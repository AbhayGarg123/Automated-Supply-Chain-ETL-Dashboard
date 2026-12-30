CREATE DATABASE IF NOT EXISTS supply_chain_db;
USE supply_chain_db;

CREATE TABLE products_master (
    product_id VARCHAR(20) PRIMARY KEY,
    product_name VARCHAR(100),
    category VARCHAR(50),
    reorder_level INT,
    supplier_name VARCHAR(100)
);

CREATE TABLE daily_inventory_logs (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    log_date DATE,
    product_id VARCHAR(20),
    warehouse_city VARCHAR(50),
    units_sold INT,
    closing_stock INT,
    delivery_days INT,
    FOREIGN KEY (product_id) REFERENCES products_master(product_id),
    UNIQUE INDEX unique_daily_entry (log_date, product_id, warehouse_city)
);
