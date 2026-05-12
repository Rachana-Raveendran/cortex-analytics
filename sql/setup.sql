-- Cortex Analytics Setup
-- Run in a Snowflake worksheet before using the Streamlit app in SNOWFLAKE_MODE

-- 1. Create database and schema
CREATE DATABASE IF NOT EXISTS FREIGHT_ANALYTICS;
USE DATABASE FREIGHT_ANALYTICS;
CREATE SCHEMA IF NOT EXISTS PUBLIC;

-- 2. Create the FREIGHT table
CREATE OR REPLACE TABLE FREIGHT (
    SHIPMENT_ID   VARCHAR(10)    NOT NULL PRIMARY KEY,
    DATE          DATE           NOT NULL,
    CARRIER       VARCHAR(50)    NOT NULL,
    ORIGIN        VARCHAR(100)   NOT NULL,
    DESTINATION   VARCHAR(100)   NOT NULL,
    STATUS        VARCHAR(20)    NOT NULL,
    DELAY_DAYS    NUMBER(3,0)    DEFAULT 0,
    COST_USD      NUMBER(10,2)   NOT NULL,
    WEIGHT_KG     NUMBER(10,1)   NOT NULL,
    ON_TIME       BOOLEAN        NOT NULL
);

-- 3. Create a file format for CSV upload
CREATE OR REPLACE FILE FORMAT CSV_FORMAT
    TYPE = 'CSV'
    FIELD_OPTIONALLY_ENCLOSED_BY = '"'
    SKIP_HEADER = 1
    NULL_IF = ('NULL', 'null', '');

-- 4. Create a stage for loading the freight CSV
CREATE OR REPLACE STAGE FREIGHT_STAGE
    FILE_FORMAT = CSV_FORMAT;

-- 5. Load data (after PUT-ing freight.csv into the stage)
-- PUT file:///path/to/freight.csv @FREIGHT_STAGE;
-- COPY INTO FREIGHT FROM @FREIGHT_STAGE;

-- 6. Verify
SELECT COUNT(*), STATUS FROM FREIGHT GROUP BY STATUS ORDER BY COUNT(*) DESC;

-- 7. Grant access (adjust role as needed)
-- GRANT SELECT ON TABLE FREIGHT TO ROLE ANALYST;
