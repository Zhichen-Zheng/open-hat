import pandas as pd

from config import CONFIG


def _ensure_dirs() -> None:
    CONFIG.processed_dir.mkdir(parents=True, exist_ok=True)


def generate_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["signal"] = "HOLD"
    df["reason"] = ""
    df["signal_strength"] = "NONE"

    macd_cross_up = (df["macd"] > df["macd_signal"]) & (df["macd"].shift(1) <= df["macd_signal"].shift(1))
    kdj_dead_cross = (df["kdj_k"] < df["kdj_d"]) & (df["kdj_k"].shift(1) >= df["kdj_d"].shift(1))

    buy_rules = [
        (df["close"] <= df["bb_lower"]),
        (df["rsi_6"] < 35),
        macd_cross_up,
    ]
    sell_rules = [
        (df["wr_10"] > -20),
        (df["kdj_k"] > 80),
        kdj_dead_cross,
    ]

    df["buy_score"] = sum(rule.astype(int) for rule in buy_rules)
    df["sell_score"] = sum(rule.astype(int) for rule in sell_rules)

    strong_buy = df["buy_score"] >= 3
    weak_buy = (df["buy_score"] == 2) & ~strong_buy
    strong_sell = df["sell_score"] >= 3
    weak_sell = (df["sell_score"] == 2) & ~strong_sell

    df.loc[strong_buy, "signal"] = "BUY"
    df.loc[strong_buy, "reason"] = "BB触底 + RSI超卖 + MACD金叉"
    df.loc[strong_buy, "signal_strength"] = "STRONG"
    df.loc[weak_buy, "signal"] = "BUY"
    df.loc[weak_buy, "reason"] = "指标满足 2/3（弱信号）"
    df.loc[weak_buy, "signal_strength"] = "WEAK"

    df.loc[strong_sell, "signal"] = "SELL"
    df.loc[strong_sell, "reason"] = "WR高位 + KDJ死叉"
    df.loc[strong_sell, "signal_strength"] = "STRONG"
    df.loc[weak_sell, "signal"] = "SELL"
    df.loc[weak_sell, "reason"] = "指标满足 2/3（弱信号）"
    df.loc[weak_sell, "signal_strength"] = "WEAK"

    # 每 3 个交易日筛选一次信号（若无信号则标记 HOLD）
    df["trade_index"] = range(len(df))
    df["is_report_day"] = df["trade_index"] % 3 == 0
    report_df = df[df["is_report_day"]].copy()
    # 执行日 = 下一交易日，避免使用当日收盘价产生数据泄露
    report_df["exec_date"] = report_df["date"].shift(-1)
    report_df = report_df.dropna(subset=["exec_date"])
    return report_df


def main() -> None:
    _ensure_dirs()
    path = CONFIG.processed_dir / "daily_with_indicators.csv"
    df = pd.read_csv(path, parse_dates=["date"])
    report_df = generate_signals(df)
    report_df.to_csv(CONFIG.processed_dir / "strategy_signals.csv", index=False)
    print("[DONE] strategy signals generated")


if __name__ == "__main__":
    main()
