import os
from datetime import datetime

import pandas as pd
import yfinance as yf

from config import CONFIG


def _ensure_dirs() -> None:
    CONFIG.raw_dir.mkdir(parents=True, exist_ok=True)


def _normalize_ohlcv(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    if "date" not in df.columns:
        for alt in ["datetime", "time", "trade_date"]:
            if alt in df.columns:
                df = df.rename(columns={alt: "date"})
                break
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])
    if "adj_close" not in df.columns and "close" in df.columns:
        df["adj_close"] = df["close"]
    return df


def _load_qmt_csv(filename: str) -> pd.DataFrame:
    path = CONFIG.raw_dir / filename
    if not path.exists():
        raise FileNotFoundError(
            f"Missing {filename}. Export QMT data to {path} first."
        )
    data = pd.read_csv(path)
    data = _normalize_ohlcv(data)
    required = {"date", "open", "high", "low", "close"}
    if not required.issubset(data.columns):
        raise ValueError(f"QMT data missing columns: {required - set(data.columns)}")
    return data


def fetch_yahoo_daily() -> pd.DataFrame:
    data = yf.download(
        CONFIG.ticker_yahoo,
        start=CONFIG.start_date,
        end=CONFIG.end_date,
        interval="1d",
        auto_adjust=False,
        progress=False,
    )
    if data.empty:
        raise ValueError("Yahoo daily data is empty.")
    data = data.rename(
        columns={
            "Open": "open",
            "High": "high",
            "Low": "low",
            "Close": "close",
            "Adj Close": "adj_close",
            "Volume": "volume",
        }
    )
    data.index.name = "date"
    data = data.reset_index()
    # yfinance sometimes writes a ticker row into CSV; drop any rows without date
    data = data[data["date"].notna()]
    return data


def fetch_yahoo_60m() -> pd.DataFrame:
    data = yf.download(
        CONFIG.ticker_yahoo,
        start=CONFIG.start_date,
        end=CONFIG.end_date,
        interval="60m",
        auto_adjust=False,
        progress=False,
    )
    if data.empty:
        return pd.DataFrame()
    data = data.rename(
        columns={
            "Open": "open",
            "High": "high",
            "Low": "low",
            "Close": "close",
            "Adj Close": "adj_close",
            "Volume": "volume",
        }
    )
    data.index.name = "datetime"
    return data.reset_index()


def fetch_tushare_hk_daily() -> pd.DataFrame:
    token = os.getenv("TUSHARE_TOKEN")
    if not token:
        return pd.DataFrame()
    import tushare as ts

    ts.set_token(token)
    pro = ts.pro_api()
    data = pro.hk_daily(
        ts_code=CONFIG.ticker_tushare,
        start_date=CONFIG.start_date.replace("-", ""),
        end_date=CONFIG.end_date.replace("-", ""),
    )
    if data.empty:
        return pd.DataFrame()
    data = data.sort_values("trade_date")
    data = data.rename(
        columns={
            "trade_date": "date",
            "open": "open",
            "high": "high",
            "low": "low",
            "close": "close",
            "vol": "volume",
            "amount": "amount",
        }
    )
    data["date"] = pd.to_datetime(data["date"])
    return data


def main() -> None:
    _ensure_dirs()
    if CONFIG.data_source == "qmt":
        daily = _load_qmt_csv("qmt_daily.csv")
        daily.to_csv(CONFIG.raw_dir / "yahoo_daily.csv", index=False)

        hourly_path = CONFIG.raw_dir / "qmt_60m.csv"
        if hourly_path.exists():
            hourly = _load_qmt_csv("qmt_60m.csv")
            hourly.to_csv(CONFIG.raw_dir / "yahoo_60m.csv", index=False)
    else:
        daily = fetch_yahoo_daily()
        daily.to_csv(CONFIG.raw_dir / "yahoo_daily.csv", index=False)

        hourly = fetch_yahoo_60m()
        if not hourly.empty:
            hourly.to_csv(CONFIG.raw_dir / "yahoo_60m.csv", index=False)

        hk_daily = fetch_tushare_hk_daily()
        if not hk_daily.empty:
            hk_daily.to_csv(CONFIG.raw_dir / "tushare_hk_daily.csv", index=False)

    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[DONE] data_fetch completed at {stamp}")


if __name__ == "__main__":
    main()
