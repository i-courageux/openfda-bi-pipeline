import os
from datetime import datetime, timedelta
 
import requests
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
 
OPENFDA_URL = "https://api.fda.gov/drug/enforcement.json"

def fetch_openfda_data(since_date):
    """
    Ask OpenFDA for recall records reported between `since_date`
    (a string like '20240101') and today.
    Returns a plain Python list of dictionaries (one per recall).
    """
    today = datetime.today().strftime("%Y%m%d")
    params = {
        "search": f"report_date:[{since_date} TO {today}]",
        "sort": "report_date:asc",
        "limit": 100,
    }
 
    response = requests.get(OPENFDA_URL, params=params, timeout=30)
 
    # OpenFDA returns HTTP 404 when nothing matches the search —
    # that means "no new records", not an error.
    if response.status_code == 404:
        return []
 
    response.raise_for_status()  # raises an error for any other failure
    return response.json().get("results", [])

COLUMNS = [
    "recall_number", "product_description", "reason_for_recall",
    "classification", "status", "recalling_firm", "report_date",
    "state", "country",
]
 
def clean_data(raw_records):
    """
    Turn the raw list of dicts from OpenFDA into a tidy DataFrame
    that matches our MySQL table exactly.
    """
    if not raw_records:
        return pd.DataFrame(columns=COLUMNS)
 
    df = pd.json_normalize(raw_records)
 
    # Some columns might not exist on every record — add them as empty
    for col in COLUMNS:
        if col not in df.columns:
            df[col] = None
    df = df[COLUMNS]
 
    # Fill missing text fields instead of leaving blanks
    text_cols = ["product_description", "reason_for_recall",
                 "recalling_firm", "state", "country"]
    df[text_cols] = df[text_cols].fillna("Unknown")
 
    # Convert OpenFDA's YYYYMMDD text into a real date
    df["report_date"] = pd.to_datetime(
        df["report_date"], format="%Y%m%d", errors="coerce"
    )
 
    # A row with no recall_number can't be deduplicated safely — drop it
    df = df.dropna(subset=["recall_number"])
    df = df.drop_duplicates(subset=["recall_number"])
 
    return df

def get_last_report_date(engine):
    """Find the newest report_date already stored, so we only
    fetch records newer than that. If the table is empty, start
    90 days back."""
    with engine.connect() as conn:
        result = conn.execute(
            text("SELECT MAX(report_date) FROM drug_recalls")
        ).scalar()
 
    if result is None:
        start_date = datetime.today() - timedelta(days=90)
        return start_date.strftime("%Y%m%d")
    return result.strftime("%Y%m%d")
 
 
def load_to_mysql(df, engine):
    """Insert cleaned rows, silently skipping any that already
    exist (same recall_number). Returns how many were actually
    new."""
    if df.empty:
        return 0
 
    insert_sql = text("""
        INSERT IGNORE INTO drug_recalls
        (recall_number, product_description, reason_for_recall,
         classification, status, recalling_firm, report_date,
         state, country)
        VALUES (:recall_number, :product_description, :reason_for_recall,
                :classification, :status, :recalling_firm, :report_date,
                :state, :country)
    """)
 
    inserted = 0
    with engine.begin() as conn:
        for record in df.to_dict(orient="records"):
            result = conn.execute(insert_sql, record)
            inserted += result.rowcount
    return inserted
 
 
def log_run(engine, fetched, inserted, status):
    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO pipeline_log
            (records_fetched, records_inserted, status)
            VALUES (:fetched, :inserted, :status)
        """), {"fetched": fetched, "inserted": inserted, "status": status})

def main():
    load_dotenv()
    engine = create_engine(
        f"mysql+pymysql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
        f"@{os.getenv('DB_HOST')}/{os.getenv('DB_NAME')}"
    )
 
    fetched, inserted = 0, 0
    try:
        since_date = get_last_report_date(engine)
        print(f"Fetching recalls reported since {since_date}...")
 
        raw_records = fetch_openfda_data(since_date)
        fetched = len(raw_records)
        print(f"Fetched {fetched} raw record(s) from OpenFDA.")
 
        df = clean_data(raw_records)
        print(f"{len(df)} record(s) remain after cleaning.")
 
        inserted = load_to_mysql(df, engine)
        print(f"Inserted {inserted} new row(s) into MySQL.")
 
        log_run(engine, fetched, inserted, "success")
        print("Pipeline run complete.")
 
    except Exception as e:
        print(f"Pipeline failed: {e}")
        log_run(engine, fetched, inserted, "failed")
 
 
if __name__ == "__main__":
    main()
