import streamlit as st
from translations import TRANSLATIONS

# --- Page Config ---
st.set_page_config(
    page_title="Open-hat - Trading Strategy Engine",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# 确保全局语言状态可用
if 'lang' in st.query_params:
    st.session_state['language'] = st.query_params['lang']
elif 'language' not in st.session_state:
    st.session_state['language'] = 'en'

T = TRANSLATIONS[st.session_state['language']]

def update_lang():
    new_lang = 'en' if st.session_state['lang_radio'] == "English" else 'zh'
    st.session_state['language'] = new_lang
    st.query_params['lang'] = new_lang

lang_choice = st.radio(
    "Language",
    ["English", "中文"],
    index=0 if st.session_state.get('language', 'en') == 'en' else 1,
    label_visibility="collapsed",
    horizontal=True,
    key="lang_radio",
    on_change=update_lang
)

# 强行隐去顶部导航，保持极致简洁，注入高级 CSS 质感
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;800&display=swap');

    /* Global Styles & Vibe */
    .stApp {
        background: radial-gradient(circle at center, #1a1f2c 0%, #0e1117 100%);
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, Arial, sans-serif;
    }
    #MainMenu {visibility: hidden;}
    header {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* 强行接管语言切换按钮，钉在浏览器真实右上角 */
    div[data-testid="stRadio"] {
        position: fixed !important;
        top: 1.5rem !important;
        right: 2.5rem !important;
        z-index: 99999 !important;
    }
    
    /* 搜索框强力居中美化 (The Search Bar Anatomy) */
    div[data-baseweb="input"] {
        background-color: rgba(255, 255, 255, 0.03) !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 50px !important;
        padding: 0.5rem 1rem !important;
        transition: all 0.3s ease !important;
    }
    
    div[data-baseweb="input"]:focus-within {
        border-color: #a0aec0 !important;
        box-shadow: 0 0 10px rgba(255, 255, 255, 0.1) !important;
        background-color: rgba(255, 255, 255, 0.08) !important;
    }

    div[data-baseweb="input"] input {
        text-align: center !important;
        font-size: 1.3rem !important;
        font-weight: 400 !important;
        letter-spacing: 1px !important;
        color: #e2e8f0 !important;
        background: transparent !important;
    }
    
    div[data-baseweb="input"] input::placeholder {
        color: #4a5568 !important;
        font-size: 14px !important;
    }
</style>
""", unsafe_allow_html=True)

# 把内容推到屏幕视觉中心
st.markdown("<br><br><br><br><br>", unsafe_allow_html=True)

# 大标题 (纯白品牌名)
st.markdown(
    "<h1 style='text-align: center; font-size: 3.8rem; font-weight: 800; font-family: \"Inter\", sans-serif; "
    "color: #ffffff; margin-bottom: 0; padding-bottom: 5px;'>Open-hat</h1>", 
    unsafe_allow_html=True
)
st.markdown(
    f"<div style='text-align: center; font-size: 1.1rem; color: #888888; font-weight: 400; margin-bottom: 4rem; font-family: \"Inter\", sans-serif;'>"
    f"{T['home_subtitle']}</div>", 
    unsafe_allow_html=True
)

# 搜索框居中
col1, col2, col3 = st.columns([1, 2, 1])

with col2:
    current_code = st.session_state.get('global_stock_code', '')
    if current_code:
        target_label = "Current Target" if st.session_state['language'] == 'en' else "当前追踪"
        clear_text = "Clear Selection" if st.session_state['language'] == 'en' else "重置选择"
        
        def clear_stock():
            st.session_state.pop('global_stock_code', None)

        st.markdown(f"<div style='text-align: center; color: #a0aec0; margin-bottom: 1rem;'>{target_label}: <strong>{current_code}</strong></div>", unsafe_allow_html=True)
        col_clear1, col_clear2, col_clear3 = st.columns([1, 2, 1])
        with col_clear2:
            st.button(clear_text, use_container_width=True, on_click=clear_stock)
        st.markdown("<br>", unsafe_allow_html=True)

    placeholder_text = "Enter ticker (e.g. 600519)" if st.session_state['language'] == 'en' else "输入代码回车 (如 600519)"
    stock_code = st.text_input(
        "标的搜索 (Search Security)",
        placeholder=placeholder_text,
        label_visibility="collapsed",
        key="search_input"
    )
    
    if stock_code and stock_code.strip() != current_code:
        st.session_state['global_stock_code'] = stock_code.strip()
        st.switch_page("pages/4_个股分析报告.py")

# 底部说明文案
st.markdown("<br><br><br><br>", unsafe_allow_html=True)
st.markdown(
    "<div style='text-align: center; font-size: 0.85rem; color: #555; letter-spacing: 1px;'>Press <strong>Enter</strong> to launch deep analysis</div>", 
    unsafe_allow_html=True
)
