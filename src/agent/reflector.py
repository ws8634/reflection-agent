"""
ReflectorAgent - 通用评审者智能体核心实现
基于状态管理的评估工作流
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, TypedDict, Union

from ..criteria.criteria import (
    CriterionResult, EvaluationCriteriaSet, CriteriaFactory
)
from ..feedback.generator import FeedbackGenerator, FeedbackReport
from ..llm_mock.base import BaseLLM, ChatMessage
from ..llm_mock.mock_llm import MockLLM
from ..roles.roles import Role, RoleFactory


class EvaluationPhase(Enum):
    """评估阶段枚举"""
    INITIALIZING = "initializing"
    UNDERSTANDING_CONTEXT = "understanding_context"
    ANALYZING_CONTENT = "analyzing_content"
    APPLYING_CRITERIA = "applying_criteria"
    GENERATING_FEEDBACK = "generating_feedback"
    COMPLETED = "completed"
    ERROR = "error"


class EvaluationState(TypedDict):
    """
    评估状态定义
    用于在工作流各节点间传递状态
    """
    phase: EvaluationPhase
    original_intent: Optional[str]
    agent_output: Optional[Any]
    agent_type: Optional[str]
    selected_role: Optional[Role]
    selected_criteria: Optional[EvaluationCriteriaSet]
    llm_responses: List[Dict[str, Any]]
    evaluation_results: List[CriterionResult]
    overall_score: float
    feedback_report: Optional[FeedbackReport]
    errors: List[str]
    metadata: Dict[str, Any]


@dataclass
class EvaluationConfig:
    """
    评估配置
    """
    role_id: str = "intent_analyst"
    criteria_set_id: Optional[str] = None
    enable_llm_evaluation: bool = True
    enable_rule_based_evaluation: bool = True
    max_iterations: int = 3
    require_improvement_suggestions: bool = True
    context: Dict[str, Any] = field(default_factory=dict)


class ReflectorAgent:
    """
    通用评审者智能体
    
    功能特性：
    1. 角色驱动：支持多种评审角色（高级软件工程师、事实核查员等）
    2. 多维度评估：基于可配置的评估标准
    3. 混合评估：结合规则评估和LLM评估
    4. 状态管理：完整的评估状态追踪
    5. 结构化反馈：生成详细的评估报告
    """
    
    def __init__(
        self,
        llm: Optional[BaseLLM] = None,
        config: Optional[EvaluationConfig] = None
    ):
        """
        初始化ReflectorAgent
        
        Args:
            llm: LLM实例（如果为None，默认使用MockLLM）
            config: 评估配置
        """
        self.llm = llm or MockLLM(model_name="reflector-mock-llm")
        self.config = config or EvaluationConfig()
        self.feedback_generator = FeedbackGenerator()
        
        self._evaluation_history: List[Dict[str, Any]] = []
    
    def evaluate(
        self,
        original_intent: str,
        agent_output: Any,
        agent_type: str = "general",
        config: Optional[EvaluationConfig] = None
    ) -> FeedbackReport:
        """
        执行完整的评估流程
        
        Args:
            original_intent: 原始意图/需求描述
            agent_output: 待评估的Agent产出
            agent_type: Agent类型（用于选择合适的评估策略）
            config: 可选的覆盖配置
            
        Returns:
            评估报告
        """
        current_config = config or self.config
        
        state: EvaluationState = {
            "phase": EvaluationPhase.INITIALIZING,
            "original_intent": original_intent,
            "agent_output": agent_output,
            "agent_type": agent_type,
            "selected_role": None,
            "selected_criteria": None,
            "llm_responses": [],
            "evaluation_results": [],
            "overall_score": 0.0,
            "feedback_report": None,
            "errors": [],
            "metadata": {
                "start_time": datetime.now().isoformat(),
                "agent_type": agent_type,
                "config": current_config.__dict__.copy() if current_config else {}
            }
        }
        
        try:
            state = self._initialize_evaluation(state, current_config)
            
            state = self._understand_context(state)
            
            state = self._analyze_content(state)
            
            state = self._apply_criteria(state, current_config)
            
            state = self._generate_feedback(state)
            
            state["phase"] = EvaluationPhase.COMPLETED
            
        except Exception as e:
            state["phase"] = EvaluationPhase.ERROR
            state["errors"].append(str(e))
            raise
        
        finally:
            state["metadata"]["end_time"] = datetime.now().isoformat()
            self._evaluation_history.append({
                "state": state,
                "report": state["feedback_report"].to_dict() if state["feedback_report"] else None
            })
        
        if state["feedback_report"] is None:
            raise RuntimeError("评估过程未能生成报告")
        
        return state["feedback_report"]
    
    def _initialize_evaluation(
        self,
        state: EvaluationState,
        config: EvaluationConfig
    ) -> EvaluationState:
        """
        初始化评估：选择角色和评估标准
        """
        state["phase"] = EvaluationPhase.INITIALIZING
        
        role = RoleFactory.get_role(config.role_id)
        if role is None:
            role = RoleFactory.create_intent_analyst_role()
        state["selected_role"] = role
        
        criteria_set_id = config.criteria_set_id
        if criteria_set_id is None:
            criteria_set_id = self._auto_select_criteria(state["agent_type"] or "")
        
        criteria = CriteriaFactory.get_criteria_set(criteria_set_id)
        if criteria is None:
            criteria = CriteriaFactory.create_intent_alignment_criteria()
        state["selected_criteria"] = criteria
        
        return state
    
    def _auto_select_criteria(self, agent_type: str) -> str:
        """
        根据Agent类型自动选择评估标准
        """
        type_mapping = {
            "code": "code_quality",
            "coding": "code_quality",
            "software": "code_quality",
            "fact": "fact_check",
            "research": "fact_check",
            "content": "fact_check",
            "test": "code_quality",
            "testing": "code_quality",
            "intent": "intent_alignment",
            "requirement": "intent_alignment",
        }
        
        agent_type_lower = agent_type.lower()
        for key, criteria_id in type_mapping.items():
            if key in agent_type_lower:
                return criteria_id
        
        return "intent_alignment"
    
    def _understand_context(self, state: EvaluationState) -> EvaluationState:
        """
        理解上下文阶段
        分析原始意图和产出之间的关系
        """
        state["phase"] = EvaluationPhase.UNDERSTANDING_CONTEXT
        
        if self.config.enable_llm_evaluation:
            try:
                understanding_prompt = self._build_understanding_prompt(
                    state["original_intent"] or "",
                    state["agent_output"]
                )
                
                response = self.llm.generate(understanding_prompt)
                
                state["llm_responses"].append({
                    "phase": "understanding_context",
                    "prompt": understanding_prompt,
                    "response": response.to_dict()
                })
                
            except Exception as e:
                state["errors"].append(f"上下文理解阶段错误: {str(e)}")
        
        return state
    
    def _build_understanding_prompt(
        self,
        original_intent: str,
        agent_output: Any
    ) -> str:
        """
        构建上下文理解的提示词
        """
        output_str = str(agent_output) if agent_output else ""
        
        prompt_parts = [
            "# 上下文理解任务",
            "",
            "## 原始意图",
            original_intent,
            "",
            "## 产出内容",
            output_str[:2000] if len(output_str) > 2000 else output_str,
            "",
            "## 任务",
            "请分析：",
            "1. 产出内容是否理解了原始意图？",
            "2. 是否存在明显的误解或偏差？",
            "3. 关键需求点是否都被满足？",
            "",
            "请用简洁的语言总结你的分析。",
        ]
        
        return "\n".join(prompt_parts)
    
    def _analyze_content(self, state: EvaluationState) -> EvaluationState:
        """
        内容分析阶段
        深入分析产出内容的质量
        """
        state["phase"] = EvaluationPhase.ANALYZING_CONTENT
        
        role = state["selected_role"]
        if role is None:
            return state
        
        if self.config.enable_llm_evaluation:
            try:
                analysis_prompt = self._build_analysis_prompt(
                    role,
                    state["original_intent"] or "",
                    state["agent_output"]
                )
                
                response = self.llm.generate(analysis_prompt)
                
                state["llm_responses"].append({
                    "phase": "analyzing_content",
                    "prompt": analysis_prompt,
                    "response": response.to_dict()
                })
                
            except Exception as e:
                state["errors"].append(f"内容分析阶段错误: {str(e)}")
        
        return state
    
    def _build_analysis_prompt(
        self,
        role: Role,
        original_intent: str,
        agent_output: Any
    ) -> str:
        """
        构建内容分析的提示词
        """
        role_prompt = role.generate_role_prompt()
        output_str = str(agent_output) if agent_output else ""
        
        prompt_parts = [
            "# 内容分析任务",
            "",
            role_prompt,
            "",
            "## 评估背景",
            f"原始意图: {original_intent}",
            "",
            "## 待评估内容",
            output_str[:3000] if len(output_str) > 3000 else output_str,
            "",
            "## 评估要求",
            "请基于你的角色，从以下维度进行评估：",
        ]
        
        for dim in role.get_enabled_dimensions():
            prompt_parts.extend([
                f"### {dim.name}",
                f"- 描述: {dim.description}",
                f"- 权重: {dim.weight}",
            ])
            if dim.check_items:
                prompt_parts.append("- 检查要点：")
                for item in dim.check_items:
                    prompt_parts.append(f"  - {item}")
            prompt_parts.append("")
        
        prompt_parts.extend([
            "## 输出格式",
            "请提供结构化的评估，包括：",
            "1. 各维度的评分（1-10分）",
            "2. 发现的问题",
            "3. 改进建议",
        ])
        
        return "\n".join(prompt_parts)
    
    def _apply_criteria(
        self,
        state: EvaluationState,
        config: EvaluationConfig
    ) -> EvaluationState:
        """
        应用评估标准阶段
        执行规则评估和LLM评估
        """
        state["phase"] = EvaluationPhase.APPLYING_CRITERIA
        
        criteria = state["selected_criteria"]
        if criteria is None:
            return state
        
        all_results: List[CriterionResult] = []
        
        if config.enable_rule_based_evaluation:
            try:
                rule_based_results = criteria.evaluate(
                    state["agent_output"],
                    context={
                        "original_intent": state["original_intent"],
                        "agent_type": state["agent_type"],
                        **config.context
                    }
                )
                all_results.extend(rule_based_results)
            except Exception as e:
                state["errors"].append(f"规则评估错误: {str(e)}")
        
        if config.enable_llm_evaluation and state["llm_responses"]:
            try:
                llm_results = self._extract_results_from_llm_responses(
                    state["llm_responses"],
                    criteria
                )
                all_results.extend(llm_results)
            except Exception as e:
                state["errors"].append(f"LLM结果提取错误: {str(e)}")
        
        state["evaluation_results"] = all_results
        
        if all_results:
            weighted_score = criteria.calculate_weighted_score(all_results)
            state["overall_score"] = weighted_score
        else:
            state["overall_score"] = 0.0
        
        return state
    
    def _extract_results_from_llm_responses(
        self,
        llm_responses: List[Dict[str, Any]],
        criteria: EvaluationCriteriaSet
    ) -> List[CriterionResult]:
        """
        从LLM响应中提取评估结果（模拟实现）
        
        注意：在真实场景中，这应该解析LLM的结构化输出。
        这里使用模拟的方式生成结果。
        """
        results: List[CriterionResult] = []
        
        for response_data in llm_responses:
            response = response_data.get("response", {})
            content = response.get("content", "")
            
            if "高" in content or "良好" in content or "8" in content:
                pass
            elif "低" in content or "差" in content or "问题" in content:
                pass
        
        return results
    
    def _generate_feedback(self, state: EvaluationState) -> EvaluationState:
        """
        生成反馈阶段
        将评估结果转换为结构化报告
        """
        state["phase"] = EvaluationPhase.GENERATING_FEEDBACK
        
        role = state["selected_role"]
        if role is None:
            return state
        
        try:
            report = self.feedback_generator.generate_report(
                results=state["evaluation_results"],
                role=role,
                overall_score=state["overall_score"],
                max_score=100.0,
                context={
                    "original_intent": state["original_intent"],
                    "agent_output": state["agent_output"],
                    "agent_type": state["agent_type"],
                    "llm_responses": state["llm_responses"]
                }
            )
            
            report.metadata["llm_responses"] = state["llm_responses"]
            report.metadata["errors"] = state["errors"]
            report.metadata["agent_type"] = state["agent_type"]
            
            state["feedback_report"] = report
            
        except Exception as e:
            state["errors"].append(f"反馈生成错误: {str(e)}")
            raise
        
        return state
    
    def get_evaluation_history(self) -> List[Dict[str, Any]]:
        """
        获取评估历史
        """
        return self._evaluation_history.copy()
    
    def clear_history(self):
        """
        清空评估历史
        """
        self._evaluation_history = []
    
    def configure_for_scenario(
        self,
        scenario: str,
        quality: str = "good"
    ):
        """
        为特定场景配置Mock LLM
        
        Args:
            scenario: 场景类型 ("code", "fact", "test", "intent")
            quality: 质量级别 ("good", "poor")
        """
        if isinstance(self.llm, MockLLM):
            self.llm.configure_for_scenario(scenario, quality)
