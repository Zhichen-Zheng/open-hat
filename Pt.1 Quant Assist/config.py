from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    data_source: str = "qmt"  # "qmt" or "yfinance"
    ticker_yahoo: str = "0700.HK"
    ticker_tushare: str = "00700.HK"
    qmt_symbol: str = "HK.00700"
    ticker_label: str = "腾讯控股 (00700.HK)"
    start_date: str = "2025-02-01"
    end_date: str = "2026-02-01"
    frequency: str = "1d"
    lot_size: int = 100
    initial_rmb: float = 100_000.0
    fx_rmb_to_hkd: float = 1.12
    start_fully_invested: bool = True

    base_dir: Path = Path(__file__).resolve().parent
    raw_dir: Path = base_dir / "data" / "raw"
    processed_dir: Path = base_dir / "data" / "processed"
    output_dir: Path = base_dir / "outputs"


CONFIG = Config()
