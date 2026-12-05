"""Query routes: runs on http://localhost:8000/cancer/"""

from fastapi import APIRouter, HTTPException, Query
from datetime import date

from ..config import FIRST_DATA_YEAR
from ..db import query

router = APIRouter(prefix="/cancer", tags=["cancer"])



"""query 1"""
@router.get("/cancer-types/top-global")
def top_cancer_types_global(
    year: int = Query(2023, ge=FIRST_DATA_YEAR, description="Year to rank by"),
    limit: int = Query(10, ge=1, le=50, description="Number of cancer types to return"),
):
    """Top cancer types worldwide ranked by total deaths in a given year."""
    sql = """
        SELECT
            t.cancer_name,
            SUM(s.value) AS global_deaths,
            DENSE_RANK() OVER (ORDER BY SUM(s.value) DESC NULLS LAST) AS global_rank
        FROM CancerStatistic s
        JOIN CancerType t ON s.type_id = t.type_id
        WHERE s.measure = 'Deaths'
          AND s.metric = 'Number'
          AND s.sex = 'Both'
          AND s.age_group = 'All ages'
          AND s.year = %(year)s
        GROUP BY t.type_id, t.cancer_name
        ORDER BY global_rank
        LIMIT %(limit)s
    """
    return query(sql, {"year": year, "limit": limit})




"""query 2"""
TOP_BY_COUNTRY_SQL = """
    WITH ranked AS (
        SELECT
            s.iso3_code,
            s.type_id,
            s.value AS death_rate,
            ROW_NUMBER() OVER (PARTITION BY s.iso3_code ORDER BY s.value DESC) AS rn
        FROM CancerStatistic s
        WHERE s.measure = 'Deaths'
          AND s.metric = 'Rate'
          AND s.sex = 'Both'
          AND s.age_group = 'All ages'
          AND s.year = %(year)s
          AND s.value IS NOT NULL
          AND (%(iso3)s IS NULL OR s.iso3_code = %(iso3)s)
    )
    SELECT
        c.iso3_code,
        c.country_name,
        t.cancer_name,
        r.death_rate,
        r.rn AS country_rank
    FROM ranked r
    JOIN Country c ON c.iso3_code = r.iso3_code
    JOIN CancerType t ON t.type_id = r.type_id
    WHERE r.rn <= %(top_n)s
    ORDER BY c.country_name, r.rn
"""

@router.get("/countries/top-cancers")
def top_cancers_all_countries(
    year: int = Query(2023, ge=FIRST_DATA_YEAR, description="Year to rank by"),
    top_n: int = Query(5, ge=1, le=20, description="Cancer types per country"),
):
    """Top N cancer types by death rate for every country in a given year."""
    return query(TOP_BY_COUNTRY_SQL, {"year": year, "top_n": top_n, "iso3": None})


@router.get("/countries/{iso3}/top-cancers")
def top_cancers_one_country(
    iso3: str,
    year: int = Query(2023, ge=FIRST_DATA_YEAR, description="Year to rank by"),
    top_n: int = Query(5, ge=1, le=20, description="Number of cancer types"),
):
    """Top N cancer types by death rate for one country in given year"""
    rows = query(TOP_BY_COUNTRY_SQL, {"year": year, "top_n": top_n, "iso3": iso3.upper()})
    if not rows:
        raise HTTPException(status_code=404, detail=f"No data for country '{iso3}' in {year}")
    return rows

@router.get("/burden/country-rates")
def cancer_country_rates(
    year: int = Query(2023, ge=FIRST_DATA_YEAR, le=2023),
):
    """Return cancer rates, with the stored Number and Percent for mortality rows."""
    return query(
        """
        SELECT s.iso3_code, c.country_name, s.type_id, t.cancer_name,
               s.measure, s.value AS rate,
               n.value AS death_count, p.value AS death_share
        FROM CancerStatistic s
        JOIN Country c ON c.iso3_code = s.iso3_code
        JOIN CancerType t ON t.type_id = s.type_id
        LEFT JOIN CancerStatistic n
          ON (n.iso3_code, n.type_id, n.year, n.sex, n.age_group, n.measure)
           = (s.iso3_code, s.type_id, s.year, s.sex, s.age_group, s.measure)
         AND s.measure = 'Deaths' AND n.metric = 'Number'
        LEFT JOIN CancerStatistic p
          ON (p.iso3_code, p.type_id, p.year, p.sex, p.age_group, p.measure)
           = (s.iso3_code, s.type_id, s.year, s.sex, s.age_group, s.measure)
         AND s.measure = 'Deaths' AND p.metric = 'Percent'
        WHERE s.year = %(year)s
          AND s.measure IN ('Deaths', 'Incidence')
          AND s.metric = 'Rate'
          AND s.sex = 'Both'
          AND s.age_group = 'All ages'
          AND s.value IS NOT NULL
        ORDER BY t.cancer_name, s.iso3_code, s.measure
        """,
        {"year": year},
    )


@router.get("/burden/trends")
def cancer_burden_trends(
    iso3: str = Query(..., min_length=3, max_length=3),
    type_id: int = Query(..., description="Cancer type ID"),
    start_year: int = Query(FIRST_DATA_YEAR, ge=FIRST_DATA_YEAR, le=2023),
    end_year: int = Query(2023, ge=FIRST_DATA_YEAR, le=2023),
    sex: str = Query("Both"),
    age_group: str = Query("All ages"),
    measure: str = Query("Deaths"),
    metric: str = Query("Rate"),
):
    """Return yearly cancer statistics for one country and cancer type."""
    if start_year > end_year:
        raise HTTPException(
            status_code=422,
            detail="start_year must be less than or equal to end_year",
        )

    sql = """
        SELECT
            c.country_name,
            t.cancer_name,
            s.year,
            s.sex,
            s.age_group,
            s.measure,
            s.metric,
            s.value
        FROM CancerStatistic s
        JOIN Country c ON c.iso3_code = s.iso3_code
        JOIN CancerType t ON t.type_id = s.type_id
        WHERE s.iso3_code = %(iso3)s
          AND s.type_id = %(type_id)s
          AND s.year BETWEEN %(start_year)s AND %(end_year)s
          AND s.sex = %(sex)s
          AND s.age_group = %(age_group)s
          AND s.measure = %(measure)s
          AND s.metric = %(metric)s
        ORDER BY s.year
    """

    return query(
        sql,
        {
            "iso3": iso3.upper(),
            "type_id": type_id,
            "start_year": start_year,
            "end_year": end_year,
            "sex": sex,
            "age_group": age_group,
            "measure": measure,
            "metric": metric,
        },
    )

@router.get("/burden/regional-mortality-rank")
def regional_mortality_rank(year: int = Query(2023, ge=FIRST_DATA_YEAR, le=2023)):
    sql = """
        WITH country_rates AS (
        SELECT
            s.iso3_code,
            c.country_name,
            c.region,
            SUM(s.value) AS total_death_rate
        FROM CancerStatistic s
        JOIN Country c ON s.iso3_code = c.iso3_code
        WHERE s.measure = 'Deaths'
            AND s.metric = 'Rate'
            AND s.sex = 'Both'
            AND s.age_group = 'All ages'
            AND s.year = %(year)s
            AND s.value IS NOT NULL
        GROUP BY
            s.iso3_code,
            c.country_name,
            c.region
        ),
        ranked AS (
        SELECT *,
            DENSE_RANK() OVER (
                PARTITION BY region
                ORDER BY total_death_rate DESC
            ) AS region_rank
        FROM country_rates
        )
        SELECT
        region,
        country_name,
        total_death_rate,
        region_rank
        FROM ranked
        WHERE region_rank <= 5
        ORDER BY region, region_rank;
    """

    return query(sql, {"year": year})

@router.get("/burden/spending-change")
def cancer_burden_spending_change(
    start_year: int = Query(FIRST_DATA_YEAR, ge=FIRST_DATA_YEAR, le=2023),
    end_year: int = Query(2023, ge=FIRST_DATA_YEAR, le=2023),
    top_n: int = Query(3, ge=1, le=20),
):
    """Rank rising cancer death rates in countries with rising health spending share."""
    if start_year >= end_year:
        raise HTTPException(
            status_code=422,
            detail="start_year must be earlier than end_year",
        )

    sql = """
        WITH base AS (
            SELECT
                s.iso3_code,
                s.type_id,
                s.year,
                s.value AS death_rate,
                i.value AS health_share
            FROM CancerStatistic AS s
            JOIN CountryIndicator AS i
                ON s.iso3_code = i.iso3_code
               AND s.year = i.year
            WHERE s.measure = 'Deaths'
              AND s.metric = 'Rate'
              AND s.sex = 'Both'
              AND s.age_group = '50-69 years'
              AND s.year IN (%(start_year)s, %(end_year)s)
              AND i.wb_code = 'SH.XPD.CHEX.GD.ZS'
              AND s.value IS NOT NULL
              AND i.value IS NOT NULL
        ),
        two_years AS (
            SELECT
                iso3_code,
                type_id,
                MAX(death_rate) FILTER (WHERE year = %(start_year)s) AS start_rate,
                MAX(death_rate) FILTER (WHERE year = %(end_year)s) AS end_rate,
                MAX(health_share) FILTER (WHERE year = %(start_year)s) AS start_share,
                MAX(health_share) FILTER (WHERE year = %(end_year)s) AS end_share
            FROM base
            GROUP BY iso3_code, type_id
            HAVING COUNT(DISTINCT year) = 2
        ),
        changes AS (
            SELECT
                iso3_code,
                type_id,
                100.0 * (end_rate - start_rate) / NULLIF(start_rate, 0)
                    AS death_change_pct,
                end_share - start_share AS spending_change_points
            FROM two_years
            WHERE end_share > start_share
              AND end_rate > start_rate
              AND start_rate > 0
        ),
        ranked AS (
            SELECT
                *,
                ROW_NUMBER() OVER (
                    PARTITION BY iso3_code
                    ORDER BY death_change_pct DESC, type_id
                ) AS country_rank
            FROM changes
        )
        SELECT
            r.iso3_code,
            c.country_name,
            r.type_id,
            t.cancer_name,
            ROUND(r.spending_change_points::numeric, 2) AS spending_change_points,
            ROUND(r.death_change_pct::numeric, 2) AS death_change_pct,
            r.country_rank
        FROM ranked AS r
        JOIN Country AS c ON c.iso3_code = r.iso3_code
        JOIN CancerType AS t ON t.type_id = r.type_id
        WHERE r.country_rank <= %(top_n)s
        ORDER BY c.country_name, r.iso3_code, r.country_rank
    """

    return query(
        sql,
        {"start_year": start_year, "end_year": end_year, "top_n": top_n},
    )

@router.get("/burden/sex-ratio-change")
def cancer_burden_sex_ratio_change(
    start_year: int = Query(FIRST_DATA_YEAR, ge=FIRST_DATA_YEAR, le=2023),
    end_year: int = Query(2023, ge=FIRST_DATA_YEAR, le=2023),
    top_n: int = Query(3, ge=1, le=20),
):
    """Rank changes in male-to-female cancer death-rate ratios by country."""
    if start_year >= end_year:
        raise HTTPException(
            status_code=422,
            detail="start_year must be earlier than end_year",
        )

    sql = """
        WITH sex_rates AS (
            SELECT
                s.iso3_code,
                s.type_id,
                s.year,
                MAX(s.value) FILTER (WHERE s.sex = 'Male') AS male_rate,
                MAX(s.value) FILTER (WHERE s.sex = 'Female') AS female_rate
            FROM CancerStatistic AS s
            WHERE s.measure = 'Deaths'
              AND s.metric = 'Rate'
              AND s.age_group = '50-69 years'
              AND s.sex IN ('Male', 'Female')
              AND s.year IN (%(start_year)s, %(end_year)s)
              AND s.value > 0
            GROUP BY s.iso3_code, s.type_id, s.year
            HAVING COUNT(DISTINCT s.sex) = 2
        ),
        ratios AS (
            SELECT
                iso3_code,
                type_id,
                MAX(male_rate / female_rate)
                    FILTER (WHERE year = %(start_year)s) AS start_ratio,
                MAX(male_rate / female_rate)
                    FILTER (WHERE year = %(end_year)s) AS end_ratio
            FROM sex_rates
            GROUP BY iso3_code, type_id
            HAVING COUNT(DISTINCT year) = 2
        ),
        ranked AS (
            SELECT
                r.iso3_code,
                r.type_id,
                t.cancer_name,
                r.start_ratio,
                r.end_ratio,
                r.end_ratio - r.start_ratio AS ratio_change,
                ROW_NUMBER() OVER (
                    PARTITION BY r.iso3_code
                    ORDER BY ABS(r.end_ratio - r.start_ratio) DESC, r.type_id
                ) AS country_rank
            FROM ratios AS r
            JOIN CancerType AS t ON t.type_id = r.type_id
            WHERE t.cancer_name NOT ILIKE ALL (%(excluded_patterns)s::text[])
        )
        SELECT
            r.iso3_code,
            c.country_name,
            r.type_id,
            r.cancer_name,
            ROUND(r.start_ratio::numeric, 2) AS start_ratio,
            ROUND(r.end_ratio::numeric, 2) AS end_ratio,
            ROUND(r.ratio_change::numeric, 2) AS ratio_change,
            r.country_rank
        FROM ranked AS r
        JOIN Country AS c ON c.iso3_code = r.iso3_code
        WHERE r.country_rank <= %(top_n)s
        ORDER BY c.country_name, r.iso3_code, r.country_rank
    """

    return query(
        sql,
        {
            "start_year": start_year,
            "end_year": end_year,
            "top_n": top_n,
            "excluded_patterns": ["%breast%", "%prostat%", "%cervic%", "%ovari%"],
        },
    )

@router.get("/trials/collaborations")
def trial_collaborations(
    start_year: int = Query(FIRST_DATA_YEAR, ge=FIRST_DATA_YEAR, le=9998),
    end_year: int = Query(2023, ge=FIRST_DATA_YEAR, le=9998),
    min_shared_trials: int = Query(2, ge=1),
    top_ranks: int = Query(3, ge=1, le=20),
    type_id: int | None = Query(None),
):
    """Rank country pairs by shared clinical trials for each cancer type."""
    if start_year > end_year:
        raise HTTPException(
            status_code=422,
            detail="start_year must be less than or equal to end_year",
        )

    sql = """
        WITH sites AS (
            SELECT DISTINCT s.nct_id, s.iso3_code
            FROM TrialSite AS s
            JOIN ClinicalTrial AS tr ON tr.nct_id = s.nct_id
            WHERE tr.start_date >= %(start_date)s
              AND tr.start_date < %(end_date)s
        ),
        pairs AS (
            SELECT
                a.iso3_code AS country1_iso3,
                b.iso3_code AS country2_iso3,
                a.nct_id
            FROM sites AS a
            JOIN sites AS b
                ON a.nct_id = b.nct_id
               AND a.iso3_code < b.iso3_code
        ),
        collaboration AS (
            SELECT
                p.country1_iso3,
                p.country2_iso3,
                tc.type_id,
                COUNT(DISTINCT p.nct_id) AS shared_trials
            FROM pairs AS p
            JOIN TrialCancer AS tc ON tc.nct_id = p.nct_id
            WHERE (%(type_id)s::int IS NULL OR tc.type_id = %(type_id)s)
            GROUP BY p.country1_iso3, p.country2_iso3, tc.type_id
            HAVING COUNT(DISTINCT p.nct_id) >= %(min_shared_trials)s
        ),
        ranked AS (
            SELECT
                *,
                DENSE_RANK() OVER (
                    PARTITION BY type_id
                    ORDER BY shared_trials DESC
                ) AS pair_rank
            FROM collaboration
        )
        SELECT
            r.type_id,
            t.cancer_name,
            r.country1_iso3,
            c1.country_name AS country1,
            r.country2_iso3,
            c2.country_name AS country2,
            r.shared_trials,
            r.pair_rank
        FROM ranked AS r
        JOIN Country AS c1 ON c1.iso3_code = r.country1_iso3
        JOIN Country AS c2 ON c2.iso3_code = r.country2_iso3
        JOIN CancerType AS t ON t.type_id = r.type_id
        WHERE r.pair_rank <= %(top_ranks)s
        ORDER BY t.cancer_name, r.type_id, r.pair_rank,
                 r.country1_iso3, r.country2_iso3
    """

    return query(
        sql,
        {
            "start_date": date(start_year, 1, 1),
            "end_date": date(end_year + 1, 1, 1),
            "min_shared_trials": min_shared_trials,
            "top_ranks": top_ranks,
            "type_id": type_id,
        },
    )

@router.get("/burden/trend-metrics")
def cancer_burden_trend_metrics(
    start_year: int = Query(FIRST_DATA_YEAR, ge=FIRST_DATA_YEAR, le=2023),
    end_year: int = Query(2023, ge=FIRST_DATA_YEAR, le=2023),
    iso3: str | None = Query(None, min_length=3, max_length=3),
    type_id: int | None = Query(None),
):
    """Return annual death rates, year-over-year changes, and five-year means."""
    if start_year > end_year:
        raise HTTPException(
            status_code=422,
            detail="start_year must be less than or equal to end_year",
        )

    sql = """
        WITH trends AS (
            SELECT
                s.iso3_code,
                s.type_id,
                s.year,
                s.value AS death_rate,
                LAG(s.year) OVER w AS previous_year,
                LAG(s.value) OVER w AS previous_rate,
                AVG(s.value) OVER w5 AS moving_average,
                COUNT(*) OVER w5 AS observations
            FROM CancerStatistic AS s
            WHERE s.measure = 'Deaths'
              AND s.metric = 'Rate'
              AND s.sex = 'Both'
              AND s.age_group = 'All ages'
              AND s.year BETWEEN %(lookback_year)s AND %(end_year)s
              AND s.value IS NOT NULL
              AND (%(iso3)s::text IS NULL OR s.iso3_code = %(iso3)s)
              AND (%(type_id)s::int IS NULL OR s.type_id = %(type_id)s)
            WINDOW
                w AS (PARTITION BY s.iso3_code, s.type_id ORDER BY s.year),
                w5 AS (w RANGE BETWEEN 4 PRECEDING AND CURRENT ROW)
        )
        SELECT
            s.iso3_code,
            c.country_name,
            s.type_id,
            t.cancer_name,
            s.year,
            s.death_rate,
            CASE WHEN s.previous_year = s.year - 1
                THEN 100.0 * (s.death_rate - s.previous_rate)
                     / NULLIF(s.previous_rate, 0)
            END AS change_pct,
            CASE WHEN s.observations = 5
                THEN s.moving_average
            END AS five_year_mean
        FROM trends AS s
        JOIN Country AS c ON c.iso3_code = s.iso3_code
        JOIN CancerType AS t ON t.type_id = s.type_id
        WHERE s.year >= %(start_year)s
        ORDER BY c.country_name, s.iso3_code, t.cancer_name, s.type_id, s.year
    """

    return query(
        sql,
        {
            "start_year": start_year,
            "end_year": end_year,
            "lookback_year": max(FIRST_DATA_YEAR, start_year - 4),
            "iso3": iso3.upper() if iso3 is not None else None,
            "type_id": type_id,
        },
    )

@router.get("/trials/coverage")
def trial_coverage(
    type_id: int | None = Query(None, description="Optional cancer type ID"),
    start_year: int = Query(2019, ge=FIRST_DATA_YEAR, le=2023),
    end_year: int = Query(2023, ge=FIRST_DATA_YEAR, le=2023),
):
    """Rank countries by cancer trials started per 1,000 reported deaths."""
    if start_year > end_year:
        raise HTTPException(
            status_code=422,
            detail="start_year must be less than or equal to end_year",
        )

    sql = """
        WITH mortality AS (
            SELECT s.iso3_code, s.year, s.type_id, s.value
            FROM CancerStatistic AS s
            WHERE (%(type_id)s::int IS NULL OR s.type_id = %(type_id)s)
              AND s.measure = 'Deaths'
              AND s.metric = 'Number'
              AND s.sex = 'Both'
              AND s.age_group = 'All ages'
              AND s.year BETWEEN %(start_year)s AND %(end_year)s
              AND s.value IS NOT NULL
        ),
        deaths AS (
            SELECT iso3_code, SUM(value) AS total_deaths
            FROM mortality
            GROUP BY iso3_code
            HAVING COUNT(DISTINCT (year, type_id)) = %(year_count)s * (
                SELECT COUNT(DISTINCT type_id) FROM mortality
            )
               AND SUM(value) > 0
        ),
        trials AS (
            SELECT
                s.iso3_code,
                COUNT(DISTINCT tr.nct_id) AS trial_count
            FROM ClinicalTrial AS tr
            JOIN TrialSite AS s ON s.nct_id = tr.nct_id
            JOIN TrialCancer AS tc ON tc.nct_id = tr.nct_id
            WHERE tc.type_id IN (SELECT type_id FROM mortality)
              AND tr.start_date >= %(start_date)s
              AND tr.start_date < %(end_date)s
            GROUP BY s.iso3_code
        ),
        coverage AS (
            SELECT
                c.iso3_code,
                c.country_name,
                d.total_deaths,
                COALESCE(t.trial_count, 0) AS trial_count,
                1000.0 * COALESCE(t.trial_count, 0) / d.total_deaths
                    AS trials_per_1000_deaths
            FROM deaths AS d
            JOIN Country AS c ON c.iso3_code = d.iso3_code
            LEFT JOIN trials AS t ON t.iso3_code = d.iso3_code
        )
        SELECT
            iso3_code,
            country_name,
            total_deaths,
            trial_count,
            trials_per_1000_deaths,
            DENSE_RANK() OVER (
                ORDER BY trials_per_1000_deaths DESC
            ) AS coverage_rank
        FROM coverage
        ORDER BY coverage_rank, country_name, iso3_code
    """

    return query(
        sql,
        {
            "type_id": type_id,
            "start_year": start_year,
            "end_year": end_year,
            "year_count": end_year - start_year + 1,
            "start_date": date(start_year, 1, 1),
            "end_date": date(end_year + 1, 1, 1),
        },
    )

@router.get("/trials/activity-by-gdp")
def trial_activity_by_gdp(
    start_year: int = Query(2019, ge=FIRST_DATA_YEAR, le=2023),
    end_year: int = Query(2023, ge=FIRST_DATA_YEAR, le=2023),
    type_id: int | None = Query(None, description="Optional cancer type ID"),
):
    """Rank countries by cancer trial starts relative to cumulative PPP GDP."""
    if start_year > end_year:
        raise HTTPException(
            status_code=422,
            detail="start_year must be less than or equal to end_year",
        )

    sql = """
        WITH economy AS (
            SELECT
                g.iso3_code,
                SUM(g.value * p.value) AS cumulative_gdp
            FROM CountryIndicator AS g
            JOIN CountryIndicator AS p
                ON p.iso3_code = g.iso3_code
               AND p.year = g.year
            WHERE g.wb_code = 'NY.GDP.PCAP.PP.CD'
              AND p.wb_code = 'SP.POP.TOTL'
              AND g.year BETWEEN %(start_year)s AND %(end_year)s
              AND g.value > 0
              AND p.value > 0
            GROUP BY g.iso3_code
            HAVING COUNT(DISTINCT g.year) = %(year_count)s
        ),
        trials AS (
            SELECT
                s.iso3_code,
                COUNT(DISTINCT tr.nct_id) AS trial_count
            FROM ClinicalTrial AS tr
            JOIN TrialSite AS s ON s.nct_id = tr.nct_id
            WHERE tr.start_date >= %(start_date)s
              AND tr.start_date < %(end_date)s
              AND EXISTS (
                  SELECT 1
                  FROM TrialCancer AS tc
                  WHERE tc.nct_id = tr.nct_id
                    AND (
                        %(type_id)s::int IS NULL
                        OR tc.type_id = %(type_id)s
                    )
              )
            GROUP BY s.iso3_code
        ),
        activity AS (
            SELECT
                c.iso3_code,
                c.country_name,
                e.cumulative_gdp,
                COALESCE(t.trial_count, 0) AS trial_count,
                1000000000.0 * COALESCE(t.trial_count, 0) / e.cumulative_gdp
                    AS trials_per_billion_gdp
            FROM economy AS e
            JOIN Country AS c ON c.iso3_code = e.iso3_code
            LEFT JOIN trials AS t ON t.iso3_code = e.iso3_code
        )
        SELECT
            iso3_code,
            country_name,
            cumulative_gdp,
            trial_count,
            trials_per_billion_gdp,
            DENSE_RANK() OVER (
                ORDER BY trials_per_billion_gdp DESC
            ) AS activity_rank
        FROM activity
        ORDER BY activity_rank, country_name, iso3_code
    """

    return query(
        sql,
        {
            "start_year": start_year,
            "end_year": end_year,
            "year_count": end_year - start_year + 1,
            "start_date": date(start_year, 1, 1),
            "end_date": date(end_year + 1, 1, 1),
            "type_id": type_id,
        },
    )
