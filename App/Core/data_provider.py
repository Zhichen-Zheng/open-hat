# coding:utf-8
import pandas as pd
import os
import yfinance as yf
import numpy as np

class DataFactory:
    """
    统一数据获取工厂 (Data Provider Factory)
    负责屏蔽底层数据源差异 (CSV vs QMT vs Yahoo Finance)，为上层应用提供标准 DataFrame。
    """
    
    # 全局配置：是否使用 QMT 真实接口
    # 未来切换到 QMT 环境时，只需将此改为 True
    USE_QMT = False
    
    @staticmethod
    def get_daily_bars(stock_code: str, period: str = "2y") -> pd.DataFrame:
        """
        获取日线历史数据 (标准 OHLCV 格式)
        
        Args:
            stock_code (str): 股票代码 (e.g. "00700.HK")
            period (str): 数据长度 (e.g. "2y", "1y", "max")
            
        Returns:
            pd.DataFrame: columns=['date', 'open', 'high', 'low', 'close', 'volume']
        """
        if DataFactory.USE_QMT:
            return DataFactory._fetch_from_qmt(stock_code, period)
        else:
            return DataFactory._fetch_from_local_or_yahoo(stock_code, period)

    @staticmethod
    def _fetch_from_qmt(stock_code: str, period: str) -> pd.DataFrame:
        """
        [FUTURE] 从 QMT 客户端获取数据
        目前仅作为接口预留，待 QMT 环境就绪后实现。
        """
        print(f"[QMT] Fetching {stock_code} from QMT Bridge...")
        # TODO: Implement HTTP request to Windows QMT Server
        return pd.DataFrame()

    @staticmethod
    def _fetch_from_local_or_yahoo(stock_code: str, period: str) -> pd.DataFrame:
        """
        [FALLBACK] 从本地 CSV 或 Yahoo Finance 获取数据
        优先读取本地文件，失败则联网下载，再失败则生成随机数据。
        """
        # 1. 尝试读取本地 CSV (优先)
        # 修复: 只有请求腾讯数据时才使用这个硬编码的 CSV，否则直接去 yfinance 拉取对应的代码
        is_tencent = "00700" in stock_code or stock_code == "0700.HK"
        possible_paths = []
        if is_tencent:
            possible_paths = [
                "../../Pt.1 Quant Assist/data/raw/yahoo_daily.csv",
                "Platform_Web/Pt.1 Quant Assist/data/raw/yahoo_daily.csv",
                "data/raw/yahoo_daily.csv",
                "yahoo_daily.csv",
                # 绝对路径兜底
                os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "Pt.1 Quant Assist/data/raw/yahoo_daily.csv")
            ]
        
        for p in possible_paths:
            # 处理相对路径
            if not os.path.isabs(p):
                full_path = os.path.abspath(p)
            else:
                full_path = p
                
            if os.path.exists(full_path):
                try:
                    df = pd.read_csv(full_path)
                    if len(df) > 50: # 确保数据有效
                        # 标准化列名
                        df.columns = [c.lower() for c in df.columns]
                        
                        # [FIX] 强制转换数值列，处理可能的非数字字符
                        numeric_cols = ['open', 'high', 'low', 'close', 'volume']
                        for col in numeric_cols:
                            if col in df.columns:
                                df[col] = pd.to_numeric(df[col], errors='coerce')
                        
                        # 删除转换后出现 NaN 的行 (即脏数据行)
                        df = df.dropna(subset=['close'])

                        if 'date' in df.columns:
                            df['date'] = pd.to_datetime(df['date'])
                            df = df.sort_values('date')
                            return df
                except Exception as e:
                    print(f"[DataFactory] Error reading local CSV {full_path}: {e}")

        # 2. 本地没有，尝试 Yahoo Finance 下载 (次选)
        print(f"[DataFactory] Local CSV not found. Downloading {stock_code} from Yahoo Finance...")
        try:
            # yfinance 需要标准代码格式 (e.g. 0700.HK, 600519.SS)
            if len(stock_code) == 6 and stock_code.isdigit():
                ticker_symbol = f"{stock_code}.SS" if stock_code.startswith('6') else f"{stock_code}.SZ"
            elif "00700" in stock_code:
                ticker_symbol = "0700.HK"
            else:
                ticker_symbol = stock_code
                
            ticker = yf.Ticker(ticker_symbol)
            df = ticker.history(period=period)
            
            if not df.empty:
                df = df.reset_index()
                df.columns = [c.lower() for c in df.columns]
                # 重命名 Date -> date
                df = df.rename(columns={'date': 'date', 'stock split': 'split'})
                
                # [FIX] 同样对 Yahoo 数据做一次清洗，确保万无一失
                numeric_cols = ['open', 'high', 'low', 'close', 'volume']
                for col in numeric_cols:
                    if col in df.columns:
                        df[col] = pd.to_numeric(df[col], errors='coerce')
                
                # 移除时区信息 (避免 Plotly 报错)
                if df['date'].dt.tz is not None:
                    df['date'] = df['date'].dt.tz_localize(None)
                return df
        except Exception as e:
            print(f"[DataFactory] Yahoo Download failed: {e}")

        # 3. 最后的兜底：生成随机漫步数据 (Mock)
        # 仅用于演示界面，不具备分析价值
        print("[DataFactory] Generating Mock Random Data...")
        dates = pd.date_range(end=pd.Timestamp.now(), periods=300)
        base_price = 300.0
        prices = [base_price]
        for _ in range(299):
            change = np.random.normal(0, 5) # 每日波动
            new_price = prices[-1] + change
            if new_price < 10: new_price = 10 # 防止跌成负数
            prices.append(new_price)
            
        df = pd.DataFrame({
            "date": dates,
            "open": prices,
            "high": [p + abs(np.random.normal(0, 3)) for p in prices],
            "low": [p - abs(np.random.normal(0, 3)) for p in prices],
            "close": prices,
            "volume": np.random.randint(1000000, 5000000, 300)
        })
        return df
