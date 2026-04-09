import numpy as np
import pandas as pd

from config import CONFIG


def _ensure_dirs() -> None:
    CONFIG.processed_dir.mkdir(parents=True, exist_ok=True)


def _ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False).mean()


def macd(close: pd.Series) -> pd.DataFrame:
    macd_line = _ema(close, 12) - _ema(close, 26)
    signal = _ema(macd_line, 9)
    hist = macd_line - signal
    return pd.DataFrame({"macd": macd_line, "macd_signal": signal, "macd_hist": hist})


def kdj(high: pd.Series, low: pd.Series, close: pd.Series) -> pd.DataFrame:
    low_min = low.rolling(window=9).min()
    high_max = high.rolling(window=9).max()
    rsv = (close - low_min) / (high_max - low_min) * 100
    k = rsv.ewm(alpha=1 / 3, adjust=False).mean()
    d = k.ewm(alpha=1 / 3, adjust=False).mean()
    j = 3 * k - 2 * d
    return pd.DataFrame({"kdj_k": k, "kdj_d": d, "kdj_j": j})


def rsi(close: pd.Series, period: int) -> pd.Series:
    delta = close.diff()
    gain = np.where(delta > 0, delta, 0)
    loss = np.where(delta < 0, -delta, 0)
    avg_gain = pd.Series(gain, index=close.index).rolling(period).mean()
    avg_loss = pd.Series(loss, index=close.index).rolling(period).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def cci(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    tp = (high + low + close) / 3
    sma = tp.rolling(period).mean()
    mad = (tp - sma).abs().rolling(period).mean()
    return (tp - sma) / (0.015 * mad)


def wr(high: pd.Series, low: pd.Series, close: pd.Series, period: int) -> pd.Series:
    high_max = high.rolling(period).max()
    low_min = low.rolling(period).min()
    return -100 * (high_max - close) / (high_max - low_min)


def bollinger(close: pd.Series, period: int = 20, std: int = 2) -> pd.DataFrame:
    ma = close.rolling(period).mean()
    sigma = close.rolling(period).std()
    upper = ma + std * sigma
    lower = ma - std * sigma
    return pd.DataFrame({"bb_mid": ma, "bb_upper": upper, "bb_lower": lower})


def main() -> None:
    _ensure_dirs()
    path = CONFIG.raw_dir / "yahoo_daily.csv"
    data = pd.read_csv(path, parse_dates=["date"])
    data = data.sort_values("date").reset_index(drop=True)
    data = data[data["date"].notna()]
    for col in ["open", "high", "low", "close", "adj_close", "volume"]:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors="coerce")
    data = data.dropna(subset=["open", "high", "low", "close"])

    macd_df = macd(data["close"])
    kdj_df = kdj(data["high"], data["low"], data["close"])
    rsi_df = pd.DataFrame(
        {
            "rsi_6": rsi(data["close"], 6),
            "rsi_12": rsi(data["close"], 12),
            "rsi_24": rsi(data["close"], 24),
        }
    )
    cci_df = pd.DataFrame({"cci_14": cci(data["high"], data["low"], data["close"], 14)})
    wr_df = pd.DataFrame(
        {"wr_10": wr(data["high"], data["low"], data["close"], 10),
         "wr_6": wr(data["high"], data["low"], data["close"], 6)}
    )
    bb_df = bollinger(data["close"], 20, 2)

    result = pd.concat([data, macd_df, kdj_df, rsi_df, cci_df, wr_df, bb_df], axis=1)
    result.to_csv(CONFIG.processed_dir / "daily_with_indicators.csv", index=False)
    print("[DONE] indicators computed")


if __name__ == "__main__":
    main()
