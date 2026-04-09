# gjzqqmt 安装与 Python 环境配置

## 安装包位置
- QMT 安装包：`Platform_Web/gjzqqmt/XtItClient_x64_国金证券QMT实盘_2.0.8.300.exe`
- 操作说明文档：`Platform_Web/gjzqqmt/QMT操作说明文档/国金QMT极速策略交易系统-操作说明.pdf`
- Python API 文档：`Platform_Web/gjzqqmt/QMT操作说明文档/国金QMT极速策略交易系统_模型资料_Python_API_说明文档_Python3.pdf`

## 运行环境要求（来自操作说明）
- 操作系统：Windows 10 64-bit
- 处理器：Intel Core i7-7770 或更高
- 显卡：Intel HD Graphics 4400
- 内存：8 GB RAM
- 硬盘：SSD 200 GB 可用空间
- 网络：客户端建议 10M 及以上
- 分辨率：1920×1080

## 客户端安装步骤
1. 在 Windows 机器上运行安装包 `XtItClient_x64_国金证券QMT实盘_2.0.8.300.exe`。
2. 按向导完成安装，记录实际安装目录（后续 Python 库安装需要）。
3. 启动 QMT 客户端，进入登录界面：
   - 输入用户名、密码、验证码
   - 资金账号登录需账号已加入管理端白名单
4. 登录模式可选择：
   - 行情+交易
   - 独立交易
   - 独立行情

## Python 环境与第三方库安装（来自 Python API 文档）
QMT 安装包默认自带 Python 环境，且已集成部分常用库。若需要额外库，按以下步骤：

1. 安装本地 Python 3.6
   - 官方下载：`https://www.python.org/downloads/release/python-360/`
   - 建议安装路径：`C:\Python36`
2. 配置环境变量 `PATH`：
   - `C:\Python36;C:\Python36\Scripts`
3. 在命令行检查 Python：
   - `python --version`
4. 安装第三方库到 QMT 的 Python 目录：
   - 先确认 QMT 实际安装目录（以下为示例路径）
   - `pip install openpyxl -t E:\QMT 交易端 20962\bin.x64\Lib\site-packages`
5. 检查安装结果：
   - 在 `\bin.x64\Lib\site-packages` 目录确认库文件

## 注意事项
- QMT 仅支持 Windows 环境；如需在 macOS 使用，请通过 Windows 设备或虚拟机执行安装与运行。
- 第三方库需在券商管理端白名单内，才可在 QMT 内调用。

## 虚拟机安装补充说明
- 建议系统：Windows 10 64-bit
- 资源建议：4 核 CPU、8 GB 内存、SSD 磁盘、可用空间 200 GB
- 网络建议：10M 及以上，避免行情断连
- 提示：如需更稳定的行情与交易体验，建议后续迁移到物理机
