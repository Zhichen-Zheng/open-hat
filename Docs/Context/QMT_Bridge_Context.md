# 跨局域网 QMT 数据桥接环境配置与调试记录

**创建时间**: 2026-02-13  
**更新时间**: 2026-02-17
**状态**: 进行中 (Data Bridge Setup Phase)

---

## 1. 核心目标与架构
**目标**: 搭建一个实时股票交易分析网站，其中：
*   **Web 端 (Mac)**: 运行 Web 应用，负责策略计算、信号生成与 UI 展示。
*   **数据源 (Windows 10)**: 运行国金证券 QMT 交易端，负责通过局域网提供实时行情数据。

**架构设计**:
*   **Windows 端**: 运行一个轻量级 HTTP 服务 (Data Server)，监听端口，调用 `xtquant` 获取数据并返回 JSON。
*   **Mac 端**: 通过 HTTP GET 请求访问 Windows IP，获取数据并处理。
---

## 2. 环境信息
### 2.1 Windows 端 (Data Source)
*   **操作系统**: Windows 10
*   **软件**: 国金证券 QMT 实盘交易端 (XtItClient_x64_2.0.8.300)
*   **目录结构**:
    *   主程序: `XtItClient_x64_国金证券QMT实盘_2.0.8.300.exe`
    *   Python 环境: 存在于 `bin.x64` 或 `python` 目录下。
    *   关键可执行文件: `pythonw.exe`, `pip.exe`, `CefViewWing.exe` 等。
    *   **问题**: 无 `python.exe` (仅 `pythonw.exe`)，且系统未配置 Python 环境变量。

### 2.2 Mac 端 (Web Server)
*   **操作系统**: macOS
*   **角色**: 开发主力机，运行 Django/Streamlit 等 Web 框架。
*   **网络**: 与 Windows 处于同一局域网 (需确认 IP)。

---

## 3. 调试过程与解决方案

### 3.1 尝试方案 A: 外部 Python 脚本 + Flask (已搁置)
*   **思路**: 使用 QMT 自带的 `pythonw.exe` 安装 `flask` 库，并运行 `qmt_bridge.py` 脚本。
*   **操作**:
    1.  定位到 `pip.exe` 所在目录 (`D:\国金证券QMT交易端\python\lib\...\bin`)。
    2.  尝试运行 `pip install flask`。
    3.  尝试定位 `pythonw.exe` 目录 (`bin.x64` 或 `python`) 并运行 `pythonw.exe -m pip install ...`。
*   **遇到的问题**:
    *   CMD 报错 `pip不是内部或外部命令`。
    *   直接运行 `pythonw.exe` 弹出系统错误框：“此应用无法在你的电脑上运行”。
    *   **原因分析**: QMT 自带的 `pythonw.exe` 可能经过加密、修改或仅供内部调用，不支持标准命令行交互。

### 3.2 当前方案 B: 嵌入式策略服务 (推荐方案)
*   **思路**: 放弃在 CMD 中通过命令行启动 Python，改为**在 QMT 软件内部编写并运行策略**。
*   **原理**: QMT 的“模型研究/策略编辑”功能本质上就是运行 Python 代码。我们可以利用 Python 标准库 `http.server` 直接在策略里启动一个 HTTP 服务线程。
*   **优势**:
    *   **无需安装库**: 避开 `pip install` 失败的问题，只用 Python 原生库。
    *   **环境原生**: 直接复用 QMT 内部已加载好的 `xtquant` 环境，无需配置路径。
    *   **GUI 操作**: 通过点击 QMT 软件界面的“运行”按钮启动，绕过 CMD 权限问题。

---

## 4. 待执行步骤 (Next Steps)

### 步骤 1: 在 QMT 内部创建策略服务
在 Windows 的 QMT 软件中新建策略，粘贴以下代码：

```python
# coding:gbk
import threading
import json
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from xtquant import xtdata

STOCK_CODE = "00700.HK"
PORT = 8888

class MarketDataHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if '/get_tick' in self.path:
            try:
                full_tick = xtdata.get_full_tick([STOCK_CODE])
                data = full_tick.get(STOCK_CODE, {})
                
                response = {
                    "status": "ok",
                    "code": STOCK_CODE,
                    "time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()),
                    "lastPrice": data.get('lastPrice', 0),
                    "volume": data.get('volume', 0)
                }
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(response).encode('utf-8'))
            except Exception as e:
                self.send_response(500)
                self.wfile.write(str(e).encode('utf-8'))

def run_server():
    server = HTTPServer(('0.0.0.0', PORT), MarketDataHandler)
    print(f"Serving on port {PORT}...")
    server.serve_forever()

def init(C):
    xtdata.subscribe_quote(STOCK_CODE, period="1d", count=1)
    t = threading.Thread(target=run_server)
    t.daemon = True
    t.start()
```

### 步骤 2: 验证连接
1.  在 Windows QMT 点击运行策略。
2.  获取 Windows IP (cmd -> `ipconfig`)。
3.  在 Mac 浏览器访问 `http://[Windows_IP]:8888/get_tick`。

### 步骤 3: Mac 端开发
一旦数据打通，开始在 Mac 上构建 Web 应用逻辑。

---

## 5. Web 端开发进展 (Web Development Progress)
**更新时间**: 2026-02-17

### 5.1 模拟开发环境 (Mock Mode)
鉴于 Windows QMT 暂时无法连接，我们在 Mac 端构建了完整的模拟开发环境，确保前端与算法逻辑先行开发。

*   **Mock Server**: `Platform_Web/App/Mock/mock_qmt_server.py`
    *   功能: 读取本地 CSV 历史数据，模拟 QMT 的 HTTP 接口 (`/get_tick`) 返回实时 JSON 数据。
    *   **新功能**: 扩展了 CFA 级分析所需的接口:
        *   `/get_financials`: 模拟财报数据 (ROE, Net Margin, Debt/Asset)。
        *   `/get_capital_flow`: 模拟北向/南向资金流向。
        *   `/get_industry_data`: 模拟行业估值水平 (PE, PB)。
    *   优势: 接口格式与真实 QMT 策略完全一致，未来只需修改 IP 即可无缝切换。

*   **核心算法引擎**: `Platform_Web/App/Core/engine.py`
    *   功能: 封装了 MACD, KDJ, RSI, Bollinger Bands, CCI, WR 等核心指标计算逻辑。
    *   输入: Pandas DataFrame (Open, High, Low, Close, Volume)。
    *   输出: 包含指标列和买卖信号 (`signal`, `reason`) 的 DataFrame。

### 5.2 Web UI 优化 (Streamlit)
我们在 `Platform_Web/App/app.py` 中实现了高度定制化的交互界面，针对用户体验进行了多轮优化：

1.  **独立周期选择 (Per-Chart Period Selector)**:
    *   每个图表（主图 Price, 副图 MACD 等）右侧均设有独立的 Radio Button。
    *   支持 **盘中**, **5日**, **日K**, **周K**, **月K** 多周期混合展示（例如：主图看日线，MACD 看周线）。

2.  **无闪烁实时刷新 (Flicker-Free Refresh)**:
    *   利用 Streamlit 的 `@st.fragment` (或局部容器刷新技术)，实现了**仅刷新顶部 Price/Volume 数值**。
    *   下方图表区域保持静态，彻底解决了整个页面随数据更新而闪烁的问题，仅在用户手动切换周期时重绘。

3.  **视觉与交互优化**:
    *   **Volume 独立**: 成交量作为独立指标展示，采用经典的“涨红跌绿”配色。
    *   **MACD 配色**: 优化为 蓝(快线) + 橙(慢线) + 红/绿柱，提升辨识度。
    *   **布局**: 移除冗余的图表标题和图标，采用专业的金融终端风格配色（深色背景 + 强调色）。
    *   **Sidebar**: 提供指标勾选与 Tooltip 悬停说明，支持动态增删副图。

### 5.3 架构重构与页面导航 (New Architecture)
为了提升用户体验与专业感，我们将单页面应用重构为**多页面应用 (Multipage App)** 结构：

1.  **多页面架构**:
    *   `Home.py`: 首页，负责展示功能模块入口。
    *   `pages/2_监控面板.py`: 原 Dashboard，负责实时盯盘与技术指标分析。
    *   `pages/3_交易分析报告.py`: 负责回测与账户分析 (已深度开发)。
    *   `pages/4_个股分析报告.py`: 负责深度个股研报。包含 "Market Fundamental" (市场基本面), "Stock Fundamental" (个股基本面), "Sentiment" (舆情分析) 三大板块。

2.  **国际化支持 (i18n)**:
    *   创建 `translations.py`，支持中英文一键切换。
    *   所有页面标题、按钮、图表说明均实现动态翻译。

3.  **导航与交互升级**:
    *   **顶部导航栏 (Top Navbar)**: 移除了默认的左侧 Sidebar，改为全局顶栏导航 `navbar.py`，风格更加简洁高端。
    *   **可点击卡片**: 首页的三个功能模块（监控、交易、个股）被设计为**等高对齐的点击卡片**，点击即可无缝跳转至对应模块。
    *   **视觉风格**: 去除了冗余的 Emoji 图标，采用专业的金融终端风格配色（深色背景 + 强调色）。

### 5.4 交易分析报告 (Deep Analysis Report)
在 `pages/3_交易分析报告.py` 中完成了深度交易系统的构建：

1.  **向导式配置 (Wizard Workflow)**:
    *   实现了 **配置面板 -> 生成报告** 的两阶段工作流。
    *   **策略说明书 (Strategy Handbook)**: 在页面底部嵌入了详细的策略词典，解释各项指标定义。
    *   **风险偏好量化**: 明确定义了 Conservative/Moderate/Aggressive 三种风险偏好对应的 RSI 阈值、盈亏比要求和 ATR 止损倍数。

2.  **六维深度分析矩阵**:
    *   从 Trend, Volatility, Momentum, MTF Resonance, Structure, Volume 六个维度对行情进行量化评分。
    *   提供详细的文字解读，而非仅显示数值。

3.  **执行计划三段论**:
    *   生成逻辑严密的执行计划：**信号回溯** -> **盈亏比推演** -> **最终指令**。
    *   动态计算 R:R (盈亏比) 并通过仪表盘可视化展示。

### 5.5 个股分析报告 (Individual Stock Report)
在 `pages/4_个股分析报告.py` 中实现了基于 CFA 标准的深度基本面分析系统：

1.  **市场基本面分析 (Market Fundamental Analysis)**:
    *   **四因子模型**: 基于 Growth (增长), Liquidity (流动性), External (外部环境), Valuation (估值) 四大维度构建评分体系。
    *   **白盒推演 (White-box Logic)**: 系统不仅输出分数，还通过 `MarketAnalyzer` 动态生成逻辑推演文案，解释“为什么”得出该结论。
    *   **投资时钟**: 结合 Merrill Lynch 投资时钟理论，自动判断当前市场周期 (如 Recovery, Overheat) 并给出相应策略。
    *   **Actionable Advice**: 针对 A 股和港股分别提供差异化的投资建议。
    
2.  **UI/UX 创新**:
    *   **雷达图可视化**: 使用 Plotly 绘制四维雷达图，直观展示市场状态。
    *   **双栏 Verdict**: 采用“左侧信号拆解 + 右侧行动建议”的高效布局。
    *   **专业化设计**: 去除 Emoji，统一使用 Status Dot (绿/黄/红) 表示状态，提升专业度。
