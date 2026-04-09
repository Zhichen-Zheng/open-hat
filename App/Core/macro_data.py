import requests
import pandas as pd
import datetime
import numpy as np
import random

class MacroDataFetcher:
    """
    Fetches macroeconomic indicators from public free APIs.
    Sources:
    - US 10Y Treasury Yield: Yahoo Finance (^TNX)
    - USD Index (DXY): Yahoo Finance (DX-Y.NYB)
    - VIX: Yahoo Finance (^VIX)
    - China Macro: Simulated/Static (NBS)
    """

    @staticmethod
    def get_us_treasury_yield():
        try:
            import yfinance as yf
            ticker = yf.Ticker("^TNX")
            hist = ticker.history(period="1d")
            if not hist.empty:
                val = hist['Close'].iloc[-1]
                return float(val) if isinstance(val, (float, int, np.float64)) else 3.50
            return 3.50
        except Exception as e:
            print(f"Error fetching US Treasury Yield: {e}")
            return 3.50

    @staticmethod
    def get_usd_index():
        try:
            import yfinance as yf
            ticker = yf.Ticker("DX-Y.NYB")
            hist = ticker.history(period="1d")
            if not hist.empty:
                val = hist['Close'].iloc[-1]
                return float(val) if isinstance(val, (float, int, np.float64)) else 102.50
            return 102.50
        except Exception as e:
            print(f"Error fetching USD Index: {e}")
            return 102.50

    @staticmethod
    def get_vix_index():
        try:
            import yfinance as yf
            ticker = yf.Ticker("^VIX")
            hist = ticker.history(period="1d")
            if not hist.empty:
                val = hist['Close'].iloc[-1]
                return float(val) if isinstance(val, (float, int, np.float64)) else 15.0
            return 15.0 
        except Exception as e:
            print(f"Error fetching VIX: {e}")
            return 15.0

    @staticmethod
    def get_china_macro_data():
        """
        Simulates fetching Chinese macro data.
        CFA-level indicator set for A/H stock analysis.
        """
        return {
            # --- Growth Momentum ---
            "gdp_growth": 5.2,       # China GDP Growth (YoY %)
            "pmi_manuf": 50.2,       # Manufacturing PMI (>50 = expansion)
            "ppi": -2.5,             # PPI (YoY %) - negative = deflationary
            "ind_prod": 6.8,         # Industrial Production (YoY %)

            # --- Liquidity Condition ---
            "m2_growth": 8.7,        # M2 Money Supply Growth (YoY %)
            "m1_growth": 3.6,        # M1 Money Supply Growth (YoY %)
            "dr007": 1.85,           # DR007 interbank repo rate (%)
            "cpi": 0.3,              # CPI (YoY %)

            # --- Valuation Safety ---
            "all_a_pe": 16.5,        # All-A PE (TTM)
            "all_a_pe_pctl": 0.35,   # All-A PE 5-year percentile (0-1)
            "all_a_pb": 1.55,        # All-A PB
            "all_a_pb_pctl": 0.20,   # All-A PB 5-year percentile (0-1)
            "cn_10y_yield": 2.30,    # China 10Y Gov Bond Yield (%)
            "ah_premium": 142.5,     # Hang Seng AH Premium Index

            # --- External ---
            "usd_cnh": 7.15,         # USD/CNH exchange rate
        }

    @staticmethod
    def _generate_sparkline_data(base, volatility=0.05, n=120):
        """Generate mock historical trend data for sparklines (approx 120 days for 6M)."""
        data = [base]
        for _ in range(n - 1):
            change = base * volatility * (random.random() - 0.5)
            data.append(round(data[-1] + change, 4))
        return data

    @staticmethod
    def get_macro_environment():
        """
        Aggregates all macro data into a structured dictionary for the analysis report.
        """
        us_10y = MacroDataFetcher.get_us_treasury_yield()
        dxy = MacroDataFetcher.get_usd_index()
        vix = MacroDataFetcher.get_vix_index()
        cn_macro = MacroDataFetcher.get_china_macro_data()

        # --- Derived Calculations ---
        m2_gdp_gap = cn_macro['m2_growth'] - cn_macro['gdp_growth']
        m1_m2_spread = cn_macro['m1_growth'] - cn_macro['m2_growth']
        
        # ERP = Earnings Yield - Risk Free Rate = (1/PE) - 10Y Bond Yield
        erp = round((1.0 / cn_macro['all_a_pe']) * 100 - cn_macro['cn_10y_yield'], 2)

        # --- Status Labels ---
        growth_status = "Stable"
        if cn_macro['gdp_growth'] > 5.0 and cn_macro['pmi_manuf'] > 50:
            growth_status = "Strong"
        elif cn_macro['pmi_manuf'] < 49.5:
            growth_status = "Weak"

        liquidity_status = "Neutral"
        if m1_m2_spread > 0: liquidity_status = "Very Loose (活钱涌入)"
        elif m2_gdp_gap > 3.0: liquidity_status = "Loose"
        elif m2_gdp_gap < -1.0: liquidity_status = "Tight"

        inflation_status = "Healthy"
        if cn_macro['cpi'] < 0.5: inflation_status = "Deflation Risk"
        elif cn_macro['cpi'] > 3.0: inflation_status = "Overheat"

        external_pressure = "Neutral"
        if us_10y > 4.0 or dxy > 103:
            external_pressure = "High (Headwind)"
        elif us_10y < 3.5 and dxy < 100:
            external_pressure = "Low (Tailwind)"

        # --- Sparkline Data (mock 6-month trends) ---
        sparklines = {
            'ppi_trend': MacroDataFetcher._generate_sparkline_data(cn_macro['ppi'], 0.08),
            'pmi_trend': MacroDataFetcher._generate_sparkline_data(cn_macro['pmi_manuf'], 0.01),
            'm1_m2_trend': MacroDataFetcher._generate_sparkline_data(m1_m2_spread, 0.15),
            'dr007_trend': MacroDataFetcher._generate_sparkline_data(cn_macro['dr007'], 0.03),
            'erp_trend': MacroDataFetcher._generate_sparkline_data(erp, 0.05),
            'ah_premium_trend': MacroDataFetcher._generate_sparkline_data(cn_macro['ah_premium'], 0.02),
            'usd_cnh_trend': MacroDataFetcher._generate_sparkline_data(cn_macro['usd_cnh'], 0.005),
        }

        return {
            # --- Raw Values ---
            "us_10y_yield": us_10y,
            "dxy_index": dxy,
            "vix_index": vix,
            "cn_gdp": cn_macro['gdp_growth'],
            "cn_cpi": cn_macro['cpi'],
            "cn_ppi": cn_macro['ppi'],
            "cn_m2": cn_macro['m2_growth'],
            "cn_m1": cn_macro['m1_growth'],
            "cn_pmi": cn_macro['pmi_manuf'],
            "cn_ind_prod": cn_macro['ind_prod'],
            "dr007": cn_macro['dr007'],
            "usd_cnh": cn_macro['usd_cnh'],

            # --- Valuation ---
            "all_a_pe": cn_macro['all_a_pe'],
            "all_a_pe_pctl": cn_macro['all_a_pe_pctl'],
            "all_a_pb": cn_macro['all_a_pb'],
            "all_a_pb_pctl": cn_macro['all_a_pb_pctl'],
            "cn_10y_yield": cn_macro['cn_10y_yield'],
            "ah_premium": cn_macro['ah_premium'],
            "erp": erp,

            # --- Derived ---
            "m2_gdp_gap": round(m2_gdp_gap, 2),
            "m1_m2_spread": round(m1_m2_spread, 2),

            # --- Status Labels ---
            "growth_status": growth_status,
            "liquidity_status": liquidity_status,
            "inflation_status": inflation_status,
            "external_pressure": external_pressure,
            "last_updated": datetime.datetime.now().strftime("%Y-%m-%d"),

            # --- Sparklines ---
            "sparklines": sparklines,
        }

if __name__ == "__main__":
    print("Fetching Macro Data...")
    data = MacroDataFetcher.get_macro_environment()
    for k, v in data.items():
        if k != 'sparklines':
            print(f"  {k}: {v}")
    print("  sparklines: [7 series generated]")
