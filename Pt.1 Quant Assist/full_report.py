from pathlib import Path

import pandas as pd

from config import CONFIG


def _ensure_dirs() -> None:
    CONFIG.output_dir.mkdir(parents=True, exist_ok=True)


def _format_buy_detail(row: pd.Series) -> str:
    details = []
    if row.get("rule_bb", False):
        details.append(
            f"BB触底：收盘 {row['signal_close']:.2f} ≤ 下轨 {row['bb_lower']:.2f}"
        )
    if row.get("rule_rsi", False):
        details.append(f"RSI超卖：RSI6 {row['rsi_6']:.2f} < 35")
    if row.get("rule_macd", False):
        details.append("MACD金叉：MACD 上穿 Signal")
    if not details:
        return "指标信号不完整（缺少指标数据或未满足阈值）"
    return "；".join(details)


def _format_sell_detail(row: pd.Series) -> str:
    details = []
    if row.get("rule_wr", False):
        details.append(f"WR高位：WR10 {row['wr_10']:.2f} > -20")
    if row.get("rule_kdj", False):
        details.append(f"KDJ高位：K {row['kdj_k']:.2f} > 80")
    if row.get("rule_kdj_cross", False):
        details.append("KDJ死叉：K 下穿 D")
    if not details:
        return "指标信号不完整（缺少指标数据或未满足阈值）"
    return "；".join(details)


def build_strategy_table(signals: pd.DataFrame, prices: pd.DataFrame) -> pd.DataFrame:
    signals = signals.copy()
    if "exec_date" not in signals.columns:
        signals["exec_date"] = signals["date"]
    signals["exec_date"] = pd.to_datetime(signals["exec_date"])

    indicators = prices.copy()
    indicators = indicators.sort_values("date")
    indicators["macd_cross_up"] = (indicators["macd"] > indicators["macd_signal"]) & (
        indicators["macd"].shift(1) <= indicators["macd_signal"].shift(1)
    )
    indicators["kdj_dead_cross"] = (indicators["kdj_k"] < indicators["kdj_d"]) & (
        indicators["kdj_k"].shift(1) >= indicators["kdj_d"].shift(1)
    )
    indicators["rule_bb"] = indicators["close"] <= indicators["bb_lower"]
    indicators["rule_rsi"] = indicators["rsi_6"] < 35
    indicators["rule_macd"] = indicators["macd_cross_up"]
    indicators["rule_wr"] = indicators["wr_10"] > -20
    indicators["rule_kdj"] = indicators["kdj_k"] > 80
    indicators["rule_kdj_cross"] = indicators["kdj_dead_cross"]

    required_cols = {
        "close",
        "bb_lower",
        "rsi_6",
        "macd",
        "macd_signal",
        "wr_10",
        "kdj_k",
        "kdj_d",
    }
    if required_cols.issubset(signals.columns):
        merged = signals.copy()
        merged = merged.rename(columns={"close": "signal_close"})
        if "rule_bb" not in merged.columns:
            merged["rule_bb"] = merged["signal_close"] <= merged["bb_lower"]
            merged["rule_rsi"] = merged["rsi_6"] < 35
            merged["rule_macd"] = (merged["macd"] > merged["macd_signal"]) & (
                merged["macd"].shift(1) <= merged["macd_signal"].shift(1)
            )
            merged["rule_wr"] = merged["wr_10"] > -20
            merged["rule_kdj"] = merged["kdj_k"] > 80
            merged["rule_kdj_cross"] = (merged["kdj_k"] < merged["kdj_d"]) & (
                merged["kdj_k"].shift(1) >= merged["kdj_d"].shift(1)
            )
    else:
        price_map = indicators[
            [
                "date",
                "close",
                "bb_lower",
                "rsi_6",
                "macd",
                "macd_signal",
                "wr_10",
                "kdj_k",
                "kdj_d",
                "rule_bb",
                "rule_rsi",
                "rule_macd",
                "rule_wr",
                "rule_kdj",
                "rule_kdj_cross",
            ]
        ].rename(columns={"date": "signal_date", "close": "signal_close"})

        merged = pd.merge(signals, price_map, left_on="date", right_on="signal_date", how="left")
        if merged.empty:
            merged = signals.copy()
            merged["signal_close"] = None
            merged["bb_lower"] = None
            merged["rsi_6"] = None
            merged["macd"] = None
            merged["macd_signal"] = None
            merged["wr_10"] = None
            merged["kdj_k"] = None
            merged["kdj_d"] = None
            merged["rule_bb"] = False
            merged["rule_rsi"] = False
            merged["rule_macd"] = False
            merged["rule_wr"] = False
            merged["rule_kdj"] = False
            merged["rule_kdj_cross"] = False

    merged["trigger_detail"] = ""
    buy_mask = merged["signal"] == "BUY"
    sell_mask = merged["signal"] == "SELL"
    merged.loc[buy_mask, "trigger_detail"] = merged[buy_mask].apply(_format_buy_detail, axis=1)
    merged.loc[sell_mask, "trigger_detail"] = merged[sell_mask].apply(_format_sell_detail, axis=1)

    exec_price_map = prices[["date", "close"]].rename(
        columns={"date": "exec_date", "close": "exec_price"}
    )
    merged = pd.merge(merged, exec_price_map, on="exec_date", how="left")

    table = merged[
        [
            "date",
            "exec_date",
            "signal",
            "signal_strength",
            "exec_price",
            "trigger_detail",
        ]
    ]
    return table


def main() -> None:
    _ensure_dirs()
    indicators = pd.read_csv(CONFIG.processed_dir / "daily_with_indicators.csv", parse_dates=["date"])
    signals = pd.read_csv(CONFIG.processed_dir / "strategy_signals.csv", parse_dates=["date", "exec_date"])
    backtest = pd.read_csv(CONFIG.processed_dir / "backtest_result.csv", parse_dates=["date"])

    suggestions = build_strategy_table(signals, indicators)
    suggestions_path = CONFIG.output_dir / "strategy_suggestions.csv"
    suggestions.to_csv(suggestions_path, index=False)

    comparison_path = CONFIG.output_dir / "comparison_metrics.csv"
    comparison = pd.read_csv(comparison_path) if comparison_path.exists() else None

    report_path = CONFIG.output_dir / "full_report.md"
    with report_path.open("w", encoding="utf-8") as f:
        f.write("# 腾讯控股 (00700.HK) 历史数据分析与策略验证报告\n\n")
        f.write("## 一、报告摘要\n")
        f.write("- 本报告基于历史数据对腾讯控股进行指标计算、信号生成与收益评估。\n")
        f.write("- 采用多指标共振生成买卖提示，并使用下一交易日执行以避免数据泄露。\n")
        f.write("- 输出策略表现与 Buy & Hold 对比，并给出逐条策略建议解释。\n\n")

        f.write("## 二、数据范围与来源\n")
        f.write(f"- 标的：{CONFIG.ticker_label}\n")
        f.write(f"- 时间跨度：{CONFIG.start_date} — {CONFIG.end_date}\n")
        if CONFIG.data_source == "qmt":
            f.write("- 数据源：国金 QMT（日线导出）\n\n")
        else:
            f.write("- 数据源：Yahoo Finance（日线），Tushare 作为可选对照\n\n")

        f.write("## 三、指标计算逻辑（七大指标）\n")
        f.write("- MACD：EMA(12) - EMA(26)，Signal=EMA(9)\n")
        f.write("- KDJ：9 日 RSV，K/D 为 1/3 平滑，J=3K-2D\n")
        f.write("- RSI：6/12/24 日平均涨跌幅比率\n")
        f.write("- CCI：14 日 TP 与均值偏离\n")
        f.write("- WR：10/6 日威廉指标\n")
        f.write("- 布林带：20 日均线 ± 2 倍标准差\n")
        f.write("- 成交量分析：当前版本使用成交量与价格配合（替代内外盘）\n\n")

        f.write("## 四、策略信号与执行原则\n")
        f.write("- 每 3 个交易日生成一次提示\n")
        f.write("- 强信号：满足 3/3 指标共振\n")
        f.write("- 弱信号：满足 2/3 指标共振\n")
        f.write("- 执行日为下一交易日（避免数据泄露）\n\n")

        f.write("## 五、收益与风险表现（策略 vs Buy & Hold）\n")
        if comparison is not None:
            f.write(comparison.to_markdown(index=False, floatfmt=".4f"))
            f.write("\n\n")
        else:
            f.write("- 未找到对比指标表，请先运行 compare_report.py\n\n")

        f.write("## 六、图表产出\n")
        f.write("- `price_bbands.png`：K 线与布林带 + 买卖点标注\n")
        f.write("- `macd.png`：MACD 指标\n")
        f.write("- `kdj.png`：KDJ 指标\n")
        f.write("- `equity_curve.png`：策略净值 vs Buy & Hold\n\n")

        f.write("## 七、策略建议与解释（详细）\n")
        f.write(f"- 输出文件：`{suggestions_path.name}`\n")
        f.write("- 字段：提示日期、执行日期、动作、强弱、参考价、触发逻辑\n\n")
        f.write(f"- 报告频率：每 3 个交易日一条（共 {len(suggestions)} 条）\n")
        f.write(f"- BUY 信号：{(suggestions['signal']=='BUY').sum()} 条\n")
        f.write(f"- SELL 信号：{(suggestions['signal']=='SELL').sum()} 条\n")
        f.write("- 弱信号：满足 2/3 指标共振；强信号：满足 3/3 指标共振\n\n")

        detailed = suggestions[suggestions["signal"].isin(["BUY", "SELL"])].copy()
        if detailed.empty:
            f.write("- 本区间无 BUY/SELL 信号，仅建议持有。\n\n")
        else:
            f.write("逐条建议如下：\n\n")
            detailed = detailed[
                ["date", "exec_date", "signal", "signal_strength", "exec_price", "trigger_detail"]
            ]
            detailed["date"] = detailed["date"].dt.date
            detailed["exec_date"] = detailed["exec_date"].dt.date
            for _, row in detailed.iterrows():
                f.write(
                    f"- 提示日 {row['date']}，执行日 {row['exec_date']}："
                    f"{row['signal']}（{row['signal_strength']}），"
                    f"参考价 {row['exec_price']:.2f}，触发逻辑：{row['trigger_detail']}\n"
                )
            f.write("\n")

        f.write("### 面向客户的解释要点\n")
        f.write("- 多指标共振降低噪声，信号频率低是刻意的风险控制设计。\n")
        f.write("- 弱信号占比高说明该区间趋势性较弱，策略更偏稳健。\n")
        f.write("- 执行日后移避免使用当日收盘价直接交易，保证回测合规。\n\n")

        f.write("## 八、结论与说明\n")
        if comparison is not None:
            strat = float(comparison.loc[comparison["metric"] == "累计收益率", "strategy"])
            hold = float(comparison.loc[comparison["metric"] == "累计收益率", "buy_hold"])
            if hold > strat:
                f.write("- Buy & Hold 在该区间收益更高，市场偏趋势上涨。\n")
                f.write("- 策略减仓带来收益下降，但可能降低回撤和波动。\n")
            else:
                f.write("- 策略在该区间收益更高，说明信号对趋势或回撤有改善。\n")
        f.write("- 建议拉长样本或多标的验证稳健性。\n")

    print(f"[DONE] report saved: {report_path}")


if __name__ == "__main__":
    main()
