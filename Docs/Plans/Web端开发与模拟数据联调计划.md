# Web端开发与模拟数据联调计划 (QMT暂不可用替代方案)

**创建时间**: 2026-02-13  
**状态**: 激活 (Focus Shift to Web & Algorithm)

---

## 1. 背景与目标
由于 Windows 10 端的 QMT 软件暂时无法提供实时数据服务，为了不中断项目进度，现调整重心至 **Web 端 UI 设计** 与 **核心算法逻辑封装**。我们将通过“模拟数据 (Mock Data)”的方式，先行构建完整的业务流程。

---

## 2. 核心任务分解

### 2.1 模拟数据层 (Mock Data Layer)
*   **目标**: 模仿 `QMT_Bridge_Context.md` 中定义的 HTTP API，确保 QMT 恢复后可无缝切换。
*   **实现方案**:
    1.  编写 `mock_qmt_server.py`: 使用 Python `Flask` 或 `FastAPI` 运行一个本地服务。
    2.  数据来源: 读取 `Platform_Web/Pt.1 Quant Assist/data/raw/yahoo_daily.csv` 或分笔数据。
    3.  输出格式: 完全匹配 QMT Bridge 的 JSON 结构（包含 `lastPrice`, `volume`, `status` 等）。

### 2.2 核心算法封装 (Algorithm Engine)
*   **目标**: 将散落在 `Pt.1 Quant Assist` 中的脚本整合成标准模块。
*   **关键指标**:
    *   成交量分析: Active Buy/Sell (内外盘比)
    *   趋势类: MACD (12, 26, 9)
    *   摆动类: KDJ (9, 3, 3), RSI (6, 12, 24)
    *   超买超卖: CCI (14), WR (10, 6)
    *   压力支撑: Bollinger Bands (20, 2)
*   **交付件**: 一个名为 `engine/` 的包，包含 `indicators.py` 和 `strategy.py`。

### 2.3 Web 前端开发 (Frontend Development)
*   **技术栈**: Streamlit (优先，适合快速 PoC) 或 Django + Chart.js。
*   **页面设计**:
    *   **Dashboard**: 实时显示腾讯 (00700.HK) 的当前价、涨跌幅、内外盘比例卡片。
    *   **Analysis View**: 交互式 K 线图，叠加布林带，副图显示 MACD/KDJ。
    *   **Signal Panel**: 列出最近生成的买入/卖出提示及其逻辑触发条件。
    *   **Backtest Report**: 展示 1 月份的历史收益曲线、最大回撤及结余。

---

## 3. 详细执行步骤

### 第一阶段：基础设施 (Day 1)
1.  **[Mock]** 在 Mac 端启动模拟服务，确保 `http://localhost:8888/get_tick` 能返回数据。
2.  **[Modularization]** 重构 `Pt.1 Quant Assist` 的代码，将其移动到 `Platform_Web/App/Core` 目录下。

### 第二阶段：Web 原型 (Day 2-3)
1.  **[UI]** 编写 `app.py` (Streamlit)，实现基本的数据抓取与显示循环。
2.  **[Chart]** 集成 `plotly` 或 `altair` 实现高性能交互式图表。
3.  **[Logic]** 实现“每 3 个交易日深度分析”的自动触发逻辑（模拟环境下使用历史数据遍历）。

### 第三阶段：功能完善 (Day 4)
1.  **[PDF]** 完善 PDF 报告生成逻辑，确保符合 PoC 交付要求。
2.  **[Integration]** 预留 Windows IP 配置项，等待 QMT 环境修复。

---

## 4. 风险预估
*   **数据延迟**: 模拟数据可能无法完全模拟 Tick 级的随机性。
*   **网络配置**: 未来跨局域网访问时可能遇到防火墙或路由问题，需在 QMT 恢复后立即测试。
