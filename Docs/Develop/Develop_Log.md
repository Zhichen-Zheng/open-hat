# 开发日志 (Development Log)

**创建时间**: 2026-02-17  
**更新时间**: 2026-03-05  
**说明**: 本文档记录项目的技术实现细节、架构演进与代码变更历史 (按时间倒序排列)。

---

## Dev Entry #3 — 市场基本面分析页面全量国际化
**日期**: 2026-03-03  
**范围**: `market_analysis.py`, `4_个股分析报告.py`, `translations.py`

### 变更内容
1. **分析引擎双语化 (`market_analysis.py` 全面重写)**:
   - 所有 5 个文本生成方法新增 `lang` 参数: `_determine_cycle_phase`, `_generate_verdict`, `_generate_insights`, `_generate_strategy_reasoning`, `_build_matrix_data`
   - 中文分析文案保持原有的 CFA 级专业深度 (如 ERP 股权风险溢价推演、M1-M2 剪刀差逻辑)
   - 英文分析文案使用同等专业度的金融英语 (如 "trough-reversal pattern", "Davis Double Play", "barbell strategy")

2. **页面 UI 全量 i18n (`4_个股分析报告.py`)**:
   - 新增 ~40 个翻译键 (`mfa_*` 前缀) 到 `translations.py`
   - 替换所有硬编码字符串: 标题、tab标签、列名、信号词、spinner/expander 文字
   - 雷达图标签、Analysis Logic 框、Output Signal 文字全部动态化

3. **指标解读卡片重设计**:
   - 从扁平的 `st.info()` 蓝色框改为深色主题 HTML 卡片
   - 三列布局: 含义(绿) | 分析视角(蓝) | 判别标准(橙)
   - 顶部绿色 header 展示指标名 + 标签小药丸

4. **移除全页面 Emoji**: tab标签、expander、tooltip 中的所有 emoji 已清除

### 技术决策
- **为何在引擎层面做 i18n 而非 UI 层做翻译映射**: 分析文案是动态拼接的 (含数值插值)，不适合静态 key-value 映射。直接在引擎根据 `lang` 参数生成对应语言的文案，保证了文案的连贯性和专业性。

---

## Dev Entry #2 — Fundamental Matrix 交互增强
**日期**: 2026-03-03  
**范围**: `4_个股分析报告.py`

### 变更内容
1. **行点击 Tooltip**: 使用 `st.dataframe(on_select="rerun", selection_mode="single-row")` 实现行点击检测
2. **CSS 隐藏复选框列**: 注入 CSS 隐藏 `st.dataframe` 的默认行选择复选框
3. **Tooltip 内容**: 7 个核心指标各配有含义/视角/判别标准三维解读

### 踩坑记录
- Tooltip 字典的 key 必须与 `_build_matrix_data()` 返回的 indicator 名称**完全一致** (含空格和中文字符)，否则匹配失败但不报错

---

## Dev Entry #1 — 市场基本面分析系统搭建
**日期**: 2026-02-17  
**范围**: `market_analysis.py`, `macro_data.py`, `mock_qmt_server.py`, `4_个股分析报告.py`

### 变更内容
1. **四因子评分模型**: Growth(25%) + Liquidity(35%) + External(20%) + Valuation(20%)
2. **白盒推演引擎**: `MarketAnalyzer._generate_insights()` 基于阈值动态生成逻辑文案
3. **宏观数据层**: `MacroDataFetcher` 接入实时数据 (US 10Y, DXY, VIX) + Mock 模拟 (PMI, M2, PPI)
4. **投资时钟**: Merrill Lynch 投资时钟自动判断经济周期并映射策略
5. **UI**: Bloomberg 终端风格深色主题，Plotly 雷达图，折叠式深度分析面板

---

## Dev Entry #0 — 项目初始架构
**日期**: 2026-02-17  
**范围**: 全局架构

### 变更内容
1. 多页面架构: Home + 监控面板 + 交易分析报告 + 个股分析报告
2. 国际化基础: `translations.py` 中英文键值对
3. 顶部导航栏: `navbar.py` 替代默认 sidebar
4. Mock 开发环境: `mock_qmt_server.py` 模拟 QMT 接口
5. 核心算法引擎: `engine.py` (MACD, KDJ, RSI, BB, CCI, WR)
