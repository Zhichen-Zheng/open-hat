import math
from pathlib import Path

import pandas as pd

from config import CONFIG


def _ensure_dirs() -> None:
    CONFIG.output_dir.mkdir(parents=True, exist_ok=True)


def _max_drawdown(series: pd.Series) -> float:
    if series.empty:
        return 0.0
    return (series / series.cummax() - 1).min()


def _annualized_return(total_return: float, periods: int, trading_days: int = 252) -> float:
    if periods <= 1:
        return 0.0
    years = periods / trading_days
    return (1 + total_return) ** (1 / years) - 1


def _volatility(daily_returns: pd.Series, trading_days: int = 252) -> float:
    if daily_returns.empty:
        return 0.0
    return daily_returns.std() * math.sqrt(trading_days)


def _sharpe(daily_returns: pd.Series, trading_days: int = 252) -> float:
    if daily_returns.empty:
        return 0.0
    vol = _volatility(daily_returns, trading_days)
    if vol == 0:
        return 0.0
    return daily_returns.mean() * trading_days / vol


def build_buy_hold(prices: pd.DataFrame) -> pd.Series:
    prices = prices.copy()
    initial_hkd = CONFIG.initial_rmb * CONFIG.fx_rmb_to_hkd
    first_price = prices.iloc[0]["close"]
    lots = int(initial_hkd // (first_price * CONFIG.lot_size))
    shares = lots * CONFIG.lot_size
    cash = initial_hkd - shares * first_price
    return cash + shares * prices["close"]


def main() -> None:
    _ensure_dirs()
    backtest = pd.read_csv(CONFIG.processed_dir / "backtest_result.csv", parse_dates=["date"])
    prices = pd.read_csv(CONFIG.processed_dir / "daily_with_indicators.csv", parse_dates=["date"])
    prices = prices.sort_values("date")

    equity = backtest[["date", "equity_hkd"]].drop_duplicates("date").sort_values("date")
    buy_hold = pd.DataFrame({"date": prices["date"], "buy_hold_hkd": build_buy_hold(prices)})

    merged = pd.merge(equity, buy_hold, on="date", how="inner")
    if merged.empty:
        raise SystemExit("No overlapping dates between equity and price data.")

    merged["equity_ret"] = merged["equity_hkd"].pct_change().fillna(0)
    merged["buy_hold_ret"] = merged["buy_hold_hkd"].pct_change().fillna(0)

    periods = len(merged)
    strategy_total = merged["equity_hkd"].iloc[-1] / merged["equity_hkd"].iloc[0] - 1
    hold_total = merged["buy_hold_hkd"].iloc[-1] / merged["buy_hold_hkd"].iloc[0] - 1

    report = {
        "metric": [
            "累计收益率",
            "年化收益率",
            "最大回撤",
            "年化波动率",
            "夏普比率(无风险=0)",
        ],
        "strategy": [
            strategy_total,
            _annualized_return(strategy_total, periods),
            _max_drawdown(merged["equity_hkd"]),
            _volatility(merged["equity_ret"]),
            _sharpe(merged["equity_ret"]),
        ],
        "buy_hold": [
            hold_total,
            _annualized_return(hold_total, periods),
            _max_drawdown(merged["buy_hold_hkd"]),
            _volatility(merged["buy_hold_ret"]),
            _sharpe(merged["buy_hold_ret"]),
        ],
    }

    summary = pd.DataFrame(report)
    summary_path = CONFIG.output_dir / "comparison_metrics.csv"
    summary.to_csv(summary_path, index=False)

    md_path = CONFIG.output_dir / "comparison_report.md"
    with md_path.open("w", encoding="utf-8") as f:
        f.write("# 策略 vs Buy & Hold 对比报告\n\n")
        f.write(f"- 时间范围：{merged['date'].min().date()} — {merged['date'].max().date()}\n")
        f.write(f"- 交易日数量：{periods}\n\n")
        f.write("## 指标对比（Strategy vs Buy & Hold）\n\n")
        f.write(summary.to_markdown(index=False, floatfmt=".4f"))
        f.write("\n\n")
        f.write("## 结论提示\n")
        if hold_total > strategy_total:
            f.write("- Buy & Hold 在该区间收益更高，市场偏趋势上涨。\n")
            f.write("- 策略存在减仓/卖出信号，收益被压低但可能换取更低风险。\n")
        else:
            f.write("- 策略在该区间收益更高，说明信号对趋势或回撤有改善。\n")
        f.write("- 建议拉长样本或多标的验证稳健性。\n")

    print(f"[DONE] report saved: {md_path}")


if __name__ == "__main__":
    main()
