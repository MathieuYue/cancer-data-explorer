-- parent table
CREATE TABLE IF NOT EXISTS Country (
    iso3_code CHAR(3) PRIMARY KEY,
    country_name VARCHAR(100) NOT NULL,
    region VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS CancerType (
    type_id INT PRIMARY KEY,
    cancer_name VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS RiskFactor (
    risk_id INT PRIMARY KEY,
    risk_name VARCHAR(100) NOT NULL UNIQUE,
    category VARCHAR(100),
    unit VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS Indicator (
    wb_code VARCHAR(50) PRIMARY KEY,
    indicator_name VARCHAR(255) NOT NULL,
    unit VARCHAR(100),
    category VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS ClinicalTrial (
    nct_id VARCHAR(20) PRIMARY KEY,
    start_date DATE,
    status VARCHAR(100)
);

-- child table
CREATE TABLE IF NOT EXISTS CancerStatistic (
    stat_id BIGINT PRIMARY KEY,
    iso3_code CHAR(3) NOT NULL REFERENCES Country(iso3_code),
    type_id INT NOT NULL REFERENCES CancerType(type_id),
    year INT NOT NULL,
    sex VARCHAR(20) NOT NULL,
    age_group VARCHAR(50) NOT NULL,
    measure VARCHAR(50) NOT NULL,
    metric VARCHAR(50) NOT NULL,
    value NUMERIC,
    CONSTRAINT uq_cancer_stat
        UNIQUE (iso3_code, type_id, year, sex, age_group, measure, metric)
);

CREATE TABLE IF NOT EXISTS RiskExposure (
    iso3_code CHAR(3) NOT NULL REFERENCES Country(iso3_code),
    risk_id INT NOT NULL REFERENCES RiskFactor(risk_id),
    year INT NOT NULL,
    value NUMERIC,
    PRIMARY KEY (iso3_code, risk_id, year)
);

CREATE TABLE IF NOT EXISTS CountryIndicator (
    iso3_code CHAR(3) NOT NULL REFERENCES Country(iso3_code),
    wb_code VARCHAR(50) NOT NULL REFERENCES Indicator(wb_code),
    year INT NOT NULL,
    value NUMERIC,
    PRIMARY KEY (iso3_code, wb_code, year)
);

CREATE TABLE IF NOT EXISTS TrialCondition (
    condition_id BIGINT PRIMARY KEY,
    nct_id VARCHAR(20) NOT NULL REFERENCES ClinicalTrial(nct_id),
    condition_name VARCHAR(255) NOT NULL
);

CREATE TABLE IF NOT EXISTS TrialSite (
    nct_id VARCHAR(20) NOT NULL REFERENCES ClinicalTrial(nct_id),
    site_no INT NOT NULL,
    iso3_code CHAR(3) NOT NULL REFERENCES Country(iso3_code),
    city VARCHAR(100),
    PRIMARY KEY (nct_id, site_no)
);

-- many-to-many tables

CREATE TABLE IF NOT EXISTS CancerRiskFactor (
    type_id INT NOT NULL REFERENCES CancerType(type_id),
    risk_id INT NOT NULL REFERENCES RiskFactor(risk_id),
    PRIMARY KEY (type_id, risk_id)
);

CREATE TABLE IF NOT EXISTS TrialCancer (
    nct_id VARCHAR(20) NOT NULL REFERENCES ClinicalTrial(nct_id),
    type_id INT NOT NULL REFERENCES CancerType(type_id),
    PRIMARY KEY (nct_id, type_id)
);



