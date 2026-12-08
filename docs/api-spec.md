# Milestone 4: API Specification

**Oncosaic – Global Cancer Data Explorer**

**Group members:** Matthew Yue, Jaden Li, Tianchen Chu, Jiahang Ding

## I. Business API Routes

### 1. Top Cancer Types by Total Deaths

**Description of the functionality of the route:** Finds the top cancer types by total deaths across countries available in the database in a selected year.

**Request path:** `GET /cancer/cancer-types/top-global`

**Request parameters, types, and descriptions:**

| Parameter | Location | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `year` | Query | integer | No | `2023` | Between 2001 and 2023; filters `CancerStatistic.year`. |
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

### 2. Regional Cancer Mortality Rankings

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

### 3. Healthcare Spending vs. Cancer Mortality

**Description of the functionality of the route:** Finds countries where healthcare spending as a percentage of GDP and cancer mortality rates among people aged 50–69 both increased between two years. It returns up to three cancer types with the largest mortality percentage increases in each country.

**Request path:** `GET /cancer/burden/spending-change`

**Request parameters, types, and descriptions:**

| Parameter | Location | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `start_year` | Query | integer | No | `2001` | Between 2001 and 2023; baseline year. |
| `end_year` | Query | integer | No | `2023` | Between 2001 and 2023; comparison year. |

**Query parameters (parameters used in the SQL query):**

| Parameter | SQL use |
|---|---|
| `start_year` | Selects baseline mortality and healthcare expenditure values. |
| `end_year` | Selects comparison-year mortality and healthcare expenditure values. |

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

### 4. Changes in Gender Disparities in Cancer Mortality

**Description of the functionality of the route:** Compares male-to-female mortality ratios among people aged 50–69 between two years and returns up to three cancer types with the largest absolute changes per country. Breast, prostate, cervical, and ovarian cancers are excluded.

**Request path:** `GET /cancer/burden/sex-ratio-change`

**Request parameters, types, and descriptions:**

| Parameter | Location | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `start_year` | Query | integer | No | `2001` | Between 2001 and 2023; baseline year. |
| `end_year` | Query | integer | No | `2023` | Between 2001 and 2023; comparison year. |

**Query parameters (parameters used in the SQL query):**

| Parameter | SQL use |
|---|---|
| `start_year` | Selects the baseline year. |
| `end_year` | Selects the comparison year. |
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

### 5. International Clinical Trial Collaboration

**Description of the functionality of the route:** Counts shared clinical trials between country pairs by cancer type during the selected period. Includes pairs with at least two shared trials and returns the top three ranks within each cancer type.

**Request path:** `GET /cancer/trials/collaborations`

**Request parameters, types, and descriptions:**

| Parameter | Location | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `start_year` | Query | integer | No | `2001` | Between 2001 and 2023; includes trials starting January 1 of this year or later. |
| `end_year` | Query | integer | No | `2023` | Between 2001 and 2023; includes trials starting before January 1 of the following year. |
| `type_id` | Query | integer | No | Omitted | Filters one cancer type; omission includes all mapped types, still grouped separately by type. |

**Query parameters (parameters used in the SQL query):**

| Parameter | SQL use |
|---|---|
| `start_date` | Derived as January 1 of start_year; inclusive trial-start lower bound. |
| `end_date` | Derived as January 1 following end_year; exclusive trial-start upper bound. |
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

### 6. Cancer Mortality Trends

**Description of the functionality of the route:** Calculates annual mortality rates, year-over-year percentage changes, and five-year moving averages by cancer type for the selected country.

**Request path:** `GET /cancer/burden/trend-metrics`

**Request parameters, types, and descriptions:**

| Parameter | Location | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `start_year` | Query | integer | No | `2001` | Between 2001 and 2023; first year returned. |
| `end_year` | Query | integer | No | `2023` | Between 2001 and 2023; last year returned. |
| `iso3` | Query | string | Yes | — | Exactly three characters; converted to uppercase to select the country. |
| `type_id` | Query | integer | No | Omitted | Filters one cancer type; omission includes all available types. |

**Query parameters (parameters used in the SQL query):**

| Parameter | SQL use |
|---|---|
| `start_year` | First year returned. |
| `end_year` | Last observation year included. |
| `lookback_year` | Derived as the later of 2001 and start_year minus 4 to calculate moving averages within the supported years. |
| `iso3` | Filters mortality records by the uppercase country code. |
| `type_id` | Cancer type filter; omitted means all available types. |

**Response parameters, types, and descriptions:**

| Parameter | Type | Description |
|---|---|---|
| `type_id` | integer | Cancer type ID. |
| `cancer_name` | string | Cancer type name. |
| `year` | integer | Observation year. |
| `death_rate` | number | Annual mortality rate per 100,000 people. |
| `change_pct` | number or null | Percentage change from the previous calendar year. |
| `five_year_mean` | number or null | Mean annual mortality rate over the five-year calendar window. |

### 7. Clinical Trials Relative to Cancer Mortality

**Description of the functionality of the route:** Ranks countries by distinct trials started per 1,000 deaths in the selected year. The route uses one cancer type if specified or combines the cancer types with mortality data in that year.

**Request path:** `GET /cancer/trials/coverage`

**Request parameters, types, and descriptions:**

| Parameter | Location | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `type_id` | Query | integer | No | Omitted | Limits the results to one cancer type. Omit it to include all types with mortality data in the selected year. |
| `start_year` | Query | integer | No | `2023` | Between 2001 and 2023; the selected year. Must match `end_year`. |
| `end_year` | Query | integer | No | `2023` | Between 2001 and 2023; must match `start_year`. |

**Query parameters (parameters used in the SQL query):**

| Parameter | SQL use |
|---|---|
| `type_id` | Filters mortality records when provided. Trial mappings are restricted to the cancer types in the filtered mortality records. |
| `year` | The shared request year. Filters mortality records and requires each country to have data for every included cancer type. |
| `start_date` | January 1 of `year`; inclusive trial-start lower bound. |
| `end_date` | January 1 of the following year; exclusive trial-start upper bound. |

**Response parameters, types, and descriptions:**

| Parameter | Type | Description |
|---|---|---|
| `iso3_code` | string | Country ISO3 code. |
| `country_name` | string | Country name. |
| `total_deaths` | number | Deaths summed across the included cancer types in the selected year. |
| `trial_count` | integer | Distinct matching trials started in the selected year with a site in the country. |
| `trials_per_1000_deaths` | number | Trial starts per 1,000 deaths. |
| `coverage_rank` | integer | Dense rank, highest trials-per-death ratio first. |

### 8. Clinical Trials Relative to Economic Size

**Description of the functionality of the route:** Calculates distinct trials started per billion international dollars of PPP GDP for each country in the selected year and ranks countries by this ratio.

**Request path:** `GET /cancer/trials/activity-by-gdp`

**Request parameters, types, and descriptions:**

| Parameter | Location | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `year` | Query | integer | No | `2023` | Between 2001 and 2023; the GDP and trial-start year. |
| `type_id` | Query | integer | No | Omitted | Filters trial mappings to one cancer type; omission counts trials with any `TrialCancer` mapping once per country. |

**Query parameters (parameters used in the SQL query):**

| Parameter | SQL use |
|---|---|
| `year` | Selects PPP GDP per capita and population for the selected year. |
| `start_date` | January 1 of `year`; inclusive trial-start lower bound. |
| `end_date` | January 1 of the following year; exclusive trial-start upper bound. |
| `type_id` | Filters trial mappings; omitted means trials with any cancer-type mapping. |

**Response parameters, types, and descriptions:**

| Parameter | Type | Description |
|---|---|---|
| `iso3_code` | string | Country ISO3 code. |
| `country_name` | string | Country name. |
| `annual_gdp` | number | PPP GDP per capita multiplied by population for the selected year, in current international dollars. |
| `trial_count` | integer | Distinct matching trials started in the selected year with a site in the country. |
| `trials_per_billion_gdp` | number | Trial starts per billion international dollars of GDP in the selected year. |
| `activity_rank` | integer | Dense rank, highest trials-to-GDP ratio first. |

### 9. Annual Country Cancer Rates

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

### 10. World Bank Indicator Catalog

**Description of the functionality of the route:** Lists available World Bank indicators for the indicator selector.

**Request path:** `GET /indicators`

**Request parameters, types, and descriptions:**

None.

**Query parameters (parameters used in the SQL query):**

None.

**Response parameters, types, and descriptions:**

| Parameter | Type | Description |
|---|---|---|
| `wb_code` | string | World Bank indicator code. |
| `indicator_name` | string | Indicator name. |

### 11. Annual World Bank Indicator Values

**Description of the functionality of the route:** Returns annual observations for the selected country, indicator, and year range.

**Request path:** `GET /indicators/values`

**Request parameters, types, and descriptions:**

| Parameter | Location | Type | Required | Default | Description |
|---|---|---|---|---|---|
| `iso3` | Query | string | Yes | — | Three-letter country code, case-insensitive. |
| `wb_code` | Query | string | Yes | — | World Bank indicator code, case-insensitive. |
| `start_year` | Query | integer | Yes | — | Inclusive first year, between 2001 and 2023. |
| `end_year` | Query | integer | Yes | — | Inclusive last year, between 2001 and 2023. Must be at least `start_year`. |

**Query parameters (parameters used in the SQL query):**

| Parameter | SQL use |
|---|---|
| `iso3` | Filters observations to the country code. |
| `wb_code` | Filters observations to the indicator code. |
| `start_year` | Inclusive lower year bound. |
| `end_year` | Inclusive upper year bound. |

**Response parameters, types, and descriptions:**

| Parameter | Type | Description |
|---|---|---|
| `year` | integer | Observation year. |
| `value` | number or null | Stored indicator value. |
| `unit` | string or null | Indicator unit. |

### 12. World Bank Indicator Values by Year

`GET /indicators/values-by-year` returns non-null indicator values across countries for one year.

| Query parameter | Type | Description |
|---|---|---|
| `year` | integer | Required. A year from 2001 through 2023. |
| `wb_code` | string | Required. Repeat this parameter for up to three indicator codes. Codes are matched case-insensitively. |

The response is an array of rows ordered by indicator code and country code. Each row contains `iso3_code` (string), `wb_code` (string), `value` (number), and `unit` (string or null).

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
