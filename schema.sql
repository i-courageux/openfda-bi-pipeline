CREATE DATABASE IF NOT EXISTS openfda_bi;
USE openfda_bi;
 
CREATE TABLE IF NOT EXISTS drug_recalls (
    id                   INT AUTO_INCREMENT PRIMARY KEY,
    recall_number        VARCHAR(50) UNIQUE,
    product_description  TEXT,
    reason_for_recall    TEXT,
    classification       VARCHAR(20),
    status               VARCHAR(20),
    recalling_firm       VARCHAR(255),
    report_date          DATE,
    state                VARCHAR(10),
    country              VARCHAR(50),
    loaded_at            TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
 
CREATE TABLE IF NOT EXISTS pipeline_log (
    id                INT AUTO_INCREMENT PRIMARY KEY,
    run_time          TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    records_fetched   INT,
    records_inserted  INT,
    status            VARCHAR(20)
);
