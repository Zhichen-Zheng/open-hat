# coding:utf-8
import streamlit as st
import pandas as pd
import requests
import time
import plotly.graph_objects as go
from Core.engine import QuantEngine
from Core.data_provider import DataFactory
import os
import sys
import warnings
warnings.filterwarnings('ignore')

# --- Language & Translation Setup ---
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from navbar import render_top_nav
try:
    from translations import TRANSLATIONS
except ImportError:
    # Fallback if path issue
    TRANSLATIONS = {"en": {}, "zh": {}}

# --- Language & Translation Setup ---
if 'lang' in st.query_params:
    st.session_state['language'] = st.query_params['lang']
elif 'language' not in st.session_state:
    st.session_state['language'] = 'en'

T = TRANSLATIONS[st.session_state['language']]

# --- 接收全局状态路由 ---
current_code = st.session_state.get('global_stock_code', '600519')

# 配置
ST_CONFIG = {
    "page_title": f"{T.get('page_title', 'Tencent Quant')} - Dashboard",
    "mock_url": "http://localhost:8888/get_tick",
    "stock_code": current_code,
    "history_data": "../../Pt.1 Quant Assist/data/raw/yahoo_daily.csv"
}

# 指标解释库 (Rebuilt dynamically)
INDICATOR_INFO = {
    "Volume": {
         "def": T['ind_vol_def'],
         "how": T['ind_vol_how'],
         "pair": T['ind_vol_pair']
    },
    "MACD": {
        "def": T['ind_macd_def'],
        "how": T['ind_macd_how'],
        "pair": T['ind_macd_pair']
    },
    "KDJ": {
        "def": T['ind_kdj_def'],
        "how": T['ind_kdj_how'],
        "pair": T['ind_kdj_pair']
    },
    "RSI": {
        "def": T['ind_rsi_def'],
        "how": T['ind_rsi_how'],
        "pair": T['ind_rsi_pair']
    },
    "Bollinger Bands": {
        "def": T['ind_bb_def'],
        "how": T['ind_bb_how'],
        "pair": T['ind_bb_pair']
    },
    "CCI": {
        "def": T['ind_cci_def'],
        "how": T['ind_cci_how'],
        "pair": T['ind_cci_pair']
    },
    "WR": {
        "def": T['ind_wr_def'],
        "how": T['ind_wr_how'],
        "pair": T['ind_wr_pair']
    }
}

st.set_page_config(page_title=ST_CONFIG["page_title"], layout="wide", initial_sidebar_state="collapsed")

# 初始化引擎
engine = QuantEngine()

def fetch_realtime_data(url):
    try:
        response = requests.get(url, timeout=2)
        if response.status_code == 200:
            return response.json()
    except:
        return None
    return None

def load_history(stock_code):
    df = DataFactory.get_daily_bars(stock_code)
    # Ensure correct index and datetime formats as expected by the dashboard
    if not df.empty:
        df['date'] = pd.to_datetime(df['date'], errors='coerce')
        df = df.dropna(subset=['date'])
        for col in ['open', 'high', 'low', 'close', 'volume']:
            df[col] = pd.to_numeric(df[col], errors='coerce')
        df = df.dropna(subset=['close']).sort_values('date')
    return df


def resample_data(df, period_key):
    """
    根据选择的周期重采样数据
    """
    df = df.set_index('date')
    
    # Map translated keys back to logic keys if necessary, 
    # but simplest is to use index or specific values from the selector.
    # However, since the selector now uses translated strings, we need to map back.
    
    # Reverse mapping for period logic
    period_map = {
        T['dash_period_week']: 'W',
        T['dash_period_month']: 'M',
        T['dash_period_day']: 'D',
        T['dash_period_5d']: '5D',
        T['dash_period_intra']: 'Intra'
    }
    
    p_code = period_map.get(period_key, 'D')

    if p_code == 'W':
        # 降采样为周线 (锚点设为周五，避开 Plotly 的周末 rangebreaks 遮罩)
        logic = {'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum'}
        df_resampled = df.resample('W-FRI').agg(logic).dropna()
        df_resampled = df_resampled.reset_index()
    
    elif p_code == 'M':
         # 降采样为月线 (锚点设为 Business Month End，避开月末正好是周末的遮罩黑洞)
        logic = {'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum'}
        df_resampled = df.resample('BM').agg(logic).dropna()
        df_resampled = df_resampled.reset_index()
        
    elif p_code == 'D':
        # 保持原样
        df_resampled = df.reset_index()
        
    elif p_code == '5D':
        # 返回最近 5 条日线 (模拟短期视角)
        df_resampled = df.tail(5).reset_index()
        
    elif p_code == 'Intra':
        # 暂时返回最近 30 条日线来充当“细粒度”展示
        df_resampled = df.tail(30).reset_index()
        
    else:
        df_resampled = df.reset_index()
        
    return df_resampled

# --- Sidebar UI ---
render_top_nav()

st.sidebar.title(T['dash_settings'])
st.sidebar.markdown("---")

# --- 侧边栏输入状态双向绑定 ---
def on_monitor_stock_change():
    new_code = st.session_state['monitor_stock_input'].strip()
    if new_code:
        st.session_state['global_stock_code'] = new_code

if st.session_state.get('monitor_stock_input') != current_code:
    st.session_state['monitor_stock_input'] = current_code

st.sidebar.text_input(
    "Target Security",
    key="monitor_stock_input",
    help="Update global tracking target",
    on_change=on_monitor_stock_change
)

mode = st.sidebar.selectbox(T['dash_mode'], [T['dash_mode_realtime'], T['dash_mode_history']], key="monitor_mode")
# 只有在 Real-time 模式下才显示刷新率，但这其实主要影响顶部 Price 的刷新
refresh_rate = st.sidebar.slider(T['dash_refresh'], 1, 10, 3, key="monitor_refresh_rate")

st.sidebar.markdown("---")
st.sidebar.subheader(T['dash_indicators'])
st.sidebar.caption(T['dash_hover_help'])

selected_indicators = []
for ind, info in INDICATOR_INFO.items():
    # 构建 Tooltip 内容
    tooltip_text = f"**Def**: {info['def']}\n\n**Usage**: {info['how']}\n\n**Pair**: {info['pair']}"
    
    chk_key = f"monitor_check_{ind}"
    # 初始化跨页面记忆状态
    if chk_key not in st.session_state:
        st.session_state[chk_key] = True if ind in ["MACD", "Bollinger Bands", "Volume"] else False
        
    # 双向绑定，显式传入 key 避免生命周期锁死
    if st.sidebar.checkbox(ind, value=st.session_state[chk_key], key=chk_key, help=tooltip_text):
        selected_indicators.append(ind)

# Main Title
st.title(f"{ST_CONFIG['stock_code']}{T['dash_title_suffix']}")

# --- 绘图逻辑函数 (改为单图绘制) ---
def plot_single_chart(df, indicator, height=300):
    fig = go.Figure()

    # K-Line & Bollinger Bands (特殊处理，作为主图)
    if indicator == "Main":
        fig.add_trace(go.Candlestick(x=df['date'], open=df['open'], high=df['high'],
                                    low=df['low'], close=df['close'], name='K-Line'))
        
    elif indicator == "Volume":
        # 颜色逻辑：涨红跌绿
        colors = ['red' if row['close'] >= row['open'] else 'green' for index, row in df.iterrows()]
        fig.add_trace(go.Bar(x=df['date'], y=df['volume'], name='Volume', marker_color=colors))

    elif indicator == "MACD":
        fig.add_trace(go.Bar(x=df['date'], y=df['macd_hist'], name='MACD Hist', marker_color=df['macd_hist'].apply(lambda x: 'red' if x>0 else 'green')))
        fig.add_trace(go.Scatter(x=df['date'], y=df['macd'], name='DIF', line=dict(color='blue', width=1)))
        fig.add_trace(go.Scatter(x=df['date'], y=df['macd_signal'], name='DEA', line=dict(color='orange', width=1)))
    
    elif indicator == "KDJ":
        fig.add_trace(go.Scatter(x=df['date'], y=df['kdj_k'], name='K', line=dict(color='orange')))
        fig.add_trace(go.Scatter(x=df['date'], y=df['kdj_d'], name='D', line=dict(color='blue')))
        fig.add_trace(go.Scatter(x=df['date'], y=df['kdj_j'], name='J', line=dict(color='purple')))
        fig.add_hline(y=80, line_dash="dash", line_color="gray")
        fig.add_hline(y=20, line_dash="dash", line_color="gray")

    elif indicator == "RSI":
        fig.add_trace(go.Scatter(x=df['date'], y=df['rsi_6'], name='RSI(6)'))
        fig.add_trace(go.Scatter(x=df['date'], y=df['rsi_12'], name='RSI(12)', line=dict(dash='dot')))
        fig.add_hline(y=70, line_dash="dash", line_color="red")
        fig.add_hline(y=30, line_dash="dash", line_color="green")
        
    elif indicator == "CCI":
            fig.add_trace(go.Scatter(x=df['date'], y=df['cci_14'], name='CCI(14)'))
            fig.add_hline(y=100, line_dash="dash", line_color="red")
            fig.add_hline(y=-100, line_dash="dash", line_color="green")
            
    elif indicator == "WR":
            fig.add_trace(go.Scatter(x=df['date'], y=df['wr_10'], name='WR(10)'))
            fig.add_hline(y=-20, line_dash="dash", line_color="red")
            fig.add_hline(y=-80, line_dash="dash", line_color="green")

    # 修复：移除 undefined 标题
    # 将 title 设置为 None 或者空字符串
    # 同时设置 margin 把左上角空隙填补
    fig.update_layout(
        height=height, 
        showlegend=True, 
        xaxis_rangeslider_visible=False,
        margin=dict(l=0, r=0, t=20, b=0), # 顶部 margin 减小
        title=dict(text="") # 显式设置为空字符串，而不是 None，有时候 None 会导致默认行为
    )
    # 隐藏周末
    fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])])
        
    return fig

# --- 辅助函数：渲染带周期选择器的图表块 ---
def render_chart_block(key_prefix, indicator_name, base_df, default_period=None):
    """
    渲染一行：左边是图表 (0.85)，右边是周期选择器 (0.15)
    """
    if default_period is None:
        default_period = T['dash_period_day']

    col_chart, col_ctrl = st.columns([0.85, 0.15])
    
    with col_ctrl:
        st.write(f"**{indicator_name}**") # 在选择器上方显示指标名，作为小标题
        # 独立的周期选择器
        period = st.radio(
            T['dash_period_selector'],
            (T['dash_period_intra'], T['dash_period_5d'], T['dash_period_day'], T['dash_period_week'], T['dash_period_month']),
            index=2, # Default to Daily (index 2)
            key=f"{key_prefix}_period_{st.session_state['language']}",
            label_visibility="collapsed" # 隐藏 label
        )
    
    # 根据该图表的独立周期计算数据
    resampled_df = resample_data(base_df, period)
    
    # 动态计算指标
    full_df = engine.compute_indicators(resampled_df)
    
    # 截取数据
    display_limit = 100
    if period == T['dash_period_5d']:
        display_limit = 5
    display_df = full_df.tail(display_limit)
    
    with col_chart:
        # 如果是主图 (Main)，需要把 BB 画上去
        if indicator_name == "Main":
            fig = plot_single_chart(display_df, "Main", height=400)
            # 叠加 BB
            if "Bollinger Bands" in selected_indicators:
                fig.add_trace(go.Scatter(x=display_df['date'], y=display_df['bb_upper'], line=dict(color='rgba(173, 216, 230, 0.5)'), name='BB Upper'))
                fig.add_trace(go.Scatter(x=display_df['date'], y=display_df['bb_lower'], line=dict(color='rgba(173, 216, 230, 0.5)'), name='BB Lower'))
            fig.update_layout(title=dict(text=""))
        else:
            fig = plot_single_chart(display_df, indicator_name, height=250)
            fig.update_layout(title=dict(text=""))
            
        st.plotly_chart(fig, use_container_width=True, key=f"{key_prefix}_chart") 

# --- 新的无闪烁自动刷新逻辑 ---
# 使用 st.fragment 实现局部刷新 (Streamlit >= 1.37)
@st.fragment(run_every=3) # 每3秒自动运行此函数，且只更新此函数内的 UI！
def show_realtime_metrics():
    # 获取实时数据
    tick = fetch_realtime_data(ST_CONFIG["mock_url"])
    
    if tick:
        col_metrics = st.columns(4)
        col_metrics[0].metric(T['dash_price'], f"{tick['lastPrice']}", f"{round((tick['lastPrice']-300)/300*100, 2)}%")
        col_metrics[1].metric(T['dash_vol'], f"{tick['volume']}")
        col_metrics[2].caption(f"{T['dash_update']}{tick['time'].split(' ')[1]}")
    else:
        pass # Temporarily hide the 'Connecting to Data Bridge...' error box

if mode == T['dash_mode_realtime']:
    # 1. 顶部 Metrics (使用 fragment 独立刷新)
    show_realtime_metrics()

    st.markdown("---")

    # 2. 下方图表区域 (保持静态，除非手动交互)
    # 加载历史数据 (仅加载一次, 绑定 stock_code 作为缓存判定)
    hist_key = f"hist_df_{current_code}"
    if hist_key not in st.session_state:
        # Clear old session states when target changes to save memory
        keys_to_delete = [k for k in st.session_state.keys() if k.startswith('hist_df_')]
        for k in keys_to_delete:
            del st.session_state[k]
        st.session_state[hist_key] = load_history(current_code)
        
    hist_df = st.session_state[hist_key]
    
    if hist_df.empty or len(hist_df) < 30:
        st.warning(f"⚠️ data is insufficient for {current_code}. Please use the side panel to search for another ticker.")
    else:
        # 渲染图表
        render_chart_block("rt_main", "Main", hist_df)
        
        sub_indicators = [i for i in selected_indicators if i not in ["Bollinger Bands"]]
        for ind in sub_indicators:
            render_chart_block(f"rt_{ind}", ind, hist_df)

    # 移除 st.rerun()，因为有了 @st.fragment，metrics 会自己动，图表则保持静止。

elif mode == T['dash_mode_history']:
    hist_df = load_history(current_code)
    if hist_df.empty or len(hist_df) < 30:
        st.warning(f"⚠️ data is insufficient for {current_code}. Please use the side panel to search for another ticker.")
    else:
        # 1. Main Chart
        render_chart_block("hist_main", "Main", hist_df)
        
        # 2. Sub Charts
        sub_indicators = [i for i in selected_indicators if i not in ["Bollinger Bands"]]
        for ind in sub_indicators:
            render_chart_block(f"hist_{ind}", ind, hist_df)
        
        # Signal Log (Global)
        st.write(f"### {T['dash_signal_log']}")
        full_df = engine.compute_indicators(hist_df)
        full_df = engine.generate_signals(full_df)
        mask = (full_df['date'] >= '2026-01-01') & (full_df['date'] <= '2026-02-01')
        
        display_cols = ['date', 'close', 'signal', 'reason']
        # Rename columns for display
        df_show = full_df[mask][display_cols].tail(20)
        
        if st.session_state['language'] == 'zh':
            df_show = df_show.rename(columns={
                'date': T['dash_col_date'],
                'close': T['dash_col_close'],
                'signal': T['dash_col_signal'],
                'reason': T['dash_col_detail']
            })
            
        st.dataframe(df_show, use_container_width=True, hide_index=True)
