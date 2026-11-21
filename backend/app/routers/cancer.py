"""Query routes: runs on http://localhost:8000/cancer/"""

from fastapi import APIRouter, HTTPException, Query

from ..db import query

router = APIRouter(prefix="/cancer", tags=["cancer"])



"""query 1"""
@router.get("/cancer-types/top-global")
def top_cancer_types_global(
    year: int = Query(2023, description="Year to rank by"),
    limit: int = Query(10, ge=1, le=50, description="Number of cancer types to return"),
):
    """Top cancer types worldwide ranked by total deaths in a given year."""
    sql = """
        SELECT
            t.cancer_name,
            SUM(s.value) AS global_deaths,
            DENSE_RANK() OVER (ORDER BY SUM(s.value) DESC) AS global_rank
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
    year: int = Query(2023, description="Year to rank by"),
    top_n: int = Query(5, ge=1, le=20, description="Cancer types per country"),
):
    """Top N cancer types by death rate for every country in a given year."""
    return query(TOP_BY_COUNTRY_SQL, {"year": year, "top_n": top_n, "iso3": None})


@router.get("/countries/{iso3}/top-cancers")
def top_cancers_one_country(
    iso3: str,
    year: int = Query(2023, description="Year to rank by"),
    top_n: int = Query(5, ge=1, le=20, description="Number of cancer types"),
):
    """Top N cancer types by death rate for one country in given year"""
    rows = query(TOP_BY_COUNTRY_SQL, {"year": year, "top_n": top_n, "iso3": iso3.upper()})
    if not rows:
        raise HTTPException(status_code=404, detail=f"No data for country '{iso3}' in {year}")
    return rows

