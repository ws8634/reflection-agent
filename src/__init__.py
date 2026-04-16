"""
通用评审者智能体 (ReflectorAgent)
用于评估其他AI智能体产出的通用评审系统
"""

__version__ = "0.1.0"
__author__ = "Reflection Agent Team"

from .agent import (
    ReflectorAgent,
    EvaluationConfig,
    EvaluationState,
    EvaluationPhase
)
from .roles import (
    Role,
    RoleFactory,
    EvaluationDimension,
    SeverityLevel
)
from .criteria import (
    EvaluationCriterion,
    BinaryCriterion,
    ScaleCriterion,
    EvaluationCriteriaSet,
    CriteriaFactory,
    CriterionResult,
    EvaluationResult
)
from .feedback import (
    FeedbackGenerator,
    FeedbackReport,
    FeedbackItem,
    FeedbackPriority
)
from .llm_mock import (
    BaseLLM,
    LLMResponse,
    ChatMessage,
    MockLLM,
    ResponseRule
)
from .integration import (
    LLMClientWrapper,
    ReflectorAgentAdapter,
    ReflectorTaskType,
    ReflectorAgentRegistrar,
    register_reflector_agent,
    AgentEvaluationWorkflow,
    WorkflowStep,
    WorkflowResult,
    WorkflowStepStatus,
    WorkflowDecision,
    create_evaluation_pipeline
)

__all__ = [
    "ReflectorAgent",
    "EvaluationConfig",
    "EvaluationState",
    "EvaluationPhase",
    "Role",
    "RoleFactory",
    "EvaluationDimension",
    "SeverityLevel",
    "EvaluationCriterion",
    "BinaryCriterion",
    "ScaleCriterion",
    "EvaluationCriteriaSet",
    "CriteriaFactory",
    "CriterionResult",
    "EvaluationResult",
    "FeedbackGenerator",
    "FeedbackReport",
    "FeedbackItem",
    "FeedbackPriority",
    "BaseLLM",
    "LLMResponse",
    "ChatMessage",
    "MockLLM",
    "ResponseRule",
    "LLMClientWrapper",
    "ReflectorAgentAdapter",
    "ReflectorTaskType",
    "ReflectorAgentRegistrar",
    "register_reflector_agent",
    "AgentEvaluationWorkflow",
    "WorkflowStep",
    "WorkflowResult",
    "WorkflowStepStatus",
    "WorkflowDecision",
    "create_evaluation_pipeline"
]
