# coding:utf-8
import http.server
import json
import time
import pandas as pd
import os
import random
import threading
from urllib.parse import urlparse, parse_qs

PORT = 8888
STOCK_CODE = "00700.HK"
DATA_PATH = "../../Pt.1 Quant Assist/data/raw/yahoo_daily.csv"

# --- Data Loading ---
try:
    df = pd.read_csv(os.path.join(os.path.dirname(__file__), DATA_PATH))
    df = df[pd.to_numeric(df['close'], errors='coerce').notnull()]
    prices = pd.to_numeric(df['close']).tolist()
    volumes = pd.to_numeric(df['volume']).tolist()
    print(f"Successfully loaded {len(prices)} rows of data.")
except Exception as e:
    print(f"Error loading data: {e}")
    prices = [300.0]
    volumes = [1000000]

class MockQMTHandler(http.server.BaseHTTPRequestHandler):
    
    def _send_json(self, data):
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*') # Allow CORS for frontend
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))

    def do_GET(self):
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        query = parse_qs(parsed_path.query)

        # 1. Real-time Tick Data (Existing)
        if path == '/get_tick':
            last_idx = -1
            base_price = prices[last_idx]
            base_volume = volumes[last_idx]
            mock_price = base_price * (1 + (random.random() - 0.5) * 0.002)
            
            response = {
                "status": "ok",
                "code": STOCK_CODE,
                "time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()),
                "lastPrice": round(mock_price, 2),
                "volume": int(base_volume + random.randint(-1000, 1000))
            }
            self._send_json(response)

        # 2. Financial Data (New - for DuPont & Moat Analysis)
        # Simulates xtdata.get_financial_data()
        elif path == '/get_financials':
            # Mocking quarterly data for 00700.HK
            response = {
                "status": "ok",
                "code": STOCK_CODE,
                "report_date": "2023-12-31",
                "data": {
                    "roe": 18.5,           # Return on Equity (%)
                    "net_margin": 25.4,    # Net Profit Margin (%)
                    "asset_turnover": 0.45,# Asset Turnover
                    "leverage": 1.6,       # Financial Leverage (Assets/Equity)
                    "gross_margin": 49.8,  # Gross Margin (%)
                    "revenue_growth": 10.2,# YoY Revenue Growth (%)
                    "net_profit_growth": 35.1, # YoY Net Profit Growth (%)
                    "operating_cash_flow": 180000000000 # Operating Cash Flow
                }
            }
            self._send_json(response)

        # 3. Capital Flow Data (New - for Sentiment Analysis)
        # Simulates Southbound/Northbound fund flow
        elif path == '/get_capital_flow':
            # Mocking daily flow
            response = {
                "status": "ok",
                "code": STOCK_CODE,
                "date": time.strftime("%Y-%m-%d", time.localtime()),
                "data": {
                    "southbound_net_inflow": random.randint(-500, 2000) * 1000000, # -500M to +2B HKD
                    "main_force_inflow": random.randint(-200, 800) * 1000000,      # Large order inflow
                    "retail_inflow": random.randint(-100, 300) * 1000000           # Small order inflow
                }
            }
            self._send_json(response)

        # 4. Industry Data (New - for Industry Cycle)
        # Simulates industry comparison data
        elif path == '/get_industry_data':
            response = {
                "status": "ok",
                "industry": "Internet & Direct Marketing Retail",
                "data": {
                    "industry_pe_ttm": 22.5,
                    "industry_pb": 3.1,
                    "industry_roe": 12.0,
                    "rank_in_industry": 2, # Rank by Market Cap
                    "total_peers": 45
                }
            }
            self._send_json(response)

        else:
            self.send_response(404)
            self.end_headers()

def run_server():
    server_address = ('', PORT)
    httpd = http.server.HTTPServer(server_address, MockQMTHandler)
    print(f"Mock QMT Server running on port {PORT}...")
    print("Endpoints available:")
    print(f"  - http://localhost:{PORT}/get_tick")
    print(f"  - http://localhost:{PORT}/get_financials")
    print(f"  - http://localhost:{PORT}/get_capital_flow")
    print(f"  - http://localhost:{PORT}/get_industry_data")
    httpd.serve_forever()

if __name__ == "__main__":
    run_server()
