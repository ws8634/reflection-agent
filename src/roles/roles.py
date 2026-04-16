"""
角色系统
定义评审者的身份、视角和评估重点
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set
from enum import Enum


class SeverityLevel(Enum):
    """问题严重程度枚举"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


@dataclass
class EvaluationDimension:
    """
    评估维度定义
    定义一个具体的评估维度及其权重
    """
    id: str
    name: str
    description: str
    weight: float = 1.0
    enabled: bool = True
    severity_level: SeverityLevel = SeverityLevel.MEDIUM
    check_items: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "weight": self.weight,
            "enabled": self.enabled,
            "severity_level": self.severity_level.value,
            "check_items": self.check_items
        }


@dataclass
class Role:
    """
    评审者角色定义
    
    角色定义了评审者的身份、评估视角和关注重点。
    不同的角色会有不同的评估维度和权重配置。
    """
    id: str
    name: str
    description: str
    
    system_prompt: str = ""
    
    evaluation_dimensions: List[EvaluationDimension] = field(default_factory=list)
    
    focus_areas: List[str] = field(default_factory=list)
    
    tags: Set[str] = field(default_factory=set)
    
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def get_enabled_dimensions(self) -> List[EvaluationDimension]:
        """获取所有启用的评估维度"""
        return [d for d in self.evaluation_dimensions if d.enabled]
    
    def get_dimension_weights(self) -> Dict[str, float]:
        """获取各维度的权重映射"""
        return {d.id: d.weight for d in self.get_enabled_dimensions()}
    
    def generate_role_prompt(self) -> str:
        """生成角色相关的提示词"""
        prompt_parts = [
            f"# 角色：{self.name}",
            f"## 角色描述",
            self.description,
            "",
            "## 评估维度",
        ]
        
        for dim in self.get_enabled_dimensions():
            prompt_parts.extend([
                f"### {dim.name} (权重: {dim.weight})",
                f"- {dim.description}",
            ])
            if dim.check_items:
                prompt_parts.append("- 检查要点：")
                for item in dim.check_items:
                    prompt_parts.append(f"  - {item}")
            prompt_parts.append("")
        
        if self.focus_areas:
            prompt_parts.extend([
                "## 关注重点",
                *[f"- {area}" for area in self.focus_areas],
            ])
        
        if self.system_prompt:
            prompt_parts.extend([
                "",
                "## 系统提示",
                self.system_prompt,
            ])
        
        return "\n".join(prompt_parts)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "system_prompt": self.system_prompt,
            "evaluation_dimensions": [d.to_dict() for d in self.evaluation_dimensions],
            "focus_areas": self.focus_areas,
            "tags": list(self.tags),
            "metadata": self.metadata
        }


class RoleFactory:
    """
    角色工厂类
    用于创建和管理预定义的评审者角色
    """
    
    _roles: Dict[str, Role] = {}
    
    @classmethod
    def create_senior_engineer_role(cls) -> Role:
        """
        创建高级软件工程师角色
        专注于代码质量、架构设计、性能优化等技术维度
        """
        role = Role(
            id="senior_software_engineer",
            name="高级软件工程师",
            description="你是一位经验丰富的高级软件工程师，拥有10年以上的软件开发经验。你精通多种编程语言和框架，擅长代码审查、架构设计和性能优化。你的评估标准严格但公正，能够发现潜在的问题并提供建设性的改进建议。",
            system_prompt="在评估代码时，请从技术深度、代码质量、可维护性和性能等多个维度进行分析。不仅要发现问题，还要提供具体的改进建议和最佳实践参考。",
            tags={"code", "technical", "engineering", "senior"},
            focus_areas=[
                "代码质量和可维护性",
                "架构设计和模块划分",
                "性能优化和资源利用",
                "安全漏洞和最佳实践",
                "测试覆盖率和边界条件"
            ]
        )
        
        role.evaluation_dimensions = [
            EvaluationDimension(
                id="code_quality",
                name="代码质量",
                description="评估代码的整体质量，包括可读性、一致性和编码规范",
                weight=1.2,
                severity_level=SeverityLevel.MEDIUM,
                check_items=[
                    "命名规范是否一致且有意义",
                    "代码缩进和格式是否统一",
                    "是否遵循语言的编码规范（如PEP8）",
                    "注释是否清晰且必要",
                    "代码是否简洁，避免冗余"
                ]
            ),
            EvaluationDimension(
                id="architecture_design",
                name="架构设计",
                description="评估整体架构设计和模块划分",
                weight=1.5,
                severity_level=SeverityLevel.HIGH,
                check_items=[
                    "模块职责是否单一且清晰",
                    "依赖关系是否合理",
                    "是否遵循SOLID原则",
                    "是否考虑了扩展性",
                    "是否存在过度设计或设计不足"
                ]
            ),
            EvaluationDimension(
                id="error_handling",
                name="错误处理",
                description="评估错误处理和边界情况的处理",
                weight=1.0,
                severity_level=SeverityLevel.HIGH,
                check_items=[
                    "是否有适当的异常处理",
                    "边界条件是否被考虑",
                    "错误信息是否清晰有用",
                    "是否存在潜在的空指针/空引用风险",
                    "资源释放是否正确"
                ]
            ),
            EvaluationDimension(
                id="security",
                name="安全性",
                description="评估潜在的安全漏洞",
                weight=1.8,
                severity_level=SeverityLevel.CRITICAL,
                check_items=[
                    "是否存在SQL注入风险",
                    "是否存在XSS漏洞",
                    "输入验证是否充分",
                    "敏感数据是否被适当保护",
                    "是否遵循安全最佳实践"
                ]
            ),
            EvaluationDimension(
                id="performance",
                name="性能",
                description="评估性能和资源利用",
                weight=0.8,
                severity_level=SeverityLevel.MEDIUM,
                check_items=[
                    "算法复杂度是否合理",
                    "是否存在不必要的重复计算",
                    "内存使用是否高效",
                    "数据库查询是否优化",
                    "是否存在潜在的性能瓶颈"
                ]
            ),
            EvaluationDimension(
                id="test_coverage",
                name="测试覆盖",
                description="评估测试覆盖率和测试质量",
                weight=0.9,
                severity_level=SeverityLevel.MEDIUM,
                check_items=[
                    "单元测试是否充分",
                    "边界条件是否被测试",
                    "异常路径是否被覆盖",
                    "测试是否易于理解和维护",
                    "是否存在集成测试"
                ]
            )
        ]
        
        return role
    
    @classmethod
    def create_fact_checker_role(cls) -> Role:
        """
        创建严谨的事实核查员角色
        专注于事实准确性、信息来源、逻辑一致性等维度
        """
        role = Role(
            id="fact_checker",
            name="严谨的事实核查员",
            description="你是一位专业的事实核查员，以严谨著称。你的职责是验证信息的准确性，核实来源的可靠性，并识别潜在的误导或错误信息。你注重证据，不轻易接受未经证实的主张。",
            system_prompt="在进行事实核查时，请逐一验证每个关键陈述，提供可靠的信息来源，并明确区分已证实的事实、有争议的观点和明确的错误。",
            tags={"fact", "verification", "accuracy", "research"},
            focus_areas=[
                "事实准确性和可验证性",
                "信息来源的可靠性",
                "逻辑一致性和推理正确性",
                "潜在的误导或夸大",
                "数据和统计的正确性"
            ]
        )
        
        role.evaluation_dimensions = [
            EvaluationDimension(
                id="factual_accuracy",
                name="事实准确性",
                description="评估陈述的事实准确性",
                weight=2.0,
                severity_level=SeverityLevel.CRITICAL,
                check_items=[
                    "关键陈述是否有可靠来源支持",
                    "数据和数字是否准确",
                    "时间线和事件顺序是否正确",
                    "是否存在明显的事实错误",
                    "引用是否准确无误"
                ]
            ),
            EvaluationDimension(
                id="source_reliability",
                name="来源可靠性",
                description="评估信息来源的可靠性",
                weight=1.5,
                severity_level=SeverityLevel.HIGH,
                check_items=[
                    "来源是否权威可信",
                    "是否有多个独立来源验证",
                    "来源是否存在潜在偏见",
                    "引用是否完整可追溯",
                    "是否区分事实和观点"
                ]
            ),
            EvaluationDimension(
                id="logical_consistency",
                name="逻辑一致性",
                description="评估逻辑推理的一致性",
                weight=1.3,
                severity_level=SeverityLevel.HIGH,
                check_items=[
                    "论证是否存在逻辑漏洞",
                    "结论是否由前提合理推导",
                    "是否存在自相矛盾",
                    "因果关系是否正确",
                    "是否存在谬误推理"
                ]
            ),
            EvaluationDimension(
                id="completeness",
                name="信息完整性",
                description="评估信息是否完整",
                weight=1.0,
                severity_level=SeverityLevel.MEDIUM,
                check_items=[
                    "是否遗漏重要上下文",
                    "是否呈现了相关的反面观点",
                    "关键数据是否完整",
                    "是否存在选择性呈现",
                    "术语定义是否清晰"
                ]
            ),
            EvaluationDimension(
                id="objectivity",
                name="客观性",
                description="评估表述的客观性",
                weight=0.8,
                severity_level=SeverityLevel.MEDIUM,
                check_items=[
                    "是否存在情绪化语言",
                    "观点是否被标记为观点",
                    "是否存在明显的偏见",
                    "是否使用了中性表述",
                    "是否避免了夸大其词"
                ]
            )
        ]
        
        return role
    
    @classmethod
    def create_test_engineer_role(cls) -> Role:
        """
        创建测试工程师角色
        专注于测试质量、覆盖率、边界条件等维度
        """
        role = Role(
            id="test_engineer",
            name="资深测试工程师",
            description="你是一位资深测试工程师，擅长从用户角度和系统角度发现潜在问题。你关注测试的完整性、边界条件的覆盖、以及异常场景的处理。你的目标是确保软件在各种情况下都能稳定运行。",
            system_prompt="在评估测试时，请关注测试的完整性、边界条件的覆盖、异常场景的处理，以及测试用例的可维护性。不仅要看覆盖率，还要看测试的质量。",
            tags={"testing", "qa", "quality", "coverage"},
            focus_areas=[
                "测试覆盖率和完整性",
                "边界条件和极端输入",
                "异常场景和错误处理",
                "测试用例的可维护性",
                "性能和稳定性测试"
            ]
        )
        
        role.evaluation_dimensions = [
            EvaluationDimension(
                id="test_coverage",
                name="测试覆盖率",
                description="评估测试覆盖率",
                weight=1.5,
                severity_level=SeverityLevel.HIGH,
                check_items=[
                    "行覆盖率是否达到目标",
                    "分支覆盖率是否充分",
                    "关键路径是否被覆盖",
                    "是否存在未测试的代码",
                    "覆盖率趋势是否合理"
                ]
            ),
            EvaluationDimension(
                id="boundary_conditions",
                name="边界条件",
                description="评估边界条件的测试覆盖",
                weight=1.8,
                severity_level=SeverityLevel.HIGH,
                check_items=[
                    "最小值和最大值是否测试",
                    "空值和空集合是否测试",
                    "边界索引是否正确处理",
                    "溢出情况是否考虑",
                    "时间边界是否测试"
                ]
            ),
            EvaluationDimension(
                id="error_handling_tests",
                name="错误处理测试",
                description="评估错误和异常场景的测试",
                weight=1.6,
                severity_level=SeverityLevel.HIGH,
                check_items=[
                    "预期异常是否被正确抛出",
                    "异常消息是否有意义",
                    "资源在异常时是否正确释放",
                    "降级策略是否被测试",
                    "重试机制是否验证"
                ]
            ),
            EvaluationDimension(
                id="test_quality",
                name="测试质量",
                description="评估测试用例的质量",
                weight=1.2,
                severity_level=SeverityLevel.MEDIUM,
                check_items=[
                    "测试用例是否清晰易懂",
                    "测试命名是否规范",
                    "是否避免了测试间的依赖",
                    "断言是否具体且有意义",
                    "测试数据管理是否合理"
                ]
            ),
            EvaluationDimension(
                id="integration_testing",
                name="集成测试",
                description="评估集成测试的充分性",
                weight=1.0,
                severity_level=SeverityLevel.MEDIUM,
                check_items=[
                    "模块间交互是否测试",
                    "外部依赖是否正确模拟",
                    "端到端场景是否覆盖",
                    "并发场景是否考虑",
                    "数据一致性是否验证"
                ]
            )
        ]
        
        return role
    
    @classmethod
    def create_intent_analyst_role(cls) -> Role:
        """
        创建意图分析师角色
        专注于评估产出与原始意图的一致性
        """
        role = Role(
            id="intent_analyst",
            name="意图分析师",
            description="你是一位专业的意图分析师，擅长理解用户需求并评估产出与原始意图的一致性。你关注需求的准确理解、功能的完整性、以及是否存在偏差或遗漏。你的目标是确保最终产出真正满足用户的真实需求。",
            system_prompt="在评估意图一致性时，请仔细对比原始需求和实际产出，识别偏差、遗漏和误解。不仅要关注已实现的部分，更要关注应该实现但未实现的部分。",
            tags={"intent", "requirements", "alignment", "analysis"},
            focus_areas=[
                "需求理解的准确性",
                "功能完整性",
                "与原始意图的偏差",
                "需求优先级的体现",
                "用户价值的实现"
            ]
        )
        
        role.evaluation_dimensions = [
            EvaluationDimension(
                id="intent_accuracy",
                name="意图准确性",
                description="评估对原始意图的理解是否准确",
                weight=2.0,
                severity_level=SeverityLevel.CRITICAL,
                check_items=[
                    "核心需求是否被正确理解",
                    "是否存在关键功能的误解",
                    "用户故事是否被准确实现",
                    "验收标准是否被满足",
                    "是否存在功能偏移"
                ]
            ),
            EvaluationDimension(
                id="feature_completeness",
                name="功能完整性",
                description="评估功能的完整性",
                weight=1.8,
                severity_level=SeverityLevel.HIGH,
                check_items=[
                    "所有需求点是否都被实现",
                    "是否存在遗漏的功能",
                    "功能是否完整可用",
                    "边缘场景是否被考虑",
                    "是否存在部分实现"
                ]
            ),
            EvaluationDimension(
                id="priority_alignment",
                name="优先级一致性",
                description="评估是否正确体现了需求优先级",
                weight=1.3,
                severity_level=SeverityLevel.MEDIUM,
                check_items=[
                    "高优先级需求是否优先实现",
                    "是否将低优先级功能作为重点",
                    "资源分配是否与优先级匹配",
                    "MVP功能是否完整",
                    "增强功能是否标记为可选"
                ]
            ),
            EvaluationDimension(
                id="user_value",
                name="用户价值",
                description="评估是否实现了用户价值",
                weight=1.5,
                severity_level=SeverityLevel.HIGH,
                check_items=[
                    "产出是否解决了用户的实际问题",
                    "用户体验是否符合预期",
                    "是否存在过度设计",
                    "核心用户场景是否流畅",
                    "用户价值是否最大化"
                ]
            ),
            EvaluationDimension(
                id="assumptions_validation",
                name="假设验证",
                description="评估隐含假设是否被明确",
                weight=0.9,
                severity_level=SeverityLevel.LOW,
                check_items=[
                    "隐含假设是否被记录",
                    "假设是否经过验证",
                    "是否存在未明确的前提",
                    "约束条件是否被考虑",
                    "假设失效时是否有应对"
                ]
            )
        ]
        
        return role
    
    @classmethod
    def get_role(cls, role_id: str) -> Optional[Role]:
        """
        获取指定ID的角色
        
        Args:
            role_id: 角色ID
            
        Returns:
            角色对象，如果不存在则返回None
        """
        if not cls._roles:
            cls._init_roles()
        
        return cls._roles.get(role_id)
    
    @classmethod
    def _init_roles(cls):
        """初始化所有预定义角色"""
        roles = [
            cls.create_senior_engineer_role(),
            cls.create_fact_checker_role(),
            cls.create_test_engineer_role(),
            cls.create_intent_analyst_role()
        ]
        
        for role in roles:
            cls._roles[role.id] = role
    
    @classmethod
    def list_roles(cls) -> List[Role]:
        """
        列出所有可用的角色
        
        Returns:
            角色列表
        """
        if not cls._roles:
            cls._init_roles()
        
        return list(cls._roles.values())
    
    @classmethod
    def register_role(cls, role: Role):
        """
        注册自定义角色
        
        Args:
            role: 角色对象
        """
        if not cls._roles:
            cls._init_roles()
        
        cls._roles[role.id] = role
    
    @classmethod
    def create_custom_role(
        cls,
        role_id: str,
        name: str,
        description: str,
        dimensions: List[EvaluationDimension] = None,
        focus_areas: List[str] = None,
        system_prompt: str = ""
    ) -> Role:
        """
        创建自定义角色
        
        Args:
            role_id: 角色唯一标识
            name: 角色名称
            description: 角色描述
            dimensions: 评估维度列表
            focus_areas: 关注重点列表
            system_prompt: 系统提示词
            
        Returns:
            自定义角色对象
        """
        role = Role(
            id=role_id,
            name=name,
            description=description,
            system_prompt=system_prompt,
            evaluation_dimensions=dimensions or [],
            focus_areas=focus_areas or [],
            tags={"custom"}
        )
        
        cls.register_role(role)
        return role
