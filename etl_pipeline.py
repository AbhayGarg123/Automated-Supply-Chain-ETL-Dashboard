import os
import time
import shutil
import pandas as pd
from sqlalchemy import create_engine, text
from datetime import datetime
from urllib.parse import quote_plus
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

DB_USER = "root"
DB_PASSWORD = "YOUR_MYSQL_PASSWORD"  # Replace with your actual MySQL password before running
DB_HOST = "localhost"
DB_NAME = "supply_chain_db"

encoded_password = quote_plus(DB_PASSWORD)
engine = create_engine(f"mysql+mysqlconnector://{DB_USER}:{encoded_password}@{DB_HOST}/{DB_NAME}")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_FOLDER = os.path.join(BASE_DIR, "raw_data")
PROCESSED_FOLDER = os.path.join(BASE_DIR, "processed_data")
ALERTS_FOLDER = os.path.join(BASE_DIR, "alerts")

for folder in [RAW_FOLDER, PROCESSED_FOLDER, ALERTS_FOLDER]:
    os.makedirs(folder, exist_ok=True)


def clean_supply_chain_data(df):
    initial_rows = len(df)

    df.columns = df.columns.str.strip().str.lower()
    df = df.loc[:, ~df.columns.duplicated()]

    required_cols = ['log_date', 'product_id', 'warehouse_city', 'units_sold', 'closing_stock', 'delivery_days']
    for col in required_cols:
        if col not in df.columns:
            raise ValueError(f"Missing required column: {col}")
    df = df[required_cols].copy()

    df = df.dropna(how='all')

    df['product_id'] = df['product_id'].astype(str).str.strip().str.upper()
    df['warehouse_city'] = df['warehouse_city'].astype(str).str.strip().str.title()

    df.replace(['NAN', 'NONE', 'NULL', '', 'Nan', 'None'], pd.NA, inplace=True)
    df = df.dropna(subset=['log_date', 'product_id', 'warehouse_city'])

    df['log_date'] = pd.to_datetime(df['log_date'], errors='coerce').dt.date
    df = df.dropna(subset=['log_date'])

    numeric_cols = ['units_sold', 'closing_stock', 'delivery_days']
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors='coerce')

    df['units_sold'] = df['units_sold'].fillna(0)
    df['delivery_days'] = df['delivery_days'].fillna(df['delivery_days'].median())
    df = df.dropna(subset=['closing_stock'])

    df = df[(df['units_sold'] >= 0) & (df['closing_stock'] >= 0) & (df['delivery_days'] > 0)]

    for col in numeric_cols:
        df[col] = df[col].astype(int)

    df = df.drop_duplicates(subset=['log_date', 'product_id', 'warehouse_city'], keep='last')
    df = df.sort_values(by=['log_date', 'product_id']).reset_index(drop=True)

    cleaned_rows = len(df)
    print(f"Data Cleaning Complete: {cleaned_rows}/{initial_rows} valid records retained ({initial_rows - cleaned_rows} dirty/duplicate rows removed).")
    return df


def run_etl():
    files = [f for f in os.listdir(RAW_FOLDER) if f.endswith(".csv")]
    if not files:
        return

    for file_name in files:
        file_path = os.path.join(RAW_FOLDER, file_name)
        print(f"\nProcessing started: {file_name}...")

        try:
            raw_df = pd.read_csv(file_path)
            clean_df = clean_supply_chain_data(raw_df)

            if clean_df.empty:
                print(f"No valid records remaining in {file_name}.")
            else:
                inserted_count = 0
                with engine.begin() as conn:
                    for _, row in clean_df.iterrows():
                        query = text("""
                            INSERT IGNORE INTO daily_inventory_logs 
                            (log_date, product_id, warehouse_city, units_sold, closing_stock, delivery_days)
                            VALUES (:log_date, :product_id, :warehouse_city, :units_sold, :closing_stock, :delivery_days)
                        """)
                        result = conn.execute(query, row.to_dict())
                        inserted_count += result.rowcount

                print(f"Successfully inserted {inserted_count} new records into MySQL (duplicates ignored).")

            dest_path = os.path.join(PROCESSED_FOLDER, f"{datetime.now().strftime('%H%M%S')}_{file_name}")
            shutil.move(file_path, dest_path)
            print(f"Archived {file_name} to processed_data/.")

        except Exception as e:
            print(f"Error processing {file_name}: {e}")

    alert_query = """
    SELECT 
        d.log_date, p.product_id, p.product_name, d.warehouse_city,
        d.closing_stock, p.reorder_level,
        (p.reorder_level - d.closing_stock) AS shortage_units, p.supplier_name
    FROM daily_inventory_logs d
    JOIN products_master p ON d.product_id = p.product_id
    WHERE d.closing_stock < p.reorder_level
    AND d.log_date = (SELECT MAX(log_date) FROM daily_inventory_logs);
    """
    alert_df = pd.read_sql(alert_query, con=engine)

    if not alert_df.empty:
        today_str = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        alert_file = os.path.join(ALERTS_FOLDER, f"low_stock_alert_{today_str}.csv")
        alert_df.to_csv(alert_file, index=False)
        print(f"ALERT: {len(alert_df)} products are below reorder level! Report saved: {alert_file}")
    else:
        print("All products have sufficient stock levels.")


class CSVHandler(FileSystemEventHandler):
    def process(self, event):
        if not event.is_directory and event.src_path.endswith(".csv"):
            time.sleep(1.5)
            if os.path.exists(event.src_path) and os.path.getsize(event.src_path) > 0:
                run_etl()

    def on_created(self, event):
        self.process(event)

    def on_modified(self, event):
        self.process(event)


if __name__ == "__main__":
    run_etl()
    observer = Observer()
    observer.schedule(CSVHandler(), RAW_FOLDER, recursive=False)
    observer.start()
    print("Production ETL Automation is LIVE!")
    print("Drop 'sales_day1.csv' or 'day2.csv' into the 'raw_data/' folder to trigger processing...")
    try:
        while True:
            time.sleep(2)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
