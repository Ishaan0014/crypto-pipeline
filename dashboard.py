import streamlit as st
import pandas as pd
import sqlite3
import time
import plotly.express as px
import json
import uuid
import datetime

# --- CONFIG ---
st.set_page_config(
    page_title="Pipeline Monitor", 
    layout="wide", 
    page_icon="⚡",
    initial_sidebar_state="collapsed"
)

# --- PROFESSIONAL CSS ---
st.markdown("""
    <style>
    /* 1. Layout Fixes */
    .block-container {
        padding-top: 3.5rem;
        padding-bottom: 0rem;
        padding-left: 2rem;
        padding-right: 2rem;
    }
    
    /* 2. Metrics Styling (Clean White Text) */
    [data-testid="stMetricValue"] {
        font-size: 28px; 
        color: #ffffff;
        font-family: "Source Sans Pro", sans-serif;
    }
    [data-testid="stMetricLabel"] {
        font-size: 14px;
        color: #888888;
    }
    
    /* 3. Dark Cards */
    div[data-testid="column"] {
        background-color: #0E1117; 
        padding: 15px; 
        border-radius: 8px; 
        border: 1px solid #262730;
    }

    /* 4. Status Badge Styling */
    .status-badge {
        border: 1px solid #00FFCC;
        border-radius: 4px;
        padding: 5px;
        text-align: center;
        color: #00FFCC;
        font-weight: bold;
        letter-spacing: 1px;
        background-color: rgba(0, 255, 204, 0.05);
        margin-top: 10px;
    }
    
    .status-offline {
        border: 1px solid #FF4B4B;
        color: #FF4B4B;
        background-color: rgba(255, 75, 75, 0.05);
        border-radius: 4px;
        padding: 5px;
        text-align: center;
        font-weight: bold;
        margin-top: 10px;
    }
    </style>
    """, unsafe_allow_html=True)

DB_NAME = "stock_pipeline.db"
CONFIG_FILE = "config.json"

def get_data(table, limit=500):
    try:
        conn = sqlite3.connect(DB_NAME)
        query = f"SELECT * FROM {table} ORDER BY rowid DESC LIMIT {limit}"
        df = pd.read_sql(query, conn)
        conn.close()
        return df
    except:
        return pd.DataFrame()

# --- HEADER & SELECTOR ---
col_title, col_select, col_btn = st.columns([3, 2, 1])

with col_title:
    st.markdown("### ⚡ DATA INGESTION ENGINE")

with col_select:
    # --- CLEAN LIST (NO EMOJIS) ---
    POPULAR_STOCKS = {
        "Reliance Industries": "RELIANCE.NS",
        "Tata Motors": "TATAMOTORS.NS",
        "HDFC Bank": "HDFCBANK.NS",
        "Infosys": "INFY.NS",
        "Zomato": "ZOMATO.NS",
        "Tesla Inc.": "TSLA",
        "Apple Inc.": "AAPL",
        "Google (Alphabet)": "GOOGL",
        "Nvidia Corp": "NVDA",
        "Bitcoin (USD)": "BTC-USD",
        "Ethereum (USD)": "ETH-USD",
        "Custom Symbol...": "CUSTOM"
    }
    
    selected_label = st.selectbox(
        "Target Asset", 
        options=list(POPULAR_STOCKS.keys()), 
        label_visibility="collapsed"
    )

    if selected_label == "Custom Symbol...":
        user_ticker_input = st.text_input("Enter Ticker", value="RELIANCE.NS")
    else:
        user_ticker_input = POPULAR_STOCKS[selected_label]

with col_btn:
    if st.button("SET TARGET ⟳"):
        clean_ticker = user_ticker_input.strip().upper()
        with open(CONFIG_FILE, "w") as f:
            json.dump({"ticker": clean_ticker}, f)
        st.toast(f"Switched pipeline to: {clean_ticker}")

# --- METRICS PLACEHOLDERS ---
m1, m2, m3, m4 = st.columns(4)
p_price = m1.empty()
p_time = m2.empty()
p_sys = m3.empty()
p_status = m4.empty()

# --- MAIN LAYOUT ---
c_left, c_right = st.columns([7, 3])
chart_placeholder = c_left.empty()
logs_placeholder = c_right.empty()

# --- LIVE LOOP ---
while True:
    df_prices = get_data("stock_prices", 1000)
    
    # Identify Current Target
    current_target = user_ticker_input 
    try:
        with open(CONFIG_FILE, "r") as f:
            current_target = json.load(f).get("ticker", user_ticker_input)
    except:
        pass

    # Filter Data
    if not df_prices.empty:
        df_filtered = df_prices[df_prices['symbol'] == current_target]
    else:
        df_filtered = pd.DataFrame()

    # Update Metrics
    if not df_filtered.empty:
        latest = df_filtered.iloc[0]
        current_price = latest['price']
        last_time_str = latest['date']
        
        p_price.metric("LATEST PRICE", f"{current_price:,.2f}")
        p_time.metric("LAST DATA POINT", last_time_str)
        
        # --- NEW STATUS BADGE (NO DOT) ---
        p_status.markdown(
            f"""<div class="status-badge">SYSTEM ONLINE</div>""", 
            unsafe_allow_html=True
        )
    else:
        p_price.metric("LATEST PRICE", "Fetching...")
        p_time.metric("LAST DATA POINT", "Waiting...")
        p_status.markdown(
            f"""<div class="status-offline">INITIALIZING...</div>""", 
            unsafe_allow_html=True
        )

    # Live System Clock
    p_sys.metric("SYSTEM TIME", datetime.datetime.now().strftime("%H:%M:%S"))

    # Update Graph
    with chart_placeholder.container():
        if not df_filtered.empty:
            df_filtered['date'] = pd.to_datetime(df_filtered['date'], errors='coerce')
            df_filtered = df_filtered.dropna(subset=['date'])
            
            fig = px.area(df_filtered, x='date', y='price')
            fig.update_layout(
                height=350, margin=dict(l=0, r=0, t=10, b=0),
                xaxis=dict(showgrid=False, title=None),
                yaxis=dict(showgrid=True, gridcolor='#222', title=None),
                paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)'
            )
            fig.update_traces(line_color='#00FFCC', fillcolor='rgba(0, 255, 204, 0.1)')
            st.plotly_chart(fig, use_container_width=True, key=f"chart_{uuid.uuid4()}")
        else:
            st.info(f"WAITING FOR DATA STREAM ON {current_target}...")

    # Update Logs
    with logs_placeholder.container():
        st.markdown("##### ⚙️ PIPELINE PROGRESS")
        status_text = st.empty()
        bar = st.progress(0)
        
        df_logs = get_data("pipeline_logs", 1)
        if not df_logs.empty:
            step = df_logs['step'].iloc[0]
            if step == "Extraction":
                bar.progress(33); status_text.markdown("**Phase 1:** `FETCHING API`")
            elif step == "Transformation":
                bar.progress(66); status_text.markdown("**Phase 2:** `CLEANING DATA`")
            elif step == "Loading":
                bar.progress(100); status_text.markdown("**Phase 3:** `SAVING TO DB`")
            elif step == "Idle":
                bar.progress(0); status_text.markdown("**Status:** `WAITING...`")
                
        st.markdown("---")
        all_logs = get_data("pipeline_logs", 5)
        if not all_logs.empty:
            st.dataframe(all_logs[['timestamp', 'step']], use_container_width=True, hide_index=True, height=150)

    time.sleep(1)