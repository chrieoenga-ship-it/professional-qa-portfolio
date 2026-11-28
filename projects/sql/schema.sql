-- Schema for SQL validation.
-- Every customer column is TEXT on purpose: the raw values are loaded exactly as they appear in
-- the CSV, so SQL can detect type and format problems instead of SQLite silently converting them.

DROP TABLE IF EXISTS customers;
CREATE TABLE customers (
    row_number        INTEGER PRIMARY KEY,   -- 1-based record number in the CSV (header excluded)
    customer_id       TEXT,
    first_name        TEXT,
    last_name         TEXT,
    email             TEXT,
    phone             TEXT,
    age               TEXT,
    gender            TEXT,
    country           TEXT,
    city              TEXT,
    registration_date TEXT,
    account_status    TEXT,
    annual_income     TEXT
);

-- Reference tables, filled from config/validation_rules.json by src/database.py
DROP TABLE IF EXISTS ref_category;
CREATE TABLE ref_category (
    column_name TEXT NOT NULL,
    value       TEXT NOT NULL,
    PRIMARY KEY (column_name, value)
);

DROP TABLE IF EXISTS ref_country_city;
CREATE TABLE ref_country_city (
    country TEXT NOT NULL,
    city    TEXT NOT NULL,
    PRIMARY KEY (country, city)
);

DROP TABLE IF EXISTS ref_required_field;
CREATE TABLE ref_required_field (
    column_name TEXT PRIMARY KEY
);
