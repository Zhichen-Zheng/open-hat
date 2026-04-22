# Open-hat 项目全局规则与宪章 (rules.md)

## 1. Project Overview (项目概览)
Open-hat 是一个“白盒逻辑 + LLM 混合智能”的专业级量化投研 Web 终端。其核心宗旨是面向小白用户，通过极其直观的 UI 及动态交互，提供由 CFA 级别算法和深度逻辑支撑的专业资产分析。

### 核心物理版图 (The 6 Modules)
1. **1_首页.py**：极简中控总入口与搜股组件。
2. **2_监控面板.py**：多周期盯盘与技术面形态扫描。
3. **3_交易分析报告.py**：策略回测、盈亏比推演与执行逻辑。
4. **4_个股分析报告.py**：杜邦分析拆解与 F-Score 财务排雷（基本面）。
5. **5_新闻资讯分析.py**：LLM 驱动的舆情监控与无噪音新闻摘要 [开发中]。
6. **6_市场基本面分析.py**：宏观环境评分、ERP 溢价及美林投资时钟推演 [开发中]。

---

## 2. Architecture Map & SoC (架构职责地图)
系统的生命线在于“彻底的职责分离”，任何僭越层级的代码都将被视为严重坏味道。

- **展现层 (`pages/*.py`)**: 仅负责读取 `session_state`、调用 Core 层管道获取数据、并利用 Design Tokens 渲染 UI。**绝对边界**：严禁在此层发起直接的外部网络请求（如 API 拉取），严禁在 UI 层修改或篡改底层返回的数据字典参数（Data Immutability）。
- **数据网关 (`Core/data_manager.py`)**: 全站唯一的数据出入口。收拢管理从 AkShare 拉取、字段映射清洗、持久化落盘到离线基准加载的全生命周期，并负责内部的存储自愈。
- **计算引擎 (`Core/stock_analyzer.py`)**: 纯净且独立的逻辑“大脑”。不包含任何展现层代码，只依赖数据中心的数据结构执行数学建模排雷，输出深度结果。
- **叙事协议 (Narrative Protocol)**: 核心渲染逻辑及未来 LLM 的流式吐出内容必须严格遵循倒金字塔结构：
  1. **结论 (Conclusion)** - 一段话斩钉截铁定性。
  2. **理由 (Discussion)** - 梳理核心的逻辑链路和推导。
  3. **数据 (Result)** - 亮出支撑上述逻辑的关键核心指标。
  4. **分析 (Analysis)** - 展示底层量化计算或比率的具体拆解。

---

## 3. Technical Strict Rules (核心技术铁律)

为了杜绝项目演进中再次产生架构腐化，所有参与者必须严格遵循以下硬核红线规则：

- 🚫 **数据不可变原则 (Immutability)**：UI 层严禁重定义、写篡改 `industry_stats` 等返回的数据字典。参数配置（如 `strictness`）必须传入 Core 层级调用栈中进行逻辑处理。
- 🚫 **单一缓存原点 (Single Cache Source Truth)**：若 `DataManager` 等底层网关已具有自己的物理存储（如 SQLite+检查兜底逻辑）进行缓存把控，则其上游展现层接口**绝对严禁叠加调用 `@st.cache_data`**，以防双重缓存死锁和底层自愈机制被“内存封锁”彻底击穿。
- 🚫 **空值保留底线 (NaN Preservation over Zeros)**：在使用 Pandas 处理和对齐财报缺失数据时，**严禁使用粗暴无脑的 `.fillna(0.0)`** 抹平数据列。缺失值就是缺失值，应交由引擎底层的分析大脑进行 `Safe-Div` 过滤推演或以缺失预警展示，防止产生比如毛利率 100% 的极值并污染 Z-Score 评分池。
- 🚫 **锁定状态循环流转 (Strict Component State)**：全站交互组件必须静态绑定全局唯一的 `key` 属性。对全局路由进行修改同步，只允许使用原生方法或 `on_change` 回调，摒弃通过伪手工比较和触发的 `st.rerun()`。
- 🚫 **防脆弱拦截 (Fail-Fast with Graceful UI)**：禁止使用任何裸露宽泛的 `try...except:` 吞并堆栈报错；底层针对网络、数据的阻塞类错误必须截获、格式化为一个具有 `error=True` 等属性的中继对象，UI 层执行不崩溃的优雅降级提示。

---

## 4. Common Gotchas (疑难避坑指南)

- **Gotcha 1 - HTML / CSS 渲染撕裂**: Streamlit 对 Markdown 有特殊包裹机制。在注入内联复杂 Flexbox 组件时，必须给 HTML String 执行 `.replace('\n', '')` 阻断 Markdown 引擎将其误识别和拆行，破坏整体 CSS 板块。
- **Gotcha 2 - Pandas 周线重采样漂移**: 将日线转换为周K时，如果简单使用 `.resample('W')` 将导致绘图组件上的蜡烛图掩码出现周期错配甚至空白；必须强制锚定 `df.resample('W-FRI')` 。
- **Gotcha 3 - 导航拦截错位**: 在布局页面隐藏自带的左侧配置拦，必须显式调用全局 `initial_sidebar_state="collapsed"` 。**绝禁**在 `navbar` 使用 CSS `<style> display: none </style>` 暴力隐藏，会造成全站宽度流式计算崩溃。

---

## 5. Data Flow Summary (核心数据流出入图)

```ascii
[ User Target Search in UI/Home ] 
               ↓
    st.session_state['global_stock_code']
               ↓
[ Request via Core/data_manager.py ]  ---(Cache Miss & Dirty)--> [ AkShare API ]
               ↓        ↖---(SQLite DB Cache Fallback)
               ↓
[ Core/stock_analyzer.py (Engine) ]
               ↓
[ Assemble & Output: Inverted Pyramid Dict ] 
 {Conclusion, Discussion, Result, Analysis}
               ↓
[ UI Target Pager Render (Design Tokens) ] 
               ↓
[ Ext: LLM Insight Interceptor (Future) ]
```
