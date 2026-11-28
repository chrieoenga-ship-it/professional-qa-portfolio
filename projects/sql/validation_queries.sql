-- SQL validation queries for the customers table (SQLite).
--
-- Each block starts with "-- name: <rule>". src/database.py runs the "setup" block first, then every
-- named query, and compares the results with the Python validators. Every query returns:
--   row_number, customer_id, column_name, invalid_value
-- Named parameters (:age_min, :age_max, :income_max, :min_date, :as_of_date) come from
-- config/validation_rules.json. To run a query by hand in a SQLite tool, replace them with values,
-- e.g. :age_min = 18, :age_max = 100, :income_max = 1000000, :min_date = '2015-01-01',
-- :as_of_date = '2026-11-28'.
--
-- Rules mirror src/validators.py: values are trimmed first; categories ignore letter case; empty
-- values are only reported as missing; for duplicates, the first occurrence is the original.

-- name: setup
DROP VIEW IF EXISTS t;
DROP VIEW IF EXISTS t0;
CREATE TEMP VIEW t0 AS
SELECT row_number,
       customer_id                                         AS raw_customer_id,
       TRIM(customer_id, char(32, 9, 10, 13))              AS customer_id,
       TRIM(first_name, char(32, 9, 10, 13))               AS first_name,
       TRIM(last_name, char(32, 9, 10, 13))                AS last_name,
       TRIM(email, char(32, 9, 10, 13))                    AS email,
       TRIM(phone, char(32, 9, 10, 13))                    AS phone,
       TRIM(age, char(32, 9, 10, 13))                      AS age,
       TRIM(gender, char(32, 9, 10, 13))                   AS gender,
       TRIM(country, char(32, 9, 10, 13))                  AS country,
       TRIM(city, char(32, 9, 10, 13))                     AS city,
       TRIM(registration_date, char(32, 9, 10, 13))        AS registration_date,
       TRIM(account_status, char(32, 9, 10, 13))           AS account_status,
       TRIM(annual_income, char(32, 9, 10, 13))            AS annual_income
FROM customers;
CREATE TEMP VIEW t AS
SELECT t0.*,
       -- age is a whole number, optionally negative
       CASE WHEN age <> '' AND (age NOT GLOB '*[^0-9]*'
                 OR (substr(age, 1, 1) = '-' AND length(age) > 1 AND substr(age, 2) NOT GLOB '*[^0-9]*'))
            THEN 1 ELSE 0 END AS age_is_int,
       -- income is a decimal number: optional '-', digits, optional '.digits'
       CASE WHEN inc_body <> '' AND inc_body NOT GLOB '*[^0-9.]*' AND inc_body NOT GLOB '*.*.*'
                 AND inc_body NOT GLOB '.*' AND inc_body NOT GLOB '*.'
            THEN 1 ELSE 0 END AS income_is_num,
       -- a real calendar date in YYYY-MM-DD form (date() normalises impossible dates, so compare)
       CASE WHEN registration_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'
                 AND date(registration_date) = registration_date
            THEN 1 ELSE 0 END AS date_ok
FROM (SELECT t0.*, CASE WHEN substr(annual_income, 1, 1) = '-' THEN substr(annual_income, 2)
                        ELSE annual_income END AS inc_body FROM t0) AS t0;

-- name: R01_missing_required
SELECT row_number, raw_customer_id AS customer_id, column_name, '' AS invalid_value FROM (
    SELECT row_number, raw_customer_id, 'customer_id' AS column_name FROM t WHERE customer_id = ''
    UNION ALL SELECT row_number, raw_customer_id, 'first_name' FROM t WHERE first_name = ''
    UNION ALL SELECT row_number, raw_customer_id, 'last_name' FROM t WHERE last_name = ''
    UNION ALL SELECT row_number, raw_customer_id, 'email' FROM t WHERE email = ''
    UNION ALL SELECT row_number, raw_customer_id, 'phone' FROM t WHERE phone = ''
    UNION ALL SELECT row_number, raw_customer_id, 'age' FROM t WHERE age = ''
    UNION ALL SELECT row_number, raw_customer_id, 'gender' FROM t WHERE gender = ''
    UNION ALL SELECT row_number, raw_customer_id, 'country' FROM t WHERE country = ''
    UNION ALL SELECT row_number, raw_customer_id, 'city' FROM t WHERE city = ''
    UNION ALL SELECT row_number, raw_customer_id, 'registration_date' FROM t WHERE registration_date = ''
    UNION ALL SELECT row_number, raw_customer_id, 'account_status' FROM t WHERE account_status = ''
    UNION ALL SELECT row_number, raw_customer_id, 'annual_income' FROM t WHERE annual_income = ''
)
WHERE column_name IN (SELECT column_name FROM ref_required_field)
ORDER BY row_number, column_name;

-- name: R02_duplicate_record
SELECT c.row_number, c.customer_id, '*' AS column_name, '(entire record)' AS invalid_value
FROM customers c
WHERE EXISTS (
    SELECT 1 FROM customers e
    WHERE e.row_number < c.row_number
      AND e.customer_id = c.customer_id AND e.first_name = c.first_name AND e.last_name = c.last_name
      AND e.email = c.email AND e.phone = c.phone AND e.age = c.age AND e.gender = c.gender
      AND e.country = c.country AND e.city = c.city AND e.registration_date = c.registration_date
      AND e.account_status = c.account_status AND e.annual_income = c.annual_income)
ORDER BY c.row_number;

-- name: R03_duplicate_identifier
SELECT a.row_number, a.raw_customer_id AS customer_id, 'customer_id' AS column_name, a.customer_id AS invalid_value
FROM t a
WHERE a.customer_id <> ''
  AND EXISTS (SELECT 1 FROM t b WHERE b.customer_id = a.customer_id AND b.row_number < a.row_number)
ORDER BY a.row_number;

-- name: R04_duplicate_email
SELECT a.row_number, a.raw_customer_id AS customer_id, 'email' AS column_name, a.email AS invalid_value
FROM t a
WHERE a.email <> ''
  AND EXISTS (SELECT 1 FROM t b WHERE lower(b.email) = lower(a.email) AND b.row_number < a.row_number)
ORDER BY a.row_number;

-- name: R07_age_out_of_range
SELECT row_number, raw_customer_id AS customer_id, 'age' AS column_name, age AS invalid_value
FROM t
WHERE age_is_int = 1 AND CAST(age AS INTEGER) >= 0
  AND (CAST(age AS INTEGER) < :age_min OR CAST(age AS INTEGER) > :age_max)
ORDER BY row_number;

-- name: R08_invalid_date
SELECT row_number, raw_customer_id AS customer_id, 'registration_date' AS column_name,
       registration_date AS invalid_value
FROM t
WHERE registration_date <> '' AND date_ok = 0
ORDER BY row_number;

-- name: R09_invalid_category
SELECT row_number, raw_customer_id AS customer_id, column_name, invalid_value FROM (
    SELECT row_number, raw_customer_id, 'gender' AS column_name, gender AS invalid_value FROM t
     WHERE gender <> '' AND upper(gender) NOT IN (SELECT upper(value) FROM ref_category WHERE column_name = 'gender')
    UNION ALL
    SELECT row_number, raw_customer_id, 'country', country FROM t
     WHERE country <> '' AND upper(country) NOT IN (SELECT upper(value) FROM ref_category WHERE column_name = 'country')
    UNION ALL
    SELECT row_number, raw_customer_id, 'account_status', account_status FROM t
     WHERE account_status <> ''
       AND upper(account_status) NOT IN (SELECT upper(value) FROM ref_category WHERE column_name = 'account_status')
)
ORDER BY row_number, column_name;

-- name: R10_negative_value
SELECT row_number, raw_customer_id AS customer_id, column_name, invalid_value FROM (
    SELECT row_number, raw_customer_id, 'age' AS column_name, age AS invalid_value FROM t
     WHERE age_is_int = 1 AND CAST(age AS INTEGER) < 0
    UNION ALL
    SELECT row_number, raw_customer_id, 'annual_income', annual_income FROM t
     WHERE income_is_num = 1 AND CAST(annual_income AS REAL) < 0
)
ORDER BY row_number, column_name;

-- name: R13_value_out_of_range
SELECT row_number, raw_customer_id AS customer_id, column_name, invalid_value FROM (
    SELECT row_number, raw_customer_id, 'annual_income' AS column_name, annual_income AS invalid_value FROM t
     WHERE income_is_num = 1 AND CAST(annual_income AS REAL) > :income_max
    UNION ALL
    SELECT row_number, raw_customer_id, 'registration_date', registration_date FROM t
     WHERE date_ok = 1 AND registration_date < :min_date
)
ORDER BY row_number, column_name;

-- name: R14_referential_integrity
SELECT row_number, raw_customer_id AS customer_id, 'city' AS column_name, city AS invalid_value
FROM t
WHERE city <> ''
  AND upper(country) IN (SELECT upper(country) FROM ref_country_city)
  AND NOT EXISTS (SELECT 1 FROM ref_country_city r
                  WHERE upper(r.country) = upper(t.country) AND lower(r.city) = lower(t.city))
ORDER BY row_number;

-- name: R15_business_rule
SELECT row_number, raw_customer_id AS customer_id, column_name, invalid_value FROM (
    SELECT row_number, raw_customer_id, 'registration_date' AS column_name, registration_date AS invalid_value FROM t
     WHERE date_ok = 1 AND registration_date > :as_of_date
    UNION ALL
    SELECT row_number, raw_customer_id, 'phone', phone FROM t
     WHERE lower(account_status) = 'active' AND phone = ''
)
ORDER BY row_number, column_name;

-- name: summary_invalid_income
-- Convenience query (not compared): every income value that is not a valid amount from 0 to :income_max.
SELECT row_number, raw_customer_id AS customer_id, 'annual_income' AS column_name, annual_income AS invalid_value
FROM t
WHERE annual_income <> ''
  AND (income_is_num = 0 OR CAST(annual_income AS REAL) < 0 OR CAST(annual_income AS REAL) > :income_max)
ORDER BY row_number;
