"""
ReflectorAgent适配器
继承BaseAgent，实现与ai-native-agents系统的无缝集成
"""

from typing import Any, Dict, List, Optional
from pathlib import Path
import sys
import os

from ..agent.reflector import ReflectorAgent, EvaluationConfig, EvaluationPhase
from ..feedback.generator import FeedbackReport
from ..llm_mock.mock_llm import MockLLM
from ..roles.roles import Role, RoleFactory
from .llm_wrapper import LLMClientWrapper

_parent_dir = Path(__file__).resolve().parent.parent.parent.parent.parent.parent
_agents_dir = _parent_dir / "Agent" / "ai-native-agents"
if str(_agents_dir) not in sys.path:
    sys.path.insert(0, str(_agents_dir))

try:
    from common.models.base_agent import BaseAgent
    from common.models.agent_interface import AgentTaskType, AgentResult
    from common.llm.llm_client import LLMClient, SmartLLMClient
    from common.utils.logger import get_logger
    
    _HAS_NATIVE_INTEGRATION = True
    logger = get_logger(__name__)
    
except ImportError as e:
    _HAS_NATIVE_INTEGRATION = False
    logger = None
    
    AgentTaskType = None
    AgentResult = None
    BaseAgent = object


class ReflectorTaskType:
    """
    ReflectorAgent支持的任务类型
    """
    EVALUATE_INTENT = "EVALUATE_INTENT"
    EVALUATE_CODE = "EVALUATE_CODE"
    EVALUATE_TEST = "EVALUATE_TEST"
    EVALUATE_FACT = "EVALUATE_FACT"
    EVALUATE_CUSTOM = "EVALUATE_CUSTOM"
    
    @classmethod
    def get_all_types(cls) -> List[str]:
        return [
            cls.EVALUATE_INTENT,
            cls.EVALUATE_CODE,
            cls.EVALUATE_TEST,
            cls.EVALUATE_FACT,
            cls.EVALUATE_CUSTOM
        ]


class ReflectorAgentAdapter(BaseAgent if _HAS_NATIVE_INTEGRATION else object):
    """
    ReflectorAgent适配器
    
    继承自ai-native-agents系统的BaseAgent，实现与现有系统的无缝集成。
    
    支持的任务类型：
    - EVALUATE_INTENT: 评估意图一致性
    - EVALUATE_CODE: 评估代码质量
    - EVALUATE_TEST: 评估测试质量
    - EVALUATE_FACT: 评估事实准确性
    - EVALUATE_CUSTOM: 使用自定义角色评估
    
    输入数据格式：
    {
        "original_intent": str,      # 原始意图/需求描述
        "agent_output": Any,          # 待评估的Agent产出
        "agent_type": str,            # 产出类型（"intent", "code", "test", "fact"）
        "role_id": Optional[str],     # 可选：指定角色ID
        "criteria_set_id": Optional[str],  # 可选：指定评估标准集合
        "context": Optional[Dict]     # 可选：额外上下文
    }
    
    输出数据格式：
    {
        "success": bool,
        "score": float,
        "max_score": float,
        "grade": str,
        "summary": str,
        "key_findings": List[str],
        "feedback_items": List[Dict],
        "improvement_suggestions": List[str],
        "priority_summary": Dict[str, int],
        "raw_report": Dict  # 完整的FeedbackReport.to_dict()
    }
    """
    
    def __init__(
        self,
        enable_ai_analysis: bool = True,
        config_path: str = "./config.yaml",
        use_mock_llm: bool = False,
        custom_llm: Optional[Any] = None
    ):
        """
        初始化ReflectorAgent适配器
        
        Args:
            enable_ai_analysis: 是否启用AI分析（默认True）
            config_path: 配置文件路径（用于初始化LLMClient）
            use_mock_llm: 是否使用MockLLM（用于测试，默认False）
            custom_llm: 自定义LLM实例（可选）
        """
        if _HAS_NATIVE_INTEGRATION:
            super().__init__(
                name="ReflectorAgent",
                supported_tasks=[
                    AgentTaskType(value) if AgentTaskType else value
                    for value in ReflectorTaskType.get_all_types()
                ]
            )
        else:
            self.name = "ReflectorAgent"
            self.supported_tasks = ReflectorTaskType.get_all_types()
        
        self.enable_ai_analysis = enable_ai_analysis
        self.config_path = config_path
        self.use_mock_llm = use_mock_llm
        
        self._llm = None
        self._reflector_agent: Optional[ReflectorAgent] = None
        self._evaluation_history: List[Dict[str, Any]] = []
        
        self._init_llm(custom_llm)
        self._init_reflector_agent()
        
        if logger:
            logger.info(
                f"ReflectorAgentAdapter 初始化完成，"
                f"AI分析: {'启用' if enable_ai_analysis else '禁用'}, "
                f"LLM模式: {'Mock' if use_mock_llm else 'Native'}"
            )
    
    def _init_llm(self, custom_llm: Optional[Any] = None):
        """
        初始化LLM客户端
        """
        if custom_llm is not None:
            if isinstance(custom_llm, MockLLM):
                self._llm = custom_llm
                self.use_mock_llm = True
            elif hasattr(custom_llm, 'generate') and callable(custom_llm.generate):
                if hasattr(custom_llm, 'model_name'):
                    self._llm = custom_llm
                else:
                    self._llm = LLMClientWrapper(custom_llm)
            return
        
        if self.use_mock_llm or not _HAS_NATIVE_INTEGRATION:
            self._llm = MockLLM(model_name="reflector-mock-llm")
            self.use_mock_llm = True
            return
        
        try:
            config_path = Path(self.config_path)
            if config_path.exists():
                native_client = LLMClient(
                    backend="kimi",
                    config_path=self.config_path
                )
                self._llm = LLMClientWrapper(native_client)
            else:
                if logger:
                    logger.warning(f"配置文件不存在: {self.config_path}，使用MockLLM")
                self._llm = MockLLM(model_name="reflector-mock-llm")
                self.use_mock_llm = True
        except Exception as e:
            if logger:
                logger.warning(f"初始化Native LLMClient失败: {e}，使用MockLLM")
            self._llm = MockLLM(model_name="reflector-mock-llm")
            self.use_mock_llm = True
    
    def _init_reflector_agent(self):
        """
        初始化ReflectorAgent
        """
        config = EvaluationConfig(
            role_id="intent_analyst",
            enable_llm_evaluation=self.enable_ai_analysis,
            enable_rule_based_evaluation=True
        )
        
        self._reflector_agent = ReflectorAgent(
            llm=self._llm,
            config=config
        )
    
    def _do_execute(
        self,
        task: Any,
        input_data: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Any:
        """
        执行任务的具体逻辑（BaseAgent模板方法）
        
        Args:
            task: 任务类型
            input_data: 输入数据
            context: 执行上下文
            
        Returns:
            AgentResult: 执行结果
        """
        task_value = task.value if hasattr(task, 'value') else str(task)
        
        if logger:
            logger.info(f"ReflectorAgent执行任务: {task_value}")
        
        try:
            original_intent = input_data.get("original_intent", "")
            agent_output = input_data.get("agent_output", "")
            agent_type = input_data.get("agent_type", "general")
            role_id = input_data.get("role_id")
            criteria_set_id = input_data.get("criteria_set_id")
            extra_context = input_data.get("context", {})
            
            if not original_intent:
                return self._create_error_result("缺少必要参数: original_intent")
            
            role_id = role_id or self._get_role_for_task(task_value, agent_type)
            
            config = EvaluationConfig(
                role_id=role_id,
                criteria_set_id=criteria_set_id,
                enable_llm_evaluation=self.enable_ai_analysis,
                enable_rule_based_evaluation=True,
                context={**context, **extra_context}
            )
            
            agent_to_use = ReflectorAgent(llm=self._llm, config=config)
            
            report = agent_to_use.evaluate(
                original_intent=original_intent,
                agent_output=agent_output,
                agent_type=agent_type
            )
            
            self._evaluation_history.append({
                "task": task_value,
                "original_intent": original_intent[:200] if len(original_intent) > 200 else original_intent,
                "agent_type": agent_type,
                "role_id": role_id,
                "score": report.overall_score,
                "grade": report.get_grade(),
                "timestamp": report.timestamp
            })
            
            return self._create_success_result(report, task_value)
            
        except Exception as e:
            if logger:
                logger.error(f"ReflectorAgent执行失败: {e}", exc_info=True)
            return self._create_error_result(f"执行失败: {str(e)}")
    
    def _get_role_for_task(self, task_value: str, agent_type: str) -> str:
        """
        根据任务类型和Agent类型选择合适的角色
        """
        task_role_map = {
            ReflectorTaskType.EVALUATE_INTENT: "intent_analyst",
            ReflectorTaskType.EVALUATE_CODE: "senior_software_engineer",
            ReflectorTaskType.EVALUATE_TEST: "test_engineer",
            ReflectorTaskType.EVALUATE_FACT: "fact_checker",
            ReflectorTaskType.EVALUATE_CUSTOM: "intent_analyst"
        }
        
        role_from_task = task_role_map.get(task_value)
        if role_from_task:
            return role_from_task
        
        type_role_map = {
            "intent": "intent_analyst",
            "code": "senior_software_engineer",
            "software": "senior_software_engineer",
            "test": "test_engineer",
            "testing": "test_engineer",
            "fact": "fact_checker",
            "research": "fact_checker"
        }
        
        return type_role_map.get(agent_type.lower(), "intent_analyst")
    
    def _create_success_result(self, report: FeedbackReport, task_type: str) -> Any:
        """
        创建成功的AgentResult
        """
        data = {
            "score": report.overall_score,
            "max_score": report.max_score,
            "grade": report.get_grade(),
            "summary": report.summary,
            "key_findings": report.key_findings,
            "feedback_items": [item.to_dict() for item in report.feedback_items],
            "improvement_suggestions": report.improvement_suggestions,
            "priority_summary": report.get_priority_summary(),
            "passed_count": report.passed_count,
            "partial_count": report.partial_count,
            "failed_count": report.failed_count,
            "role_name": report.role_name,
            "role_id": report.role_id,
            "raw_report": report.to_dict()
        }
        
        score_percent = (report.overall_score / report.max_score) * 100 if report.max_score > 0 else 0
        message = (
            f"评估完成: 评分 {report.overall_score:.1f}/{report.max_score:.1f} "
            f"({score_percent:.1f}%), 等级 {report.get_grade()}"
        )
        
        if _HAS_NATIVE_INTEGRATION and AgentResult:
            return AgentResult(
                success=True,
                data=data,
                message=message,
                metadata={
                    "task_type": task_type,
                    "use_mock_llm": self.use_mock_llm,
                    "llm_model": getattr(self._llm, 'model_name', 'unknown')
                }
            )
        else:
            return {
                "success": True,
                "data": data,
                "message": message,
                "metadata": {
                    "task_type": task_type,
                    "use_mock_llm": self.use_mock_llm
                }
            }
    
    def _create_error_result(self, error_message: str) -> Any:
        """
        创建错误的AgentResult
        """
        if _HAS_NATIVE_INTEGRATION and AgentResult:
            return AgentResult(
                success=False,
                message=error_message,
                errors=[error_message]
            )
        else:
            return {
                "success": False,
                "message": error_message,
                "errors": [error_message]
            }
    
    def evaluate_intent(
        self,
        original_intent: str,
        agent_output: Any,
        context: Optional[Dict[str, Any]] = None
    ) -> Any:
        """
        便捷方法：评估意图一致性
        
        Args:
            original_intent: 原始意图
            agent_output: Agent产出
            context: 额外上下文
            
        Returns:
            评估结果
        """
        input_data = {
            "original_intent": original_intent,
            "agent_output": agent_output,
            "agent_type": "intent",
            "context": context or {}
        }
        
        return self._do_execute(
            task=ReflectorTaskType.EVALUATE_INTENT,
            input_data=input_data,
            context=context or {}
        )
    
    def evaluate_code(
        self,
        original_intent: str,
        code_output: Any,
        context: Optional[Dict[str, Any]] = None
    ) -> Any:
        """
        便捷方法：评估代码质量
        
        Args:
            original_intent: 原始意图（需求描述）
            code_output: 代码产出
            context: 额外上下文
            
        Returns:
            评估结果
        """
        input_data = {
            "original_intent": original_intent,
            "agent_output": code_output,
            "agent_type": "code",
            "context": context or {}
        }
        
        return self._do_execute(
            task=ReflectorTaskType.EVALUATE_CODE,
            input_data=input_data,
            context=context or {}
        )
    
    def configure_mock_scenario(self, scenario: str, quality: str = "good"):
        """
        配置Mock LLM的场景（仅在use_mock_llm=True时有效）
        
        Args:
            scenario: 场景类型 ("code", "fact", "test", "intent")
            quality: 质量级别 ("good", "poor")
        """
        if isinstance(self._llm, MockLLM):
            self._llm.configure_for_scenario(scenario, quality)
            if logger:
                logger.info(f"Mock LLM已配置: 场景={scenario}, 质量={quality}")
    
    def get_evaluation_history(self) -> List[Dict[str, Any]]:
        """
        获取评估历史
        """
        return self._evaluation_history.copy()
    
    def get_available_roles(self) -> List[Dict[str, Any]]:
        """
        获取可用的角色列表
        
        Returns:
            角色信息列表
        """
        roles = RoleFactory.list_roles()
        return [
            {
                "id": role.id,
                "name": role.name,
                "description": role.description,
                "dimension_count": len(role.evaluation_dimensions),
                "tags": list(role.tags)
            }
            for role in roles
        ]
