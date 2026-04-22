# 📜 研发历史快照志 (Develop History Dumps)

此文档专用于冷存储项目的过往历史快照，作为 GC 垃圾回收站存放不再处于高速缓存中的核心架构决策和痛点死亡记录 (Tombstones)。

---

## 🧠 Snapshot: 2026-04-21 (GC Trigger)
### 🛡️ 核心决策 (Core Decisions)
- **白盒化推演与金融无状态闭环**：锚定了 `MarketAnalyzer` 必须抛出可懂的“人话”分析推演而不是黑盒分数；页面全量切换“Bloomberg Dark”暗黑美学；确切落实并采用了 `@st.fragment` (或局域隔离) 避免高频 Ticks 数据带来的破坏性页面重绘闪屏。
- **跨系统的隔离墙协议**：面对 Windows 端券商软件封锁，放弃了试图在对方内网魔改环境依赖的做法，确立了 QMT 内置 `http.server` 反向代理 + Mac 侧配置无缝 Mock API 双层模拟隔离，使得前端能随时通过开关切换数据源而不断链。

### 🪦 废弃墓碑与踩坑 (Tombstones)
- **【隐秘剧毒】环境幽灵与字典断供**：教训一：必须死咬绝对路径的调用机制 `/Users/Eric/Library/Python/3.11/bin/streamlit`，否则陷入系统寻找子命令死锁。教训二：`st.dataframe` 配合多语言 i18n 渲染出来的文字用作寻找元数据的 Key 会导致 Silent Failure（不报错但失效）。模型索引字典键值**绝对不能直接依赖** UI 层渲染结果字符（如“PPI 同比”）。
- **【毁灭机制】原生警告的“全屏掩杀”反噬**：当遭遇局部不可达时，万不可随意触碰 `st.error()`，那会导致屏幕中央像贴了一块遮蔽物无法消退。遇到组件级别的数据超时或缺失应直接用 `pass` 防御并静默吸收。

---

## 🧠 Snapshot: 2026-04-21
### 🛡️ 核心决策 (Core Decisions)
- **UI 组件的状态无主化与响应式重构**：从 `A 页面` 跳 `B 页面` 经常出现状态雪崩或回退死锁。现已彻底禁止在任何业务 UI `pages/X.py` 文件中使用 `st.rerun()`。必须为所有的 `inputs` 和 `selectbox` 烙印唯一的 `key` 绑定与注册 `on_change=callback` 钩子函数实现单向状态流。
- **纯粹只读视图 (SoC 彻底解耦)**：彻底干掉了在 UI 中类似 `industry_stats["xxx"] = ...` 的越界篡改行为。现在系统里的 `4_个股分析.py` 等 UI 层已经退化成了完全只读的面板，配置重载均下放到 `data_manager` 去发车管理。
- **降维打击的自动化治理引擎部署**：摒弃了原本计划繁琐的第三方 MCP JSON Server 中转挂载，我们在架构师级别达成了觉醒，直接利用原生 Agent (Antigravity) 在 `.agent/workflows` 构建原生级 Bash-like 自动化命令体系 (`/read_rules`, `/sync`, `/snapshot`, `/ping_core`)，获得了 IDE 界面下发级的免疫能力。在命令构建时，我们认识到必须要配平 YAML Front-matter 的 `description` 块，IDE 的命令解析器才能真正认领它们。

### 🪦 废弃墓碑与踩坑 (Tombstones)
- **【剧毒墓碑】页面顶部的 `@st.cache_data` 死锁陷阱**：在 UI 文件函数层直接挂 `@st.cache_data` 会引发严重灾难。当底层的 SQLite 数据由于异常出现污染时，UI 层面的缓存仍处于 ttl 等效时间内锁死旧内存页面，彻底屏蔽了下层自带的数据自愈和抛错体系。已经全体将其废黜，改换下沉到 `Core/data_manager.py` 单一真相源闭环。
- **【极刑墓碑】无脑填空 `fillna` 粉饰真实金融数据**：之前在调试金融资产时如果偶遇“自由现金流为缺失”，曾为了快速在图表渲染通过就用代码无脑 `.fillna(0.0)`。结果使得下游分析引擎在做除法时给出了满分好学生般的虚假高分建议。记住，金融领域空值不是异常，它是真实事实的反映，**必须严格保留 NaN 并让 `Analyzer` 层自行触发容错（Safe Div/Drop）机制！**

---

## 🧠 Snapshot: 2026-04-21 (Architecture & Navigation Refactor)

### 🛡️ 核心决策 (Core Decisions)
- **单一真理来源 (Single Source of Truth) 与“订阅-发布”模式**：废弃了所有业务网格中各自为战、甚至硬编码 `00700` 测试用例的做法。确立了所有页面的起始都必须首先无条件收网 `global_stock_code`，作为唯一的订阅键驱使核心管线 (`DataFactory`) 向外分发状态，保证各页面切换时不再“货不对板”。
- **Fail-Fast 物理路由与前端渐进降级隔离**：对于内部代码逻辑错误和物理路由 (`st.page_link`) 错误，坚决走 Fail-Fast（彻底去除掩盖性的 try-except，让找不到文件的路由直接自爆）；但对于外部由于网络或业务问题产生的**市场数据残缺** (如 `df.empty` / 新股停牌股时序不足)，绝不使用 `st.stop()` 进行全站暴力冻结与死锁。强制改写为 `st.warning` 搭配局部 `return`，使得报错上方预先渲染的“侧边栏股票搜索输入框”依然存活可触，赋予用户柔性逃生的自救机制。

### 🪦 废弃墓碑与踩坑 (Tombstones)
- **【黑洞墓碑】算法代数同义反复 (Tautological Blindness)**：警告量化公式编写者！在计算盈亏比 (R:R) 算法时，如果单纯以参数滑块驱动倍数而不混合真实市场支撑线介入计算，诸如 `(target_mult*ATR)/(stop_mult*ATR)` 这样的代数方程会在分号上下将 `ATR` 直接等比消除。由于前端固定参数未变，导致无论在什么凶险股票下算出来的动态盈亏比，永远输出死水般的 `2.0`。
- **【幽灵墓碑】Pandas vs Plotly 的空间隐身对撞 (The Weekend Mask Collision)**：当你用 Pandas `.resample('W')` 将日线聚合成周线（默认戳印在星期日），然后送到已被设定为“周末隐藏遮罩” `rangebreaks=[bounds=["sat", "mon"]]` 的 Plotly K线图引擎时……Plotly 会绝对忠诚地判定这 100% 全部都是周末数据并将它们统统抹除画纸！教训：图表数据聚合锚点必须强行走 `W-FRI` (星期五收盘) 或 `BM` (工作日月末)。
- **【剧毒残局】Streamlit 本地复选框状态劫持 (Component Lock-out Cycle)**：若图省事不绑定全局唯一的 `key` 就直接渲染一个带初值的 `st.sidebar.checkbox('MACD', value=True)`，一旦你在跨页面跳转回跳时触发 `rerun`，垃圾回收机制释放了该 Widget 原属 ID，它会强制在二次重构时把你试图点掉的操作用 `value=True` 覆写并弹回。
- **【毁灭机制】CSS 样式污染的越界天灾 (Global CSS Poisoning)**：在跨页面引用的顶部栏 `navbar.py` 中偷偷写入了一小撮看起来无害的 `<style>[data-testid="stSidebar"] { display: none; }</style>`，犹如在水源投递广谱隐身毒药，它通过全局挂载污染了带有侧边栏控制器的其他所有分析仪表盘，使得打开侧边栏按钮当场蒸发。原生框架级行为隐藏只能归功于 `st.set_page_config(initial_sidebar_state="collapsed")`。

- **2026-04-22 09:36:17**: 执行 /snapshot V2 热更新引擎，将最新的错误处理降级、时序碰撞、CSS全网污染等架构补丁提纯落盘至 pro_context 蓝图。

- **2026-04-22 21:06:37**: 物理处决旧版 Home.py 僵尸路由，肃清 App 根目录冗余，确立 1_首页.py 为唯一状态收网总枢纽。
