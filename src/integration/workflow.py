"""
多Agent协同工作流
定义ReflectorAgent与其他Agent的协同流程
"""

from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime

from .reflector_adapter import ReflectorAgentAdapter, ReflectorTaskType


class WorkflowStepStatus(Enum):
    """工作流步骤状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class WorkflowDecision(Enum):
    """工作流决策"""
    CONTINUE = "continue"
    RETRY = "retry"
    ABORT = "abort"
    ESCALATE = "escalate"


@dataclass
class WorkflowStep:
    """工作流步骤"""
    step_id: str
    name: str
    description: str
    agent_name: str
    task_type: Any
    input_builder: Optional[Callable[[Dict[str, Any]], Dict[str, Any]]] = None
    output_handler: Optional[Callable[[Any, Dict[str, Any]], Dict[str, Any]]] = None
    condition: Optional[Callable[[Dict[str, Any]], bool]] = None
    status: WorkflowStepStatus = WorkflowStepStatus.PENDING
    result: Optional[Any] = None
    errors: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class WorkflowResult:
    """工作流执行结果"""
    workflow_id: str
    name: str
    status: WorkflowStepStatus
    start_time: datetime
    end_time: Optional[datetime]
    steps: List[WorkflowStep]
    final_decision: WorkflowDecision
    summary: str
    errors: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class AgentEvaluationWorkflow:
    """
    Agent评估工作流
    
    定义了一个标准的评估流程：
    1. 意图Agent生成需求理解
    2. 代码扫描Agent分析代码质量
    3. 测试Agent生成测试方案
    4. ReflectorAgent评估每个步骤的产出
    5. 综合评估并给出最终决策
    
    使用示例：
        >>> from src.integration import AgentEvaluationWorkflow, ReflectorAgentAdapter
        >>> 
        >>> reflector = ReflectorAgentAdapter(use_mock_llm=True)
        >>> workflow = AgentEvaluationWorkflow(reflector_agent=reflector)
        >>> 
        >>> original_intent = "创建一个用户登录功能"
        >>> agent_outputs = {
        ...     "intent": "意图Agent的产出",
        ...     "code": "代码扫描结果",
        ...     "test": "测试方案"
        ... }
        >>> 
        >>> result = workflow.execute(original_intent, agent_outputs)
        >>> print(f"最终决策: {result.final_decision}")
    """
    
    def __init__(
        self,
        reflector_agent: Optional[ReflectorAgentAdapter] = None,
        use_mock_llm: bool = True,
        config_path: str = "./config.yaml"
    ):
        """
        初始化评估工作流
        
        Args:
            reflector_agent: ReflectorAgent实例（可选）
            use_mock_llm: 是否使用Mock LLM
            config_path: 配置文件路径
        """
        if reflector_agent:
            self.reflector = reflector_agent
        else:
            self.reflector = ReflectorAgentAdapter(
                enable_ai_analysis=True,
                config_path=config_path,
                use_mock_llm=use_mock_llm
            )
        
        self._workflow_history: List[WorkflowResult] = []
    
    def create_standard_workflow(
        self,
        original_intent: str,
        agent_outputs: Dict[str, Any]
    ) -> List[WorkflowStep]:
        """
        创建标准的多Agent评估工作流
        
        Args:
            original_intent: 原始意图
            agent_outputs: 各Agent的产出字典
                - "intent": 意图Agent的产出
                - "code": 代码扫描Agent的产出
                - "test": 测试Agent的产出
                
        Returns:
            工作流步骤列表
        """
        steps = []
        
        if "intent" in agent_outputs:
            steps.append(WorkflowStep(
                step_id="evaluate_intent",
                name="评估意图一致性",
                description="使用ReflectorAgent评估意图Agent的产出是否与原始意图一致",
                agent_name="ReflectorAgent",
                task_type=ReflectorTaskType.EVALUATE_INTENT,
                input_builder=lambda ctx: {
                    "original_intent": original_intent,
                    "agent_output": agent_outputs["intent"],
                    "agent_type": "intent"
                }
            ))
        
        if "code" in agent_outputs:
            steps.append(WorkflowStep(
                step_id="evaluate_code",
                name="评估代码质量",
                description="使用ReflectorAgent评估代码扫描结果和代码质量",
                agent_name="ReflectorAgent",
                task_type=ReflectorTaskType.EVALUATE_CODE,
                input_builder=lambda ctx: {
                    "original_intent": original_intent,
                    "agent_output": agent_outputs["code"],
                    "agent_type": "code"
                }
            ))
        
        if "test" in agent_outputs:
            steps.append(WorkflowStep(
                step_id="evaluate_test",
                name="评估测试方案",
                description="使用ReflectorAgent评估测试Agent的产出",
                agent_name="ReflectorAgent",
                task_type=ReflectorTaskType.EVALUATE_TEST,
                input_builder=lambda ctx: {
                    "original_intent": original_intent,
                    "agent_output": agent_outputs["test"],
                    "agent_type": "test"
                }
            ))
        
        return steps
    
    def execute(
        self,
        original_intent: str,
        agent_outputs: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> WorkflowResult:
        """
        执行评估工作流
        
        Args:
            original_intent: 原始意图/需求
            agent_outputs: 各Agent的产出
            context: 额外上下文
            
        Returns:
            WorkflowResult: 工作流执行结果
        """
        import uuid
        
        workflow_id = f"WF-{uuid.uuid4().hex[:8].upper()}"
        start_time = datetime.now()
        
        steps = self.create_standard_workflow(original_intent, agent_outputs)
        execution_context = {
            "original_intent": original_intent,
            "agent_outputs": agent_outputs,
            **(context or {})
        }
        
        errors = []
        all_scores = []
        
        for step in steps:
            step.status = WorkflowStepStatus.RUNNING
            
            try:
                if step.condition and not step.condition(execution_context):
                    step.status = WorkflowStepStatus.SKIPPED
                    continue
                
                if step.input_builder:
                    input_data = step.input_builder(execution_context)
                else:
                    input_data = {
                        "original_intent": original_intent,
                        "agent_output": agent_outputs.get(step.step_id.replace("evaluate_", ""), ""),
                        "agent_type": step.step_id.replace("evaluate_", "")
                    }
                
                result = self.reflector._do_execute(
                    task=step.task_type,
                    input_data=input_data,
                    context=execution_context
                )
                
                step.result = result
                step.status = WorkflowStepStatus.COMPLETED
                
                if hasattr(result, 'data') and result.data:
                    if isinstance(result.data, dict):
                        score = result.data.get('score')
                        if score is not None:
                            all_scores.append(score)
                            execution_context[f"{step.step_id}_score"] = score
                
                if step.output_handler:
                    step.output_handler(result, execution_context)
                    
            except Exception as e:
                step.status = WorkflowStepStatus.FAILED
                step.errors.append(str(e))
                errors.append(f"{step.name}: {str(e)}")
        
        end_time = datetime.now()
        
        final_decision = self._make_final_decision(steps, all_scores)
        
        summary = self._generate_summary(steps, all_scores, final_decision)
        
        result = WorkflowResult(
            workflow_id=workflow_id,
            name="多Agent产出评估工作流",
            status=WorkflowStepStatus.COMPLETED if not errors else WorkflowStepStatus.FAILED,
            start_time=start_time,
            end_time=end_time,
            steps=steps,
            final_decision=final_decision,
            summary=summary,
            errors=errors,
            metadata={
                "original_intent": original_intent[:200] if len(original_intent) > 200 else original_intent,
                "agent_count": len(agent_outputs),
                "avg_score": sum(all_scores) / len(all_scores) if all_scores else 0,
                "execution_context": execution_context
            }
        )
        
        self._workflow_history.append(result)
        
        return result
    
    def _make_final_decision(
        self,
        steps: List[WorkflowStep],
        scores: List[float]
    ) -> WorkflowDecision:
        """
        根据评估结果做出最终决策
        
        Args:
            steps: 工作流步骤
            scores: 所有评分
            
        Returns:
            WorkflowDecision: 最终决策
        """
        failed_steps = [s for s in steps if s.status == WorkflowStepStatus.FAILED]
        if failed_steps:
            return WorkflowDecision.ABORT
        
        if not scores:
            return WorkflowDecision.ESCALATE
        
        avg_score = sum(scores) / len(scores)
        
        if avg_score >= 80:
            return WorkflowDecision.CONTINUE
        elif avg_score >= 60:
            return WorkflowDecision.RETRY
        else:
            return WorkflowDecision.ABORT
    
    def _generate_summary(
        self,
        steps: List[WorkflowStep],
        scores: List[float],
        decision: WorkflowDecision
    ) -> str:
        """
        生成工作流执行摘要
        
        Args:
            steps: 工作流步骤
            scores: 所有评分
            decision: 最终决策
            
        Returns:
            str: 摘要文本
        """
        completed_steps = [s for s in steps if s.status == WorkflowStepStatus.COMPLETED]
        failed_steps = [s for s in steps if s.status == WorkflowStepStatus.FAILED]
        skipped_steps = [s for s in steps if s.status == WorkflowStepStatus.SKIPPED]
        
        avg_score = sum(scores) / len(scores) if scores else 0
        
        decision_messages = {
            WorkflowDecision.CONTINUE: "✅ 所有评估通过，可以继续下一阶段",
            WorkflowDecision.RETRY: "⚠️ 部分评估项需要改进，建议重新执行相关Agent",
            WorkflowDecision.ABORT: "❌ 评估未通过，存在严重问题需要修复",
            WorkflowDecision.ESCALATE: "⚠️ 无法自动决策，需要人工介入"
        }
        
        parts = [
            f"工作流执行摘要:",
            f"- 总步骤数: {len(steps)}",
            f"- 已完成: {len(completed_steps)}",
            f"- 失败: {len(failed_steps)}",
            f"- 跳过: {len(skipped_steps)}",
            f"- 平均评分: {avg_score:.1f}/100",
            f"- 最终决策: {decision.value}",
            f"",
            decision_messages.get(decision, "未知决策")
        ]
        
        if scores:
            parts.append("")
            parts.append("各步骤评分:")
            for step in completed_steps:
                if step.result and hasattr(step.result, 'data'):
                    if isinstance(step.result.data, dict):
                        score = step.result.data.get('score', 'N/A')
                        grade = step.result.data.get('grade', 'N/A')
                        parts.append(f"  - {step.name}: {score}/100 (等级: {grade})")
        
        return "\n".join(parts)
    
    def get_workflow_history(self) -> List[WorkflowResult]:
        """
        获取工作流执行历史
        
        Returns:
            工作流结果列表
        """
        return self._workflow_history.copy()
    
    def clear_history(self):
        """清空历史记录"""
        self._workflow_history = []


def create_evaluation_pipeline(
    original_intent: str,
    intent_output: Any = None,
    code_output: Any = None,
    test_output: Any = None,
    use_mock_llm: bool = True
) -> WorkflowResult:
    """
    便捷函数：创建并执行评估管道
    
    Args:
        original_intent: 原始意图
        intent_output: 意图Agent产出（可选）
        code_output: 代码扫描产出（可选）
        test_output: 测试Agent产出（可选）
        use_mock_llm: 是否使用Mock LLM
        
    Returns:
        WorkflowResult: 工作流结果
    """
    agent_outputs = {}
    
    if intent_output:
        agent_outputs["intent"] = intent_output
    if code_output:
        agent_outputs["code"] = code_output
    if test_output:
        agent_outputs["test"] = test_output
    
    if not agent_outputs:
        raise ValueError("至少需要提供一个Agent的产出")
    
    workflow = AgentEvaluationWorkflow(use_mock_llm=use_mock_llm)
    
    return workflow.execute(
        original_intent=original_intent,
        agent_outputs=agent_outputs
    )
