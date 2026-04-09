# Stock Trading Platform Web Application (Development Mock Version)

由于目前 Windows QMT 无法直接连接，您可以在 Mac 上通过以下方式运行网页前端进行开发和调试。

## 1. 运行模拟数据服务 (Mock Server)
首先启动模拟 QMT 数据的本地服务：

```bash
cd "Platform_Web/App/Mock"
python3 mock_qmt_server.py
```
该服务会读取历史数据并在 `http://localhost:8888/get_tick` 提供模拟的实时报价。

## 2. 启动 Streamlit 网页前端
在另一个终端窗口中启动网页应用：

```bash
cd "Platform_Web/App"
streamlit run app.py
```

## 3. 目录结构说明
*   `App/app.py`: 网页主程序，负责 UI 和实时刷新。
*   `App/Core/engine.py`: 核心算法引擎，包含 MACD、RSI、布林带等 7 大指标和买卖信号逻辑。
*   `App/Mock/mock_qmt_server.py`: 模拟 QMT 桥接的数据源。

## 4. 后续步骤
当 Windows 10 的 QMT 软件恢复可用后：
1.  在 Windows QMT 中运行 `Docs/Context/QMT_Bridge_Context.md` 中的策略服务代码。
2.  修改 `app.py` 中的 `mock_url` 为 Windows 电脑的 IP 地址（例如 `http://192.168.1.100:8888/get_tick`）。
3.  即可实现真实环境的实时监控。
