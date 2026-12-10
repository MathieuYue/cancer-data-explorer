# cancer-data-explorer

## Project Overview

Cancer remains one of the major global health challenges. In 2024, 20.6 million new cases were reported, causing 9.8 million deaths worldwide. Additionally, the number of annual cancer cases is projected to increase by 67% by 2050. Although the causes, prevention, and treatment of cancer has been studied extensively and survival rates are at an all time high, the incidence and survival rates vary greatly by geography. Such great variance can be attributed to differences in economic development, healthcare accessibility, demographics, and environment and behavioral risk factors like smoking, alcohol consumption, and air pollution.

Understanding these associations is important for oncological researchers, policymakers and the general public. A large corpus of cancer related data are publicly available through sources such as Global Burden of Disease (GBD) and the World Health Organization (WHO). However, such data are often distributed across multiple datasets and platforms. Users who want to individually explore cancer outcomes in relation to different indicators are required to download, clean, and combine datasets before being able to draw meaningful comparisons.

Our project, Oncosaic, aims to address these problems by developing an interactive web application that integrates global cancer statistics with demographic, healthcare, and environment/behavioral indicators. The platform allows users to explore cancer incidence and mortality across over 200 countries and 40 cancer types based on an underlying Postgres SQL Database. Users can visualize geographic distributions, track changes in cancer mortality over time, and compare trends across countries and cancer types. The application also supports correlation analysis, enabling users to investigate potential relationships between cancer outcomes and factors such as GDP, healthcare expenditure, smoking prevalence, and air pollution.

## Database Connection

The project database is hosted on Amazon RDS using PostgreSQL.

**Preprocessing**
Run clean_all file in preprocess folder. 
Clean all raw files into one CSV per table, matching schema.sql exactly
Manully uplode every csv file to corresponding table. 


**Connection Details**

- **Host:** cancer-rds.csogzkly15on.us-east-1.rds.amazonaws.com
- **Port:** 5432
- **Database:** cancer

**Connection Instructions (DataGrip)**

1. Open DataGrip and create a PostgreSQL data source.
2. Enter your connection credencials.
3. Download the PostgreSQL driver if prompted, then click Test Connection.
4. After a successful connection, save the settings and open a query console to run SQL queries.

## Sources and References

- [Global Burden of Disease (GBD) 2023 — IHME](https://vizhub.healthdata.org/gbd-results/)
- [World Development Indicators — World Bank](https://data.worldbank.org/indicator)
- [Aggregate Analysis of ClinicalTrials.gov (AACT) — CTTI](https://aact.ctti-clinicaltrials.org/)
