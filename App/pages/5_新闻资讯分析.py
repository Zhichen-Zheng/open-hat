# coding:utf-8
import streamlit as st
import sys
import os

# 导入业务层
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from navbar import render_top_nav

# ==========================================
# 职责定义：LLM 驱动的舆情监控与新闻摘要。
# 预期功能：抓取个股及行业维度的实时资讯，并利用 LLM 执行舆情情感分析、降噪与结构化摘要。
# ==========================================

def main():
    st.set_page_config(page_title="5. 新闻资讯分析", layout="wide", initial_sidebar_state="collapsed")
    render_top_nav()

    st.title("📰 新闻资讯分析 (News & Sentiment)")
    st.info("🚧 模块火热开发中：基于 LLM 的舆情监控与结构化新闻摘要即将上线。")
    st.caption("Under Development: LLM-driven sentiment monitoring and noise-reduction summaries.")

if __name__ == "__main__":
    main()
