import matplotlib.pyplot as plt
import pandas as pd

from config import CONFIG


def _ensure_dirs() -> None:
    CONFIG.output_dir.mkdir(parents=True, exist_ok=True)


def plot_price_with_bbands(df: pd.DataFrame, trades: pd.DataFrame) -> None:
    plt.figure(figsize=(10, 5))
    plt.plot(df["date"], df["close"], label="Close")
    plt.plot(df["date"], df["bb_upper"], label="BB Upper")
    plt.plot(df["date"], df["bb_mid"], label="BB Mid")
    plt.plot(df["date"], df["bb_lower"], label="BB Lower")
    if not trades.empty:
        buys = trades[trades["signal"] == "BUY"]
        sells = trades[trades["signal"] == "SELL"]
        if not buys.empty:
            plt.scatter(buys["date"], buys["price"], marker="^", color="green", label="BUY")
        if not sells.empty:
            plt.scatter(sells["date"], sells["price"], marker="v", color="red", label="SELL")
    plt.title("Price with Bollinger Bands")
    plt.legend()
    plt.tight_layout()
    plt.savefig(CONFIG.output_dir / "price_bbands.png")
    plt.close()


def plot_macd(df: pd.DataFrame) -> None:
    plt.figure(figsize=(10, 4))
    plt.plot(df["date"], df["macd"], label="MACD")
    plt.plot(df["date"], df["macd_signal"], label="Signal")
    plt.bar(df["date"], df["macd_hist"], label="Hist", alpha=0.4)
    plt.title("MACD")
    plt.legend()
    plt.tight_layout()
    plt.savefig(CONFIG.output_dir / "macd.png")
    plt.close()


def plot_kdj(df: pd.DataFrame) -> None:
    plt.figure(figsize=(10, 4))
    plt.plot(df["date"], df["kdj_k"], label="K")
    plt.plot(df["date"], df["kdj_d"], label="D")
    plt.plot(df["date"], df["kdj_j"], label="J")
    plt.title("KDJ")
    plt.legend()
    plt.tight_layout()
    plt.savefig(CONFIG.output_dir / "kdj.png")
    plt.close()


def plot_equity(df: pd.DataFrame) -> None:
    if df.empty:
        return
    plt.figure(figsize=(10, 4))
    plt.plot(df["date"], df["equity_hkd"], label="Equity HKD")
    plt.title("Equity Curve (HKD)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(CONFIG.output_dir / "equity_curve.png")
    plt.close()


def plot_equity_with_buy_hold(equity_df: pd.DataFrame, price_df: pd.DataFrame) -> None:
    if equity_df.empty or price_df.empty:
        return
    initial_hkd = CONFIG.initial_rmb * CONFIG.fx_rmb_to_hkd
    first_price = price_df.iloc[0]["close"]
    lots = int(initial_hkd // (first_price * CONFIG.lot_size))
    shares = lots * CONFIG.lot_size
    cash = initial_hkd - shares * first_price
    price_df = price_df.copy()
    price_df["buy_hold_hkd"] = cash + shares * price_df["close"]

    plt.figure(figsize=(10, 4))
    plt.plot(equity_df["date"], equity_df["equity_hkd"], label="Strategy Equity HKD")
    plt.plot(price_df["date"], price_df["buy_hold_hkd"], label="Buy & Hold HKD", linestyle="--")
    plt.title("Equity vs Buy & Hold (HKD)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(CONFIG.output_dir / "equity_curve.png")
    plt.close()

def main() -> None:
    _ensure_dirs()
    indicators = pd.read_csv(CONFIG.processed_dir / "daily_with_indicators.csv", parse_dates=["date"])
    backtest = pd.read_csv(CONFIG.processed_dir / "backtest_result.csv", parse_dates=["date"])
    trades = backtest[backtest["signal"].isin(["BUY", "SELL"])].copy()
    plot_price_with_bbands(indicators, trades)
    plot_macd(indicators)
    plot_kdj(indicators)
    plot_equity_with_buy_hold(backtest, indicators[["date", "close"]])
    print("[DONE] visualization generated")


if __name__ == "__main__":
    main()
