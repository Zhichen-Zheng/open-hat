# Open-hat 活体现状蓝图 (Pro Context)
> 本文档由原生 /snapshot 引擎自动热更新维护。最后状态同步时间: 2026-04-22 21:06:37

## 1. Tech Stack
- **Frontend / Framework**: Streamlit (Python)
- **Data Source**: AkShare (全量替代 QMT 作为金融数据与行情获取网关)
- **Cache & Storage**: SQLite (`App/data/cache/fundamental_data.db`)
- **Agentic IDE Integration**: MCP Server (`openhat_mcp.py`) + Antigravity Native Workflows (`.agent/workflows/*.md`)

## 2. Module Status
- `1_首页.py`: [固化] 极简中控总入口与搜股组件。强制向 `session_state['global_stock_code']` 广播状态，现已作为全站唯一的物理启动根节点。
- `2_监控面板.py`: [固化] 多周期盯盘与技术面形态扫描。已彻底剔除全局霸道 CSS 隐藏侧边栏的逻辑，改为原生 `initial_sidebar_state="collapsed"`，并注入了复选框全生命周期 `key` 绑定与图表周末数据对齐 (W-FRI)。
- `3_交易分析报告.py`: [固化] 策略回测、盈亏比推演与执行逻辑。重构为柔性降级错误提示（取代直接的 `st.stop()`），并且将侧边栏路由提升，避免网络失败导致的交互锁死。盈亏比代数计算同义反复黑洞已修复。
- `4_个股分析报告.py`: [固化] 杜邦分析拆解与 F-Score 财务排雷。退化为绝对的只读渲染面板。已明确补充 Mock Data 模拟常量数据的透明化备注，错误处理升级为无损返回 (`return` 而非 `st.stop()`)。
- `5_新闻资讯分析.py`: [建设中] LLM 驱动的舆情监控与无噪音新闻摘要。
- `6_市场基本面分析.py`: [建设中] 宏观环境评分、ERP 溢价及美林投资时钟推演。

## 3. Global Data Schema
- **数据管线**: UI 组件通过绑定全局唯一的 `key` 产生回调事件 -> `Core/data_manager.py` 向 AkShare 发起数据请求并缓存在本地 SQLite -> 提取后输送给 `Core/stock_analyzer.py` 进行 `Safe-Div` 过滤推演 -> 返回 UI 端以倒金字塔格式进行渲染。
- **状态管理契约**: 严禁在页面端（UI 视图层）跨权越界篡改返回的数据字典。一切状态必须被动通过 `session_state` 或向 `DataManager` 重发请求。对于外部时序与数据残缺，由 UI 端进行无阻断警告（柔性退回）而不是强制停机。

## 4. Tombstones
- **【数据穿透失效】**: 曾试图在 UI 层的 wrapper 函数上套用 `@st.cache_data`。这引发了内存死锁，使得底层的 SQLite 即使更新，前端也读不到最新数据。
- **【填充粉饰危机】**: 曾试图无脑使用 `.fillna(0.0)` 处理财务缺失数据。这导致分析引擎（Analyzer）在后续除法推演时输出虚高的假结论。缺失值必须被严酷保留并触发引擎层面的容错！
- **【前端刷新雪崩】**: 曾滥用 `st.rerun()` 进行状态强制刷新，导致 Streamlit 后台疯狂重绘组件，丧失流畅度。
- **【上下文折叠危机】**: 曾只使用无脑追加模式存储 `dev_history`。如果不加以 V2 蓝图的双轨隔离，后期会在超长研发周期中因记忆矛盾而精神分裂。
- **【代数同义反复】**: 在盈亏比量化模型计算中，不混合前低等硬结构而是单用纯粹的 ATR 乘数 `(ATR*x)/(ATR*y)` 会导致 `ATR` 变量彻底约分抵消，造成分析引擎无论何种极端行情永远输出恒定比例常量 2.0！必须混合极值结构参量防御。
- **【周期蒸发碰撞】**: Pandas 使用 `.resample('W')` 聚合生成周线数据（默认定戳于周日），一旦撞上 Plotly 的 `rangebreaks` （屏蔽双休展示）配置，整张图数据点将被 100% 当场抹除！必须强制锚点至工作日（如 `W-FRI`）。
- **【全局 CSS 连坐隐身】**: 在公共头文件 `navbar.py` 中写死 `display: none` 以强杀 Streamlit 原生侧边栏，会引发所有子页面的侧滑控制器点击后“原地飞升”的蒸发故障。应当遵守宪章采用原生 `st.set_page_config` API。
- **【无匙锁死循环】**: 给交互输入框赋初值 `value=True` 而不绑定唯一绝对 `key`，一旦涉及切页导致的组件垃圾回收再挂载，系统将陷入用户“点击-重载-初值强制覆写弹回”的绝望死锁中！这是必须实施全站“Key Injection Protocol”的核心原因。
- **【路由僵尸陷阱】**: 曾保留旧版的 `Home.py` 与 `1_首页.py` 并存，不仅干扰 Streamlit 原生主路由映射导致侧边栏双重入口，且旧版代码携带的 `<a href>` 锚点跳转会彻底打破单页应用 (SPA) 状态机。务必保证根目录下唯一的业务启动级 `.py`。
