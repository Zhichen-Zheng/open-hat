import pandas as pd

from config import CONFIG


def _ensure_dirs() -> None:
    CONFIG.processed_dir.mkdir(parents=True, exist_ok=True)


def backtest(signals: pd.DataFrame, price_df: pd.DataFrame) -> pd.DataFrame:
    cash_hkd = CONFIG.initial_rmb * CONFIG.fx_rmb_to_hkd
    position = 0
    equity_curve = []

    price_df = price_df.set_index("date").sort_index()
    if price_df.empty:
        return pd.DataFrame()

    # 如果客户已全仓持有，使用首个交易日价格建仓
    if CONFIG.start_fully_invested:
        first_date = price_df.index.min()
        first_price = price_df.loc[first_date, "close"]
        if first_price > 0:
            lots = int(cash_hkd // (first_price * CONFIG.lot_size))
            shares = lots * CONFIG.lot_size
            cost = shares * first_price
            cash_hkd -= cost
            position += shares

    signals = signals.copy()
    if "exec_date" not in signals.columns:
        signals["exec_date"] = signals["date"]
    signals["exec_date"] = pd.to_datetime(signals["exec_date"])
    signals = signals.sort_values("exec_date")
    signals_by_date = {
        k: v.to_dict("records") for k, v in signals.groupby("exec_date")
    }

    for current_date, row in price_df.iterrows():
        day_signals = signals_by_date.get(current_date, [])
        last_signal = "HOLD"
        for sig in day_signals:
            last_signal = sig.get("signal", "HOLD")
            if last_signal == "BUY" and cash_hkd > row["close"] * CONFIG.lot_size:
                lots = int(cash_hkd // (row["close"] * CONFIG.lot_size))
                shares = lots * CONFIG.lot_size
                cost = shares * row["close"]
                cash_hkd -= cost
                position += shares
            elif last_signal == "SELL" and position > 0:
                cash_hkd += position * row["close"]
                position = 0

        equity = cash_hkd + position * row["close"]
        equity_curve.append(
            {
                "date": current_date,
                "signal": last_signal,
                "price": row["close"],
                "position": position,
                "cash_hkd": cash_hkd,
                "equity_hkd": equity,
            }
        )

    result = pd.DataFrame(equity_curve)
    if result.empty:
        return result
    result["equity_rmb"] = result["equity_hkd"] / CONFIG.fx_rmb_to_hkd
    result["cum_return"] = result["equity_hkd"] / (CONFIG.initial_rmb * CONFIG.fx_rmb_to_hkd) - 1
    result["drawdown"] = result["equity_hkd"] / result["equity_hkd"].cummax() - 1
    return result


def main() -> None:
    _ensure_dirs()
    signals = pd.read_csv(CONFIG.processed_dir / "strategy_signals.csv", parse_dates=["date", "exec_date"])
    prices = pd.read_csv(CONFIG.processed_dir / "daily_with_indicators.csv", parse_dates=["date"])
    result = backtest(signals, prices)
    result.to_csv(CONFIG.processed_dir / "backtest_result.csv", index=False)
    print("[DONE] backtest completed")


if __name__ == "__main__":
    main()
