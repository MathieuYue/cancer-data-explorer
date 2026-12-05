# Milestone 4: API Specification

**Oncosaic – Global Cancer Data Explorer**

**Group members:** Matthew Yue, Jaden Li, Tianchen Chu, Jiahang Ding

## I. Analytical API Routes

### 1. Top Cancer Types by Total Deaths

**Description of the functionality of the route:** Finds the top cancer types by total deaths across countries available in the database in a selected year.

**Request path:** `GET /cancer/cancer-types/top-global`

**Request parameters, types, and descriptions:**

| Parameter | Location | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `year` | Query | integer | No | `2023` | Filters `CancerStatistic.year`. Must be 2001 or later. |
| `limit` | Query | integer | No | `10` | Between 1 and 50; limits the number of returned cancer types. |

**Query parameters (parameters used in the SQL query):**

| Parameter | SQL use |
|---|---|
| `year` | Filters the observation year. |
| `limit` | Limits the number of returned cancer types. |

**Response parameters, types, and descriptions:**

| Parameter | Type | Description |
|---|---|---|
| `cancer_name` | string | Cancer type name. |
| `global_deaths` | number or null | Total reported deaths across available countries. |
| `global_rank` | integer | Dense rank by total deaths, highest first, with missing totals last. |

### 2. Top Cancer Types by Country

#### 2.1 All Countries

**Description of the functionality of the route:** Finds the cancer types with the highest mortality rates for each country in a selected year.

**Request path:** `GET /cancer/countries/top-cancers`

**Request parameters, types, and descriptions:**

| Parameter | Location | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `year` | Query | integer | No | `2023` | Filters the mortality year. Must be 2001 or later. |
| `top_n` | Query | integer | No | `5` | Between 1 and 20; limits cancer types returned per country. |

**Query parameters (parameters used in the SQL query):**

| Parameter | SQL use |
|---|---|
| `year` | Filters the observation year. |
| `top_n` | Limits cancer types returned per country. |
| `iso3` | Set internally to NULL to include all countries. |

**Response parameters, types, and descriptions:**

| Parameter | Type | Description |
|---|---|---|
| `iso3_code` | string | Country ISO3 code. |
| `country_name` | string | Country name. |
| `cancer_name` | string | Cancer type name. |
| `death_rate` | number | Mortality rate per 100,000 people. |
| `country_rank` | integer | Row-number rank within the country. |

#### 2.2 One Country

**Description of the functionality of the route:** Finds the cancer types with the highest mortality rates for a selected country and year.

**Request path:** `GET /cancer/countries/{iso3}/top-cancers`

**Request parameters, types, and descriptions:**

| Parameter | Location | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `iso3` | Path | string | Yes | — | Converted to uppercase and filters the country. |
| `year` | Query | integer | No | `2023` | Filters the mortality year. Must be 2001 or later. |
| `top_n` | Query | integer | No | `5` | Between 1 and 20; limits returned cancer types. |

**Query parameters (parameters used in the SQL query):**

| Parameter | SQL use |
|---|---|
| `iso3` | Uppercase country code used to filter records. |
| `year` | Filters the observation year. |
| `top_n` | Limits cancer types returned for the country. |

**Response parameters, types, and descriptions:**

| Parameter | Type | Description |
|---|---|---|
| `iso3_code` | string | Country ISO3 code. |
| `country_name` | string | Country name. |
| `cancer_name` | string | Cancer type name. |
| `death_rate` | number | Mortality rate per 100,000 people. |
| `country_rank` | integer | Row-number rank within the country. |

### 3. Filtered Cancer Statistics

**Description of the functionality of the route:** Retrieves cancer statistics for a country based on the selected cancer type, years, sex, age group, measure, and metric.

**Request path:** `GET /cancer/burden/trends`

**Request parameters, types, and descriptions:**

| Parameter | Location | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `iso3` | Query | string | Yes | — | Exactly 3 characters; converted to uppercase and filters the country. |
| `type_id` | Query | integer | Yes | — | Filters the cancer type. |
| `start_year` | Query | integer | No | `2001` | Between 2001 and 2023; inclusive lower year bound. |
| `end_year` | Query | integer | No | `2023` | Between 2001 and 2023; inclusive upper year bound. |
| `sex` | Query | string | No | `Both` | Exact match on the stored sex label. |
| `age_group` | Query | string | No | `All ages` | Exact match on the stored age-group label. |
| `measure` | Query | string | No | `Deaths` | Exact match on the stored measure label. |
| `metric` | Query | string | No | `Rate` | Exact match on the stored metric label. |

**Query parameters (parameters used in the SQL query):**

| Parameter | SQL use |
|---|---|
| `iso3` | Uppercase country code used to filter records. |
| `type_id` | Filters the cancer type. |
| `start_year` | Inclusive first observation year. |
| `end_year` | Inclusive last observation year. |
| `sex` | Filters the sex label. |
| `age_group` | Filters the age-group label. |
| `measure` | Filters the measure label. |
| `metric` | Filters the metric label. |

**Response parameters, types, and descriptions:**

| Parameter | Type | Description |
|---|---|---|
| `country_name` | string | Country name. |
| `cancer_name` | string | Cancer type name. |
| `year` | integer | Observation year. |
| `sex` | string | Selected sex label. |
| `age_group` | string | Selected age-group label. |
| `measure` | string | Selected measure label. |
| `metric` | string | Selected metric label. |
| `value` | number or null | Reported statistic in the selected metric. |

### 4. Regional Cancer Mortality Rankings

**Description of the functionality of the route:** For each region, returns countries in the top five dense ranks by combined cancer mortality rate for the selected year.

**Request path:** `GET /cancer/burden/regional-mortality-rank`

**Request parameters, types, and descriptions:**

| Parameter | Location | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `year` | Query | integer | No | `2023` | Between 2001 and 2023; the mortality year to rank. |

**Query parameters (parameters used in the SQL query):**

| Parameter | SQL use |
|---|---|
| `year` | Filters mortality records by `CancerStatistic.year`. |

**Response parameters, types, and descriptions:**

| Parameter | Type | Description |
|---|---|---|
| `region` | string or null | Region stored in `Country`. |
| `country_name` | string | Country name. |
| `total_death_rate` | number | Sum of available cancer-specific mortality rates per 100,000 people. |
| `region_rank` | integer | Dense rank within the region, highest combined rate first. |

### 5. Healthcare Spending vs. Cancer Mortality

**Description of the functionality of the route:** Finds countries where healthcare spending as a percentage of GDP and cancer mortality rates among people aged 50–69 both increased between two years. It returns the cancer types with the largest mortality percentage increases in each country.

**Request path:** `GET /cancer/burden/spending-change`

**Request parameters, types, and descriptions:**

| Parameter | Location | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `start_year` | Query | integer | No | `2001` | Between 2001 and 2023; baseline year. |
| `end_year` | Query | integer | No | `2023` | Between 2001 and 2023; comparison year. |
| `top_n` | Query | integer | No | `3` | Between 1 and 20; limits cancer types per country. |

**Query parameters (parameters used in the SQL query):**

| Parameter | SQL use |
|---|---|
| `start_year` | Selects baseline mortality and healthcare expenditure values. |
| `end_year` | Selects comparison-year mortality and healthcare expenditure values. |
| `top_n` | Limits ranked cancer types per country. |

**Response parameters, types, and descriptions:**

| Parameter | Type | Description |
|---|---|---|
| `iso3_code` | string | Country ISO3 code. |
| `country_name` | string | Country name. |
| `type_id` | integer | Cancer type ID. |
| `cancer_name` | string | Cancer type name. |
| `spending_change_points` | number | Increase in health expenditure share, in percentage points, rounded to 2 decimals. |
| `death_change_pct` | number | Percentage increase in mortality rate, rounded to 2 decimals. |
| `country_rank` | integer | Row-number rank within the country, largest mortality increase first. |

### 6. Changes in Gender Disparities in Cancer Mortality

**Description of the functionality of the route:** Compares male-to-female mortality ratios among people aged 50–69 between two years and returns the largest absolute changes per country. Breast, prostate, cervical, and ovarian cancers are excluded.

**Request path:** `GET /cancer/burden/sex-ratio-change`

**Request parameters, types, and descriptions:**

| Parameter | Location | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `start_year` | Query | integer | No | `2001` | Between 2001 and 2023; baseline year. |
| `end_year` | Query | integer | No | `2023` | Between 2001 and 2023; comparison year. |
| `top_n` | Query | integer | No | `3` | Between 1 and 20; limits cancer types per country. |

**Query parameters (parameters used in the SQL query):**

| Parameter | SQL use |
|---|---|
| `start_year` | Selects the baseline year. |
| `end_year` | Selects the comparison year. |
| `top_n` | Limits ranked cancer types per country. |
| `excluded_patterns` | Set internally to [%breast%, %prostat%, %cervic%, %ovari%] for case-insensitive cancer-name exclusion. |

**Response parameters, types, and descriptions:**

| Parameter | Type | Description |
|---|---|---|
| `iso3_code` | string | Country ISO3 code. |
| `country_name` | string | Country name. |
| `type_id` | integer | Cancer type ID. |
| `cancer_name` | string | Cancer type name. |
| `start_ratio` | number | Baseline male mortality rate divided by female mortality rate, rounded to 2 decimals. |
| `end_ratio` | number | Comparison-year male-to-female ratio, rounded to 2 decimals. |
| `ratio_change` | number | Comparison ratio minus baseline ratio, rounded to 2 decimals. |
| `country_rank` | integer | Row-number rank within the country, largest absolute ratio change first. |

### 7. International Clinical Trial Collaboration

**Description of the functionality of the route:** Counts shared clinical trials between country pairs for each cancer type during a selected period and ranks the pairs by the number of shared trials.

**Request path:** `GET /cancer/trials/collaborations`

**Request parameters, types, and descriptions:**

| Parameter | Location | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `start_year` | Query | integer | No | `2001` | Between 2001 and 9998; includes trials starting January 1 of this year or later. |
| `end_year` | Query | integer | No | `2023` | Between 2001 and 9998; includes trials starting before January 1 of the following year. |
| `min_shared_trials` | Query | integer | No | `2` | At least 1; minimum shared trials for each country-pair/cancer combination. |
| `top_ranks` | Query | integer | No | `3` | Between 1 and 20; maximum dense rank returned per cancer type. |
| `type_id` | Query | integer | No | Omitted | Filters one cancer type; omission includes all mapped types, still grouped separately by type. |

**Query parameters (parameters used in the SQL query):**

| Parameter | SQL use |
|---|---|
| `start_date` | Derived as January 1 of start_year; inclusive trial-start lower bound. |
| `end_date` | Derived as January 1 following end_year; exclusive trial-start upper bound. |
| `min_shared_trials` | Minimum distinct trials per country-pair/cancer combination. |
| `top_ranks` | Maximum dense rank returned per cancer type. |
| `type_id` | Filters the cancer type; omitted means no type filter. |

**Response parameters, types, and descriptions:**

| Parameter | Type | Description |
|---|---|---|
| `type_id` | integer | Cancer type ID. |
| `cancer_name` | string | Cancer type name. |
| `country1_iso3` | string | First country ISO3 code. |
| `country1` | string | First country name. |
| `country2_iso3` | string | Second country ISO3 code. |
| `country2` | string | Second country name. |
| `shared_trials` | integer | Distinct trials shared by the pair for this cancer type. |
| `pair_rank` | integer | Dense rank within the cancer type, most shared trials first. |

### 8. Cancer Mortality Trends

**Description of the functionality of the route:** Calculates annual mortality rates, year-over-year percentage changes, and five-year moving averages for each country and cancer type.

**Request path:** `GET /cancer/burden/trend-metrics`

**Request parameters, types, and descriptions:**

| Parameter | Location | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `start_year` | Query | integer | No | `2001` | Between 2001 and 2023; first year returned. |
| `end_year` | Query | integer | No | `2023` | Between 2001 and 2023; last year returned. |
| `iso3` | Query | string | No | Omitted | Exactly 3 characters when supplied; converted to uppercase; omission includes all available countries. |
| `type_id` | Query | integer | No | Omitted | Filters one cancer type; omission includes all available types. |

**Query parameters (parameters used in the SQL query):**

| Parameter | SQL use |
|---|---|
| `start_year` | First year returned. |
| `end_year` | Last observation year included. |
| `lookback_year` | Derived as the later of 2001 and start_year minus 4 to calculate moving averages within the supported years. |
| `iso3` | Uppercase country filter; omitted means all available countries. |
| `type_id` | Cancer type filter; omitted means all available types. |

**Response parameters, types, and descriptions:**

| Parameter | Type | Description |
|---|---|---|
| `iso3_code` | string | Country ISO3 code. |
| `country_name` | string | Country name. |
| `type_id` | integer | Cancer type ID. |
| `cancer_name` | string | Cancer type name. |
| `year` | integer | Observation year. |
| `death_rate` | number | Annual mortality rate per 100,000 people. |
| `change_pct` | number or null | Percentage change from the previous calendar year. |
| `five_year_mean` | number or null | Mean annual mortality rate over the five-year calendar window. |

### 9. Clinical Trials Relative to Cancer Mortality

**Description of the functionality of the route:** Ranks countries by distinct trials started per 1,000 deaths during the selected period. The route uses one cancer type if specified or combines the cancer types with mortality data during the period.

**Request path:** `GET /cancer/trials/coverage`

**Request parameters, types, and descriptions:**

| Parameter | Location | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `type_id` | Query | integer | No | Omitted | Limits the results to one cancer type. Omit it to include all types with mortality data in the period. |
| `start_year` | Query | integer | No | `2019` | Between 2001 and 2023; first mortality year and trial-start year. |
| `end_year` | Query | integer | No | `2023` | Between 2001 and 2023; last mortality year and trial-start year. |

**Query parameters (parameters used in the SQL query):**

| Parameter | SQL use |
|---|---|
| `type_id` | Filters mortality records when provided. Trial mappings are restricted to the cancer types in the filtered mortality records. |
| `start_year` | Inclusive first mortality year. |
| `end_year` | Inclusive last mortality year. |
| `year_count` | Derived as end_year minus start_year plus 1; requires each country to have mortality data for every included type in every year. |
| `start_date` | Derived as January 1 of start_year; inclusive trial-start lower bound. |
| `end_date` | Derived as January 1 following end_year; exclusive trial-start upper bound. |

**Response parameters, types, and descriptions:**

| Parameter | Type | Description |
|---|---|---|
| `iso3_code` | string | Country ISO3 code. |
| `country_name` | string | Country name. |
| `total_deaths` | number | Deaths summed across the included cancer types and years. |
| `trial_count` | integer | Distinct matching trials started in the period with a site in the country. |
| `trials_per_1000_deaths` | number | Trial starts per 1,000 deaths. |
| `coverage_rank` | integer | Dense rank, highest trials-per-death ratio first. |

### 10. Clinical Trials Relative to Economic Size

**Description of the functionality of the route:** Calculates distinct trials started per billion international dollars of cumulative PPP GDP for each country and ranks countries by this ratio.

**Request path:** `GET /cancer/trials/activity-by-gdp`

**Request parameters, types, and descriptions:**

| Parameter | Location | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `start_year` | Query | integer | No | `2019` | Between 2001 and 2023; first GDP year and trial-start year. |
| `end_year` | Query | integer | No | `2023` | Between 2001 and 2023; last GDP year and trial-start year. |
| `type_id` | Query | integer | No | Omitted | Filters trial mappings to one cancer type; omission counts trials with any `TrialCancer` mapping once per country. |

**Query parameters (parameters used in the SQL query):**

| Parameter | SQL use |
|---|---|
| `start_year` | Inclusive first GDP year. |
| `end_year` | Inclusive last GDP year. |
| `year_count` | Derived as end_year minus start_year plus 1; requires economic data for every year. |
| `start_date` | Derived as January 1 of start_year; inclusive trial-start lower bound. |
| `end_date` | Derived as January 1 following end_year; exclusive trial-start upper bound. |
| `type_id` | Filters trial mappings; omitted means trials with any cancer-type mapping. |

**Response parameters, types, and descriptions:**

| Parameter | Type | Description |
|---|---|---|
| `iso3_code` | string | Country ISO3 code. |
| `country_name` | string | Country name. |
| `cumulative_gdp` | number | Sum of annual PPP GDP estimates, in current international dollars. |
| `trial_count` | integer | Distinct matching trials started in the period with a site in the country. |
| `trials_per_billion_gdp` | number | Trial starts per billion international dollars of cumulative GDP. |
| `activity_rank` | integer | Dense rank, highest trials-to-GDP ratio first. |

### 11. Annual Country Cancer Rates

**Description of the functionality of the route:** Returns annual mortality and incidence rates by country and cancer type for all ages and both sexes. Mortality rows also include the stored death count and share of all deaths when available.

**Request path:** `GET /cancer/burden/country-rates`

**Request parameters, types, and descriptions:**

| Parameter | Location | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `year` | Query | integer | No | `2023` | Observation year, between 2001 and 2023. |

**Query parameters (parameters used in the SQL query):**

| Parameter | SQL use |
|---|---|
| `year` | Filters the rates to the requested year. The death count and share are matched to the same country, cancer type, year, and demographic group. |

**Response parameters, types, and descriptions:**

| Parameter | Type | Description |
|---|---|---|
| `iso3_code` | string | Country ISO3 code. |
| `country_name` | string | Country name. |
| `type_id` | integer | Cancer type ID. |
| `cancer_name` | string | Cancer type name. |
| `measure` | string | `Deaths` or `Incidence`. |
| `rate` | number | Stored `Rate` per 100,000 people. |
| `death_count` | number or null | Stored `Deaths` value for metric `Number`. Null when unavailable or for incidence rows. |
| `death_share` | number or null | Stored `Deaths` value for metric `Percent`, returned as a fraction. Null when unavailable or for incidence rows. |

## II. Auxiliary API Routes

### 1. API Root

**Description of the functionality of the route:** Confirms the API entry point and directs users to the interactive documentation.

**Request path:** `GET /`

**Request parameters, types, and descriptions:**

None.

**Query parameters (parameters used in the SQL query):**

None.

**Response parameters, types, and descriptions:**

| Parameter | Type | Description |
|---|---|---|
| `message` | string | `API is running. See /docs for all routes.` |

### 2. Server Health

**Description of the functionality of the route:** Checks whether the backend server responds to requests.

**Request path:** `GET /health`

**Request parameters, types, and descriptions:**

None.

**Query parameters (parameters used in the SQL query):**

None.

**Response parameters, types, and descriptions:**

| Parameter | Type | Description |
|---|---|---|
| `status` | string | `ok`. |

### 3. Database Health

**Description of the functionality of the route:** Checks database connectivity and returns the connected database name and PostgreSQL version.

**Request path:** `GET /health/db`

**Request parameters, types, and descriptions:**

None.

**Query parameters (parameters used in the SQL query):**

None.

**Response parameters, types, and descriptions:**

| Parameter | Type | Description |
|---|---|---|
| `status` | string | `ok` when the query succeeds. |
| `database` | string | Connected database name. |
| `version` | string | PostgreSQL version information. |

## III. World Bank Indicators

### List indicators

`GET /indicators` returns the indicator catalog, ordered by name and code.
Each item contains `wb_code`, `indicator_name`, `unit`, and `category`.
The unit and category can be null.

### Retrieve country-year observations

`GET /indicators/values` joins stored observations to country and indicator
metadata. Results are ordered by country code, indicator code, and year.

| Query parameter | Type | Description |
|---|---|---|
| `iso3` | string | Optional three-letter country code, such as `USA`. |
| `wb_code` | string | Optional World Bank indicator code, such as `SH.XPD.CHEX.GD.ZS`. |
| `start_year` | integer | Inclusive first year, from 2001 to 9999. Defaults to 2001. |
| `end_year` | integer | Optional inclusive last year, from 2001 to 9999. |
| `limit` | integer | Page size, from 1 to 1,000. Defaults to 100. |
| `offset` | integer | Number of matching observations to skip. Defaults to 0. |

Country and indicator codes are case-insensitive. A reversed year range returns
HTTP 422. Each observation carries the four catalog fields plus `iso3_code`,
`country_name`, `year`, and `value`. Stored null values are returned as null.
Filters that match no observations return an empty array.

Example request for U.S. health expenditure as a share of GDP:

```http
GET /indicators/values?iso3=USA&wb_code=SH.XPD.CHEX.GD.ZS&start_year=2019&end_year=2023
```
