# coding:utf-8
import streamlit as st
import pandas as pd
import sys
import os

# 导入业务层
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from Core.data_manager import StockDataManager
from Core.stock_analyzer import StockFundamentalAnalyzer
from navbar import render_top_nav
from translations import TRANSLATIONS

# 动态语言读取：每次渲染都即时读取 session_state，确保切换语言后立即生效
def get_T():
    lang = st.session_state.get('language', 'en')
    return TRANSLATIONS[lang]

# 页面配置 (页面标题使用当前语言)
st.set_page_config(page_title=get_T()['fa_page_title'], layout="wide", initial_sidebar_state="collapsed")
# 语言初始化
if 'lang' in st.query_params:
    st.session_state['language'] = st.query_params['lang']
elif 'language' not in st.session_state:
    st.session_state['language'] = 'en'

# ==========================================
# 0. UI Visual Optimization (Bloomberg & React-bits Style)
# ==========================================
def inject_bloomberg_css():
    st.markdown("""
        <style>
        /* 极致空间压缩 */
        .block-container{padding-top:1.5rem!important;padding-bottom:1rem!important;padding-left:2rem!important;padding-right:2rem!important;max-width:95%!important;}
        /* 隐藏流俗标记 */
        #MainMenu{visibility:hidden;}header{visibility:hidden;}footer{visibility:hidden;}

        /* ═══ 杜邦证据链卡片 (全局提权注入，防 Markdown 过滤) ═══ */
        .evidence-row{display:flex!important;align-items:center!important;background-color:#15171B;border:1px solid #2D3748;border-radius:6px;margin-bottom:12px;padding:16px 24px;transition:background-color .2s,border-color .2s;border-left:4px solid transparent;}
        .evidence-row:hover{background-color:#1A202C;border-color:#4A5568;}
        .status-excellent{border-left-color:#48BB78!important;}
        .status-warning{border-left-color:#ECC94B!important;}
        .status-danger{border-left-color:#F56565!important;}
        .val-excellent{color:#48BB78;}
        .val-warning{color:#ECC94B;}
        .val-danger{color:#F56565;}
        .evidence-left{flex:0 0 280px!important;padding-right:20px;border-right:1px solid rgba(255,255,255,.05);}
        .evidence-right{flex:1!important;padding-left:40px;}
        .metric-name{font-size:13px;color:#A0AEC0;margin-bottom:6px;font-weight:600;text-transform:uppercase;letter-spacing:.5px;}
        .metric-value-container{display:flex;align-items:baseline;gap:12px;}
        .metric-val{font-size:26px;font-weight:700;}
        .z-tag{font-size:11px;padding:2px 6px;border-radius:4px;background-color:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.08);color:#CBD5E0;font-family:monospace;}
        .insight-msg{color:#E2E8F0;font-size:14px;line-height:1.6;margin-bottom:8px;font-weight:400;}
        .insight-meta{font-size:12px;color:#718096;margin-bottom:4px;}
        .insight-formula{font-size:11px;color:#4A5568;font-family:monospace;}

        /* ═══ F-Score 九宫格 (全局提权注入) ═══ */
        .fscore-grid{display:grid!important;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:8px;}
        .fscore-card{background:#15171B;border:1px solid #2D3748;border-radius:6px;padding:16px 18px;transition:border-color .2s,background .2s;}
        .fscore-card:hover{background:#1A202C;border-color:#4A5568;}
        .fscore-card.pass{background:#0d2b1a;border-color:#276749;}
        .fscore-card.pass:hover{background:#133a22;border-color:#48BB78;}
        .fscore-card.fail{background:#1a0d0d;border-color:#742A2A;}
        .fscore-card.fail:hover{background:#2d1010;border-color:#F56565;}
        .fscore-status{font-size:22px;margin-bottom:8px;}
        .fscore-name{font-size:13px;font-weight:700;color:#E2E8F0;margin-bottom:4px;}
        .fscore-cat{font-size:10px;color:#4A5568;text-transform:uppercase;letter-spacing:.5px;margin-bottom:8px;}
        .fscore-desc{font-size:12px;color:#718096;line-height:1.5;}
        </style>
    """, unsafe_allow_html=True)

# ==========================================
# 1. 数据流管道对接 (Data Pipeline Wiring)
# ==========================================
def fetch_and_analyze(stock_code: str, strictness: float):
    dm = StockDataManager()
    analyzer = StockFundamentalAnalyzer()
    
    # 1. 抓取基本面宽表
    df_history = dm.get_financial_reports(stock_code)
    if df_history is None or df_history.empty:
        return None, None, None, None, None
        
    # 2. 行业基准统计（未来由市场网关替换）
    # 完全剥离前端手写的篡改逻辑，交由底层统一透传管理
    industry_stats = dm.get_industry_benchmark(stock_code, strictness_factor=strictness)
    
    # 3. 运行杜邦引擎
    report = analyzer.run_dupont_analysis(df_history, industry_stats)

    # 4. 运行 F-Score 防守引擎
    fscore = analyzer.run_fscore_analysis(df_history)
    
    last_update = df_history['report_date'].iloc[0] if 'report_date' in df_history.columns else "N/A"
    meta_info = {"last_update": last_update, "sample_size": len(df_history)}
    
    return df_history, report, industry_stats, meta_info, fscore

# ==========================================
# 2. 局部白盒渲染函数 (Render Dupont Breakdown)
# ==========================================
DUPONT_MSG_EN = {
    "现金净流入大于核心净利，主业造血极强，无账面富贵风险。": "Cash net inflow exceeds core net profit. Strong business cash generation, low accounting risk.",
    "现金流及格，但可能存在一定的应收款项滞库现象。": "Cash flow is acceptable, but there may be slightly delayed receivables.",
    "高危警告：严重缺乏现金支撑，账面利润面临暴雷风险！": "High Risk: Severe lack of cash support. Significant risk of paper profit collapse!",
    "税负压力低，可能正享受高新企业税收优惠。": "Low tax burden. May be enjoying high-tech enterprise tax benefits.",
    "正常企业标准税负水平 (约15%-25%)。": "Normal corporate standard tax burden (around 15%-25%).",
    "税负压力极大，大幅吞噬了业务利润。": "Extremely high tax burden, significantly eroding operating profits.",
    "利息支出可忽略不计，财务结构极度稳健。": "Negligible interest expense, extremely robust financial structure.",
    "背负一定的债务杠杆，利息支出处于可控范围。": "Carries some debt leverage, but interest expense is manageable.",
    "被债务利息严重拖垮，大半利润都在“给银行打工”。": "Severely dragged down by debt interest; most profits go to banks.",
    "盈利能力领先行业均值达1个标准差(前16%)，拥有极深护城河。": "Profitability leads industry mean by 1+ std dev. Deep moat.",
    "盈利能力围绕行业中枢波动，符合均值回归预期。": "Profitability fluctuates around industry average. In line with expectations.",
    "大幅落后行业平均盈利水平，产品可能陷入恶性价格战。": "Significantly lags behind industry average profitability. Possible price war.",
    "运营极其高效，资产周转率超越行业一众对手。": "Highly efficient operations. Asset turnover outperforms industry peers.",
    "运营效率中规中矩，符合行业常态。": "Average operational efficiency, in line with industry norms.",
    "资产极其沉重且低效，面临产能过剩或库存积压。": "Assets are heavy and inefficient. Facing overcapacity or inventory backlog.",
    "行业逆风区：杠杆疯狂高企，财务风险处于危险边缘。": "Industry Headwind: Leverage is dangerously high. Financial risk is critical.",
    "合理利用杠杆撬动收益。": "Reasonable use of leverage to boost returns.",
    "靠着极低甚至零杠杆傲视群雄，资产极其纯粹。": "Dominates peers with extremely low or zero leverage. Clean balance sheet."
}

def render_executive_summary(report, meta_info):
    T = get_T()
    lang = st.session_state.get('language', 'en')
    st.markdown(f"## {T['fa_exec_title']}")
    st.caption(f"{T['fa_data_as_of']}`{meta_info['last_update']}` | {T['fa_sample_size']}`{meta_info['sample_size']}`")
    
    col_metric, col_text = st.columns([1.5, 3.5])
    diags = report.get('diagnostics', {})
    
    # 提炼所有的黄/红警告 (完全抛弃 Emoji)
    warnings = []
    for k, v in diags.items():
        if v.get('alert') in ['🔴', '🟡']:
            if lang == 'en':
                severity = "[Critical Risk]" if v.get('alert') == '🔴' else "[Marginal Warning]"
                raw_name = v.get('name', '')
                disp_name = raw_name.split('(')[1].replace(')', '').strip() if '(' in raw_name else raw_name
                disp_msg = DUPONT_MSG_EN.get(v.get('message', ''), v.get('message', ''))
            else:
                severity = "【严峻负向】" if v.get('alert') == '🔴' else "【边际警告】"
                disp_name = v.get('name', '').split(' (')[0]
                disp_msg = v.get('message', '')
            warnings.append(f"> **{severity} {disp_name}**: {disp_msg}")
            
    with col_metric:
        om_node = diags.get('operating_margin', {})
        om_val = om_node.get('raw_value', 0) * 100
        z_str = f"Z: {om_node.get('z_score', 0.0):+.2f}"
        
        om_title = "Core Operating Margin" if lang == 'en' else "核心营业利润率 (Operating Margin)"

        st.markdown(f"""
        <div style="background:#15171B; border:1px solid #2D3748; border-radius:6px; padding:20px; transition: border-color 0.2s ease; margin-top:16px; min-height:160px; display:flex; flex-direction:column; justify-content:center;">
            <div style="color:#A0AEC0; font-size:13px; font-weight:600; text-transform:uppercase; margin-bottom:12px;">{om_title}</div>
            <div style="display:flex; align-items:baseline; gap:12px;">
                <div style="font-size:36px; font-weight:700; color:#E2E8F0;">{om_val:.1f}%</div>
                <div style="font-size:11px; background:rgba(255,255,255,0.05); padding:3px 8px; border-radius:4px; color:#CBD5E0; font-family:monospace; border:1px solid rgba(255,255,255,0.1);">{z_str}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
    with col_text:
        if not warnings:
            st.markdown(f"<span style='color:#48BB78; font-weight:600; font-size:15px;'>[PASS] No critical risks detected. Five-step fundamentals operating efficiently.</span>"
                        if st.session_state['language'] == 'en' else
                        "<span style='color:#48BB78; font-weight:600; font-size:15px;'>[评估通过] 暂无严峻风险，五步法各项核心脉络运转高效，基本面极其强健。</span>",
                        unsafe_allow_html=True)
        else:
            st.markdown("\n\n".join(warnings))


def render_whitebox_evidence(report, industry_stats, df_history):
    T = get_T()
    st.markdown("<div style='margin-top:2rem;'></div>", unsafe_allow_html=True)
    st.markdown(f"## {T['fa_evidence_title']}")
    
    # 明确标注伪造数据
    mock_note = "(*Note: Industry benchmarks are demo fixed thresholds)" if st.session_state.get('language', 'en') == 'en' else "(*注：当前行业基准为 Demo 固定阈值)"
    st.markdown(f"<div style='font-size: 0.8rem; color: #718096; margin-top: -10px; margin-bottom: 20px;'>{mock_note}</div>", unsafe_allow_html=True)

    diags = report.get('diagnostics', {})
    alert_map = {'🟢': 'excellent', '🟡': 'warning', '🔴': 'danger'}
    inverse_metrics = ['equity_multiplier', 'tax_burden', 'interest_burden']

    html_rows = []
    for key, node in diags.items():
        base_status = alert_map.get(node.get('alert', ''), 'warning')
        if key in inverse_metrics:
            status_cls = {'excellent': 'danger', 'danger': 'excellent'}.get(base_status, 'warning')
        else:
            status_cls = base_status

        z_raw = node.get('z_score')
        z_str = f"Z: {z_raw:+.2f}" if z_raw is not None else "ABS_VAL"
        raw_val = node.get('raw_value', 0)
        formatted_val = f"{raw_val:.2f}"

        if z_raw is not None:
            p50 = industry_stats.get(f"{key}_p50", "--")
            p75 = industry_stats.get(f"{key}_p75", "--")
            meta_str = T['fa_industry_dist'].format(val=formatted_val, p50=p50, p75=p75)
        else:
            meta_str = T['fa_abs_ruler']

        raw_msg = node.get('message', '')
        raw_name = node.get('name', '')
        lang = st.session_state.get('language', 'en')

        if lang == 'en':
            msg = DUPONT_MSG_EN.get(raw_msg, raw_msg)
            clean_name = raw_name.split('(')[1].replace(')', '').strip() if '(' in raw_name else raw_name
        else:
            msg = raw_msg
            clean_name = raw_name.split(' (')[0]

        # 关键修复: 所有 HTML 全部压缩为单行，彻底阻断 Markdown 解析器插入 <p> 标签
        row = (f'<div class="evidence-row status-{status_cls}">'
               f'<div class="evidence-left">'
               f'<div class="metric-name">{clean_name}</div>'
               f'<div class="metric-value-container">'
               f'<div class="metric-val val-{status_cls}">{formatted_val}</div>'
               f'<div class="z-tag">{z_str}</div>'
               f'</div></div>'
               f'<div class="evidence-right">'
               f'<div class="insight-msg">{msg}</div>'
               f'<div class="insight-meta">{meta_str}</div>'
               f'<div class="insight-formula">EXPR: &lt;{key}&gt;</div>'
               f'</div></div>')
        html_rows.append(row)

    # 一次性渲染，无任何空行，Markdown 解析器无处插脚
    st.markdown("".join(html_rows), unsafe_allow_html=True)

# ==========================================
# 3. F-Score 防守专属渲染函数
# ==========================================
SIGNAL_META_KEYS = {
    "strong_buy":       ("fa_signal_strong", "#48BB78", "#0d2b1a"),
    "neutral":          ("fa_signal_neutral", "#ECC94B", "#2b2400"),
    "risk":             ("fa_signal_risk",    "#F56565", "#2b0d0d"),
    "data_unavailable": ("fa_signal_nodata",  "#718096", "#1a1a1a"),
}

CATEGORY_KEYS = {
    "Profitability":              "fa_cat_profitability",
    "Leverage_Liquidity_Source":  "fa_cat_leverage",
    "Operating_Efficiency":       "fa_cat_efficiency",
}

def render_fscore_tab(fscore: dict):
    T = get_T()
    if not fscore or fscore.get('signal') == 'data_unavailable':
        st.warning("F-Score " + ("data insufficient, need at least 2 reporting periods." if st.session_state['language'] == 'en' else "数据不足，需至少两个报告期的历史财报。"))
        return

    total    = fscore['total_score']
    signal   = fscore.get('signal', 'neutral')
    details  = fscore.get('details', {})
    has_prev = fscore.get('has_prev_period', False)

    t_key, color, bg = SIGNAL_META_KEYS.get(signal, SIGNAL_META_KEYS['neutral'])
    label = T[t_key]

    warn_html = (f'<div style="color:#718096;font-size:12px;margin-top:6px;">{T["fa_fscore_warn_prev"]}</div>'
                 if not has_prev else '')
    header = (f'<div style="background:{bg};border:2px solid {color};border-radius:8px;padding:24px 32px;margin-bottom:24px;display:flex;align-items:center;gap:32px;">'
              f'<div style="font-size:64px;font-weight:900;color:{color};">{total}<span style="font-size:28px;color:#718096;"> / 9</span></div>'
              f'<div><div style="color:{color};font-size:18px;font-weight:700;margin-bottom:4px;">Piotroski F-Score</div>'
              f'<div style="color:#A0AEC0;font-size:14px;">{label}</div>{warn_html}</div></div>')
    st.markdown(header, unsafe_allow_html=True)

    # F-Score CSS 已在 inject_bloomberg_css() 全局注入，此处不再重复

    # ── 构建九宫格 HTML (全部单行压缩，无 Emoji，用色彩标签代替) ──
    # CSS for PASS/FAIL badges already in global inject_bloomberg_css
    cards_html = '<div class="fscore-grid">'
    for rule_id, item in details.items():
        passed  = item['passed']
        badge   = ('<span style="display:inline-block;padding:2px 10px;border-radius:3px;font-size:11px;font-weight:700;background:#0d2b1a;color:#48BB78;border:1px solid #48BB78;">PASS</span>'
                   if passed else
                   '<span style="display:inline-block;padding:2px 10px;border-radius:3px;font-size:11px;font-weight:700;background:#2b0d0d;color:#F56565;border:1px solid #F56565;">FAIL</span>')
        cls     = 'fscore-card pass' if passed else 'fscore-card fail'
        cat_key = CATEGORY_KEYS.get(item.get('category', ''), 'fa_cat_profitability')
        cat_label = T.get(cat_key, item.get('category', ''))
        f_num   = rule_id.split('_')[0]  # e.g. F1
        lang = st.session_state.get('language', 'en')
        raw_desc = item.get("description", "")
        if lang == 'en' and '(' in raw_desc:
            disp_desc = raw_desc.split('(')[1].replace(')', '').strip()
        else:
            disp_desc = raw_desc.split(' (')[0] if '(' in raw_desc else raw_desc

        cards_html += (f'<div class="{cls}">'
                       f'<div class="fscore-status" style="margin-bottom:10px;">{badge}</div>'
                       f'<div class="fscore-name">{f_num} · {item["name"]}</div>'
                       f'<div class="fscore-cat">{cat_label}</div>'
                       f'<div class="fscore-desc">{disp_desc}</div>'
                       f'</div>')
    cards_html += '</div>'
    st.markdown(cards_html, unsafe_allow_html=True)

def main():
    inject_bloomberg_css()
    render_top_nav()

    T = get_T()

    # --- 接收全局状态路由 ---
    # 如果是从首页跳转来的，就用首页传过来的代码；如果是直接强行进入这个页面的，默认给个 600519 兜底
    current_code = st.session_state.get('global_stock_code', '600519')

    st.sidebar.title(T['fa_sidebar_title'])
    st.sidebar.markdown("---")
    strictness = st.sidebar.select_slider(
        T['fa_strictness_label'],
        options=[0.5, 1.0, 1.5, 2.0],
        value=1.0,
        help=T['fa_strictness_help'],
        key="fa_strictness"
    )
    
    # --- 侧边栏输入状态双向绑定 ---
    def on_fa_stock_change():
        new_code = st.session_state['fa_target_stock_input'].strip()
        if new_code:
            st.session_state['global_stock_code'] = new_code

    if st.session_state.get('fa_target_stock_input') != current_code:
        st.session_state['fa_target_stock_input'] = current_code

    st.sidebar.text_input(
        T['fa_stock_input'], 
        help=T['fa_stock_help'],
        key="fa_target_stock_input",
        on_change=on_fa_stock_change
    )

    st.title(T['fa_main_title'])

    # 加载管道 (含杜邦 + F-Score 双引擎)
    df_hist, report, industry, meta, fscore = fetch_and_analyze(stock_code.strip(), strictness)

    if df_hist is None or report is None:
        fallback_msg = T.get('fa_error_no_data', f"⚠️ data is insufficient for {stock_code}. Please use the side panel to search for another ticker.").format(stock_code)
        st.warning(fallback_msg)
        # 用 return 代替 st.stop()，优雅降级，保留上方已经渲染的 sidebar 和重置操作
        return

    # ── 开发者探针 (永久保留，默认折叠) ──
    with st.sidebar.expander(T['fa_debug_expander'], expanded=False):
        st.caption(T['fa_debug_caption'])
        key_cols = ['report_date', 'operating_revenue', 'net_profit', 'core_net_profit',
                    'pre_tax_profit', 'interest_expense', 'total_assets', 'total_equity',
                    'operating_cash_flow']
        probe_cols = [c for c in key_cols if c in df_hist.columns]
        st.dataframe(df_hist[probe_cols].head(3), use_container_width=True)
        st.caption(f"{len(df_hist)} periods | {len(df_hist.columns)} cols")
        missing = [c for c in key_cols if c not in df_hist.columns]
        if missing:
            st.warning(T['fa_debug_missing'] + str(missing))
        else:
            st.success(T['fa_debug_ok'])

    # 共享头部：Executive Summary
    render_executive_summary(report, meta)

    st.markdown("<div style='margin-top:1.5rem;'></div>", unsafe_allow_html=True)

    # 双引擎 Tab 切换
    tab_offense, tab_defense = st.tabs([T['fa_tab_offense'], T['fa_tab_defense']])

    with tab_offense:
        st.markdown("<div style='margin-top:1rem;'></div>", unsafe_allow_html=True)
        render_whitebox_evidence(report, industry, df_hist)

    with tab_defense:
        st.markdown("<div style='margin-top:1rem;'></div>", unsafe_allow_html=True)
        render_fscore_tab(fscore)

if __name__ == "__main__":
    main()
