import os
import traceback
from datetime import datetime

import pandas as pd

try:
    from xtquant import xtdata
except Exception as exc:  # pragma: no cover - runtime environment specific
    raise SystemExit(
        "xtquant not found. Please run this script with QMT's Python environment."
    ) from exc


def _to_date_str(date_str: str) -> str:
    return date_str.replace("-", "")


def _extract_series(field_df: pd.DataFrame, symbol: str) -> pd.Series:
    if hasattr(field_df, "columns") and symbol in field_df.columns:
        return field_df[symbol]
    return field_df.iloc[:, 0]


def _fetch_qmt_history(symbol: str, period: str, start: str, end: str) -> pd.DataFrame:
    xtdata.download_history_data(symbol, period, start, end)
    fields = ["open", "high", "low", "close", "volume", "amount"]
    data = xtdata.get_market_data(fields, [symbol], period=period, start_time=start, end_time=end)
    if not data:
        return pd.DataFrame()

    open_df = data.get("open")
    if open_df is None or open_df.empty:
        return pd.DataFrame()

    df = pd.DataFrame(
        {
            "date": open_df.index,
            "open": _extract_series(open_df, symbol).values,
            "high": _extract_series(data.get("high"), symbol).values,
            "low": _extract_series(data.get("low"), symbol).values,
            "close": _extract_series(data.get("close"), symbol).values,
            "volume": _extract_series(data.get("volume"), symbol).values,
            "amount": _extract_series(data.get("amount"), symbol).values,
        }
    )
    df["date"] = pd.to_datetime(df["date"])
    df["adj_close"] = df["close"]
    return df


def _log(path: str, message: str) -> None:
    with open(path, "a", encoding="utf-8") as f:
        f.write(message.rstrip() + "\n")


def main() -> None:
    symbol = os.getenv("QMT_SYMBOL", "HK.00700")
    start = _to_date_str(os.getenv("QMT_START", "2025-02-01"))
    end = _to_date_str(os.getenv("QMT_END", "2026-02-01"))
    output_dir = os.getenv("QMT_OUTPUT_DIR", os.getcwd())
    os.makedirs(output_dir, exist_ok=True)
    log_path = os.path.join(output_dir, "qmt_fetch.log")
    _log(log_path, f"[INFO] symbol={symbol} start={start} end={end}")
    _log(log_path, f"[INFO] output_dir={output_dir}")

    try:
        daily = _fetch_qmt_history(symbol, "1d", start, end)
        if daily.empty:
            raise SystemExit("QMT daily data is empty.")
        daily_path = os.path.join(output_dir, "qmt_daily.csv")
        daily.to_csv(daily_path, index=False)
        _log(log_path, f"[OK] wrote {daily_path}")

        hourly = _fetch_qmt_history(symbol, "60m", start, end)
        if not hourly.empty:
            hourly_path = os.path.join(output_dir, "qmt_60m.csv")
            hourly.to_csv(hourly_path, index=False)
            _log(log_path, f"[OK] wrote {hourly_path}")
        else:
            _log(log_path, "[WARN] 60m data empty")
    except Exception:
        _log(log_path, "[ERROR] " + traceback.format_exc())
        raise

    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    _log(log_path, f"[DONE] QMT export completed at {stamp}")


if __name__ == "__main__":
    main()
