import streamlit as st
import sys
import os
import plotly.graph_objects as go
import pandas as pd
import numpy as np

# --- Setup Path ---
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

# --- Language & Translation Setup ---
try:
    from translations import TRANSLATIONS
except ImportError:
    TRANSLATIONS = {"en": {}, "zh": {}}

if 'language' not in st.session_state:
    st.session_state['language'] = 'en'

T = TRANSLATIONS[st.session_state['language']]

from navbar import render_top_nav
from Core.market_analysis import MarketAnalyzer

# --- Page Config ---
st.set_page_config(page_title=T['report_stock_title'], layout="wide", initial_sidebar_state="collapsed")
render_top_nav()

# --- State Management ---
if 'stock_analysis_page' not in st.session_state:
    st.session_state['stock_analysis_page'] = 'menu'

def set_page(page_name):
    st.session_state['stock_analysis_page'] = page_name

# =====================================================
# CUSTOM CSS — Bloomberg Terminal Style
# =====================================================
st.markdown("""
<style>
    .stApp {
        background-color: #0e1117; 
        font-family: 'SF Pro Display', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
    }
    
    @keyframes fadeInUp {
        from { opacity: 0; transform: translate3d(0, 40px, 0); }
        to { opacity: 1; transform: translate3d(0, 0, 0); }
    }
    
    .hero-container {
        padding: 2rem 2rem 3rem 2rem;
        text-align: center;
        animation: fadeInUp 1.2s ease-out;
    }
    .hero-title {
        font-size: 3.5rem;
        font-weight: 700;
        background: linear-gradient(120deg, #ffffff 0%, #a0a0a0 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
        letter-spacing: -1px;
    }
    .hero-subtitle {
        font-size: 1.2rem;
        color: #888;
        font-weight: 300;
        margin-bottom: 2rem;
    }

    /* Status Dots */
    .status-dot {
        display: inline-block;
        width: 10px;
        height: 10px;
        border-radius: 50%;
        margin-right: 6px;
        vertical-align: middle;
    }
    .status-green  { background-color: #4CAF50; }
    .status-yellow { background-color: #FFC107; }
    .status-red    { background-color: #F44336; }

    /* Verdict Badge */
    .verdict-badge {
        display: inline-block;
        padding: 5px 18px;
        border-radius: 20px;
        font-weight: bold;
        font-size: 1rem;
        margin-top: 10px;
    }
    .verdict-buy  { background-color: rgba(76, 175, 80, 0.2); color: #4CAF50; border: 1px solid #4CAF50; }
    .verdict-hold { background-color: rgba(255, 193, 7, 0.2); color: #FFC107; border: 1px solid #FFC107; }
    .verdict-sell { background-color: rgba(244, 67, 54, 0.2); color: #F44336; border: 1px solid #F44336; }

    /* Section Headers */
    .section-header {
        font-size: 1.3rem;
        font-weight: 600;
        color: #e0e0e0;
        margin-bottom: 0.5rem;
        letter-spacing: -0.3px;
    }

    /* Logic Box details (borders removed for st.container) */
    .logic-title {
        font-size: 1.15rem;
        font-weight: bold;
        color: #4CAF50;
        margin-bottom: 12px;
    }
    .logic-text {
        font-size: 0.95rem;
        color: #ccc;
        line-height: 1.7;
    }
    .logic-quote {
        border-left: 3px solid #4CAF50;
        padding-left: 15px;
        margin: 12px 0;
        font-style: italic;
        color: #ddd;
    }

    /* Signal Tag */
    .signal-tag {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 4px;
    }
    .signal-bullish  { background: rgba(76,175,80,0.15); color: #4CAF50; }
    .signal-neutral  { background: rgba(255,193,7,0.15); color: #FFC107; }
    .signal-bearish  { background: rgba(244,67,54,0.15); color: #F44336; }

    /* Deep-dive metric card: tight centered group */
    div[data-testid="stMetric"] {
        padding: 8px 12px;
        height: 100%;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        gap: 4px;
    }

    /* Metric label (indicator name) */
    div[data-testid="stMetricLabel"] {
        width: 100%;
        display: flex;
        justify-content: center;
    }
    div[data-testid="stMetricLabel"] > div,
    div[data-testid="stMetricLabel"] p,
    div[data-testid="stMetricLabel"] label {
        font-size: 1.1rem !important;
        font-weight: 600 !important;
        color: #ddd !important;
        text-align: center !important;
        justify-content: center !important;
    }

    /* Metric value (the number) */
    div[data-testid="stMetricValue"] {
        width: 100%;
        display: flex;
        justify-content: center;
    }
    div[data-testid="stMetricValue"] > div {
        font-size: 2rem !important;
        font-weight: 700 !important;
        text-align: center !important;
        justify-content: center !important;
    }

    /* Metric delta (signal badge) */
    div[data-testid="stMetricDelta"] {
        width: 100%;
        display: flex;
        justify-content: center;
    }
    div[data-testid="stMetricDelta"] > div {
        font-size: 0.95rem !important;
        text-align: center !important;
        justify-content: center !important;
        padding: 3px 10px;
        background: rgba(255,255,255,0.05);
        border-radius: 10px;
    }
</style>
""", unsafe_allow_html=True)


# =====================================================
# HELPER FUNCTIONS
# =====================================================


def render_custom_metric(title, value, delta_text, delta_color="normal"):
    if delta_color == "normal":
        color = "#4CAF50"
        bg = "rgba(76, 175, 80, 0.15)"
        arrow = "↑"
    elif delta_color == "inverse":
        color = "#F44336"
        bg = "rgba(244, 67, 54, 0.15)"
        arrow = "↓"
    else:
        color = "#aaaaaa"
        bg = "rgba(255, 255, 255, 0.05)"
        arrow = "−"
        
    return f'''
    <div style="display: flex; flex-direction: column; align-items: center; justify-content: center; height: 180px; gap: 6px;">
        <div style="font-size: 1.15rem; font-weight: 600; color: #ddd; text-align: center; width: 100%;">{title}</div>
        <div style="font-size: 2.3rem; font-weight: 700; color: #fff; text-align: center; width: 100%; line-height: 1.2;">{value}</div>
        <div style="display: flex; justify-content: center; width: 100%; margin-top: 8px;">
            <div style="font-size: 1rem; font-weight: 500; color: {color}; background: {bg}; padding: 4px 12px; border-radius: 12px; display: inline-flex; align-items: center; gap: 4px;">
                <span>{arrow}</span> <span>{delta_text}</span>
            </div>
        </div>
    </div>
    '''

def render_radar_chart(scores):
    categories = [T['mfa_tab_growth'], T['mfa_tab_liquidity'], T['mfa_tab_external'], T['mfa_tab_valuation']]
    values = [scores['growth'], scores['liquidity'], scores['external'], scores['valuation']]
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=values, theta=categories, fill='toself',
        name='Market Score',
        line_color='#00CC96',
        fillcolor='rgba(0,204,150,0.15)'
    ))
    fig.update_layout(
        polar=dict(
            radialaxis=dict(visible=True, range=[0, 100], tickfont=dict(color="#666", size=10)),
            angularaxis=dict(tickfont=dict(color="#aaa", size=11)),
        ),
        showlegend=False,
        margin=dict(l=65, r=65, t=35, b=35),
        height=295,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color="white")
    )
    return fig

def get_score_color(score):
    if score >= 70: return "#4CAF50"
    if score >= 40: return "#FFC107"
    return "#F44336"

def get_verdict_class(score):
    if score > 60: return "verdict-buy"
    if score > 40: return "verdict-hold"
    return "verdict-sell"

def get_signal_class(score):
    if score > 60: return "signal-bullish"
    if score > 40: return "signal-neutral"
    return "signal-bearish"


# =====================================================
# MAIN CONTENT — MENU PAGE
# =====================================================
if st.session_state['stock_analysis_page'] == 'menu':
    
    st.markdown(f"""<div class="hero-container"><div class="hero-title">{T['report_stock_title']}</div><div class="hero-subtitle">{T['card_stock_desc']}</div></div>""", unsafe_allow_html=True)

    col_l, col_m, col_r = st.columns([1, 2, 1])
    with col_m:
        with st.container(border=True):
            st.markdown(f"""<div style='text-align: center;'><h3 style='margin-bottom: 5px;'>{T['stock_market_fund']}</h3><p style='color: #888; font-size: 0.9rem; margin-top: 0;'>{T['stock_market_fund_desc']}</p></div>""", unsafe_allow_html=True)
            if st.button(T['btn_go'], key="btn_market", use_container_width=True):
                set_page('market')
                st.rerun()

        with st.container(border=True):
            st.markdown(f"""<div style='text-align: center;'><h3 style='margin-bottom: 5px;'>{T['stock_ind_fund']}</h3><p style='color: #888; font-size: 0.9rem; margin-top: 0;'>{T['stock_ind_fund_desc']}</p></div>""", unsafe_allow_html=True)
            if st.button(T['btn_go'], key="btn_ind_fund", use_container_width=True):
                set_page('stock_fund')
                st.rerun()

        with st.container(border=True):
            st.markdown(f"""<div style='text-align: center;'><h3 style='margin-bottom: 5px;'>{T['stock_sentiment']}</h3><p style='color: #888; font-size: 0.9rem; margin-top: 0;'>{T['stock_sentiment_desc']}</p></div>""", unsafe_allow_html=True)
            if st.button(T['btn_go'], key="btn_sentiment", use_container_width=True):
                set_page('sentiment')
                st.rerun()


# =====================================================
# MARKET FUNDAMENTAL ANALYSIS — FULL REWRITE
# =====================================================
elif st.session_state['stock_analysis_page'] == 'market':
    
    # --- Header + Back ---
    col_back, col_title, col_spacer = st.columns([0.08, 0.6, 0.32])
    with col_back:
        if st.button(f"← {T['btn_back']}"):
            set_page('menu')
            st.rerun()
    with col_title:
        st.markdown(f"## {T['stock_market_fund']}")
    
    st.divider()

    # --- Run Analysis ---
    with st.spinner(T['mfa_analyzing']):
        lang = st.session_state.get('language', 'en')
        analysis = MarketAnalyzer.analyze_macro_environment(force_refresh=True, lang=lang)
        scores = analysis['scores']
        details = analysis['details']
        insights = analysis['insights']
        reasoning = analysis.get('strategy_reasoning', {})
        matrix_data = analysis.get('matrix_data', [])

    # ========================================
    # SECTION 1: EXECUTIVE SUMMARY (Top Bar)
    # ========================================
    st.markdown(f"### {T['mfa_exec_summary']}")

    top_col1, top_col2, top_col3 = st.columns([1.2, 1.2, 2.6])

    with top_col1:
        with st.container(border=True, height=295):
            verdict_cls = get_verdict_class(scores['composite'])
            color = get_score_color(scores['composite'])
            st.markdown(f"""
            <div style="text-align: center; height: 100%; display: flex; flex-direction: column; justify-content: center;">
                <div style="font-size: 0.85rem; color: #888; margin-bottom: 8px;">{T['mfa_system_score']}</div>
                <div style="font-size: 3rem; font-weight: 700; color: {color}; line-height: 1;">
                    {scores['composite']}
                    <span style="font-size: 1rem; color: #555;"> / 100</span>
                </div>
                <div><div class="verdict-badge {verdict_cls}" style="margin-top: 12px;">{analysis['verdict']}</div></div>
                <div style="margin-top: 14px; text-align: left; font-size: 0.88rem;">
                    <div style="color: #888; margin-bottom: 4px;">{T['mfa_cycle_phase']}</div>
                    <div style="color: #fff; font-weight: 500;">{analysis['cycle_phase']}</div>
                    <div style="color: #888; margin-top: 8px; margin-bottom: 4px;">{T['mfa_strategy']}</div>
                    <div style="color: #4CAF50; font-weight: 500;">{analysis['strategy_recommendation']}</div>
                </div>
                </div>
                """, unsafe_allow_html=True)

    with top_col2:
        with st.container(border=True, height=295):
            st.plotly_chart(render_radar_chart(scores), use_container_width=True)

    with top_col3:
        with st.container(border=True, height=295):
            a_share_logic = reasoning.get('a_share_logic', 'N/A')
            hk_share_logic = reasoning.get('hk_share_logic', 'N/A')
            st.markdown(f"""
            <div style="height: 100%; overflow-y: auto;">
                <div style="font-size: 1.1rem; font-weight: 600; color: #4CAF50; margin-bottom: 14px;">
                    {T['mfa_actionable']}
                </div>
                <div style="margin-bottom: 14px;">
                    <div style="font-weight: 600; color: #ddd; margin-bottom: 4px;">{T['mfa_a_share']}</div>
                    <div style="color: #bbb; font-size: 0.92rem; line-height: 1.6;">{a_share_logic}</div>
                </div>
                <div>
                    <div style="font-weight: 600; color: #ddd; margin-bottom: 4px;">{T['mfa_hk_share']}</div>
                    <div style="color: #bbb; font-size: 0.92rem; line-height: 1.6;">{hk_share_logic}</div>
                </div>
                </div>
                """, unsafe_allow_html=True)

    st.divider()

    # ========================================
    # SECTION 2: FUNDAMENTAL MATRIX TABLE
    # ========================================
    st.markdown(f"### {T['mfa_fund_matrix']}")

    if matrix_data:
        df_matrix = pd.DataFrame(matrix_data)
        df_matrix.columns = ["Category", "Indicator", "Current", "MoM Δ", "Trend (6M)", "Percentile (5Y)", "Signal"]
        
        # CSS to hide the checkbox/selection column visually
        st.markdown("""
        <style>
        /* Hide the row-selection checkbox column */
        div[data-testid="stDataFrame"] div[data-testid="column-header-select"],
        div[data-testid="stDataFrame"] div[role="gridcell"]:first-child input[type="checkbox"],
        div[data-testid="stDataFrame"] th:first-child,
        div[data-testid="stDataFrame"] [data-testid="StyledLinkIconContainer"] {
            display: none !important;
        }
        </style>
        """, unsafe_allow_html=True)

        event = st.dataframe(
            df_matrix,
            column_config={
                "Category": st.column_config.TextColumn(T['mfa_col_dimension'], width="small"),
                "Indicator": st.column_config.TextColumn(T['mfa_col_indicator'], width="medium"),
                "Current": st.column_config.TextColumn(T['mfa_col_latest']),
                "MoM Δ": st.column_config.NumberColumn(
                    T['mfa_col_mom'], 
                    help=T['mfa_mom_help'],
                    format="%+.2f"
                ),
                "Trend (6M)": st.column_config.LineChartColumn(
                    T['mfa_col_sparkline'], width="medium"
                ),
                "Percentile (5Y)": st.column_config.ProgressColumn(
                    T['mfa_col_pctl'],
                    help=T['mfa_pctl_help'],
                    format="%d%%",
                    min_value=0,
                    max_value=100,
                ),
                "Signal": st.column_config.TextColumn(T['mfa_col_signal']),
            },
            hide_index=True,
            use_container_width=True,
            on_select="rerun",
            selection_mode="single-row",
        )
        
        # --- Indicator Tooltip on Row Click ---
        lang = st.session_state.get('language', 'en')
        lbl_meaning = "含义" if lang == 'zh' else "Definition"
        lbl_perspective = "分析视角" if lang == 'zh' else "Perspective"
        lbl_signal = "判别标准" if lang == 'zh' else "Signal Guide"

        if lang == 'zh':
            matrix_tooltips = {
                "PPI 同比":       {"tag": "工业通胀水平",   "meaning": "工业生产者出厂价格指数同比。",                                    "perspective": "直接决定工业企业的利润率空间。",                                                   "signal": "正值 → 需求旺盛、企业有定价权；负值加深 → 通缩、降价去库存压力。"},
                "制造业 PMI":     {"tag": "制造业景气度",   "meaning": "采购经理指数。",                                                 "perspective": "经济活动的领先指标，反映企业生产扩张意愿。",                                           "signal": ">50 扩张区间；<50 收缩区间（荣枯线）。"},
                "M1-M2 剪刀差":   {"tag": "活钱派生能力",   "meaning": "M1增速减去M2增速的剪刀差。",                                       "perspective": "衡量资金是活跃参与交易 (M1)，还是趴在银行吃利息 (M2)。",                                "signal": "差值转正/收窄 → 活钱入市利多；持续扩大 → 流动性陷阱。"},
                "DR007":          {"tag": "银行间流动性",   "meaning": "银行间存款类金融机构7天期质押式回购利率。",                             "perspective": "央行货币政策的基准锚，反映金融机构资金宽裕程度。",                                      "signal": "< 政策利率 (~1.8%) → 市场不缺钱；飙升 → 资金面紧张。"},
                "ERP 风险溢价":   {"tag": "股市性价比",     "meaning": "股权风险溢价 (1/PE − 10年国债收益率)。",                              "perspective": "衡量买股票比买无风险国债能多赚多少补偿收益。",                                         "signal": ">3% → 股市极具投资性价比；<1.5% → 估值透支、风险极高。"},
                "AH 股溢价指数":  {"tag": "AH股溢价",       "meaning": "恒生沪深港通AH股溢价指数。",                                       "perspective": "衡量同时在 A/港股上市的公司，A股比港股贵多少。",                                       "signal": ">140 → 港股极度便宜（洼地价值）；≈120 → 均衡回归。"},
                "USD/CNH 汇率":   {"tag": "汇率压力",       "meaning": "美元兑离岸人民币汇率。",                                           "perspective": "直接影响外资对中国资产的购买力预期和北向资金流向。",                                    "signal": ">7.2 → 贬值/资本外流压力；<7.1 → 外资预期改善。"},
            }
        else:
            matrix_tooltips = {
                "PPI (YoY)":      {"tag": "Industrial Inflation",   "meaning": "Producer Price Index, Year-over-Year.",                                      "perspective": "Directly determines profit margin space for industrial enterprises.",                  "signal": "Positive → strong demand & pricing power; Negative → deflationary pressure."},
                "PMI (Manuf)":    {"tag": "Manufacturing Sentiment", "meaning": "Purchasing Managers' Index.",                                                 "perspective": "Leading indicator for economic activity and corporate expansion willingness.",          "signal": ">50 expansionary; <50 contractionary."},
                "M1-M2 Spread":   {"tag": "Money Velocity",          "meaning": "M1 growth minus M2 growth.",                                                  "perspective": "Measures if money is actively chasing assets (M1) or sitting idle in banks (M2).",      "signal": "Positive / Narrowing → equity-bullish; Widening → liquidity trap."},
                "DR007":          {"tag": "Interbank Liquidity",     "meaning": "7-day repo rate for depository institutions.",                                 "perspective": "Anchor of PBOC monetary policy; reflects systemic liquidity.",                         "signal": "Below policy rate (~1.8%) → easy money; Spikes → liquidity squeeze."},
                "ERP":            {"tag": "Equity Risk Premium",     "meaning": "1/PE minus 10Y Treasury Yield.",                                              "perspective": "Compensation for holding risky equities over risk-free bonds.",                        "signal": ">3% → stocks deeply undervalued; <1.5% → overvalued / risky."},
                "AH Premium":    {"tag": "A-H Valuation Gap",       "meaning": "Hang Seng Stock Connect China AH Premium Index.",                              "perspective": "Measures how much more expensive A-shares are vs dual-listed H-shares.",               "signal": ">140 → HK shares extremely cheap; ≈120 → fair equilibrium."},
                "USD/CNH":        {"tag": "FX Pressure",             "meaning": "US Dollar to Offshore RMB exchange rate.",                                    "perspective": "Directly impacts foreign purchasing power and Northbound capital flows.",              "signal": ">7.2 → depreciation / outflow pressure; <7.1 → improving expectations."},
            }

        # Show tooltip card when a row is clicked
        if event and event.selection and event.selection.rows:
            selected_row_idx = event.selection.rows[0]
            clicked_indicator = df_matrix.iloc[selected_row_idx]["Indicator"]
            if clicked_indicator in matrix_tooltips:
                tip = matrix_tooltips[clicked_indicator]
                st.markdown(f"""
                <div style="
                    margin-top: 12px;
                    border: 1px solid rgba(255,255,255,0.08);
                    border-radius: 10px;
                    background: linear-gradient(145deg, rgba(30,35,48,0.95), rgba(18,22,30,0.98));
                    overflow: hidden;
                ">
                    <!-- Header -->
                    <div style="
                        padding: 10px 18px;
                        background: rgba(76,175,80,0.12);
                        border-bottom: 1px solid rgba(76,175,80,0.25);
                        display: flex; align-items: center; gap: 10px;
                    ">
                        <span style="font-size: 1.05rem; font-weight: 700; color: #fff;">{clicked_indicator}</span>
                        <span style="
                            font-size: 0.72rem; font-weight: 600; color: #4CAF50;
                            background: rgba(76,175,80,0.15); padding: 2px 10px; border-radius: 10px;
                        ">{tip['tag']}</span>
                    </div>
                    <!-- Body: 3-column -->
                    <div style="display: grid; grid-template-columns: 1fr 1.2fr 1.2fr; gap: 0; padding: 0;">
                        <div style="padding: 12px 16px; border-right: 1px solid rgba(255,255,255,0.06);">
                            <div style="font-size: 0.68rem; font-weight: 600; color: #4CAF50; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 6px;">{lbl_meaning}</div>
                            <div style="font-size: 0.82rem; color: #ccc; line-height: 1.55;">{tip['meaning']}</div>
                        </div>
                        <div style="padding: 12px 16px; border-right: 1px solid rgba(255,255,255,0.06);">
                            <div style="font-size: 0.68rem; font-weight: 600; color: #2196F3; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 6px;">{lbl_perspective}</div>
                            <div style="font-size: 0.82rem; color: #ccc; line-height: 1.55;">{tip['perspective']}</div>
                        </div>
                        <div style="padding: 12px 16px;">
                            <div style="font-size: 0.68rem; font-weight: 600; color: #FF9800; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 6px;">{lbl_signal}</div>
                            <div style="font-size: 0.82rem; color: #ccc; line-height: 1.55;">{tip['signal']}</div>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
        
        # --- Interactive Chart Section ---
        st.markdown("<br>", unsafe_allow_html=True)
        with st.expander(T['mfa_expander'], expanded=False):
            selected_indicator = st.selectbox(
                T['mfa_select_indicator'],
                df_matrix["Indicator"].tolist()
            )
            
            if selected_indicator:
                # Find the trend data for the selected indicator
                row = df_matrix[df_matrix["Indicator"] == selected_indicator].iloc[0]
                trend_data = row["Trend (6M)"]
                
                if trend_data:
                    # Create a simulated date range for the 6M trend (exactly 120 trading days)
                    dates = pd.bdate_range(end=pd.Timestamp.today(), periods=len(trend_data))
                    
                    fig = go.Figure()
                    fig.add_trace(go.Scatter(
                        x=dates, 
                        y=trend_data,
                        mode='lines+markers',
                        name=selected_indicator,
                        line=dict(color='#00CC96', width=2),
                        marker=dict(size=4, color='#00CC96')
                    ))
                    
                    fig.update_layout(
                        title=f"{selected_indicator} - {T['mfa_trend_suffix']}",
                        xaxis_title="Date",
                        yaxis_title="Value",
                        height=350,
                        margin=dict(l=40, r=40, t=50, b=40),
                        paper_bgcolor='rgba(0,0,0,0)',
                        plot_bgcolor='rgba(0,0,0,0)',
                        font=dict(color="white"),
                        xaxis=dict(
                            gridcolor='rgba(255,255,255,0.1)',
                            rangebreaks=[
                                dict(bounds=["sat", "mon"]) # Hide weekends
                            ]
                        ),
                        yaxis=dict(gridcolor='rgba(255,255,255,0.1)'),
                        hovermode="x unified"
                    )
                    
                    st.plotly_chart(fig, use_container_width=True)

                    if selected_indicator in matrix_tooltips:
                        tip = matrix_tooltips[selected_indicator]
                        st.markdown(f"""
                        <div style="margin-top:8px; border:1px solid rgba(255,255,255,0.08); border-radius:10px; background:linear-gradient(145deg,rgba(30,35,48,0.95),rgba(18,22,30,0.98)); overflow:hidden;">
                            <div style="padding:10px 18px; background:rgba(76,175,80,0.12); border-bottom:1px solid rgba(76,175,80,0.25); display:flex; align-items:center; gap:10px;">
                                <span style="font-size:1.05rem; font-weight:700; color:#fff;">{selected_indicator}</span>
                                <span style="font-size:0.72rem; font-weight:600; color:#4CAF50; background:rgba(76,175,80,0.15); padding:2px 10px; border-radius:10px;">{tip['tag']}</span>
                            </div>
                            <div style="display:grid; grid-template-columns:1fr 1.2fr 1.2fr; gap:0; padding:0;">
                                <div style="padding:12px 16px; border-right:1px solid rgba(255,255,255,0.06);">
                                    <div style="font-size:0.68rem; font-weight:600; color:#4CAF50; text-transform:uppercase; letter-spacing:0.5px; margin-bottom:6px;">{lbl_meaning}</div>
                                    <div style="font-size:0.82rem; color:#ccc; line-height:1.55;">{tip['meaning']}</div>
                                </div>
                                <div style="padding:12px 16px; border-right:1px solid rgba(255,255,255,0.06);">
                                    <div style="font-size:0.68rem; font-weight:600; color:#2196F3; text-transform:uppercase; letter-spacing:0.5px; margin-bottom:6px;">{lbl_perspective}</div>
                                    <div style="font-size:0.82rem; color:#ccc; line-height:1.55;">{tip['perspective']}</div>
                                </div>
                                <div style="padding:12px 16px;">
                                    <div style="font-size:0.68rem; font-weight:600; color:#FF9800; text-transform:uppercase; letter-spacing:0.5px; margin-bottom:6px;">{lbl_signal}</div>
                                    <div style="font-size:0.82rem; color:#ccc; line-height:1.55;">{tip['signal']}</div>
                                </div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

                else:
                    st.warning(T['mfa_no_trend'])

    st.divider()

    # ========================================
    # SECTION 3: DEEP DIVE TABS (4 Factors)
    # ========================================
    st.markdown(f"### {T['mfa_deep_dive']}")

    tab1, tab2, tab3, tab4 = st.tabs([
        f"{T['mfa_tab_growth']} ({scores['growth']})",
        f"{T['mfa_tab_liquidity']} ({scores['liquidity']})",
        f"{T['mfa_tab_valuation']} ({scores['valuation']})",
        f"{T['mfa_tab_external']} ({scores['external']})",
    ])

    # --- Tab 1: Growth ---
    with tab1:
        col_chart, col_text = st.columns([5, 5])
        with col_chart:
            c1, c2, c3 = st.columns(3)
            with c1:
                with st.container(border=True, height=240):
                    st.markdown(render_custom_metric("GDP Growth", f"{details['cn_gdp']}%", T['hint_target5'], "normal"), unsafe_allow_html=True)
            with c2:
                with st.container(border=True, height=240):
                    st.markdown(render_custom_metric("PMI (Manuf)", f"{details['cn_pmi']:.1f}", T['hint_expansion'] if details['cn_pmi']>50 else T['hint_contraction'], "normal" if details['cn_pmi']>50 else "inverse"), unsafe_allow_html=True)
            with c3:
                with st.container(border=True, height=240):
                    st.markdown(render_custom_metric("PPI (YoY)", f"{details['cn_ppi']}%", T['hint_recovery'] if details['cn_ppi']>-3 else T['hint_deflation'], "normal" if details['cn_ppi']>-3 else "inverse"), unsafe_allow_html=True)
        with col_text:
            signal_cls = get_signal_class(scores['growth'])
            with st.container(border=True, height=240):
                st.markdown(f"""
                <div style="height: 100%; overflow-y: auto; display: flex; flex-direction: column; justify-content: center;">
                <div class="logic-title" style="text-align: center;">{T['mfa_analysis_logic']}</div>
                <div class="logic-text">
                    <div class="logic-quote">{insights['growth']}</div>
                    <b>{T['mfa_output_signal']}</b>
                    <span class="signal-tag {signal_cls}">
                        {T['mfa_sig_strong'] if scores['growth']>60 else T['mfa_sig_stable'] if scores['growth']>40 else T['mfa_sig_weak']} ({scores['growth']}/100)
                    </span>
                </div>
                </div>
                """, unsafe_allow_html=True)

    # --- Tab 2: Liquidity ---
    with tab2:
        col_chart, col_text = st.columns([5, 5])
        with col_chart:
            c1, c2, c3 = st.columns(3)
            with c1:
                with st.container(border=True, height=240):
                    st.markdown(render_custom_metric("M1-M2 Spread", f"{details['m1_m2_spread']}%", T['hint_bull_signal'] if details['m1_m2_spread']>0 else T['hint_narrowing'] if details['m1_m2_spread']>-5 else T['hint_wide_gap'], "normal" if details['m1_m2_spread']>-3 else "inverse"), unsafe_allow_html=True)
            with c2:
                with st.container(border=True, height=240):
                    st.markdown(render_custom_metric("DR007", f"{details['dr007']}%", T['hint_policy18'], "normal" if details['dr007']<2.0 else "inverse"), unsafe_allow_html=True)
            with c3:
                with st.container(border=True, height=240):
                    st.markdown(render_custom_metric("M2-GDP Gap", f"{details['m2_gdp_gap']}%", T['hint_loose'] if details['m2_gdp_gap']>0 else T['hint_tight'], "normal" if details['m2_gdp_gap']>0 else "off"), unsafe_allow_html=True)
        with col_text:
            signal_cls = get_signal_class(scores['liquidity'])
            with st.container(border=True, height=240):
                st.markdown(f"""
                <div style="height: 100%; overflow-y: auto; display: flex; flex-direction: column; justify-content: center;">
                <div class="logic-title" style="text-align: center;">{T['mfa_analysis_logic']}</div>
                <div class="logic-text">
                    <div class="logic-quote">{insights['liquidity']}</div>
                    <b>{T['mfa_output_signal']}</b>
                    <span class="signal-tag {signal_cls}">
                        {T['mfa_sig_loose'] if scores['liquidity']>60 else T['mfa_sig_neutral'] if scores['liquidity']>40 else T['mfa_sig_tight']} ({scores['liquidity']}/100)
                    </span>
                </div>
                </div>
                """, unsafe_allow_html=True)

    # --- Tab 3: Valuation ---
    with tab3:
        col_chart, col_text = st.columns([5, 5])
        with col_chart:
            c1, c2, c3 = st.columns(3)
            with c1:
                with st.container(border=True, height=240):
                    st.markdown(render_custom_metric("ERP", f"{details['erp']:.1f}%", T['hint_high_value'] if details['erp']>3.5 else T['hint_fair_value'] if details['erp']>2.0 else T['hint_low_value'], "normal" if details['erp']>2.5 else "inverse"), unsafe_allow_html=True)
            with c2:
                with st.container(border=True, height=240):
                    st.markdown(render_custom_metric("All-A PE Pctl", f"{details['all_a_pe_pctl']*100:.0f}%", f"PE: {details['all_a_pe']:.1f}x", "normal" if details['all_a_pe_pctl']<0.5 else "inverse"), unsafe_allow_html=True)
            with c3:
                with st.container(border=True, height=240):
                    st.markdown(render_custom_metric("AH Premium", f"{details['ah_premium']:.0f}", T['hint_hk_cheap'] if details['ah_premium']>140 else T['hint_neutral'], "normal" if details['ah_premium']>130 else "off"), unsafe_allow_html=True)
        with col_text:
            signal_cls = get_signal_class(scores['valuation'])
            with st.container(border=True, height=240):
                st.markdown(f"""
                <div style="height: 100%; overflow-y: auto; display: flex; flex-direction: column; justify-content: center;">
                <div class="logic-title" style="text-align: center;">{T['mfa_analysis_logic']}</div>
                <div class="logic-text">
                    <div class="logic-quote">{insights['valuation']}</div>
                    <b>{T['mfa_output_signal']}</b>
                    <span class="signal-tag {signal_cls}">
                        {T['mfa_sig_undervalued'] if scores['valuation']>60 else T['mfa_sig_fair'] if scores['valuation']>40 else T['mfa_sig_overvalued']} ({scores['valuation']}/100)
                    </span>
                </div>
                </div>
                """, unsafe_allow_html=True)

    # --- Tab 4: External ---
    with tab4:
        col_chart, col_text = st.columns([5, 5])
        with col_chart:
            c1, c2, c3 = st.columns(3)
            with c1:
                with st.container(border=True, height=240):
                    st.markdown(render_custom_metric("US 10Y Yield", f"{details['us_10y_yield']}%", T['hint_risk_free'], "inverse"), unsafe_allow_html=True)
            with c2:
                with st.container(border=True, height=240):
                    st.markdown(render_custom_metric("USD/CNH", f"{details['usd_cnh']:.2f}", T['hint_depreciation'] if details['usd_cnh']>7.2 else T['hint_oscillation'], "inverse" if details['usd_cnh']>7.15 else "off"), unsafe_allow_html=True)
            with c3:
                with st.container(border=True, height=240):
                    st.markdown(render_custom_metric("VIX", f"{details['vix_index']:.1f}", T['hint_fear_gauge'], "inverse"), unsafe_allow_html=True)
        with col_text:
            signal_cls = get_signal_class(scores['external'])
            with st.container(border=True, height=240):
                st.markdown(f"""
                <div style="height: 100%; overflow-y: auto; display: flex; flex-direction: column; justify-content: center;">
                <div class="logic-title" style="text-align: center;">{T['mfa_analysis_logic']}</div>
                <div class="logic-text">
                    <div class="logic-quote">{insights['external']}</div>
                    <b>{T['mfa_output_signal']}</b>
                    <span class="signal-tag {signal_cls}">
                        {T['mfa_sig_tailwind'] if scores['external']>60 else T['mfa_sig_neutral'] if scores['external']>40 else T['mfa_sig_headwind']} ({scores['external']}/100)
                    </span>
                </div>
                </div>
                """, unsafe_allow_html=True)


# =====================================================
# PLACEHOLDER PAGES
# =====================================================
elif st.session_state['stock_analysis_page'] == 'stock_fund':
    if st.button(f"← {T['btn_back']}"):
        set_page('menu')
        st.rerun()
    st.divider()
    st.markdown(f"## {T['stock_ind_fund']}")
    st.info(T['under_construction'])

elif st.session_state['stock_analysis_page'] == 'sentiment':
    if st.button(f"← {T['btn_back']}"):
        set_page('menu')
        st.rerun()
    st.divider()
    st.markdown(f"## {T['stock_sentiment']}")
    st.info(T['under_construction'])
