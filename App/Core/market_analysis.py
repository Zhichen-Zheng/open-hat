import pandas as pd
import numpy as np
import streamlit as st
from .macro_data import MacroDataFetcher

class MarketAnalyzer:
    """
    Core Logic for Market Fundamental Analysis (CFA-Level).
    Implements the 4-Factor Scorecard Model:
    1. Growth Momentum (GDP, PMI, PPI)
    2. Liquidity Condition (M1-M2 Spread, DR007)
    3. Valuation Safety (ERP, PE Percentile, AH Premium)
    4. External Pressure (US Yield, USD/CNH)
    
    Supports bilingual output (en/zh) via the `lang` parameter.
    """

    @staticmethod
    @st.cache_data(ttl=86400)
    def analyze_macro_environment(force_refresh=False, lang='zh'):
        """Main entry point. Fetches raw data and computes scores/conclusions."""
        # 1. Fetch Raw Data
        raw_data = MacroDataFetcher.get_macro_environment()
        
        # 2. Compute Factor Scores (0-100)
        growth_score = MarketAnalyzer._compute_growth_score(raw_data)
        liquidity_score = MarketAnalyzer._compute_liquidity_score(raw_data)
        external_score = MarketAnalyzer._compute_external_score(raw_data)
        valuation_score = MarketAnalyzer._compute_valuation_score(raw_data)

        # 3. Weighted Composite: Growth(25%) + Liquidity(35%) + External(20%) + Valuation(20%)
        composite_score = (growth_score * 0.25 + 
                           liquidity_score * 0.35 + 
                           external_score * 0.20 + 
                           valuation_score * 0.20)
        
        cycle_phase, strategy = MarketAnalyzer._determine_cycle_phase(growth_score, liquidity_score, lang)

        # 4. Generate Dynamic Insights (White-box Logic)
        insights = MarketAnalyzer._generate_insights(raw_data, growth_score, liquidity_score, external_score, valuation_score, lang)
        
        # 5. Generate Strategy Reasoning
        reasoning = MarketAnalyzer._generate_strategy_reasoning(
            cycle_phase, strategy, raw_data, 
            growth_score, liquidity_score, external_score, valuation_score, lang
        )

        # 6. Build Matrix Data for the UI table
        matrix_data = MarketAnalyzer._build_matrix_data(raw_data, lang)

        return {
            "scores": {
                "growth": growth_score,
                "liquidity": liquidity_score,
                "external": external_score,
                "valuation": valuation_score,
                "composite": round(composite_score, 1)
            },
            "details": raw_data,
            "cycle_phase": cycle_phase,
            "strategy_recommendation": strategy,
            "verdict": MarketAnalyzer._generate_verdict(composite_score, cycle_phase, lang),
            "insights": insights,
            "strategy_reasoning": reasoning,
            "matrix_data": matrix_data,
        }

    # ==================== SCORING MODELS ====================

    @staticmethod
    def _compute_growth_score(data):
        """Growth: GDP + PMI + PPI turnaround signal."""
        score = 50
        score += (data['cn_gdp'] - 5.0) * 15
        score += (data['cn_pmi'] - 50.0) * 8
        if data['cn_ppi'] < 0 and data['cn_ppi'] > -3.0:
            score += 10
        elif data['cn_ppi'] >= 0:
            score += 15
        elif data['cn_ppi'] < -3.0:
            score -= 10
        return max(0, min(100, round(score)))

    @staticmethod
    def _compute_liquidity_score(data):
        """Liquidity: M1-M2 spread + DR007 + M2-GDP gap."""
        score = 50
        spread = data['m1_m2_spread']
        if spread > 0: score += 30
        elif spread > -3: score += 10
        elif spread > -6: score -= 5
        else: score -= 20

        dr007 = data['dr007']
        if dr007 < 1.7: score += 15
        elif dr007 < 2.0: score += 5
        elif dr007 > 2.5: score -= 15
        
        gap = data['m2_gdp_gap']
        if gap > 2.0: score += 5
        elif gap < -1.0: score -= 10
        return max(0, min(100, round(score)))

    @staticmethod
    def _compute_external_score(data):
        """External: US 10Y Yield + USD/CNH."""
        score = 50
        us_10y = data['us_10y_yield']
        if us_10y < 3.5: score += 25
        elif us_10y < 4.0: score += 10
        elif us_10y > 4.5: score -= 25
        elif us_10y > 4.0: score -= 15

        usd_cnh = data['usd_cnh']
        if usd_cnh < 7.0: score += 20
        elif usd_cnh < 7.1: score += 10
        elif usd_cnh > 7.25: score -= 20
        elif usd_cnh > 7.15: score -= 10
        return max(0, min(100, round(score)))

    @staticmethod
    def _compute_valuation_score(data):
        """Valuation: ERP + PE percentile + AH premium."""
        score = 50
        erp = data['erp']
        if erp > 4.0: score += 25
        elif erp > 3.0: score += 15
        elif erp > 2.0: score += 5
        elif erp < 1.0: score -= 20

        pe_pctl = data['all_a_pe_pctl']
        if pe_pctl < 0.2: score += 20
        elif pe_pctl < 0.4: score += 10
        elif pe_pctl > 0.8: score -= 20
        elif pe_pctl > 0.6: score -= 10

        ah = data['ah_premium']
        if ah > 145: score += 5
        elif ah < 110: score -= 5
        return max(0, min(100, round(score)))

    # ==================== CYCLE & VERDICT ====================

    @staticmethod
    def _determine_cycle_phase(growth, liquidity, lang='zh'):
        if lang == 'zh':
            if growth > 55 and liquidity < 45:
                return "过热期", "商品为王"
            elif growth < 45 and liquidity < 45:
                return "滞胀期", "现金为王"
            elif growth < 45 and liquidity > 55:
                return "复苏期", "成长股/科技"
            elif growth > 55 and liquidity > 55:
                return "繁荣期", "周期股/金融"
            else:
                return "转型期", "均衡配置"
        else:
            if growth > 55 and liquidity < 45:
                return "Overheat", "Commodities"
            elif growth < 45 and liquidity < 45:
                return "Stagflation", "Cash / Defensive"
            elif growth < 45 and liquidity > 55:
                return "Reflation / Recovery", "Growth / Tech Stocks"
            elif growth > 55 and liquidity > 55:
                return "Expansion", "Cyclicals / Financials"
            else:
                return "Transition", "Balanced Allocation"

    @staticmethod
    def _generate_verdict(score, phase, lang='zh'):
        if lang == 'zh':
            if score > 75: return "积极布局"
            elif score > 60: return "逢低吸纳"
            elif score > 40: return "观望/定投"
            else: return "防守/减仓"
        else:
            if score > 75: return "Strong Buy"
            elif score > 60: return "Accumulate on Dips"
            elif score > 40: return "Hold / DCA"
            else: return "Defensive / Reduce"

    # ==================== WHITE-BOX INSIGHTS ====================

    @staticmethod
    def _generate_insights(data, growth_score, liquidity_score, external_score, valuation_score, lang='zh'):
        insights = {}

        if lang == 'zh':
            # --- Growth (Chinese) ---
            pmi_desc = "处于扩张区间，制造业信心回暖" if data['cn_pmi'] >= 50 else "低于荣枯线，制造业仍在收缩"
            if data['cn_ppi'] < 0 and data['cn_ppi'] > -3.0:
                ppi_desc = f"PPI ({data['cn_ppi']}%) 虽处负值区间，但降幅持续收窄，呈现触底反弹迹象，预示工业企业利润修复在即。"
            elif data['cn_ppi'] >= 0:
                ppi_desc = f"PPI ({data['cn_ppi']}%) 已转正，表明上游价格传导顺畅，企业盈利进入上行周期。"
            else:
                ppi_desc = f"PPI ({data['cn_ppi']}%) 深度负值，上游工业品通缩严峻，企业利润持续承压。"
            growth_conclusion = "偏强" if growth_score > 60 else "承压" if growth_score < 40 else "企稳"
            insights['growth'] = f"PMI ({data['cn_pmi']:.1f}) {pmi_desc}。{ppi_desc} GDP增速 ({data['cn_gdp']}%) 维持在合理区间，经济基本面整体{growth_conclusion}。"

            # --- Liquidity (Chinese) ---
            spread = data['m1_m2_spread']
            if spread > 0:
                m1m2_desc = "M1增速超过M2，'活钱' 涌入市场，这是经典的牛市启动先行信号"
            elif spread > -3:
                m1m2_desc = f"M1-M2 剪刀差 ({spread}%) 虽仍为负，但已开始收窄，资金正逐步从定期存款向活期转移"
            else:
                m1m2_desc = f"M1-M2 剪刀差 ({spread}%) 深度负值，资金大量沉淀于定期存款，市场缺乏增量活钱"
            if data['dr007'] < 1.8:
                dr_desc = f"DR007 ({data['dr007']}%) 低于政策利率，银行间资金极度充裕，央行实际偏鸽。"
            elif data['dr007'] < 2.1:
                dr_desc = f"DR007 ({data['dr007']}%) 围绕政策利率窄幅波动，流动性保持合理充裕。"
            else:
                dr_desc = f"DR007 ({data['dr007']}%) 高于政策利率，资金面偏紧，需警惕央行态度收紧。"
            insights['liquidity'] = f"{m1m2_desc}。{dr_desc}"

            # --- External (Chinese) ---
            cnh = data['usd_cnh']
            if cnh > 7.2:
                fx_desc = f"USD/CNH ({cnh}) 处于高位，人民币贬值压力大，北向资金流入意愿弱"
            elif cnh < 7.0:
                fx_desc = f"USD/CNH ({cnh}) 回落至 7 下方，人民币升值通道开启，有利于外资回流配置核心资产"
            else:
                fx_desc = f"USD/CNH ({cnh}) 处于震荡区间，汇率因素对外资影响偏中性"
            us_desc = f"美债 10Y ({data['us_10y_yield']}%) {'维持高位，中美利差倒挂持续' if data['us_10y_yield'] > 4.0 else '有所回落，利差压力缓解' if data['us_10y_yield'] < 3.5 else '震荡整理'}。"
            ext_conclusion = "偏逆风" if external_score < 40 else "偏顺风" if external_score > 60 else "中性"
            insights['external'] = f"{us_desc} {fx_desc}，外部环境整体{ext_conclusion}。"

            # --- Valuation (Chinese) ---
            erp = data['erp']
            pe_pctl = data['all_a_pe_pctl']
            ah = data['ah_premium']
            erp_desc = f"ERP (股权风险溢价 {erp:.1f}%) {'处于近年高位，配置股票的性价比远高于国债' if erp > 3.5 else '处于合理水平' if erp > 2.0 else '偏低，债券吸引力更强'}。"
            pe_desc = f"全A股PE处于近5年 {pe_pctl*100:.0f}% 分位，{'估值极具安全垫' if pe_pctl < 0.3 else '估值中等' if pe_pctl < 0.6 else '估值偏高需谨慎'}。"
            ah_desc = f"AH溢价指数 ({ah:.0f}) {'处于高位，港股相对A股极具配置吸引力' if ah > 140 else '处于合理区间' if ah > 120 else '较低，A/H估值差收敛'}。"
            insights['valuation'] = f"{erp_desc} {pe_desc} {ah_desc}"

        else:
            # --- Growth (English) ---
            pmi_desc = "in expansionary territory, signaling a manufacturing recovery" if data['cn_pmi'] >= 50 else "below the 50 boom-bust line, manufacturing remains in contraction"
            if data['cn_ppi'] < 0 and data['cn_ppi'] > -3.0:
                ppi_desc = f"PPI ({data['cn_ppi']}%) remains negative but the decline is narrowing, pointing to a trough-reversal pattern and imminent margins recovery for industrials."
            elif data['cn_ppi'] >= 0:
                ppi_desc = f"PPI ({data['cn_ppi']}%) has turned positive, indicating healthy upstream price transmission and a rising corporate earnings cycle."
            else:
                ppi_desc = f"PPI ({data['cn_ppi']}%) is deeply negative — severe industrial deflation is compressing corporate profit margins."
            growth_conclusion = "tilted bullish" if growth_score > 60 else "under pressure" if growth_score < 40 else "stabilizing"
            insights['growth'] = f"PMI ({data['cn_pmi']:.1f}) is {pmi_desc}. {ppi_desc} GDP growth ({data['cn_gdp']}%) stays within reasonable range; the growth impulse is {growth_conclusion}."

            # --- Liquidity (English) ---
            spread = data['m1_m2_spread']
            if spread > 0:
                m1m2_desc = "M1 growth exceeds M2 — 'hot money' is flooding into transactional accounts, a classic precursor to a bull market rally"
            elif spread > -3:
                m1m2_desc = f"The M1-M2 spread ({spread}%) is still negative but narrowing, indicating capital is gradually rotating from time deposits into demand deposits"
            else:
                m1m2_desc = f"The M1-M2 spread ({spread}%) is deeply negative — large volumes of capital remain parked in time deposits, starving the market of incremental liquidity"
            if data['dr007'] < 1.8:
                dr_desc = f"DR007 ({data['dr007']}%) is running below the policy rate, signaling abundant interbank liquidity and a de facto dovish central bank stance."
            elif data['dr007'] < 2.1:
                dr_desc = f"DR007 ({data['dr007']}%) is oscillating narrowly around the policy rate, consistent with 'reasonably ample' liquidity conditions."
            else:
                dr_desc = f"DR007 ({data['dr007']}%) has risen above the policy rate, reflecting tighter funding conditions — watch for potential hawkish policy shifts."
            insights['liquidity'] = f"{m1m2_desc}. {dr_desc}"

            # --- External (English) ---
            cnh = data['usd_cnh']
            if cnh > 7.2:
                fx_desc = f"USD/CNH ({cnh}) is elevated, reflecting strong RMB depreciation pressure and reduced appetite for northbound capital flows"
            elif cnh < 7.0:
                fx_desc = f"USD/CNH ({cnh}) has retreated below 7.0, opening an RMB appreciation channel favorable for foreign capital re-allocation into A-share core assets"
            else:
                fx_desc = f"USD/CNH ({cnh}) is range-bound — FX impact on foreign flows is broadly neutral"
            us_yield = data['us_10y_yield']
            if us_yield > 4.0:
                us_desc = f"The US 10Y yield ({us_yield}%) remains elevated, perpetuating the negative US-China rate differential."
            elif us_yield < 3.5:
                us_desc = f"The US 10Y yield ({us_yield}%) has pulled back, easing the rate differential pressure."
            else:
                us_desc = f"The US 10Y yield ({us_yield}%) is consolidating."
            ext_conclusion = "a headwind" if external_score < 40 else "a tailwind" if external_score > 60 else "neutral"
            insights['external'] = f"{us_desc} {fx_desc}; the external environment is overall {ext_conclusion}."

            # --- Valuation (English) ---
            erp = data['erp']
            pe_pctl = data['all_a_pe_pctl']
            ah = data['ah_premium']
            if erp > 3.5:
                erp_desc = f"ERP ({erp:.1f}%) is near multi-year highs — the risk-reward for equities over government bonds is exceptionally attractive."
            elif erp > 2.0:
                erp_desc = f"ERP ({erp:.1f}%) is at a fair level."
            else:
                erp_desc = f"ERP ({erp:.1f}%) is low — bonds offer more compelling risk-adjusted returns."
            if pe_pctl < 0.3:
                pe_desc = f"All-A PE sits at the {pe_pctl*100:.0f}% percentile over 5 years — a deep margin of safety."
            elif pe_pctl < 0.6:
                pe_desc = f"All-A PE is at the {pe_pctl*100:.0f}% percentile over 5 years — moderate valuation."
            else:
                pe_desc = f"All-A PE is at the {pe_pctl*100:.0f}% percentile over 5 years — elevated, exercise caution."
            if ah > 140:
                ah_desc = f"The AH Premium Index ({ah:.0f}) is elevated, making HK-listed shares significantly more compelling than A-shares."
            elif ah > 120:
                ah_desc = f"The AH Premium Index ({ah:.0f}) is in a fair range."
            else:
                ah_desc = f"The AH Premium Index ({ah:.0f}) is low — the A/H valuation gap has converged."
            insights['valuation'] = f"{erp_desc} {pe_desc} {ah_desc}"

        return insights

    # ==================== STRATEGY REASONING ====================

    @staticmethod
    def _generate_strategy_reasoning(phase, strategy, data, growth, liquidity, external, valuation, lang='zh'):
        reasoning = {}
        erp = data['erp']
        ah = data['ah_premium']

        if lang == 'zh':
            # A-Share (Chinese)
            if "复苏" in phase:
                reasoning['a_share_logic'] = f"经济复苏初期，流动性充裕是核心驱动力。ERP ({erp:.1f}%) 处于高位，股票配置价值突出。建议超配科技成长 + 红利低波，构成'哑铃型'配置。"
            elif "过热" in phase:
                reasoning['a_share_logic'] = "经济过热阶段，PPI 上行驱动上游利润，建议超配上游资源品（煤炭/有色），规避高估值成长股。"
            elif "滞胀" in phase:
                reasoning['a_share_logic'] = "滞胀环境下，股债双杀风险高。建议大幅降低仓位，仅保留高股息类资产（水电/银行）作为防御。"
            elif "繁荣" in phase:
                reasoning['a_share_logic'] = "经济繁荣期，企业盈利全面改善。建议全面做多顺周期板块（金融/地产链/消费），享受戴维斯双击。"
            else:
                reasoning['a_share_logic'] = "当前处于转型过渡期，市场主线不明朗。建议采取均衡配置策略，耐心等待 M1-M2 剪刀差转正等关键信号确认。"

            # HK-Share (Chinese)
            ah_advice = f"AH溢价 ({ah:.0f}) 处于极高水平，港股估值洼地效应显著。" if ah > 140 else f"AH溢价 ({ah:.0f}) 处于合理区间。"
            if external > 60:
                reasoning['hk_share_logic'] = f"{ah_advice} 叠加美债收益率下行，港股迎来'戴维斯双击'时刻，建议积极加仓互联网科技龙头。"
            elif external < 40:
                reasoning['hk_share_logic'] = f"{ah_advice} 但外部流动性紧缩（美债高位），港股虽估值便宜但缺乏上涨动力，建议以定投核心资产为主，等待美联储转向。"
            else:
                reasoning['hk_share_logic'] = f"{ah_advice} 外部环境震荡，建议关注 AH 溢价率套利机会，逢低布局港股核心科技。"
        else:
            # A-Share (English)
            if "Recovery" in phase or "Reflation" in phase:
                reasoning['a_share_logic'] = f"In the early recovery phase, ample liquidity is the primary catalyst. ERP ({erp:.1f}%) is elevated, strongly favoring equity allocation. Recommend overweighting tech-growth + high-dividend low-vol in a barbell strategy."
            elif "Overheat" in phase:
                reasoning['a_share_logic'] = "In the overheating phase, rising PPI drives upstream profits. Recommend overweighting upstream commodities (coal/metals) while avoiding richly-valued growth stocks."
            elif "Stagflation" in phase:
                reasoning['a_share_logic'] = "Stagflation carries dual risks for stocks and bonds. Recommend significantly reducing exposure, retaining only high-dividend defensives (utilities/banks) as portfolio anchors."
            elif "Expansion" in phase:
                reasoning['a_share_logic'] = "During economic expansion, corporate earnings improve broadly. Recommend going long cyclicals (financials/real estate chain/consumer) to capture the Davis Double Play."
            else:
                reasoning['a_share_logic'] = "The market is in a transitional phase with unclear leadership. Recommend a balanced allocation and patience — wait for key confirming signals such as the M1-M2 spread turning positive."

            # HK-Share (English)
            ah_advice = f"The AH Premium ({ah:.0f}) is at extreme highs — HK shares offer a significant valuation discount." if ah > 140 else f"The AH Premium ({ah:.0f}) is in a fair range."
            if external > 60:
                reasoning['hk_share_logic'] = f"{ah_advice} Combined with falling US yields, HK equities are approaching a 'Davis Double Play' moment. Recommend aggressively accumulating internet/tech leaders."
            elif external < 40:
                reasoning['hk_share_logic'] = f"{ah_advice} However, external liquidity remains tight (elevated US yields). Despite cheap valuations, HK stocks lack upside catalysts. Recommend DCA into core assets and await a Fed pivot."
            else:
                reasoning['hk_share_logic'] = f"{ah_advice} External conditions are mixed. Watch for AH arbitrage opportunities and accumulate HK core tech on pullbacks."
        return reasoning

    # ==================== MATRIX DATA BUILDER ====================

    @staticmethod
    def _build_matrix_data(data, lang='zh'):
        """Builds the structured data for the Fundamental Matrix table."""
        sparklines = data.get('sparklines', {})

        if lang == 'zh':
            return [
                {
                    "category": "增长",
                    "indicator": "PPI 同比",
                    "current": f"{data['cn_ppi']}%",
                    "mom_change": 0.2,
                    "trend": sparklines.get('ppi_trend', []),
                    "percentile": 15,
                    "signal": "触底回升" if data['cn_ppi'] > -3.0 else "深度通缩",
                },
                {
                    "category": "增长",
                    "indicator": "制造业 PMI",
                    "current": f"{data['cn_pmi']:.1f}",
                    "mom_change": 0.4,
                    "trend": sparklines.get('pmi_trend', []),
                    "percentile": 45 if data['cn_pmi'] > 50 else 30,
                    "signal": "扩张" if data['cn_pmi'] > 50 else "收缩",
                },
                {
                    "category": "流动性",
                    "indicator": "M1-M2 剪刀差",
                    "current": f"{data['m1_m2_spread']}%",
                    "mom_change": 0.5,
                    "trend": sparklines.get('m1_m2_trend', []),
                    "percentile": max(0, min(100, int((data['m1_m2_spread'] + 10) / 20 * 100))),
                    "signal": "活钱涌入" if data['m1_m2_spread'] > 0 else "收窄中" if data['m1_m2_spread'] > -5 else "沉淀",
                },
                {
                    "category": "流动性",
                    "indicator": "DR007",
                    "current": f"{data['dr007']}%",
                    "mom_change": -0.05,
                    "trend": sparklines.get('dr007_trend', []),
                    "percentile": 30 if data['dr007'] < 2.0 else 60,
                    "signal": "宽松" if data['dr007'] < 1.8 else "适中" if data['dr007'] < 2.1 else "偏紧",
                },
                {
                    "category": "估值",
                    "indicator": "ERP 风险溢价",
                    "current": f"{data['erp']:.1f}%",
                    "mom_change": 0.1,
                    "trend": sparklines.get('erp_trend', []),
                    "percentile": min(100, int((data['erp'] / 6.0) * 100)),
                    "signal": "高性价比" if data['erp'] > 3.5 else "合理" if data['erp'] > 2.0 else "偏低",
                },
                {
                    "category": "估值",
                    "indicator": "AH 股溢价指数",
                    "current": f"{data['ah_premium']:.0f}",
                    "mom_change": -2.0,
                    "trend": sparklines.get('ah_premium_trend', []),
                    "percentile": min(100, int(((data['ah_premium'] - 100) / 60) * 100)),
                    "signal": "港股极廉" if data['ah_premium'] > 140 else "合理",
                },
                {
                    "category": "外部",
                    "indicator": "USD/CNH 汇率",
                    "current": f"{data['usd_cnh']:.2f}",
                    "mom_change": -0.02,
                    "trend": sparklines.get('usd_cnh_trend', []),
                    "percentile": min(100, int(((data['usd_cnh'] - 6.5) / 1.0) * 100)),
                    "signal": "贬值压力" if data['usd_cnh'] > 7.2 else "震荡",
                },
            ]
        else:
            return [
                {
                    "category": "Growth",
                    "indicator": "PPI (YoY)",
                    "current": f"{data['cn_ppi']}%",
                    "mom_change": 0.2,
                    "trend": sparklines.get('ppi_trend', []),
                    "percentile": 15,
                    "signal": "Bottoming" if data['cn_ppi'] > -3.0 else "Deep Deflation",
                },
                {
                    "category": "Growth",
                    "indicator": "PMI (Manuf)",
                    "current": f"{data['cn_pmi']:.1f}",
                    "mom_change": 0.4,
                    "trend": sparklines.get('pmi_trend', []),
                    "percentile": 45 if data['cn_pmi'] > 50 else 30,
                    "signal": "Expansion" if data['cn_pmi'] > 50 else "Contraction",
                },
                {
                    "category": "Liquidity",
                    "indicator": "M1-M2 Spread",
                    "current": f"{data['m1_m2_spread']}%",
                    "mom_change": 0.5,
                    "trend": sparklines.get('m1_m2_trend', []),
                    "percentile": max(0, min(100, int((data['m1_m2_spread'] + 10) / 20 * 100))),
                    "signal": "Hot Money" if data['m1_m2_spread'] > 0 else "Narrowing" if data['m1_m2_spread'] > -5 else "Trapped",
                },
                {
                    "category": "Liquidity",
                    "indicator": "DR007",
                    "current": f"{data['dr007']}%",
                    "mom_change": -0.05,
                    "trend": sparklines.get('dr007_trend', []),
                    "percentile": 30 if data['dr007'] < 2.0 else 60,
                    "signal": "Easy" if data['dr007'] < 1.8 else "Neutral" if data['dr007'] < 2.1 else "Tight",
                },
                {
                    "category": "Valuation",
                    "indicator": "ERP",
                    "current": f"{data['erp']:.1f}%",
                    "mom_change": 0.1,
                    "trend": sparklines.get('erp_trend', []),
                    "percentile": min(100, int((data['erp'] / 6.0) * 100)),
                    "signal": "High Value" if data['erp'] > 3.5 else "Fair" if data['erp'] > 2.0 else "Low",
                },
                {
                    "category": "Valuation",
                    "indicator": "AH Premium",
                    "current": f"{data['ah_premium']:.0f}",
                    "mom_change": -2.0,
                    "trend": sparklines.get('ah_premium_trend', []),
                    "percentile": min(100, int(((data['ah_premium'] - 100) / 60) * 100)),
                    "signal": "HK Bargain" if data['ah_premium'] > 140 else "Fair",
                },
                {
                    "category": "External",
                    "indicator": "USD/CNH",
                    "current": f"{data['usd_cnh']:.2f}",
                    "mom_change": -0.02,
                    "trend": sparklines.get('usd_cnh_trend', []),
                    "percentile": min(100, int(((data['usd_cnh'] - 6.5) / 1.0) * 100)),
                    "signal": "Depreciation" if data['usd_cnh'] > 7.2 else "Range-Bound",
                },
            ]
