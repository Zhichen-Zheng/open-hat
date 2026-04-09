import streamlit as st
import os
import sys

# Ensure translations can be imported
sys.path.append(os.path.dirname(__file__))

try:
    from translations import TRANSLATIONS
except ImportError:
    TRANSLATIONS = {"en": {}, "zh": {}}

def render_top_nav():
    """
    Renders the top navigation bar.
    Must be called on every page.
    """
    # Get current language
    lang = st.session_state.get('language', 'en')
    T = TRANSLATIONS.get(lang, TRANSLATIONS['en'])

    # CSS to style the navigation bar specifically
    st.markdown("""
        <style>
        /* Hide sidebar completely */
        [data-testid="stSidebar"] {
            display: none;
        }
        [data-testid="stSidebarCollapsedControl"] {
            display: none;
        }
        
        /* Top Nav Styling */
        div[data-testid="stHorizontalBlock"] > div[data-testid="column"] {
            text-align: left; /* Align links to left */
        }
        
        /* Add some padding to the top nav container */
        .nav-container {
            margin-bottom: 2rem;
            border-bottom: 1px solid rgba(255,255,255,0.1);
            padding-bottom: 1rem;
        }
        </style>
    """, unsafe_allow_html=True)

    with st.container():
        # Use more space for columns to allow full text display
        col1, col2, col3, col4, _ = st.columns([0.15, 0.15, 0.15, 0.15, 0.4])
        
        with col1:
            st.page_link("Home.py", label=T.get('home_title', 'Home'))
        
        with col2:
            st.page_link("pages/2_监控面板.py", label=T.get('card_monitor_title', 'Monitor'))
            
        with col3:
            st.page_link("pages/3_交易分析报告.py", label=T.get('report_trading_title', 'Trading'))
            
        with col4:
            st.page_link("pages/4_个股分析报告.py", label=T.get('report_stock_title', 'Stock'))
            
        st.markdown("<div class='nav-container'></div>", unsafe_allow_html=True)
