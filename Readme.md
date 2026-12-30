# 📦 End-to-End Automated Supply Chain & Inventory Pipeline

An automated ETL (Extract, Transform, Load) data pipeline and executive analytics dashboard built using **Python, MySQL, and Power BI**. This project automates daily inventory ingestion, cleans messy raw data, prevents duplicate database entries, triggers automated low-stock alerts, and visualizes real-time supply chain KPIs.

![Dashboard Preview](dashboard_preview.png)

---

## 🚀 Key Features

* **Real-Time File Ingestion (`Watchdog`):** Automatically monitors the `raw_data/` directory and triggers the ETL pipeline the moment a new CSV file is dropped.
* **Production-Grade Data Cleaning (`Pandas`):**
  * Removes duplicate columns, blank rows, and invalid/negative stock entries.
  * Standardizes text formatting (e.g., trimming spaces, title-casing city names, upper-casing product IDs).
  * Handles missing values and parses inconsistent date formats safely.
* **Database Integrity & Deduplication (`MySQL`):** Uses composite `UNIQUE INDEX` constraints `(log_date, product_id, warehouse_city)` alongside `INSERT IGNORE` to prevent duplicate records across multiple runs.
* **Automated Low-Stock Alerting:** Runs an automated SQL `JOIN` against `products_master` after every ingestion to generate timestamped CSV alert reports in the `alerts/` folder whenever `closing_stock < reorder_level`.
* **Interactive Power BI Dashboard:** Tracks Total Units Sold, Latest Closing Stock, Critical Low-Stock Alerts, Average Delivery Days, City-wise Sales, and Supplier Reorder Action Lists using custom DAX measures.

---

## 🛠️ Tech Stack

* **Programming & Automation:** Python (`pandas`, `sqlalchemy`, `mysql-connector-python`, `watchdog`)
* **Database:** MySQL
* **Visualization & BI:** Microsoft Power BI Desktop (DAX, Power Query)

---

## 📂 Project Structure

```text
Supply_Chain_Automation/
│
├── raw_data/                  # Drop incoming daily CSV files here
├── processed_data/            # Successfully processed files are archived here
├── alerts/                    # Auto-generated low-stock alert reports
├── sample_data/               # Sample raw CSV format for testing
├── etl_pipeline.py            # Main automated ETL & Watchdog script
├── schema.sql                 # MySQL database & table setup queries
├── Supply_Chain_Dashboard.pbix # Power BI dashboard file
├── dashboard_preview.png      # Dashboard screenshot
└── README.md                  # Project documentation
```

---

## ⚙️ How to Run Locally

### 1. Database Setup
1. Open **MySQL Workbench** and run the queries inside `schema.sql` to create `supply_chain_db`, `products_master`, and `daily_inventory_logs`.
2. Populate `products_master` with your product catalog and reorder thresholds.

### 2. Install Python Dependencies
```bash
pip install pandas sqlalchemy mysql-connector-python watchdog
```

### 3. Configure & Start Automation
1. Open `etl_pipeline.py` and update your MySQL credentials (`DB_USER`, `DB_PASSWORD`).
2. Start the live folder watcher:
```bash
python etl_pipeline.py
```
3. Drop any new CSV file from `sample_data/` into `raw_data/`—the script will automatically clean, load into MySQL, archive the file, and generate low-stock alerts.

### 4. View Dashboard
Open `Supply_Chain_Dashboard.pbix` in **Power BI Desktop**, update the MySQL connection credentials if prompted, and click **Refresh** to view live metrics.
