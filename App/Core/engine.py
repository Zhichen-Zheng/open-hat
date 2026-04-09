# coding:utf-8
import numpy as np
import pandas as pd

class QuantEngine:
    """
    AlphaSignal Core Engine (v4.0)
    Features:
    - Customizable Indicators (用户可配置指标组合)
    - Dynamic Risk Management (基于资金量的动态仓位建议)
    - Flexible Time Horizon (支持长短线偏好)
    """
    def __init__(self):
        pass

    @staticmethod
    def _ema(series: pd.Series, span: int) -> pd.Series:
        return series.ewm(span=span, adjust=False).mean()

    @staticmethod
    def _atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
        high_low = df['high'] - df['low']
        high_close = (df['high'] - df['close'].shift()).abs()
        low_close = (df['low'] - df['close'].shift()).abs()
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        true_range = ranges.max(axis=1)
        return true_range.rolling(period).mean()

    def compute_indicators(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        基础指标计算 (Layer 1 & Layer 2 Feature Extraction)
        始终计算所有指标，但在评分阶段 (generate_report) 动态过滤。
        """
        df = data.copy()
        # 确保按日期排序
        if 'date' in df.columns:
            df = df.sort_values('date')
        
        close = df["close"]
        high = df["high"]
        low = df["low"]
        volume = df["volume"]

        # --- 基础指标 ---
        # MACD
        macd_line = self._ema(close, 12) - self._ema(close, 26)
        signal = self._ema(macd_line, 9)
        df["macd"] = macd_line
        df["macd_signal"] = signal
        df["macd_hist"] = macd_line - signal

        # KDJ
        low_min = low.rolling(window=9).min()
        high_max = high.rolling(window=9).max()
        rsv = (close - low_min) / (high_max - low_min).replace(0, np.nan) * 100
        df["kdj_k"] = rsv.ewm(alpha=1/3, adjust=False).mean()
        df["kdj_d"] = df["kdj_k"].ewm(alpha=1/3, adjust=False).mean()
        df["kdj_j"] = 3 * df["kdj_k"] - 2 * df["kdj_d"]

        # RSI
        for p in [6, 12, 24]:
            delta = close.diff()
            gain = np.where(delta > 0, delta, 0)
            loss = np.where(delta < 0, -delta, 0)
            avg_gain = pd.Series(gain, index=close.index).rolling(p).mean()
            avg_loss = pd.Series(loss, index=close.index).rolling(p).mean()
            rs = avg_gain / avg_loss.replace(0, np.nan)
            df[f"rsi_{p}"] = 100 - (100 / (1 + rs))

        # Bollinger Bands
        ma20 = close.rolling(20).mean()
        sigma = close.rolling(20).std()
        df["bb_mid"] = ma20
        df["bb_upper"] = ma20 + 2 * sigma
        df["bb_lower"] = ma20 - 2 * sigma
        df["bb_width"] = (df["bb_upper"] - df["bb_lower"]) / ma20

        # --- 高级统计特征 ---
        
        # 1. 波动率体制 (Volatility Regime)
        df["atr"] = self._atr(df, 14)
        df["atr_ma"] = df["atr"].rolling(30).mean()
        df["vol_ratio"] = df["atr"] / df["atr_ma"]
        
        # 2. 趋势偏离度 (Trend Deviation)
        ma60 = close.rolling(60).mean()
        df["ma60"] = ma60
        df["trend_dev"] = (close - ma60) / ma60
        
        # 3. 动能排名 (Momentum Rank)
        df["rsi_rank"] = df["rsi_6"].rolling(250).apply(lambda x: pd.Series(x).rank(pct=True).iloc[-1])
        
        # 4. 量能异常 (Volume Anomaly)
        vol_ma20 = volume.rolling(20).mean()
        df["vol_ratio_val"] = volume / vol_ma20

        return df

    def get_weekly_context(self, df: pd.DataFrame) -> dict:
        """
        获取周线级别的市场状态 (Layer 3 Context)
        """
        if len(df) < 20:
             return {"trend": "NEUTRAL", "reason": "Insufficient Data"}

        logic = {'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum'}
        df_w = df.resample('W', on='date').agg(logic).dropna()
        
        if len(df_w) < 20:
             return {"trend": "NEUTRAL", "reason": "Insufficient Weekly Data"}

        df_w['ma20'] = df_w['close'].rolling(20).mean()
        current_w = df_w.iloc[-1]
        
        trend = "NEUTRAL"
        if current_w['close'] > current_w['ma20']:
            trend = "BULLISH"
        elif current_w['close'] < current_w['ma20']:
            trend = "BEARISH"
            
        return {
            "trend": trend,
            "ma20_price": current_w['ma20'],
            "close": current_w['close']
        }

    def detect_structure(self, df: pd.DataFrame, lookback=20) -> dict:
        """
        识别支撑压力位与价格结构 (Layer 3 Structure)
        """
        if len(df) < lookback:
            return {}
            
        recent_data = df.tail(lookback)
        resistance = recent_data['high'].max()
        support = recent_data['low'].min()
        current_price = df.iloc[-1]['close']
        position_pct = (current_price - support) / (resistance - support) if resistance != support else 0.5
        
        return {
            "resistance": resistance,
            "support": support,
            "position_pct": position_pct 
        }

    def analyze_risk(self, entry_price: float, atr: float, structure: dict, config: dict) -> dict:
        """
        风控计算与盈亏比分析 (Layer 4 Execution - Customizable)
        
        Args:
            entry_price: 当前价格
            atr: 平均真实波幅
            structure: 结构位字典
            config: 用户配置 (stop_multiplier, target_multiplier, capital, risk_per_trade)
        """
        stop_mult = config.get('stop_loss_atr', 2.0)
        target_mult = config.get('target_atr', 3.0)
        capital = config.get('capital', 100000)
        risk_pct = config.get('risk_per_trade', 0.01) # 1% default

        # 动态止损：基于 ATR 倍数
        # 结构位作为一个辅助参考，如果结构位在 ATR 范围内，优先用结构位 (更精确)
        # 但为了简化逻辑且保证风控一致性，这里主要以 ATR 为主，结构位做修正
        
        # 1. 基础 ATR 止损
        stop_loss = entry_price - (stop_mult * atr)
        
        # 2. 基础 ATR 止盈
        target = entry_price + (target_mult * atr)
        
        # 计算单笔风险金额
        risk_amount = capital * risk_pct
        
        # 计算单股风险
        risk_per_share = entry_price - stop_loss
        
        # 建议仓位 (股数)
        position_size = int(risk_amount / risk_per_share) if risk_per_share > 0 else 0
        
        # 盈亏比
        reward = target - entry_price
        rr_ratio = reward / risk_per_share if risk_per_share > 0 else 0.0
        
        return {
            "stop_loss": round(stop_loss, 2),
            "target": round(target, 2),
            "risk_per_share": round(risk_per_share, 2),
            "total_risk": round(risk_amount, 2),
            "reward": round(reward, 2),
            "rr_ratio": round(rr_ratio, 2),
            "position_size": position_size,
            "capital_usage": round(position_size * entry_price, 2),
            "is_executable": rr_ratio >= 1.5
        }

    def generate_report(self, df: pd.DataFrame, selected_indicators: list = None, user_config: dict = None) -> dict:
        """
        生成定制化分析报告 (Layer 5 Presentation - Customizable)
        
        Args:
            df: 数据
            selected_indicators: 用户勾选的指标列表 (e.g. ['MA', 'RSI', 'MACD'])
            user_config: 用户配置字典 (risk, horizon, etc.)
        """
        # 默认配置
        if selected_indicators is None:
            selected_indicators = ['MA', 'RSI', 'MACD', 'Vol', 'Structure']
        if user_config is None:
            user_config = {}

        # 1. 计算所有指标 (基础数据)
        df_full = self.compute_indicators(df)
        if df_full.empty:
            return {}
        latest = df_full.iloc[-1]
        
        # 2. 环境识别
        weekly_ctx = self.get_weekly_context(df_full)
        structure = self.detect_structure(df_full)
        
        # 3. 动态评分 (基于 Selected Indicators)
        total_score = 50 # 基准分
        score_components = {} # 记录各项得分详情
        
        # --- Trend Logic (MA) ---
        if 'MA' in selected_indicators:
            trend_score = 0
            if latest['trend_dev'] > 0: trend_score += 20
            if latest['trend_dev'] > 0.15: trend_score -= 10 # 过热
            if weekly_ctx['trend'] == 'BULLISH': trend_score += 20
            score_components['Trend (MA)'] = trend_score
            total_score += trend_score
            
        # --- Momentum Logic (RSI) ---
        if 'RSI' in selected_indicators:
            mom_score = 0
            # 根据风险偏好调整超买阈值
            risk_tolerance = user_config.get('risk_tolerance', 'Conservative')
            overbought_thresh = 0.95 if risk_tolerance == 'Conservative' else 0.80
            
            if latest['rsi_rank'] < 0.10: mom_score += 30 # 超卖反弹
            elif latest['rsi_rank'] > overbought_thresh: mom_score -= 30 # 超买风险
            score_components['Momentum (RSI)'] = mom_score
            total_score += mom_score

        # --- MACD Logic ---
        if 'MACD' in selected_indicators:
            macd_score = 0
            if latest['macd_hist'] > 0 and latest['macd_hist'] > latest['macd_hist']: # 动能增强
                 macd_score += 15
            elif latest['macd'] > 0: # 零轴上方
                 macd_score += 10
            score_components['MACD'] = macd_score
            total_score += macd_score
            
        # --- Volatility Logic ---
        if 'Vol' in selected_indicators:
            vol_score = 0
            if latest['vol_ratio'] < 0.7: vol_score += 20 # Squeeze
            elif latest['vol_ratio'] > 2.0: vol_score -= 10 # High Risk
            score_components['Volatility'] = vol_score
            total_score += vol_score
            
        # 归一化分数 (0-100)
        # 简单处理：限制在 0-100 之间
        final_score = max(0, min(100, total_score))
        
        # 4. 信号判定
        signal = "WAIT"
        signal_desc = "观望"
        
        # 激进模式下，分数门槛降低
        buy_thresh = 65 if user_config.get('risk_tolerance') == 'Aggressive' else 75
        
        if final_score >= buy_thresh:
            signal = "BUY"
            signal_desc = "建议买入"
        elif final_score <= 30:
            signal = "SELL"
            signal_desc = "建议减仓"
            
        # 5. 风控计算 (基于 User Config)
        risk_data = self.analyze_risk(latest['close'], latest['atr'], structure, user_config)
        
        return {
            "summary": {
                "score": round(final_score, 1),
                "signal": signal,
                "signal_desc": signal_desc,
                "close": latest['close'],
                "date": latest['date'] if 'date' in latest else None,
                "components": score_components
            },
            "context": {
                "weekly_trend": weekly_ctx['trend'],
                "trend_dev": round(latest['trend_dev'] * 100, 2),
                "vol_ratio": round(latest['vol_ratio'], 2),
                "rsi_rank": round(latest['rsi_rank'] * 100, 1)
            },
            "technical": {
                "ma60": round(latest['ma60'], 2),
                "rsi": round(latest['rsi_6'], 1),
                "macd_hist": round(latest['macd_hist'], 3),
                "structure": structure,
                "atr": latest['atr']
            },
            "plan": risk_data,
            "config": user_config
        }
