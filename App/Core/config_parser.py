# coding:utf-8
from pydantic import BaseModel, Field, ValidationError
from typing import List
import json
import os

class FScoreRule(BaseModel):
    """
    单个 Piotroski F-Score 规则的数据类型校验规范
    """
    indicator_id: str = Field(..., description="唯一指标ID，例如 'F1_ROA'")
    category: str = Field(..., description="所属分类（如 Profitability）")
    name: str = Field(..., description="指标英文全称")
    formula: str = Field(..., description="计算公式或概念说明")
    required_metrics: List[str] = Field(..., min_items=1, description="计算该指标必须用到的底层财务数据 Key")
    rule_type: str = Field(..., description="计算比较的类型(如 positive, increase_from_prev 等)")
    weight: float = Field(1.0, description="得分权重")
    description: str = Field(..., description="指标校验规则的具体文字描述")

class FScoreConfig(BaseModel):
    """
    整个 F-Score 配置文件的数据类型校验规范
    """
    fscore_rules: List[FScoreRule] = Field(..., description="包含9个 F-Score 规则项的列表")

# --- DuPont Analysis Models ---

class DiagnosticTier(BaseModel):
    level: str = Field(..., description="诊断级别: excellent, warning, danger")
    condition: str = Field(..., description="诊断触发条件，例如 'val >= 1.0'")
    alert: str = Field(..., description="UI 状态灯 Emoji: 🟢, 🟡, 🔴")
    msg: str = Field(..., description="推演文案")

class DupontNode(BaseModel):
    id: str = Field(..., description="节点唯一标识，如 operating_margin")
    name: str = Field(..., description="节点展示名称")
    formula: str = Field(..., description="计算指标的逻辑表达式")
    use_zscore: bool = Field(False, description="是否需要基于行业均值和标差计算首层 Z-Score")
    diagnostic_scale: List[DiagnosticTier] = Field(..., description="基于阈值或 Z-score 划定的判定级别数组")

class DupontSchema(BaseModel):
    engine_mode: str
    base_metrics_required: List[str]
    nodes: List[DupontNode]

class DupontConfig(BaseModel):
    dupont_schema: DupontSchema

class ConfigParser:
    """
    配置与规则层的解析器 (单例/工具类)
    负责读取 JSON 并使用 Pydantic 提供严谨校验，失败则提供清晰报错信息。
    """
    
    @staticmethod
    def load_fscore_rules(file_path: str = None) -> FScoreConfig:
        """
        加载并校验 F-Score 规则。
        若不提供 file_path，则默认指向相对路径下的 rules_fscore.json
        """
        if file_path is None:
            base_dir = os.path.dirname(os.path.dirname(__file__))
            file_path = os.path.join(base_dir, "Config", "rules_fscore.json")
            
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"[ConfigParser] 致命错误：找不到配置文件: {file_path}")
            
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                raw_data = json.load(f)
                
            # 执行 Pydantic 强校验
            validated_config = FScoreConfig(**raw_data)
            return validated_config
            
        except json.JSONDecodeError as e:
            raise ValueError(f"[ConfigParser] 致命错误：{file_path} 格式非法，不是标准的 JSON 文件。详情: {e}")
        except Exception as e:
            # 直接中断程序，防守层规则不容许错误
            raise ValueError(f"[ConfigParser] Rule Engine validation failed. {e}")

    @staticmethod
    def load_dupont_rules(file_path: str = None) -> DupontConfig:
        """
        加载并校验 Dupont (杜邦分析) 的 Z-Score 及5步法规则引擎。
        """
        if file_path is None:
            base_dir = os.path.dirname(os.path.dirname(__file__))
            file_path = os.path.join(base_dir, "Config", "rules_dupont.json")
            
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"[ConfigParser] 致命错误：找不到杜邦配置文件: {file_path}")
            
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                raw_data = json.load(f)
            return DupontConfig(**raw_data)
        except ValidationError as e:
            print(f"❌ [ConfigParser] 杜邦配置 {file_path} 校验失败！")
            print(e.json())
            raise ValueError("Dupont Rule validation failed.")

# 仅供本地测试
if __name__ == "__main__":
    try:
        config = ConfigParser.load_fscore_rules()
        print(f"✅ 成功加载并校验 F-Score 规则，共 {len(config.fscore_rules)} 项。")
        for rule in config.fscore_rules:
            print(f" - {rule.indicator_id}: 需要依赖数据 {rule.required_metrics}")
    except Exception as ex:
        print(ex)
