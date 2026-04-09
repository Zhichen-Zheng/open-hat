# 数据流程（Tushare + Yahoo Finance 版本）

## 目录结构
- `data/raw/`：原始数据（Yahoo/Tushare）
- `data/processed/`：指标与信号输出
- `outputs/`：图表与报告产物

## 依赖
- `pandas`
- `numpy`
- `yfinance`
- `tushare`
- `matplotlib`

## 运行顺序
1. `python3 data_fetch.py`
2. `python3 indicators.py`
3. `python3 strategy_signals.py`
4. `python3 backtest.py`
5. `python3 visualize.py`

## Tushare Token
设置环境变量 `TUSHARE_TOKEN`（用于 Tushare 数据接口）：
```
export TUSHARE_TOKEN="你的token"
```

若未设置 token，会自动跳过 Tushare 数据拉取。
