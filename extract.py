import yfinance as yf
import pandas as pd
import datetime
import time
import sqlite3
import json
import os

DB_NAME = "stock_pipeline.db"
CONFIG_FILE = "config.json"
DEFAULT_CONFIG = {"ticker": "RELIANCE.NS"}

def get_target_ticker():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                return json.load(f).get("ticker", "RELIANCE.NS")
        except:
            return "RELIANCE.NS"
    return "RELIANCE.NS"

def save_log(step, status, details):
    try:
        conn = sqlite3.connect(DB_NAME)
        log_entry = {
            'timestamp': datetime.datetime.now().strftime("%H:%M:%S"),
            'step': step,
            'status': status,
            'details': details
        }
        pd.DataFrame([log_entry]).to_sql('pipeline_logs', conn, if_exists='append', index=False)
        conn.close()
    except:
        pass

def save_prices_to_db(df, ticker):
    conn = sqlite3.connect(DB_NAME)
    # Prepare data for DB
    clean_data = []
    for index, row in df.iterrows():
        clean_data.append({
            'date': index.strftime('%Y-%m-%d %H:%M:%S'),
            'symbol': ticker,
            'price': round(float(row['Close']), 2)
        })
    
    pd.DataFrame(clean_data).to_sql('stock_prices', conn, if_exists='append', index=False)
    conn.close()
    return clean_data[-1]['price'] # Return latest price

def run_pipeline():
    ticker = get_target_ticker()
    print(f"1️⃣ Extracting {ticker}...")
    
    try:
        stock = yf.Ticker(ticker)
        
        # --- STRATEGY: TRY LIVE, FALLBACK TO HISTORY ---
        # 1. Try fetching last 15 mins (Live Intraday)
        data = stock.history(period="1d", interval="1m")
        
        # 2. If empty (Market Closed), fetch last 5 DAYS (History)
        if data.empty or len(data) < 2:
            print("⚠️ Market Closed/No Data. Backfilling History...")
            save_log("Extraction", "Backfill", "Market Closed - Fetching History")
            data = stock.history(period="5d", interval="1h") # Hourly data for history
        
        if data.empty:
            save_log("Extraction", "Failed", "No data found")
            time.sleep(2)
            return

        # --- LOADING ---
        # Save ALL the rows we found (not just one)
        latest_price = save_prices_to_db(data, ticker)
        
        save_log("Loading", "Success", f"Synced {len(data)} rows")
        print(f"✅ Success: {ticker} @ {latest_price}")
        
        # --- IDLE ---
        # If we just grabbed history, sleep longer (don't spam)
        save_log("Idle", "Waiting", "Pipeline Sleeping...")
        time.sleep(5) 

    except Exception as e:
        print(f"❌ Error: {e}")
        save_log("Error", "Failed", str(e))

if __name__ == "__main__":
    if not os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "w") as f:
            json.dump(DEFAULT_CONFIG, f)
            
    print("🚀 Pipeline Engine Started...")
    while True:
        run_pipeline()
        time.sleep(5)