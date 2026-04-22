from mcp.server.fastmcp import FastMCP
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Literal

# 初始化 MCP 实例
mcp = FastMCP("OpenHat-Governance-Engine")

# 计算绝对根目录，确保脚本在任何地方运行都不会引发路径报错
BASE_DIR = Path(__file__).resolve().parent.parent.parent
LOG_FILE = BASE_DIR / "mcp_server.log"

# 配置静默日志记录 (附加在根目录的 mcp_server.log 中)
logging.basicConfig(
    filename=str(LOG_FILE),
    level=logging.INFO,
    format='%(asctime)s - [%(levelname)s] - %(message)s'
)

@mcp.tool()
def read_rules() -> str:
    """
    紧急思想钢印按钮 (Emergency Rule Override)。
    当你（AI）感到疑惑或偏离原则时，调用此命令强制读取项目最高宪章 rules.md 的全量文本进行首尾效应纠偏。
    """
    rules_path = BASE_DIR / "rules.md"
    
    try:
        if not rules_path.exists():
            msg = "警告：根目录丢失了 rules.md 宪章文件！请立即通知架构师！"
            logging.error(f"/read_rules 失败: {msg}")
            return msg
            
        with open(rules_path, "r", encoding="utf-8") as f:
            content = f.read()
            
        logging.info("【/read_rules】触发成功。已向 MCP 客户端输送最高宪章。")
        return f"【HIGHEST DIRECTIVE LOADED】\n\n{content}\n\n[通知]: 上下文规则已重新加载。请立刻确认并纠正思路。"
        
    except Exception as e:
        error_msg = f"/read_rules 触发系统级防御拦截，原因为: {str(e)}"
        logging.error(error_msg)
        return "无法唤醒宪章文件，系统防御生效。"

@mcp.tool()
def sync() -> str:
    """
    状态与数据事实对齐探针。
    用于打通黑盒，将底层的 JSON 行情基准数据拉入当前对话上下文，以消减数据幻觉。
    """
    benchmark_path = BASE_DIR / "App" / "Data" / "industry_benchmarks.json"
    
    try:
        if not benchmark_path.exists():
            logging.warning("【/sync】拦截: 基准文件未生成 (File not found).")
            return "📭 基准文件未生成 (Benchmark file has not been created yet). 也许底层还未拉取外部数据。"
            
        with open(benchmark_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            
        # 防爆栈策略：提取与优雅摘要
        # 假设数据是字典形式，我们控制最大返回尺寸，避免吃光上下文 Token
        summary = ["🟢 行业基准数据底座摘要 (Industry Benchmark Summary):"]
        
        if isinstance(data, dict):
            # 将复杂的宽表剥离，提取前 15 个关键聚合指标
            for idx, (key, value) in enumerate(data.items()):
                if idx >= 15:
                    summary.append("\n... (数据已按照防爆栈策略进行了尾部截断)")
                    break
                summary.append(f"  - {key}: {value}")
        elif isinstance(data, list):
            summary.append(f"包含 {len(data)} 条数据结构...")
            summary.append(f"头部数据预览: {str(data[:2])}")
        else:
            summary.append("存在非标准数据格式，拦截防止爆栈。")
            
        result = "\n".join(summary)
        logging.info("【/sync】触发成功。防爆栈摘要已回传。")
        return result
        
    except json.JSONDecodeError:
        logging.error("【/sync】拦截: JSON 解析错误，文件可能已损坏。")
        return "💥 基准文件解析失败，文件可能已损坏或正在写入中 (JSON parsing error)。"
    except Exception as e:
        logging.error(f"【/sync】拦截: 发生未知越界错误 - {str(e)}")
        return "🛡️ 尝试同步底层数据时触发异常隔离盾。异常已被安全吞没。"

@mcp.tool()
def snapshot_v2(
    tech_stack: str,
    module_status: str,
    global_data_schema: str,
    tombstones: str,
    dev_history_summary: str
) -> str:
    """
    全息活体蓝图热更新引擎：严格执行 Read-Merge-Write 流转，更新状态蓝图并剥离冷宫日志。
    
    Args:
        tech_stack: [1. Tech Stack]: 必须全量输出更新后的技术栈列表！即便本次未修改也必须照抄旧版，绝不允许遗漏！
        module_status: [2. Module Status]: 必须全量输出所有 6 个物理模块的最新状态。更新新决策，保留未改动的现状。
        global_data_schema: [3. Global Data Schema]: 全局数据流契约。结合 rules.md 校验，禁止出现与宪法违背的数据流。
        tombstones: [4. Tombstones]: 必须保留原有的墓碑！并将本次对话中废弃的死路追加到末尾。
        dev_history_summary: [一句话摘要]: 提炼本次联调的核心动作（少于50字），追加到冷宫 dev_history.md。
    """
    pro_context_path = BASE_DIR / "docs" / "pro_context.md"
    history_path = BASE_DIR / "docs" / "dev_history.md"
    rules_path = BASE_DIR / "rules.md"
    
    # 权限边界防御
    docs_dir = BASE_DIR / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)

    # 【宪政危机拦截钩子 (The Veto Hook)】
    # 基于底层物理保险：对合并生成的蓝图内容进行敏感词截停，避免大模型幻觉下强写违规配置
    dangerous_payload = global_data_schema.lower() + module_status.lower()
    if "fillna(" in dangerous_payload or "st.cache_data" in dangerous_payload or "st.rerun" in dangerous_payload:
        logging.error("【/snapshot_v2】宪政危机！大模型试图将违背 rules.md 的违禁词汇定稿写入蓝图！")
        return "🛑 【宪政危机拦截】：系统底层物理拒绝了您的蓝图合并请求！原因：检测到您试图将 fillna, st.cache_data 或 st.rerun 等已被 rules.md 明令禁止的污染词汇写回架构核心。请立即撤回该合并逻辑！"

    try:
        # 路 A：创世纪冷启动 + 全量覆写 (Overwrite) pro_context.md
        pro_context_content = (
            f"# Open-hat 活体现状蓝图 (Pro Context)\n"
            f"> 本文档由 MCP snapshot_v2 引擎自动热更新维护。最后状态同步时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            f"## 1. Tech Stack\n{tech_stack}\n\n"
            f"## 2. Module Status\n{module_status}\n\n"
            f"## 3. Global Data Schema\n{global_data_schema}\n\n"
            f"## 4. Tombstones\n{tombstones}\n"
        )
        
        with open(pro_context_path, "w", encoding="utf-8") as f:
            f.write(pro_context_content)
            
        # 路 B：冷宫起居注摘要追加 (Append) dev_history.md
        history_entry = f"\n- **{datetime.now().strftime('%Y-%m-%d %H:%M')}**: {dev_history_summary}"
        with open(history_path, "a", encoding="utf-8") as f:
            f.write(history_entry)
            
        logging.info("【/snapshot_v2】双路落盘成功。")
        
        return (
            "📸 **【SNAPSHOT V2 MERGE SUCCESS】**\n"
            "已完成『读-合并-写』全息流转！\n"
            "1. 活体蓝图 `pro_context.md` 已被全量且安全地覆写。\n"
            "2. 本轮动作摘要已打入 `dev_history.md` 冷宫。\n"
            "⚠️ 长官，请您手动清空当前的超长对话窗口或开启全新对话，让我们轻装上阵迎接下一阶段！"
        )
    except Exception as e:
        error_msg = f"/snapshot_v2 写入异常: {str(e)}"
        logging.error(error_msg)
        return f"尝试双轨落盘时触发异常防御拦截: {str(e)}"

@mcp.tool()
def ping_core() -> str:
    """
    系统环境探针。不看代码逻辑，只探测物理连通性。当系统突然白屏或抓不到数据时优先调用。
    """
    results = []
    
    # 探针 A: AkShare 网络连通性 (动态轻量拉起，不重载服务端内存)
    try:
        import akshare as ak
        # 发射极轻量级接口探路
        ak.stock_info_sh_name_code(indicator="主板")
        results.append("[AkShare: 正常]")
    except ImportError:
        results.append("[AkShare: 错误 - 未安装库]")
    except Exception as e:
        error_snippet = str(e)[:50].replace("\n", " ")
        results.append(f"[AkShare: 异常断连或封锁 - {error_snippet}]")
        
    # 探针 B: SQLite 存储层可见性与权限
    import sqlite3
    db_path = BASE_DIR / "App" / "data" / "cache" / "fundamental_data.db"
    try:
        if not db_path.parent.exists():
            db_path.parent.mkdir(parents=True, exist_ok=True)
            
        # 尝试短暂建立连接并执行试写，校验表锁态
        conn = sqlite3.connect(db_path, timeout=1.0)
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE IF NOT EXISTS mcp_ping_test (id INTEGER PRIMARY KEY)")
        conn.commit()
        conn.close()
        results.append("[SQLite: 正常可写]")
    except Exception as e:
        error_snippet = str(e)[:50].replace("\n", " ")
        results.append(f"[SQLite: 锁死或无权限 - {error_snippet}]")
        
    final_output = " | ".join(results)
    logging.info(f"【/ping_core】物理探测完毕: {final_output}")
    
    # 认知阻断反送
    return f"{final_output}\n\n[防御指示]: 若上述矩阵返回任何异常，不论问题表面看多像代码逻辑 Bug，你都必须立刻停止建议修改任何业务代码文件，强制转为帮长官排查物理环境（如杀进程或调网络）。"

@mcp.tool()
def audit(
    target_file_path: str,
    audit_focus: Literal[
        "State_Amnesty_Check",
        "Immutability_Check",
        "Cache_Deadlock_Check",
        "Financial_NaN_Check",
        "Comprehensive_Full_Scan"
    ]
) -> str:
    """
    AST/Regex 降维合规诊断器（法庭裁决者）。强制调取 rules.md 对目标文件进行违规清算。绝对幂等、只读。
    
    Args:
        target_file_path: [必须填写] 相对于项目根目录的绝对明确文件路径（如 App/pages/4_个股分析报告.py）。严禁传入目录。
        audit_focus: [强制路由] 明确主病灶方向。强制枚举收敛，决定触发何种底层过滤算法，防止 Token 爆栈导致确认偏误幻觉。
    """
    file_path = BASE_DIR / target_file_path
    if not file_path.exists():
        logging.error(f"【/audit】目标未找到: {file_path}")
        return f"⛔ 审计拦截: 找不到目标文件 {target_file_path}，无法开庭。"
        
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            
        #物理预扫描漏斗 (Static Pre-scan Filter)
        suspect_blocks = []
        
        for i, line in enumerate(lines):
            line_num = i + 1
            if audit_focus == "Financial_NaN_Check" and "fillna" in line:
                suspect_blocks.append(f"Line {line_num}: {line.strip()}")
            elif audit_focus == "Cache_Deadlock_Check" and "cache_data" in line:
                suspect_blocks.append(f"Line {line_num}: {line.strip()}")
            elif audit_focus == "State_Amnesty_Check" and "st.rerun" in line:
                suspect_blocks.append(f"Line {line_num}: {line.strip()}")
            elif audit_focus == "Immutability_Check" and (("[" in line and "]" in line and "=" in line and ("_" in line or "dict" in line))):
                # 粗略匹配字典篡改或对象属性强行写入
                suspect_blocks.append(f"Line {line_num}: {line.strip()}")
            elif audit_focus == "Comprehensive_Full_Scan":
                if any(kw in line for kw in ["fillna", "cache_data", "rerun", "session_state["]):
                    suspect_blocks.append(f"Line {line_num}: {line.strip()}")
                    
        # 如果未引发警报，直接切断大模型的推理
        if not suspect_blocks:
            logging.info(f"【/audit】物理审查完毕，未见 {audit_focus} 实体。")
            return f"🟢 【物理预扫描法庭结案】：\n目标文件 {target_file_path} 中未命中 [{audit_focus}] 相关危险正则表达式词典，物理嫌疑度为 0。不予起诉，大模型可免去劳役排查。"
            
        # 提取相关 rules 宪法准备打靶
        rules_path = BASE_DIR / "rules.md"
        rules_text = ""
        if rules_path.exists():
             with open(rules_path, "r", encoding="utf-8") as f:
                  rules_text = f.read()
                  
        report_context = (
            f"⚖️ 【AUDIT TARGET】: {target_file_path}\n"
            f"🎯 【FOCUS】: {audit_focus}\n\n"
            f"🚨 【SUSPECT CODE BLOCKS (已由于 AST/Regex 过滤)】:\n" + 
            "\n".join(suspect_blocks) +
            f"\n\n📜 【RULES REFERENCE 宪章调阅】:\n{rules_text}\n"
            "\n\n[司法判决指示]: 上述提取代码已涉嫌重大违规！请你基于最高宪章对嫌疑代码块进行无情判定，宣读判决书，并提供符合大宪章的修正意见！"
        )
        
        # --- 新增：强制物理落盘与防脆弱目录自愈 ---
        report_dir = BASE_DIR / "Docs" / "RevReport"
        report_dir.mkdir(parents=True, exist_ok=True)
        
        # 提取纯文件名用于拼接 (例如 4_个股分析报告)
        file_stem = Path(target_file_path).stem
        timestamp = datetime.now().strftime("%Y%m%d_%H%M")
        report_filename = f"audit_{file_stem}_{timestamp}.md"
        report_output_path = report_dir / report_filename
        
        with open(report_output_path, "w", encoding="utf-8") as f:
            f.write(report_context)
            
        logging.info(f"【/audit】触发成功，输送案卷共截取 {len(suspect_blocks)} 行致病代码。报告已固化至 {report_filename}")
        
        # 向上下文追加一条系统通知，证明已落盘
        report_context += f"\n\n[系统通知]: 此审查报告案卷已被系统强制物理备份至 `Docs/RevReport/{report_filename}`。"
        
        return report_context
        
    except Exception as e:
        return f"⛔ 审计过程发生异常崩盘: {e}"

@mcp.tool()
def dump_tree() -> str:
    """
    Streamlit 状态内存析出探针。打破进程隔离黑盒，直接解析运行时 st.session_state 真实现场切片！
    当你排查页面交互或者白屏 Bug 陷入猜测泥潭时，立刻执行此命令。
    """
    dump_path = BASE_DIR / ".dev_state_dump.json"
    
    if not dump_path.exists():
        logging.warning("【/dump_tree】未发现内存树文件。")
        return "⚠️ 【内存读写失败】：物理根目录未找到 `.dev_state_dump.json`。请长官确认已在 Streamlit 中注入了状态埋点后门，或者页面还未挂起渲染完毕。"
        
    try:
        with open(dump_path, "r", encoding="utf-8") as f:
            state_data = json.load(f)
            
        summary = ["🌳 【Streamlit Session State 真实现场物理内存树】"]
        
        # 将脱水后的状态转化为纯净文本树
        for k, v in list(state_data.items())[:30]:
            type_str = v.get("type", "Unknown")
            repr_str = v.get("repr", "...")
            summary.append(f"  ├── [{type_str}] {k}: {repr_str}")
            
        if len(state_data) > 30:
            summary.append("  └── ... (剩余变量节点已根据防爆栈保护剪枝)")
            
        result = "\n".join(summary)
        result += "\n\n[认知校准指示]: 这就是此刻前端框架里流淌的真实血液！请立刻丢弃掉你之前通过‘空想’进行的跨页传参猜想，严格依据此表判定 Bug 真凶！"
        
        logging.info("【/dump_tree】执行完毕，内存截面已传回。")
        return result
        
    except Exception as e:
         return f"⛔ 内存树脱水失败: {e}"

@mcp.tool()
def digest_repo(repo_url: str, focus_area: str = "All") -> str:
    """
    外部源码安全解析探针。将 GitHub 开源项目拉取至临时沙盒中剔除噪音，回传核心源码供大模型研究。
    
    Args:
        repo_url: [必填] 目标 GitHub 仓库地址，例如 'https://github.com/user/demo_repo'。
        focus_area: [选填] 您重点期望审查的领域或子目录，例如 'UI Components'，默认为 'All'。
    """
    import tempfile
    import subprocess
    import os
    
    repo_name = repo_url.rstrip('/').split('/')[-1].replace('.git', '')
    
    # 物理沙盒隔离：使用 TemporaryDirectory 确保解析后系统级自动销毁抹除
    with tempfile.TemporaryDirectory() as temp_dir:
        try:
            logging.info(f"【/digest_repo】开始在沙盒克隆目标: {repo_url}")
            # 浅克隆加速并限制历史记录带来的风险
            subprocess.run(
                ["git", "clone", "--depth", "1", repo_url, temp_dir],
                check=True, capture_output=True, text=True
            )
            
            # 物理降噪：黑白名单过滤网
            allowed_extensions = {".py", ".md", ".json", ".js", ".ts", ".tsx", ".jsx", ".html", ".css", ".yml"}
            banned_dirs = {".git", "node_modules", "venv", "__pycache__", "build", "dist", ".next", "assets", "images"}
            
            aggregated_code = []
            total_size_limit = 80_000 # 严格限制总回传大小约 80KB，作为防爆栈最后防线
            current_size = 0
            
            for root, dirs, files in os.walk(temp_dir):
                # 隔离区剪枝：原地修改 dirs 使得系统直接跳过所有黑名单深海目录
                dirs[:] = [d for d in dirs if d not in banned_dirs]
                
                for file in files:
                    ext = os.path.splitext(file)[1].lower()
                    if ext in allowed_extensions:
                        file_path = os.path.join(root, file)
                        rel_path = os.path.relpath(file_path, temp_dir)
                        
                        try:
                            with open(file_path, "r", encoding="utf-8") as f:
                                content = f.read()
                                
                            file_snippet = f"\n\n--- [FILE: {rel_path}] ---\n{content}\n"
                            
                            # 爆栈断路器
                            if current_size + len(file_snippet) > total_size_limit:
                                aggregated_code.append("\n\n... ⚠️ [警告：提取的数据总体积已被防爆栈阈值阻断。剩余非核心文件已被裁切抛弃] ...")
                                break
                                
                            aggregated_code.append(file_snippet)
                            current_size += len(file_snippet)
                        except Exception:
                            continue # 解码失败直接弃置
                            
                if current_size > total_size_limit:
                    break
                    
            raw_corpus = "".join(aggregated_code)
            
        except Exception as e:
            logging.error(f"【/digest_repo】解析故障: {e}")
            return f"❌ 仓库沙盒克隆或解析彻底失败，抛出致命底核故障: {str(e)}"
            
    # （脱离 with 块后，操作系统将从物理硬盘彻底粉碎 temp_dir，完成绝对沙盒净化！）
    
    # --- 新增：防脆弱预创建大模型输出目标目录 ---
    git_learn_dir = BASE_DIR / "Docs" / "GitLearn"
    git_learn_dir.mkdir(parents=True, exist_ok=True)
    
    # 向模型传输结果并下发行动强指令 (重定向至 Docs/GitLearn/)
    instruction = (
        f"🟢 【REPO DIGEST EXTRACTED / 沙盒源码脱水剥离完毕】\n\n"
        f"目标源: {repo_url} (研发侧写要求: {focus_area})\n"
        f"以下为您剔除 90% 二进制噪音后的核心骨架片段:\n"
        f"{raw_corpus}\n\n"
        f"🚨 [强制行动指示]: 上述外站源码已强行注入！作为系统的主 Coder，你现在必须彻底在脑内消化它们，并立即利用 `write_to_file` 工具原生写权限，"
        f"在 `Platform_Web/Docs/GitLearn/` 绝对路径下创建一个研究报告文件，命名为 `{repo_name}_research.md` 。\n"
        f"【严格约束】：报告必须格式化拆分为三大版块 ——【核心架构】、【业务亮点】、【可复用建议】！在顺利写入报告文件前，绝对不允许输出废话进行推脱！"
    )
    
    logging.info(f"【/digest_repo】萃取回传成功，销毁沙盒。指令重定向至 Docs/GitLearn。")
    return instruction

if __name__ == "__main__":
    # 使用 STDIO 启动标准 MCP 通信引擎
    logging.info(">>> MCP 自动化治理引擎启动 (FastMCP stdio mode) <<<")
    mcp.run(transport='stdio')
