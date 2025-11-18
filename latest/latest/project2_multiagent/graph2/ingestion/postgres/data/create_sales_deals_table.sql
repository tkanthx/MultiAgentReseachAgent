
-- Create table for sales deals
CREATE TABLE IF NOT EXISTS sales.sales_deals1 (
    deal_id        VARCHAR(32) PRIMARY KEY,
    customer_name  VARCHAR(255) NOT NULL,
    deal_value     NUMERIC(12,2) NOT NULL,
    close_date     DATE NOT NULL,
    sales_stage    VARCHAR(64) NOT NULL,
    win_status     BOOLEAN NOT NULL,
    sales_rep      VARCHAR(128) NOT NULL,
    product_line   VARCHAR(128) NOT NULL
);
