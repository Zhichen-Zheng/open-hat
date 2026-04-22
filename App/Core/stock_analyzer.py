# coding:utf-8
import pandas as pd
import numpy as np
from typing import Dict, Any, List
import os
import sys

# 导入同级目录下的配置解析器
try:
    from Core.config_parser import ConfigParser, DupontConfig, FScoreConfig
except ImportError:
    from config_parser import ConfigParser, DupontConfig, FScoreConfig

class StockFundamentalAnalyzer:
    """
    领域引擎层：个股基本面分析器
    目前集成：硬核五步杜邦拆解 + Z-Score 行业比较
    """
    
    def __init__(self):
        # 引擎初始化时自动预加载并死锁 JSON 配置，保证极速校验
        self.dupont_config: DupontConfig = ConfigParser.load_dupont_rules()
        self.fscore_config: FScoreConfig = ConfigParser.load_fscore_rules()

    def _preprocess_dataframe(self, df_history: pd.DataFrame) -> pd.DataFrame:
        """
        内部方法：数据清洗与派生字段推演 (含 Fallback 防守机制)
        
        Args:
            df_history: 必须是按 report_date 降序排列的历史财报表
        """
        df = df_history.copy()
        
        # 🚨 风险 2 防守：扣非净利润缺失时，平滑降级为归母净利润
        if 'core_net_profit' not in df.columns or df['core_net_profit'].isnull().all():
            if 'net_profit' in df.columns:
                df['core_net_profit'] = df['net_profit']
            else:
                df['core_net_profit'] = 0.0

        # 🚨 风险 3 防守：“平均”口径的时序计算 (当前 + 上期 / 2)
        # 注意 df 是降序的，所以 T 期的上期是 shift(-1)
        if 'total_assets' in df.columns:
            if len(df) >= 2:
                df['avg_total_assets'] = (df['total_assets'] + df['total_assets'].shift(-1)) / 2
            else:
                df['avg_total_assets'] = df['total_assets']
                
        if 'total_equity' in df.columns:
            if len(df) >= 2:
                df['avg_total_equity'] = (df['total_equity'] + df['total_equity'].shift(-1)) / 2
            else:
                df['avg_total_equity'] = df['total_equity']

        return df

    def run_dupont_analysis(self, df_stock_history: pd.DataFrame, industry_stats: Dict[str, float]) -> Dict[str, Any]:
        """
        执行杜邦推演树！
        
        Args:
            df_stock_history: 个股历史财务数据 (Pandas DataFrame)
            industry_stats: 包含行业基准特征的字典，格式必须为:
                            {'operating_margin_mean': 0.15, 'operating_margin_std': 0.05, ...}
                            
        Returns:
            Dict: 包含计算结果、状态灯、和推演文案的结构化 JSON
        """
        if df_stock_history.empty:
            return {"status": "error", "message": "No financial data available for analysis."}
            
        # 🛡️ 极端降级：如果有网络或上游穿透引发的值缺失，将基准参数强行初始化
        if industry_stats is None:
            industry_stats = {}
            
        # 1. 前置宽表处理 (补齐 avg_total_assets 等)
        df_prepared = self._preprocess_dataframe(df_stock_history)
        
        # 提取当期 (T=0) 的数据作为上下文
        current_context = df_prepared.iloc[0].to_dict()
        
        results = {}
        
        # 2. 遍历执行 JSON 中定义的诊断节点
        for node in self.dupont_config.dupont_schema.nodes:
            # 内部安全求值引擎，计算绝对比率 (如 0.25)
            try:
                # 巧妙利用 Python env 将当前数据代入 formula 公式
                raw_value = eval(node.formula, {}, current_context)
            except ZeroDivisionError:
                raw_value = 0.0
            except Exception as e:
                raw_value = 0.0
                print(f"⚠️ [Analyzer] 节点 {node.id} 公式执行异常，置为 0: {e}")

            # 3. Z-Score 动态评估判定
            evaluation_value = raw_value
            is_zscore_applied = False
            
            if node.use_zscore:
                # 尝试抓取上游数据网关计算好的行业均值和标准差
                mean_key = f"{node.id}_mean"
                std_key = f"{node.id}_std"
                
                # 🛡️ Fallback: 如果上游行业数据缺失，Z-Score 只能降级为 0 (意味着刚好及格)
                mean_val = industry_stats.get(mean_key, raw_value)
                std_val = industry_stats.get(std_key, 1e-5) 
                if std_val == 0: std_val = 1e-5
                
                evaluation_value = (raw_value - mean_val) / std_val
                is_zscore_applied = True
            
            # 4. JSON 映射诊断器 (Diagnostic Matcher)
            matched_tier = None
            for tier in node.diagnostic_scale:
                # 替换条件语句中的 'val' 为 evaluation_value 进行安全求值
                condition_expr = tier.condition.replace('val', str(evaluation_value))
                try:
                    if eval(condition_expr, {}, {}):
                        matched_tier = tier
                        break
                except Exception:
                    continue
            
            # 打包该节点的深度结构体
            results[node.id] = {
                "name": node.name,
                "raw_value": round(raw_value, 4),
                "z_score": round(evaluation_value, 4) if is_zscore_applied else None,
                "alert": matched_tier.alert if matched_tier else "⚪",
                "message": matched_tier.msg if matched_tier else "诊断条件未匹配"
            }
            
        return {
            "engine_mode": self.dupont_config.dupont_schema.engine_mode,
            "diagnostics": results
        }

    def run_fscore_analysis(self, df_stock_history: pd.DataFrame) -> Dict[str, Any]:
        """
        执行 Piotroski F-Score 九项防守基石评分。

        Args:
            df_stock_history: 历史财务 DataFrame，降序排列，需至少含 T0 和 T1 两期。

        Returns:
            {
              "total_score": int (0-9),
              "signal": "strong_buy" | "neutral" | "risk",
              "details": { "F1_ROA": {"name": ..., "passed": True/False, "description": ...}, ... }
            }
        """
        if df_stock_history.empty:
            return {"total_score": 0, "signal": "data_unavailable", "details": {}}

        df = df_stock_history.copy()

        # 遵循宪章法则：不强制替换 NaN，直接让后续异常除法抛向拦截器
        # (移除了原有的无脑 fillna(0.0))

        # T0 = 当期 (最新一行)，T1 = 上一期 (第二行)
        has_prev = len(df) >= 2
        t0 = df.iloc[0]
        t1 = df.iloc[1] if has_prev else t0  # 没有上期数据时 fallback 到当期 (各 YoY 指标视为未通过)

        def safe_div(a, b, default=0.0):
            """安全除法：分母为零或遇 NaN 毒瘤时进行容错断路"""
            try:
                a_val = float(a)
                b_val = float(b)
                if pd.isna(a_val) or pd.isna(b_val):
                    return float('nan') # 致命空值保留 NaN，防止极值膨胀
                return a_val / b_val if b_val != 0 else default
            except Exception:
                return float('nan')

        # ── 预先计算各期所需比率 ──
        roa_t0 = safe_div(t0.get('net_profit', 0),   t0.get('total_assets', 1))
        roa_t1 = safe_div(t1.get('net_profit', 0),   t1.get('total_assets', 1))

        lev_t0 = safe_div(t0.get('total_liabilities', 0), t0.get('total_assets', 1))
        lev_t1 = safe_div(t1.get('total_liabilities', 0), t1.get('total_assets', 1))

        # 流动比率：如果缺 total_current_liabilities，用 total_liabilities * 0.5 近似
        tcl_t0 = t0.get('total_current_liabilities', None) or (t0.get('total_liabilities', 0) * 0.5)
        tcl_t1 = t1.get('total_current_liabilities', None) or (t1.get('total_liabilities', 0) * 0.5)
        liq_t0 = safe_div(t0.get('total_current_assets', 0), tcl_t0)
        liq_t1 = safe_div(t1.get('total_current_assets', 0), tcl_t1)

        gm_t0 = safe_div(t0.get('operating_revenue', 0) - t0.get('operating_cost', 0), t0.get('operating_revenue', 1))
        gm_t1 = safe_div(t1.get('operating_revenue', 0) - t1.get('operating_cost', 0), t1.get('operating_revenue', 1))

        at_t0 = safe_div(t0.get('operating_revenue', 0), t0.get('total_assets', 1))
        at_t1 = safe_div(t1.get('operating_revenue', 0), t1.get('total_assets', 1))

        # ── 九项判定逻辑 (与 rules_fscore.json indicator_id 严格对齐) ──
        rules_eval = {
            "F1_ROA":             roa_t0 > 0,
            "F2_CFO":             float(t0.get('operating_cash_flow', 0)) > 0,
            "F3_ROA_CHANGE":      (roa_t0 > roa_t1) if has_prev else False,
            "F4_ACCRUALS":        float(t0.get('operating_cash_flow', 0)) > float(t0.get('net_profit', 0)),
            "F5_LEVERAGE_CHANGE": (lev_t0 < lev_t1) if has_prev else False,
            "F6_LIQUIDITY_CHANGE":(liq_t0 > liq_t1) if has_prev else False,
            "F7_EQUITY_ISSUANCE": (float(t0.get('total_share_capital', 0)) <= float(t1.get('total_share_capital', 0))) if has_prev else True,
            "F8_MARGIN_CHANGE":   (gm_t0 > gm_t1) if has_prev else False,
            "F9_TURNOVER_CHANGE": (at_t0 > at_t1) if has_prev else False,
        }

        # ── 与 JSON 中的元数据合并拼装结果 ──
        details = {}
        total_score = 0
        rule_map = {r.indicator_id: r for r in self.fscore_config.fscore_rules}

        for rule_id, passed in rules_eval.items():
            rule_meta = rule_map.get(rule_id)
            score = 1 if passed else 0
            total_score += score
            details[rule_id] = {
                "name":        rule_meta.name if rule_meta else rule_id,
                "category":    rule_meta.category if rule_meta else "Unknown",
                "description": rule_meta.description if rule_meta else "",
                "passed":      bool(passed),
                "score":       score,
            }

        # ── 综合信号判断 ──
        if total_score >= 8:
            signal = "strong_buy"     # 基本面极强，财务透明
        elif total_score >= 5:
            signal = "neutral"        # 中规中矩
        else:
            signal = "risk"           # 高风险警告

        return {
            "total_score": total_score,
            "max_score":   9,
            "signal":      signal,
            "has_prev_period": has_prev,
            "details":     details,
        }

# --- 测试沙盒 ---
if __name__ == "__main__":
    # 模拟数据层发来的 T 0 和 T -1 财报
    mock_df = pd.DataFrame({
        "core_net_profit": [800, 700],
        "pre_tax_profit": [1000, 850],
        "operating_revenue": [5000, 4500],
        "total_assets": [10000, 9000],
        "total_equity": [5000, 4500],
        "operating_cash_flow": [900, 600],
        "income_tax_expense": [150, 120],
        "interest_expense": [50, 30]
    })
    
    # 模拟数据层提供的跨行业 Z-Score 预拌材料
    mock_industry = {
        "operating_margin_mean": 0.15,
        "operating_margin_std": 0.05,
        "asset_turnover_mean": 0.40,
        "asset_turnover_std": 0.10,
        "equity_multiplier_mean": 2.5,
        "equity_multiplier_std": 0.5
    }
    
    analyzer = StockFundamentalAnalyzer()
    report = analyzer.run_dupont_analysis(mock_df, mock_industry)
    
    import json
    print("🎯 杜邦分析推演结果：")
    print(json.dumps(report, indent=2, ensure_ascii=False))
