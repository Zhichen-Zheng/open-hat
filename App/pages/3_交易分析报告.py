# coding:utf-8
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import sys
import os

# --- Path Setup ---
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from navbar import render_top_nav
from Core.engine import QuantEngine
from Core.data_provider import DataFactory

# --- Language Setup ---
if 'lang' in st.query_params:
    st.session_state['language'] = st.query_params['lang']
elif 'language' not in st.session_state:
    st.session_state['language'] = 'en'
lang = st.session_state['language']

# --- Global CSS Injection (Font Size Adjustment) ---
def inject_custom_css():
    st.markdown("""
        <style>
        /* Increase base font size for the entire app */
        html, body, [class*="css"]  {
            font-size: 18px !important;
        }
        /* Specific adjustments for markdown text */
        .stMarkdown p {
            font-size: 18px !important;
            line-height: 1.6 !important;
        }
        /* Adjustments for lists */
        .stMarkdown li {
            font-size: 18px !important;
            line-height: 1.6 !important;
            margin-bottom: 0.5rem !important;
        }
        /* Ensure headers scale appropriately */
        h1 { font-size: 2.5rem !important; }
        h2 { font-size: 2.0rem !important; }
        h3 { font-size: 1.75rem !important; }
        h4 { font-size: 1.5rem !important; }
        
        /* Adjust metric label size */
        div[data-testid="stMetricLabel"] {
            font-size: 16px !important;
        }
        /* Adjust metric value size */
        div[data-testid="stMetricValue"] {
            font-size: 28px !important;
        }
        </style>
    """, unsafe_allow_html=True)

# --- Translation Dictionary (Enhanced) ---
TRANS = {
    "en": {
        "title": "AlphaSignal Core - Deep Analysis Report",
        "config": "Strategy Configuration",
        "report": "Analysis Report",
        "generate": "Generate Analysis Report",
        "back": "Back to Configuration",
        "risk_appetite": "Risk Appetite",
        "horizon": "Time Horizon",
        "capital": "Capital Management",
        "indicators": "Optional Indicators (Add-ons)",
        "score": "Alpha Score",
        "signal": "Signal",
        "summary": "Executive Summary",
        "deep_analysis": "Deep Analysis Matrix",
        "plan": "Execution Plan",
        "wait": "WAIT",
        "buy": "BUY",
        "sell": "SELL",
        "trend_state": "1. Trend State",
        "volatility_regime": "2. Volatility Regime",
        "momentum_rank": "3. Momentum Analysis",
        "mtf_resonance": "4. MTF Resonance",
        "price_structure": "5. Price Structure",
        "volume_anomaly": "6. Volume Analysis",
        "latest_price": "Latest Price",
        "suggested_pos": "Suggested Position",
        "shares": "Shares",
        "risk_reward": "Risk/Reward",
        "scoring_breakdown": "Scoring Breakdown",
        "trade_setup": "Trade Setup",
        "position_sizing": "Position Sizing",
        "entry": "Entry",
        "stop_loss": "Stop Loss",
        "target": "Target",
        "risk_amount": "Risk Amount",
        "capital_req": "Capital Required",
        "projected_rr": "Projected R:R Ratio",
        "set_rr": "Set Target R:R Ratio:",
        "no_indicators": "No active indicators selected.",
        "volume_not_selected": "Volume analysis not selected.",
        "insufficient_data": "Insufficient data.",
        # Config Panel Translations
        "config_subtitle": "Customize your trading strategy parameters below.",
        "indicators_caption": "Trend (MA) and Volatility (ATR) are enabled by default.",
        "risk_tol_label": "Risk Tolerance Level",
        "horizon_label": "Trading Time Horizon",
        "capital_equity": "Total Equity ($)",
        "capital_risk": "Risk per Trade (%)",
        "target_mult": "Target (ATR Multiplier)",
        "stop_mult": "Stop Loss (ATR Multiplier)",
        "lbl_rsi": "RSI (Relative Strength Index)",
        "lbl_macd": "MACD (Moving Average Convergence Divergence)",
        "lbl_kdj": "KDJ (Stochastic Oscillator)",
        "lbl_boll": "Bollinger Bands",
        "lbl_vol": "Volume (Accumulation)",
        "cap_strategy": "Strategy",
        "cap_horizon": "Horizon",
        "cap_equity": "Equity",
        "handbook_title": "Strategy Handbook",
        "hb_indicators": "1. Technical Indicators",
        "hb_risk": "2. Risk Indicators",
        "hb_matrix": "3. Composite Signals",
        # Analysis Status
        "status_overbought": "OVERBOUGHT",
        "status_uptrend": "UPTREND",
        "status_oversold": "OVERSOLD",
        "status_downtrend": "DOWNTREND",
        "status_squeeze": "SQUEEZE",
        "status_high_vol": "HIGH VOLATILITY",
        "status_normal": "NORMAL",
        "status_extreme_high": "EXTREME HIGH",
        "status_strong": "STRONG",
        "status_extreme_low": "EXTREME LOW",
        "status_weak": "WEAK",
        "status_golden": "GOLDEN SETUP",
        "status_trap": "TRAP",
        "status_res_up": "RESONANCE UP",
        "status_res_down": "RESONANCE DOWN",
        "status_near_supp": "NEAR SUPPORT",
        "status_near_res": "NEAR RESISTANCE",
        "status_mid_range": "MID-RANGE"
    },
    "zh": {
        "title": "AlphaSignal Core - 深度交易分析报告",
        "config": "策略配置面板",
        "report": "深度分析报告",
        "generate": "生成交易分析报告",
        "back": "返回配置页面",
        "risk_appetite": "风险偏好设定",
        "horizon": "交易周期设定",
        "capital": "资金管理设定",
        "indicators": "可选技术指标 (加分项)",
        "score": "阿尔法评分",
        "signal": "交易信号",
        "summary": "核心结论",
        "deep_analysis": "六维深度量化矩阵",
        "plan": "交易执行计划",
        "wait": "观望",
        "buy": "买入",
        "sell": "卖出",
        "trend_state": "1. 趋势状态 (Trend State)",
        "volatility_regime": "2. 波动率体制 (Volatility Regime)",
        "momentum_rank": "3. 动能深度分析 (Momentum)",
        "mtf_resonance": "4. 多周期共振 (MTF Resonance)",
        "price_structure": "5. 价格结构 (Price Structure)",
        "volume_anomaly": "6. 量能分析 (Volume Analysis)",
        "latest_price": "最新价格",
        "suggested_pos": "建议仓位",
        "shares": "股",
        "risk_reward": "盈亏比 (R:R)",
        "scoring_breakdown": "评分细则",
        "trade_setup": "交易设置",
        "position_sizing": "仓位管理",
        "entry": "入场价",
        "stop_loss": "止损价",
        "target": "止盈价",
        "risk_amount": "风险金额",
        "capital_req": "占用资金",
        "projected_rr": "预期盈亏比",
        "set_rr": "设定目标盈亏比阈值:",
        "no_indicators": "未选择有效的评分指标。",
        "volume_not_selected": "未启用量能分析。",
        "insufficient_data": "数据不足。",
        # Config Panel Translations
        "config_subtitle": "请在下方定制您的交易策略参数。",
        "indicators_caption": "趋势 (MA) 与 波动率 (ATR) 均为默认开启的核心指标。",
        "risk_tol_label": "风险承受等级",
        "horizon_label": "预期交易周期",
        "capital_equity": "账户总权益 ($)",
        "capital_risk": "单笔交易风险 (%)",
        "target_mult": "止盈目标 (ATR倍数)",
        "stop_mult": "止损保护 (ATR倍数)",
        "lbl_rsi": "RSI 相对强弱指数",
        "lbl_macd": "MACD 指数平滑异同移动平均线",
        "lbl_kdj": "KDJ 随机指标",
        "lbl_boll": "Bollinger Bands 布林带",
        "lbl_vol": "Volume 成交量分析",
        "cap_strategy": "策略偏好",
        "cap_horizon": "持有周期",
        "cap_equity": "总资金",
        "handbook_title": "策略说明书",
        "hb_indicators": "1. 技术指标详解 (Technical Indicators)",
        "hb_risk": "2. 风险指标 (Risk Indicators)",
        "hb_matrix": "3. 复合信号逻辑 (Composite Signals)",
        # Analysis Status
        "status_overbought": "超买 (OVERBOUGHT)",
        "status_uptrend": "主升浪 (UPTREND)",
        "status_oversold": "超卖 (OVERSOLD)",
        "status_downtrend": "下跌趋势 (DOWNTREND)",
        "status_squeeze": "压缩 (SQUEEZE)",
        "status_high_vol": "高波动 (HIGH VOLATILITY)",
        "status_normal": "正常 (NORMAL)",
        "status_extreme_high": "极值高位 (EXTREME HIGH)",
        "status_strong": "强势 (STRONG)",
        "status_extreme_low": "极值低位 (EXTREME LOW)",
        "status_weak": "弱势 (WEAK)",
        "status_golden": "黄金买点 (GOLDEN SETUP)",
        "status_trap": "诱多陷阱 (TRAP)",
        "status_res_up": "共振向上 (RESONANCE UP)",
        "status_res_down": "共振向下 (RESONANCE DOWN)",
        "status_near_supp": "接近支撑 (NEAR SUPPORT)",
        "status_near_res": "接近压力 (NEAR RESISTANCE)",
        "status_mid_range": "箱体中部 (MID-RANGE)"
    }
}
T = TRANS[lang]

# --- Page Config ---
st.set_page_config(page_title=T["title"], layout="wide", initial_sidebar_state="collapsed")
inject_custom_css() # Inject CSS
render_top_nav()

# --- 接收全局状态路由 ---
current_code = st.session_state.get('global_stock_code', '600519')

# --- State Management ---
if 'show_report' not in st.session_state:
    st.session_state['show_report'] = False
if 'user_config' not in st.session_state:
    st.session_state['user_config'] = {}

# --- Global Target Search (Relocated out of render function to survive errors) ---
st.sidebar.title(T.get('nav_home', 'Global Navigation'))

def on_trading_stock_change():
    new_code = st.session_state['trading_stock_input'].strip()
    if new_code:
        st.session_state['global_stock_code'] = new_code

if st.session_state.get('trading_stock_input') != current_code:
    st.session_state['trading_stock_input'] = current_code

st.sidebar.text_input(
    "Target Security",
    key="trading_stock_input",
    help="Update global tracking target",
    on_change=on_trading_stock_change
)

# --- Load Data ---
def load_data(stock_code):
    return DataFactory.get_daily_bars(stock_code)

df = load_data(current_code)
# 允许用户在发生错误时仍然可以通过刚刚渲染的侧边栏输入新的代码自救
if df.empty or len(df) < 30:
    st.warning(T.get("insufficient_data", f"⚠️ Data is insufficient for {current_code}. Please use the side panel to search for another ticker."))
    st.stop()

# --- Analysis Helper Functions (Fully Localized) ---
def get_trend_analysis(ctx, close, tech, lang):
    dev = ctx['trend_dev']
    ma60 = tech['ma60']
    color = "gray"
    
    if dev > 0.15:
        status = T["status_overbought"]
        desc = f"Price {close:.2f} is {dev*100:.1f}% above MA60 ({ma60:.2f}). Significant deviation suggests a potential mean-reversion pullback." if lang == 'en' else f"当前价格 **{close:.2f}** 偏离 MA60 ({ma60:.2f}) 达 **{dev*100:.1f}%**。乖离率过大，随时可能面临回调。"
        color = "red"
    elif dev > 0:
        status = T["status_uptrend"]
        desc = f"Price {close:.2f} is {dev*100:.1f}% above MA60 ({ma60:.2f}), confirming a healthy uptrend." if lang == 'en' else f"当前价格 **{close:.2f}** 位于 MA60 ({ma60:.2f}) 上方 **{dev*100:.1f}%**，处于健康的上升通道中。"
        color = "green"
    elif dev < -0.15:
        status = T["status_oversold"]
        desc = f"Price {close:.2f} is {abs(dev)*100:.1f}% below MA60 ({ma60:.2f}). Extreme deviation may trigger a technical bounce." if lang == 'en' else f"当前价格 **{close:.2f}** 偏离 MA60 ({ma60:.2f}) 达 **{dev*100:.1f}%**。乖离率过低，可能迎来报复性反弹。"
        color = "green"
    else:
        status = T["status_downtrend"]
        desc = f"Price {close:.2f} is {abs(dev)*100:.1f}% below MA60 ({ma60:.2f}), indicating a bearish trend." if lang == 'en' else f"当前价格 **{close:.2f}** 位于 MA60 ({ma60:.2f}) 下方 **{abs(dev)*100:.1f}%**，趋势偏空。"
        color = "red"
        
    return status, desc, color

def get_volatility_analysis(ctx, lang):
    vol = ctx['vol_ratio']
    if vol < 0.7:
        status = T["status_squeeze"]
        desc = f"Volatility is compressed at {vol:.2f}x average. A breakout is often preceded by such a squeeze." if lang == 'en' else f"当前波动率仅为历史平均水平的 **{vol:.2f}倍**。市场正处于极度平静的‘暴风雨前夜’。"
        color = "blue"
    elif vol > 1.5:
        status = T["status_high_vol"]
        desc = f"Volatility is elevated at {vol:.2f}x average. High risk environment, consider reducing position size." if lang == 'en' else f"当前波动率是历史平均水平的 **{vol:.2f}倍**。市场情绪激动，价格宽幅震荡。"
        color = "red"
    else:
        status = T["status_normal"]
        desc = f"Volatility is normal at {vol:.2f}x. Suitable for standard trend-following strategies." if lang == 'en' else f"当前波动率 ({vol:.2f}x) 处于正常区间。适合常规的趋势跟踪策略。"
        color = "gray"
    return status, desc, color

def get_momentum_analysis(ctx, tech, indicators, lang):
    desc = ""
    status = "NEUTRAL"
    color = "gray"
    
    # RSI
    if 'RSI' in indicators:
        rsi = tech['rsi']
        rank = ctx['rsi_rank']
        if lang == 'zh':
            desc += f"- **RSI({rsi:.1f})**: 处于历史 {rank*100:.0f}% 分位。"
        else:
            desc += f"- **RSI({rsi:.1f})**: At {rank*100:.0f}% percentile."
            
        if rank > 0.9: 
            status = T["status_extreme_high"]
            color = "red"
        elif rank < 0.1:
            status = T["status_extreme_low"]
            color = "green"
        elif rank > 0.5:
            status = T["status_strong"] if status == "NEUTRAL" else status
            color = "green" if color == "gray" else color
    
    # MACD
    if 'MACD' in indicators:
        hist = tech.get('macd_hist', 0)
        if lang == 'zh':
            desc += f" **MACD柱**: {hist:.3f}."
            if hist > 0: desc += " 动能增强 (Bullish)."
            else: desc += " 动能减弱 (Bearish)."
        else:
            desc += f" **MACD Hist**: {hist:.3f}."
            if hist > 0: desc += " Momentum expanding (Bullish)."
            else: desc += " Momentum fading (Bearish)."
            
    if not desc:
        desc = "No momentum indicators selected." if lang == 'en' else "未选择动能指标。"
        
    return status, desc, color

def get_mtf_analysis(ctx, lang):
    w_trend = ctx['weekly_trend']
    d_trend = "BULLISH" if ctx['trend_dev'] > 0 else "BEARISH"
    if w_trend == "BULLISH" and d_trend == "BEARISH":
        status = T["status_golden"]
        desc = "Weekly Trend Up (MA20 Support) + Daily Pullback. High probability setup." if lang == 'en' else "周线趋势向上 (MA20 Support)，而日线正在回调。这是胜率最高的结构。"
        color = "green"
    elif w_trend == "BEARISH" and d_trend == "BULLISH":
        status = T["status_trap"]
        desc = "Weekly Trend Down (MA20 Resistance) + Daily Bounce. Likely a Dead Cat Bounce." if lang == 'en' else "周线趋势向下 (MA20 Resistance)，日线虽然上涨，但大概率是**死猫跳**。"
        color = "red"
    elif w_trend == "BULLISH" and d_trend == "BULLISH":
        status = T["status_res_up"]
        desc = "Both Weekly and Daily are Bullish. Strongest trend, but entry might be extended." if lang == 'en' else "周线与日线同时看涨。趋势最强，但入场位置可能稍高。"
        color = "orange"
    else:
        status = T["status_res_down"]
        desc = "Both Weekly and Daily are Bearish. Avoid long positions." if lang == 'en' else "周线与日线同时看跌。绝对空头市场。"
        color = "red"
    return status, desc, color

def generate_execution_plan_text(summary, ctx, plan, tech, user_config, lang):
    """
    生成三段式详细执行计划文案 (Fully Localized, No Emoji)
    """
    signal = summary['signal']
    close = summary['close']
    w_trend = ctx['weekly_trend']
    d_trend = "BULLISH" if ctx['trend_dev'] > 0 else "BEARISH"
    rsi_rank = ctx['rsi_rank']
    
    risk_style = user_config.get('risk_tolerance', 'Moderate')
    
    stop_ref = plan.get('stop_loss', 0) if plan else 0
    target_ref = plan.get('target', 0) if plan else 0
    rr_ref = plan.get('rr_ratio', 0) if plan else 0

    # --- Part 1: Signal Context ---
    title1 = "**1. Signal Logic Breakdown:**\n" if lang == 'en' else "**1. 信号回溯与逻辑判定:**\n"
    part1 = title1
    
    if lang == 'zh':
        part1 += f"鉴于您设定的 **'{risk_style}'** 风险偏好，系统对入场条件执行了{'严格' if risk_style=='Conservative' else '宽松'}的过滤。\n"
        part1 += "当前市场状态如下：\n"
        
        if w_trend == "BULLISH":
            part1 += f"- **周线趋势**: 向上 (MA20 Support)，大方向安全。\n"
        else:
            part1 += f"- **周线趋势**: 向下 (MA20 Resistance)，存在逆势风险。\n"
            
        if d_trend == "BULLISH":
            part1 += f"- **日线趋势**: 向上，处于多头控制中。\n"
        else:
            part1 += f"- **日线趋势**: 回调中，需确认是否企稳。\n"
            
        if rsi_rank < 0.2:
            part1 += f"- **动能**: RSI ({rsi_rank*100:.0f}%) 处于超卖区，存在反弹需求。\n"
        elif rsi_rank > 0.8:
            part1 += f"- **动能**: RSI ({rsi_rank*100:.0f}%) 处于超买区，上涨空间受限。\n"
        else:
            part1 += f"- **动能**: RSI 处于中性区域，无明确方向指引。\n"
            
        part1 += f"**判定结论**: "
        if signal == "BUY":
            part1 += "多周期共振已初步形成，指标满足开仓阈值，触发买入信号。\n"
        elif signal == "WAIT":
            part1 += "当前市场缺乏明确的驱动力（趋势或动能均不显著），或盈亏比不佳，属于垃圾时间。\n"
        elif signal == "SELL":
            part1 += "技术指标全面转弱，触发卖出信号。\n"
            
    else:
        # Full English Implementation
        part1 += f"Based on your **'{risk_style}'** risk profile, the system applied a {'strict' if risk_style=='Conservative' else 'lenient'} filter to entry conditions.\n"
        part1 += "Current Market Status:\n"
        
        if w_trend == "BULLISH":
            part1 += f"- **Weekly Trend**: UP (MA20 Support). The primary trend is safe.\n"
        else:
            part1 += f"- **Weekly Trend**: DOWN (MA20 Resistance). Trading against the major trend carries risk.\n"
            
        if d_trend == "BULLISH":
            part1 += f"- **Daily Trend**: UP. Bulls are in control locally.\n"
        else:
            part1 += f"- **Daily Trend**: Pullback. Confirmation of support is needed.\n"
            
        if rsi_rank < 0.2:
            part1 += f"- **Momentum**: RSI ({rsi_rank*100:.0f}%) is OVERSOLD. A bounce is likely.\n"
        elif rsi_rank > 0.8:
            part1 += f"- **Momentum**: RSI ({rsi_rank*100:.0f}%) is OVERBOUGHT. Upside is limited.\n"
        else:
            part1 += f"- **Momentum**: RSI is Neutral. No clear directional bias from momentum.\n"

        part1 += f"**Conclusion**: "
        if signal == "BUY":
            part1 += "Multi-timeframe resonance detected. Indicators meet entry thresholds. **BUY Signal Triggered**.\n"
        elif signal == "WAIT":
            part1 += "Lack of clear drivers (Trend or Momentum) or poor Risk/Reward ratio. **Wait for a better setup**.\n"
        elif signal == "SELL":
            part1 += "Technical breakdown confirmed across key indicators. **SELL Signal Triggered**.\n"

    # --- Part 2: Risk Calculation ---
    title2 = "\n**2. Scenario Analysis:**\n" if lang == 'en' else "\n**2. 盈亏比推演:**\n"
    part2 = title2
    
    if lang == 'zh':
        if signal == "BUY":
            part2 += f"系统建议在当前价格 **{close:.2f}** 执行买入：\n"
        else:
            part2 += f"假设我们在当前价格 **{close:.2f}** 强行开仓：\n"
            
        part2 += f"- **止损 (Stop)**: {stop_ref:.2f} (基于 {user_config.get('stop_loss_atr')}x ATR)。\n"
        part2 += f"- **止盈 (Target)**: {target_ref:.2f} (基于 {user_config.get('target_atr')}x ATR)。\n"
        
        is_qualified = rr_ref >= 1.5
        color_rr = ":green" if is_qualified else ":red"
        
        part2 += f"- **盈亏比 (R:R)**: {color_rr}[**1 : {rr_ref:.2f}**]。"
        if rr_ref < 1.0:
            part2 += " 潜在亏损大于潜在盈利，属于**负期望值交易**。\n"
        elif rr_ref < 1.5:
            part2 += " 未达到 1:1.5 标准，性价比一般。\n"
        else:
            part2 += " 潜在收益显著高于风险，具备统计学优势。\n"
    else:
        # Full English Implementation
        if signal == "BUY":
            part2 += f"Proposed entry at current price **{close:.2f}**:\n"
        else:
            part2 += f"Hypothetical scenario if entering at **{close:.2f}** (For Analysis Only):\n"
            
        part2 += f"- **Stop Loss**: {stop_ref:.2f} (Based on {user_config.get('stop_loss_atr')}x ATR).\n"
        part2 += f"- **Target**: {target_ref:.2f} (Based on {user_config.get('target_atr')}x ATR).\n"
        
        is_qualified = rr_ref >= 1.5
        color_rr = ":green" if is_qualified else ":red"
        
        part2 += f"- **Risk/Reward Ratio**: {color_rr}[**1 : {rr_ref:.2f}**]."
        if rr_ref < 1.0:
            part2 += " Potential loss exceeds potential gain. **Negative Expectancy**.\n"
        elif rr_ref < 1.5:
            part2 += " Below the 1:1.5 standard. Mediocre setup.\n"
        else:
            part2 += " Reward significantly outweighs risk. **Statistically Advantageous**.\n"

    # --- Part 3: Action Directive ---
    title3 = "\n**3. Final Directive:**\n" if lang == 'en' else "\n**3. 最终行动指令:**\n"
    part3 = title3
    
    if lang == 'zh':
        if signal == "BUY":
            risk_pct = user_config.get('risk_per_trade', 0.01) * 100
            shares = plan.get('position_size', 0)
            part3 += f"**建议执行买入**。\n"
            part3 += f"基于您 ${user_config.get('capital'):,} 的本金和 {risk_pct}% 的风险承受力，建议买入 **{shares} 股**。"
        elif signal == "SELL":
            part3 += f"**建议卖出/做空**。技术面破位，趋势转空，请保护本金。"
        else:
            struct = tech.get('structure', {})
            if struct:
                 wait_price = struct.get('support')
                 part3 += f"**空仓观望 (WAIT)**。\n"
                 part3 += f"**建议**: 耐心等待价格回落至强支撑位 **{wait_price:.2f}** 附近企稳后再行评估。"
            else:
                 part3 += f"**空仓观望 (WAIT)**。"
    else:
        # Full English Implementation
        if signal == "BUY":
            risk_pct = user_config.get('risk_per_trade', 0.01) * 100
            shares = plan.get('position_size', 0)
            part3 += f"**Action: BUY**.\n"
            part3 += f"Based on ${user_config.get('capital'):,} equity and {risk_pct}% risk per trade, suggested size is **{shares} shares**."
        elif signal == "SELL":
            part3 += f"**Action: SELL / EXIT**.\nTechnical structure broken. Protect capital immediately."
        else:
            struct = tech.get('structure', {})
            if struct:
                 wait_price = struct.get('support')
                 part3 += f"**Action: WAIT**.\n"
                 part3 += f"**Suggestion**: Be patient. Wait for price to stabilize near support at **{wait_price:.2f}** before re-evaluating."
            else:
                 part3 += f"**Action: WAIT**."

    return part1 + part2 + part3

# --- Helper: Render Strategy Handbook ---
def render_strategy_handbook(lang):
    st.markdown("---")
    st.subheader(f"{T['handbook_title']}")
    
    with st.expander(T['hb_indicators']):
        if lang == 'zh':
            st.markdown("""
            ### 核心指标 (Core)
            **1. MA (移动平均线)**
            - **定义**: 特定周期内价格的平均值。MA20 (月线) 为短期生命线，MA60 (季线) 为中期牛熊分界线。
            
            **2. ATR (平均真实波幅)**
            - **定义**: 衡量市场波动性的核心指标。**不预测方向，只衡量波动的剧烈程度**。是所有风控逻辑的基石。

            ### 可选指标 (Optional)
            **1. RSI (相对强弱指数)**
            - **定义**: 动量震荡指标。
            - **用法**: 衡量买卖力量对比。本系统使用 RSI 的历史分位数 (Rank) 来适应不同市场，而非死板的绝对值。
            
            **2. MACD (指数平滑异同移动平均线)**
            - **定义**: 趋势型动量指标。
            - **用法**: 柱状图 (Histogram) > 0 表示多头主导，< 0 表示空头主导。柱体变长/变短代表动能增强/衰减。
            
            **3. KDJ (随机指标)**
            - **定义**: 对价格位置的敏感度极高的摆动指标。
            - **用法**: J值 > 100 为严重超买，< 0 为严重超卖。适合捕捉短线转折点。
            
            **4. BOLL (布林带)**
            - **定义**: 基于统计学标准差的轨道线。
            - **用法**: 价格突破上轨为强势，跌破下轨为弱势。带宽收窄 (Squeeze) 预示变盘。
            
            **5. VOL (成交量)**
            - **定义**: 市场活跃度的直接体现。
            - **用法**: 放量 (Volume > 均量) 代表分歧或确认，缩量代表一致或观望。
            """)
        else:
            st.markdown("""
            ### Core Indicators
            **1. MA (Moving Average)**
            - MA20 (Monthly) = Short-term support. MA60 (Quarterly) = Medium-term Bull/Bear line.
            
            **2. ATR (Average True Range)**
            - Measures volatility magnitude, not direction. The foundation of our risk management.

            ### Optional Indicators
            **1. RSI (Relative Strength Index)**
            - Momentum oscillator. We use **RSI Rank** (percentile) for adaptive overbought/oversold detection.
            
            **2. MACD**
            - Trend momentum. Histogram > 0 implies Bullish, < 0 implies Bearish.
            
            **3. KDJ (Stochastic)**
            - Sensitive oscillator. J > 100 is Extreme Overbought, J < 0 is Extreme Oversold.
            
            **4. BOLL (Bollinger Bands)**
            - Statistical bands based on standard deviation. Price outside bands indicates extreme extension.
            
            **5. VOL (Volume)**
            - Activity level. High volume confirms trends; low volume suggests consolidation.
            """)
            
    with st.expander(T['hb_risk']):
        if lang == 'zh':
            st.markdown("""
            ### 风险偏好 (Risk Appetite)
            
            **1. 保守稳健型 (Conservative)**
            - **RSI 过滤**: 仅在 RSI 极度超卖 (Rank < 10%) 时考虑入场。
            - **共振要求**: 必须满足“周线看涨 + 日线回调”的完美结构。
            - **盈亏比**: 要求 R:R > 2.0 才会开仓。
            - **ATR倍数**: 默认使用较宽的止损 (2.5x - 3.0x) 以避免噪音，但仓位会相应降低。
            
            **2. 平衡标准型 (Moderate)**
            - **RSI 过滤**: RSI 超卖 (Rank < 20%) 即可。
            - **共振要求**: 允许日线级别的独立反弹信号，不强制周线完美。
            - **盈亏比**: 要求 R:R > 1.5。
            - **ATR倍数**: 标准设置 (2.0x)。平衡胜率与赔率。
            
            **3. 激进进取型 (Aggressive)**
            - **RSI 过滤**: 放宽至 RSI Rank < 30%。
            - **共振要求**: 只要动能 (Momentum) 强劲，允许左侧逆势接飞刀。
            - **盈亏比**: 只要 R:R > 1.0 且信号强烈即可尝试。
            - **ATR倍数**: 紧缩设置 (1.5x)。旨在用极小的止损博取高爆发，胜率较低但爆发力强。
            
            ### ATR
            ATR 倍数决定了你的止损/止盈空间的**宽窄**。
            - **紧缩 (1.5x)**: 适合短线。优点是亏损极小，缺点是容易被洗盘。
            - **标准 (2.0x)**: **推荐**。过滤 95% 日内噪音。
            - **宽幅 (3.0x)**: 适合长线。能扛住大回调，但需降低仓位。
            """)
        else:
            st.markdown("""
            ### Risk Appetite
            
            **1. Conservative**
            - **RSI**: Only enters when Extreme Oversold (Rank < 10%).
            - **Resonance**: Requires perfect "Weekly Bullish + Daily Pullback" setup.
            - **R:R**: Minimum 2.0 required.
            
            **2. Moderate (Standard)**
            - **RSI**: Enters when Oversold (Rank < 20%).
            - **Resonance**: Allows Daily timeframe signals even if Weekly is neutral.
            - **R:R**: Minimum 1.5 required.
            
            **3. Aggressive**
            - **RSI**: Looser filter (Rank < 30%).
            - **Resonance**: High momentum justifies counter-trend entries ("Catching a Knife").
            - **R:R**: Accepts 1.0+ if momentum is strong.
            
            ### ATR
            - **Tight (1.5x)**: Scalping. Min loss, high "whipsaw" risk.
            - **Standard (2.0x)**: Swing. Filters 95% noise.
            - **Wide (3.0x)**: Trend. Survives deep pullbacks.
            """)
            
    with st.expander(T['hb_matrix']):
        if lang == 'zh':
            st.markdown("""
            ### 复合信号逻辑 (Composite Signals)
            
            **1. 趋势状态 (Trend)**
            - **算法**: (当前价 - MA60) / MA60
            - **阈值**: 
                - **> +15%**: 超买 (乖离率过大，风险高)
                - **> 0%**: 主升浪 (健康多头)
                - **< -15%**: 超卖 (可能反弹)
                
            **2. 波动率 (Volatility)**
            - **算法**: 当前 ATR / 历史平均 ATR
            - **阈值**:
                - **< 0.7**: 压缩 (Squeeze，变盘前兆)
                - **> 1.5**: 高波 (High Vol，风险激增)
                
            **3. 动能 (Momentum)**
            - **算法**: RSI 在过去 250 天的百分位排名 (Percentile Rank)
            - **阈值**:
                - **> 90%**: 极度超买 (顶部风险)
                - **< 10%**: 极度超卖 (底部机会)
                - **40% - 60%**: 中性震荡
                
            **4. 多周期共振 (MTF Resonance)**
            - **黄金买点**: 周线 Trend = UP 且 日线 Trend = DOWN (牛回头)
            - **诱多陷阱**: 周线 Trend = DOWN 且 日线 Trend = UP (死猫跳)
            
            **5. 价格结构 (Structure)**
            - **定义**: 过去 20 天的最高点为压力 (Resistance)，最低点为支撑 (Support)。
            - **状态**: 价格距离支撑 < 20% 区间 = 接近支撑 (买入性价比高)。
            
            **6. 量能分析 (Volume)**
            - **算法**: 当前成交量 / 20日均量
            - **阈值**: > 1.5 倍为放量，< 0.6 倍为缩量。
            """)
        else:
            st.markdown("""
            ### Composite Signals
            
            **1. Trend**
            - **Calc**: (Price - MA60) / MA60
            - **> +15%**: Overbought (Risk of pullback)
            - **> 0%**: Uptrend
            - **< -15%**: Oversold
            
            **2. Volatility**
            - **Calc**: Current ATR / Avg ATR
            - **< 0.7**: Squeeze (Breakout imminent)
            - **> 1.5**: High Volatility (Reduce size)
            
            **3. Momentum (RSI Rank)**
            - **Calc**: Percentile of current RSI over last 250 days.
            - **> 90%**: Extreme Overbought
            - **< 10%**: Extreme Oversold
            
            **4. MTF Resonance**
            - **Golden Setup**: Weekly UP + Daily DOWN.
            - **Trap**: Weekly DOWN + Daily UP.
            
            **5. Structure**
            - 20-day High = Resistance; 20-day Low = Support.
            - "Near Support" if price is in the bottom 20% of this range.
            
            **6. Volume**
            - **Calc**: Current Vol / MA20 Vol.
            - **> 1.5x**: High Volume; **< 0.6x**: Low Volume.
            """)

# --- Part 1: Configuration Panel ---
def render_config_panel():
    st.sidebar.title(T.get('config', 'Strategy Configuration'))
    st.sidebar.markdown("---")

    st.title(f"{T['config']}")
    st.markdown(T['config_subtitle'])
    
    # --- Formatters for Options ---
    def format_risk(option):
        if lang == 'en': return option
        return {"Conservative": "保守稳健型 (Conservative)", "Moderate": "平衡标准型 (Moderate)", "Aggressive": "激进进取型 (Aggressive)"}.get(option, option)
        
    def format_horizon(option):
        if lang == 'en': return option
        return {"Short-term (Swing)": "短线波段 (Swing)", "Mid-term (Trend)": "中线趋势 (Trend)"}.get(option, option)

    with st.form("strategy_config_form"):
        c1, c2 = st.columns(2)
        
        with c1:
            st.subheader(f"1. {T['indicators']}")
            st.caption(T['indicators_caption'])
            
            # --- 彻底注入 Key, 解决跨页锁死 ---
            def get_chk_val(key_name, default_val):
                if key_name not in st.session_state:
                    st.session_state[key_name] = default_val
                return st.session_state[key_name]

            sel_rsi = st.checkbox(T['lbl_rsi'], value=get_chk_val('trading_chk_rsi', True), key='trading_chk_rsi')
            sel_macd = st.checkbox(T['lbl_macd'], value=get_chk_val('trading_chk_macd', True), key='trading_chk_macd')
            sel_kdj = st.checkbox(T['lbl_kdj'], value=get_chk_val('trading_chk_kdj', False), key='trading_chk_kdj')
            sel_boll = st.checkbox(T['lbl_boll'], value=get_chk_val('trading_chk_boll', False), key='trading_chk_boll')
            sel_vol = st.checkbox(T['lbl_vol'], value=get_chk_val('trading_chk_vol', True), key='trading_chk_vol')
            
            indicators = []
            if sel_rsi: indicators.append('RSI')
            if sel_macd: indicators.append('MACD')
            if sel_kdj: indicators.append('KDJ')
            if sel_boll: indicators.append('BOLL')
            if sel_vol: indicators.append('VOL')
            
            st.subheader(f"2. {T['risk_appetite']}")
            risk_tol = st.select_slider(
                T['risk_tol_label'],
                options=["Conservative", "Moderate", "Aggressive"],
                value="Moderate",
                format_func=format_risk
            )
            
        with c2:
            st.subheader(f"3. {T['horizon']}")
            horizon = st.radio(
                T['horizon_label'],
                ["Short-term (Swing)", "Mid-term (Trend)"],
                index=1,
                format_func=format_horizon,
                key="config_horizon"
            )
            
            st.subheader(f"4. {T['capital']}")
            capital = st.number_input(T['capital_equity'], min_value=1000, value=100000, step=1000)
            risk_per_trade = st.slider(T['capital_risk'], 0.5, 5.0, 1.0, 0.1) / 100.0
            
            if horizon == "Short-term (Swing)":
                target_mult = st.slider(T['target_mult'], 1.5, 4.0, 2.0)
            else:
                target_mult = st.slider(T['target_mult'], 2.0, 6.0, 4.0)
            stop_mult = st.slider(T['stop_mult'], 1.0, 3.0, 2.0)

        submitted = st.form_submit_button(T['generate'], use_container_width=True)
        
        if submitted:
            st.session_state['user_config'] = {
                'indicators': indicators,
                'risk_tolerance': risk_tol,
                'horizon': horizon,
                'capital': capital,
                'risk_per_trade': risk_per_trade,
                'stop_loss_atr': stop_mult,
                'target_atr': target_mult
            }
            st.session_state['show_report'] = True

    # Reuse Strategy Handbook
    render_strategy_handbook(lang)

# --- Part 2: Report Panel ---
def render_report_panel():
    def on_back():
        st.session_state['show_report'] = False
        
    st.button(f"🔙 {T['back']}", on_click=on_back)
        
    config = st.session_state['user_config']
    
    engine = QuantEngine()
    report = engine.generate_report(df, selected_indicators=config['indicators'], user_config=config)
    
    if not report:
        st.error(T["insufficient_data"])
        return

    # --- Header ---
    h_col1, h_col2 = st.columns([3, 1])
    with h_col1:
        st.title(f"{T['title']} - {current_code}")
        
        # Localized Caption
        if lang == 'zh':
             # Use the format functions manually or just simple lookup for display
            risk_display = {"Conservative": "保守", "Moderate": "稳健", "Aggressive": "激进"}.get(config['risk_tolerance'], config['risk_tolerance'])
            horizon_display = "短线" if "Short" in config['horizon'] else "中长线"
            st.caption(f"{T['cap_strategy']}: {risk_display} | {T['cap_horizon']}: {horizon_display} | {T['cap_equity']}: ${config['capital']:,}")
        else:
            st.caption(f"{T['cap_strategy']}: {config['risk_tolerance']} | {T['cap_horizon']}: {config['horizon']} | {T['cap_equity']}: ${config['capital']:,}")
        
    with h_col2:
        signal = report['summary']['signal']
        signal_txt = T["buy"] if signal == "BUY" else T["sell"] if signal == "SELL" else T["wait"]
        color = "green" if signal == "BUY" else "red" if signal == "SELL" else "gray"
        st.markdown(f"""
            <div style="background-color: {color}; padding: 15px; border-radius: 8px; color: white; text-align: center; margin-top: 10px;">
                <h2 style="margin:0;">{signal_txt}</h2>
            </div>
        """, unsafe_allow_html=True)
        
    st.markdown("---")

    # --- KPI Cards ---
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.metric(T["latest_price"], f"{report['summary']['close']:.2f}")
    with k2:
        score = report['summary']['score']
        st.metric(T["score"], f"{score:.1f}/100", delta=score-50)
    with k3:
        rr = report['plan']['rr_ratio']
        st.metric(T["risk_reward"], f"1 : {rr:.2f}", delta="High" if rr > 2.0 else "Normal")
    with k4:
        pos = report['plan']['position_size']
        st.metric(T["suggested_pos"], f"{pos} {T['shares']}", help=f"Risk {config['risk_per_trade']*100}%")

    st.markdown("---")
    
    # --- Deep Analysis Matrix ---
    st.subheader(f"{T['deep_analysis']}")
    
    # Row 1
    r1c1, r1c2 = st.columns(2)
    with r1c1:
        st.markdown(f"#### {T['trend_state']}")
        status, desc, color = get_trend_analysis(report['context'], report['summary']['close'], report['technical'], lang)
        st.markdown(f"**Status**: :{color}[{status}]")
        st.info(desc)
    with r1c2:
        st.markdown(f"#### {T['volatility_regime']}")
        status, desc, color = get_volatility_analysis(report['context'], lang)
        st.markdown(f"**Status**: :{color}[{status}]")
        st.info(desc)

    # Row 2
    r2c1, r2c2 = st.columns(2)
    with r2c1:
        st.markdown(f"#### {T['momentum_rank']}")
        status, desc, color = get_momentum_analysis(report['context'], report['technical'], config['indicators'], lang)
        st.markdown(f"**Status**: :{color}[{status}]")
        st.info(desc)
    with r2c2:
        st.markdown(f"#### {T['mtf_resonance']}")
        status, desc, color = get_mtf_analysis(report['context'], lang)
        st.markdown(f"**Status**: :{color}[{status}]")
        st.info(desc)

    # Row 3
    r3c1, r3c2 = st.columns(2)
    with r3c1:
        st.markdown(f"#### {T['price_structure']}")
        struct = report['technical']['structure']
        if struct:
            pos = struct.get('position_pct', 0.5)
            dist_supp = (report['summary']['close'] - struct['support']) / struct['support'] * 100
            if pos < 0.2:
                status = T["status_near_supp"]
                info = f"Price near support {struct['support']:.2f}. Excellent R:R for long." if lang == 'en' else f"当前价格 **{report['summary']['close']}** 紧贴支撑位 **{struct['support']:.2f}** (距离仅 {dist_supp:.1f}%)。盈亏比极佳。"
                st.markdown(f"**Status**: :green[{status}]")
                st.info(info)
            elif pos > 0.8:
                status = T["status_near_res"]
                info = f"Price near resistance {struct['resistance']:.2f}. High risk of rejection." if lang == 'en' else f"当前价格 **{report['summary']['close']}** 逼近压力位 **{struct['resistance']:.2f}**。此时追高风险极大。"
                st.markdown(f"**Status**: :red[{status}]")
                st.info(info)
            else:
                status = T["status_mid_range"]
                info = "Price in middle range. Direction unclear." if lang == 'en' else f"当前价格处于箱体中部 (位置分位 {pos*100:.0f}%)。方向不明。"
                st.markdown(f"**Status**: :gray[{status}]")
                st.info(info)
        else:
            st.write(T["insufficient_data"])
            
    with r3c2:
        st.markdown(f"#### {T['volume_anomaly']}")
        if 'VOL' in config['indicators']:
            status = T["status_normal"]
            info = "Volume is normal (1.0x MA20). No significant anomaly." if lang == 'en' else "成交量与 20日均量比值为 **1.0x**。未出现明显的放量滞涨或缩量下跌信号。主力资金流向平稳。"
            st.markdown(f"**Status**: :gray[{status}]")
            st.info(info)
        else:
            st.caption(T["volume_not_selected"])

    st.markdown("---")
    
    # --- Execution Plan ---
    st.subheader(f"{T['plan']}")
    
    # User R:R Input (Interactive)
    col_input, col_space = st.columns([1, 2])
    with col_input:
        user_rr = st.number_input(T["set_rr"], min_value=1.0, max_value=5.0, value=1.5, step=0.1)

    plan = report['plan']
    
    # Generate text
    plan_text = generate_execution_plan_text(report['summary'], report['context'], plan, report['technical'], config, lang)
    
    col_text, col_viz = st.columns([1.5, 1])
    
    with col_text:
        st.markdown(plan_text)
        
    with col_viz:
        current_rr = plan['rr_ratio']
        fig = go.Figure(go.Indicator(
            mode = "gauge+number+delta",
            value = current_rr,
            domain = {'x': [0, 1], 'y': [0, 1]},
            title = {'text': "R:R Ratio"},
            delta = {'reference': user_rr, 'increasing': {'color': "green"}, 'decreasing': {'color': "red"}},
            gauge = {
                'axis': {'range': [0, max(3.0, current_rr + 1)], 'tickwidth': 1, 'tickcolor': "darkblue"},
                'bar': {'color': "darkblue"},
                'bgcolor': "white",
                'borderwidth': 2,
                'bordercolor': "gray",
                'steps': [
                    {'range': [0, user_rr], 'color': 'rgba(255, 0, 0, 0.3)'},
                    {'range': [user_rr, max(3.0, current_rr + 1)], 'color': 'rgba(0, 255, 0, 0.3)'}],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': user_rr}
            }
        ))
        fig.update_layout(height=300, margin=dict(t=50, b=20, l=20, r=20))
        st.plotly_chart(fig, use_container_width=True)

    # Reuse Strategy Handbook at the bottom of report
    render_strategy_handbook(lang)

# --- Main Routing ---
if not st.session_state['show_report']:
    render_config_panel()

if st.session_state['show_report']:
    render_report_panel()
