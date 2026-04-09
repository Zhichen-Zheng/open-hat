import streamlit as st
import time
from translations import TRANSLATIONS
from navbar import render_top_nav

# --- Language Setup ---
if 'language' not in st.session_state:
    st.session_state['language'] = 'en'

def set_language():
    # Callback not strictly necessary if we use key directly, 
    # but good for explicit action if needed.
    pass

# --- Page Config ---
st.set_page_config(
    page_title=TRANSLATIONS[st.session_state['language']]['page_title'],
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- Top Nav ---
render_top_nav()

# --- Language Switcher (Top Right or Sidebar) ---
# Putting it in sidebar as it persists better across pages in Streamlit 
# and is a standard place for app-wide settings.
# But for "on the homepage" request, I'll put a prominent toggle here too.

col_lang_spacer, col_lang = st.columns([0.85, 0.15])
with col_lang:
    lang_choice = st.radio(
        "Language",
        ["English", "中文"],
        index=0 if st.session_state['language'] == 'en' else 1,
        label_visibility="collapsed",
        horizontal=True,
        key="lang_radio"
    )
    
    # Update state based on selection
    new_lang = 'en' if lang_choice == "English" else 'zh'
    if new_lang != st.session_state['language']:
        st.session_state['language'] = new_lang
        st.rerun()

# Shortcut to current lang dict
T = TRANSLATIONS[st.session_state['language']]

# --- Custom CSS for Professional UI ---
st.markdown("""
<style>
    /* Global Styles */
    .stApp {
        background-color: #0e1117; /* Streamlit Dark Default */
        font-family: 'SF Pro Display', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
    }
    
    /* Hide Streamlit Default Elements */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Hero Section Animation */
    @keyframes fadeInUp {
        from {
            opacity: 0;
            transform: translate3d(0, 40px, 0);
        }
        to {
            opacity: 1;
            transform: translate3d(0, 0, 0);
        }
    }
    
    .hero-container {
        padding: 4rem 2rem;
        text-align: center;
        animation: fadeInUp 1.2s ease-out;
    }
    
    .hero-title {
        font-size: 4.5rem;
        font-weight: 700;
        background: linear-gradient(120deg, #ffffff 0%, #a0a0a0 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 1rem;
        letter-spacing: -1px;
    }
    
    .hero-subtitle {
        font-size: 1.5rem;
        color: #888;
        font-weight: 300;
        margin-bottom: 3rem;
    }
    
    /* Card Grid System */
    .grid-container {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 2rem;
        padding: 2rem;
        max-width: 1200px;
        margin: 0 auto;
        animation: fadeInUp 1.5s ease-out; /* Slightly delayed */
    }
    
    .feature-card {
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 16px;
        padding: 2rem;
        transition: all 0.3s ease;
        cursor: pointer;
        position: relative;
        overflow: hidden;
        height: 320px; /* Fixed height for alignment */
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }
    
    .feature-card:hover {
        transform: translateY(-5px);
        background: rgba(255, 255, 255, 0.08);
        border-color: rgba(255, 255, 255, 0.3);
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
    }
    
    .card-title {
        font-size: 1.5rem;
        font-weight: 600;
        margin-bottom: 1rem;
        color: #fff;
    }
    
    .card-desc {
        font-size: 1.1rem;
        color: #aaa;
        line-height: 1.6;
    }
    
    /* Status Indicator */
    .status-badge {
        display: inline-block;
        padding: 0.35em 0.8em;
        font-size: 0.85em;
        font-weight: 700;
        line-height: 1;
        text-align: center;
        white-space: nowrap;
        vertical-align: baseline;
        border-radius: 0.25rem;
        margin-top: 15px;
    }
    
    .status-live {
        background-color: rgba(76, 175, 80, 0.2);
        color: #4CAF50;
        border: 1px solid #4CAF50;
    }
    
    .status-dev {
        background-color: rgba(255, 193, 7, 0.2);
        color: #FFC107;
        border: 1px solid #FFC107;
    }

</style>
""", unsafe_allow_html=True)

# --- Hero Section ---
st.markdown(f"""
    <div class="hero-container">
        <div class="hero-title">{T['home_title']}</div>
        <div class="hero-subtitle">{T['home_subtitle']}</div>
    </div>
""", unsafe_allow_html=True)

# --- Navigation Cards ---
col1, col2, col3 = st.columns(3)

with col1:
    st.markdown(f"""
    <a href="监控面板" target="_self" style="text-decoration: none;">
        <div class="feature-card">
            <div class="card-title">{T['card_monitor_title']}</div>
            <div class="card-desc">
                {T['card_monitor_desc']}
            </div>
            <div class="status-badge status-live">{T['status_live']}</div>
        </div>
    </a>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <a href="交易分析报告" target="_self" style="text-decoration: none;">
        <div class="feature-card">
            <div class="card-title">{T['card_trading_title']}</div>
            <div class="card-desc">
                {T['card_trading_desc']}
            </div>
            <div class="status-badge status-dev">{T['status_dev']}</div>
        </div>
    </a>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <a href="个股分析报告" target="_self" style="text-decoration: none;">
        <div class="feature-card">
            <div class="card-title">{T['card_stock_title']}</div>
            <div class="card-desc">
                 {T['card_stock_desc']}
            </div>
            <div class="status-badge status-dev">{T['status_dev']}</div>
        </div>
    </a>
    """, unsafe_allow_html=True)

# --- Divider ---
st.markdown("<br><hr style='border: 0; height: 1px; background-image: linear-gradient(to right, rgba(255, 255, 255, 0), rgba(255, 255, 255, 0.2), rgba(255, 255, 255, 0));'>", unsafe_allow_html=True)

# --- Footer Info ---
st.markdown(f"""
<div style="text-align: center; color: #555; font-size: 0.8rem; margin-top: 2rem;">
    {T['system_status']} <span style="color: #4CAF50">● {T['online']}</span> &nbsp;|&nbsp; {T['data_source']} &nbsp;|&nbsp; {T['latency']}
</div>
""", unsafe_allow_html=True)

# --- Sidebar Cleanup ---
