import sqlite3
import pandas as pd

# 1. Connect to the database
conn = sqlite3.connect('crypto_pipeline.db')

def run_query(query_text):
    # This function runs any SQL command you give it
    df = pd.read_sql(query_text, conn)
    return df

print("--- 📊 DATA ANALYSIS REPORT 📊 ---")

# QUERY 1: Basic Check
# "Show me the last 5 rows of data"
print("\n1. The Most Recent Data:")
q1 = "SELECT * FROM prices ORDER BY date DESC LIMIT 5"
print(run_query(q1))

# QUERY 2: Aggregation (Math)
# "What is the highest and lowest Bitcoin price we recorded?"
print("\n2. Bitcoin Highs and Lows:")
q2 = """
SELECT 
    MAX(btc_price) as max_price, 
    MIN(btc_price) as min_price, 
    AVG(btc_price) as average_price
FROM prices
"""
print(run_query(q2))

# QUERY 3: Filtering
# "Show me only the times when Bitcoin was above $78,000"
# (Note: Change 78000 to a number close to your current prices)
print("\n3. High Value Moments (> $78,000):")
q3 = "SELECT * FROM prices WHERE btc_price > 78000"
print(run_query(q3))

conn.close()
