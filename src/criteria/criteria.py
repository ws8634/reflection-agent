"""
评估标准系统
定义可配置的评估标准和规则
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Union
from abc import ABC, abstractmethod


class CriterionType(Enum):
    """评估标准类型"""
    BINARY = "binary"
    SCALE = "scale"
    CUSTOM = "custom"


class EvaluationResult(Enum):
    """评估结果枚举"""
    PASS = "pass"
    PARTIAL = "partial"
    FAIL = "fail"
    NOT_APPLICABLE = "not_applicable"


@dataclass
class CriterionResult:
    """
    单个评估标准的结果
    """
    criterion_id: str
    criterion_name: str
    result: EvaluationResult
    score: float
    max_score: float
    passed: bool
    details: str = ""
    suggestions: List[str] = field(default_factory=list)
    evidence: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "criterion_id": self.criterion_id,
            "criterion_name": self.criterion_name,
            "result": self.result.value,
            "score": self.score,
            "max_score": self.max_score,
            "passed": self.passed,
            "details": self.details,
            "suggestions": self.suggestions,
            "evidence": self.evidence,
            "metadata": self.metadata
        }


class EvaluationCriterion(ABC):
    """
    评估标准基类
    定义一个可评估的标准
    """
    
    def __init__(
        self,
        criterion_id: str,
        name: str,
        description: str,
        weight: float = 1.0,
        enabled: bool = True,
        **kwargs
    ):
        self.criterion_id = criterion_id
        self.name = name
        self.description = description
        self.weight = weight
        self.enabled = enabled
        self.metadata = kwargs
    
    @abstractmethod
    def evaluate(
        self,
        content: Any,
        context: Optional[Dict[str, Any]] = None
    ) -> CriterionResult:
        """
        执行评估
        
        Args:
            content: 待评估的内容
            context: 评估上下文（包含原始意图、角色信息等）
            
        Returns:
            评估结果
        """
        pass
    
    @abstractmethod
    def get_max_score(self) -> float:
        """获取该标准的满分"""
        pass


class BinaryCriterion(EvaluationCriterion):
    """
    二元评估标准
    结果只有通过/不通过两种状态
    """
    
    def __init__(
        self,
        criterion_id: str,
        name: str,
        description: str,
        check_function: Callable[[Any, Optional[Dict]], bool],
        pass_description: str = "通过",
        fail_description: str = "未通过",
        weight: float = 1.0,
        score_value: float = 1.0,
        **kwargs
    ):
        super().__init__(
            criterion_id=criterion_id,
            name=name,
            description=description,
            weight=weight,
            **kwargs
        )
        self.check_function = check_function
        self.pass_description = pass_description
        self.fail_description = fail_description
        self.score_value = score_value
    
    def evaluate(
        self,
        content: Any,
        context: Optional[Dict[str, Any]] = None
    ) -> CriterionResult:
        try:
            passed = self.check_function(content, context)
            
            if passed:
                return CriterionResult(
                    criterion_id=self.criterion_id,
                    criterion_name=self.name,
                    result=EvaluationResult.PASS,
                    score=self.score_value,
                    max_score=self.score_value,
                    passed=True,
                    details=self.pass_description
                )
            else:
                return CriterionResult(
                    criterion_id=self.criterion_id,
                    criterion_name=self.name,
                    result=EvaluationResult.FAIL,
                    score=0.0,
                    max_score=self.score_value,
                    passed=False,
                    details=self.fail_description
                )
        except Exception as e:
            return CriterionResult(
                criterion_id=self.criterion_id,
                criterion_name=self.name,
                result=EvaluationResult.NOT_APPLICABLE,
                score=0.0,
                max_score=self.score_value,
                passed=False,
                details=f"评估过程中发生错误: {str(e)}"
            )
    
    def get_max_score(self) -> float:
        return self.score_value


class ScaleCriterion(EvaluationCriterion):
    """
    量表评估标准
    结果是一个连续的分数
    """
    
    def __init__(
        self,
        criterion_id: str,
        name: str,
        description: str,
        scale_function: Callable[[Any, Optional[Dict]], float],
        max_score: float = 10.0,
        pass_threshold: float = 6.0,
        weight: float = 1.0,
        **kwargs
    ):
        super().__init__(
            criterion_id=criterion_id,
            name=name,
            description=description,
            weight=weight,
            **kwargs
        )
        self.scale_function = scale_function
        self._max_score = max_score
        self.pass_threshold = pass_threshold
    
    def evaluate(
        self,
        content: Any,
        context: Optional[Dict[str, Any]] = None
    ) -> CriterionResult:
        try:
            score = self.scale_function(content, context)
            score = max(0.0, min(score, self._max_score))
            
            passed = score >= self.pass_threshold
            
            if score == self._max_score:
                result = EvaluationResult.PASS
            elif passed:
                result = EvaluationResult.PARTIAL
            else:
                result = EvaluationResult.FAIL
            
            details = f"得分: {score:.1f}/{self._max_score}"
            if passed:
                details += " (通过)"
            else:
                details += f" (未通过，阈值: {self.pass_threshold})"
            
            return CriterionResult(
                criterion_id=self.criterion_id,
                criterion_name=self.name,
                result=result,
                score=score,
                max_score=self._max_score,
                passed=passed,
                details=details
            )
        except Exception as e:
            return CriterionResult(
                criterion_id=self.criterion_id,
                criterion_name=self.name,
                result=EvaluationResult.NOT_APPLICABLE,
                score=0.0,
                max_score=self._max_score,
                passed=False,
                details=f"评估过程中发生错误: {str(e)}"
            )
    
    def get_max_score(self) -> float:
        return self._max_score


@dataclass
class EvaluationCriteriaSet:
    """
    评估标准集合
    包含一组相关的评估标准
    """
    set_id: str
    name: str
    description: str
    criteria: List[EvaluationCriterion] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    
    def evaluate(
        self,
        content: Any,
        context: Optional[Dict[str, Any]] = None
    ) -> List[CriterionResult]:
        """
        执行所有标准的评估
        
        Args:
            content: 待评估的内容
            context: 评估上下文
            
        Returns:
            评估结果列表
        """
        results = []
        for criterion in self.criteria:
            if criterion.enabled:
                result = criterion.evaluate(content, context)
                results.append(result)
        return results
    
    def get_enabled_criteria(self) -> List[EvaluationCriterion]:
        """获取所有启用的评估标准"""
        return [c for c in self.criteria if c.enabled]
    
    def calculate_weighted_score(
        self,
        results: List[CriterionResult]
    ) -> float:
        """
        计算加权总分
        
        Args:
            results: 评估结果列表
            
        Returns:
            加权分数（0-100）
        """
        if not results:
            return 0.0
        
        total_weight = 0.0
        weighted_score = 0.0
        
        result_map = {r.criterion_id: r for r in results}
        
        for criterion in self.get_enabled_criteria():
            result = result_map.get(criterion.criterion_id)
            if result and result.result != EvaluationResult.NOT_APPLICABLE:
                max_score = criterion.get_max_score()
                if max_score > 0:
                    normalized = (result.score / max_score) * 100
                    weighted_score += normalized * criterion.weight
                    total_weight += criterion.weight
        
        if total_weight > 0:
            return weighted_score / total_weight
        return 0.0
    
    def add_criterion(self, criterion: EvaluationCriterion):
        """添加评估标准"""
        self.criteria.append(criterion)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "set_id": self.set_id,
            "name": self.name,
            "description": self.description,
            "criteria_count": len(self.criteria),
            "enabled_count": len(self.get_enabled_criteria()),
            "tags": self.tags
        }


class CriteriaFactory:
    """
    评估标准工厂
    用于创建预定义的评估标准集合
    """
    
    @classmethod
    def create_code_quality_criteria(cls) -> EvaluationCriteriaSet:
        """
        创建代码质量评估标准集合
        """
        criteria_set = EvaluationCriteriaSet(
            set_id="code_quality",
            name="代码质量评估标准",
            description="用于评估代码质量的标准集合",
            tags=["code", "quality", "engineering"]
        )
        
        criteria_set.add_criterion(BinaryCriterion(
            criterion_id="naming_convention",
            name="命名规范",
            description="检查代码命名是否遵循规范",
            check_function=lambda c, ctx: cls._check_naming(c),
            pass_description="命名规范符合要求",
            fail_description="存在命名不规范的问题",
            score_value=1.0,
            weight=0.8
        ))
        
        criteria_set.add_criterion(ScaleCriterion(
            criterion_id="readability",
            name="代码可读性",
            description="评估代码的可读性",
            scale_function=lambda c, ctx: cls._rate_readability(c),
            max_score=10.0,
            pass_threshold=6.0,
            weight=1.2
        ))
        
        criteria_set.add_criterion(BinaryCriterion(
            criterion_id="error_handling",
            name="错误处理",
            description="检查是否有适当的错误处理",
            check_function=lambda c, ctx: cls._check_error_handling(c),
            pass_description="错误处理机制完善",
            fail_description="缺少错误处理或处理不当",
            score_value=1.0,
            weight=1.0
        ))
        
        criteria_set.add_criterion(ScaleCriterion(
            criterion_id="complexity",
            name="代码复杂度",
            description="评估代码的复杂度",
            scale_function=lambda c, ctx: cls._rate_complexity(c),
            max_score=10.0,
            pass_threshold=5.0,
            weight=1.0
        ))
        
        criteria_set.add_criterion(BinaryCriterion(
            criterion_id="security_check",
            name="安全性检查",
            description="检查是否存在明显的安全问题",
            check_function=lambda c, ctx: cls._check_security(c),
            pass_description="未发现明显的安全问题",
            fail_description="存在潜在的安全风险",
            score_value=1.0,
            weight=1.5
        ))
        
        return criteria_set
    
    @classmethod
    def create_fact_check_criteria(cls) -> EvaluationCriteriaSet:
        """
        创建事实核查评估标准集合
        """
        criteria_set = EvaluationCriteriaSet(
            set_id="fact_check",
            name="事实核查评估标准",
            description="用于评估事实准确性的标准集合",
            tags=["fact", "verification", "accuracy"]
        )
        
        criteria_set.add_criterion(ScaleCriterion(
            criterion_id="factual_accuracy",
            name="事实准确性",
            description="评估陈述的事实准确性",
            scale_function=lambda c, ctx: cls._rate_factual_accuracy(c, ctx),
            max_score=10.0,
            pass_threshold=7.0,
            weight=2.0
        ))
        
        criteria_set.add_criterion(BinaryCriterion(
            criterion_id="source_verification",
            name="来源验证",
            description="检查信息是否有可靠来源",
            check_function=lambda c, ctx: cls._check_sources(c),
            pass_description="信息有可靠来源支持",
            fail_description="缺少来源或来源不可靠",
            score_value=1.0,
            weight=1.5
        ))
        
        criteria_set.add_criterion(ScaleCriterion(
            criterion_id="logical_consistency",
            name="逻辑一致性",
            description="评估逻辑推理的一致性",
            scale_function=lambda c, ctx: cls._rate_logical_consistency(c),
            max_score=10.0,
            pass_threshold=6.0,
            weight=1.3
        ))
        
        criteria_set.add_criterion(ScaleCriterion(
            criterion_id="completeness",
            name="信息完整性",
            description="评估信息是否完整",
            scale_function=lambda c, ctx: cls._rate_completeness(c),
            max_score=10.0,
            pass_threshold=5.0,
            weight=1.0
        ))
        
        return criteria_set
    
    @classmethod
    def create_intent_alignment_criteria(cls) -> EvaluationCriteriaSet:
        """
        创建意图一致性评估标准集合
        """
        criteria_set = EvaluationCriteriaSet(
            set_id="intent_alignment",
            name="意图一致性评估标准",
            description="用于评估产出与原始意图一致性的标准集合",
            tags=["intent", "alignment", "requirements"]
        )
        
        criteria_set.add_criterion(ScaleCriterion(
            criterion_id="core_intent_match",
            name="核心意图匹配",
            description="评估核心意图是否被满足",
            scale_function=lambda c, ctx: cls._rate_intent_match(c, ctx),
            max_score=10.0,
            pass_threshold=7.0,
            weight=2.0
        ))
        
        criteria_set.add_criterion(ScaleCriterion(
            criterion_id="feature_completeness",
            name="功能完整性",
            description="评估功能实现的完整性",
            scale_function=lambda c, ctx: cls._rate_feature_completeness(c, ctx),
            max_score=10.0,
            pass_threshold=6.0,
            weight=1.8
        ))
        
        criteria_set.add_criterion(BinaryCriterion(
            criterion_id="no_misinterpretation",
            name="无误解",
            description="检查是否存在对需求的误解",
            check_function=lambda c, ctx: cls._check_misinterpretation(c, ctx),
            pass_description="未发现对需求的误解",
            fail_description="存在对需求的关键误解",
            score_value=1.0,
            weight=1.5
        ))
        
        criteria_set.add_criterion(ScaleCriterion(
            criterion_id="user_value",
            name="用户价值",
            description="评估产出是否实现用户价值",
            scale_function=lambda c, ctx: cls._rate_user_value(c, ctx),
            max_score=10.0,
            pass_threshold=5.0,
            weight=1.5
        ))
        
        return criteria_set
    
    @staticmethod
    def _check_naming(content: Any) -> bool:
        """检查命名规范（模拟实现）"""
        if isinstance(content, str):
            bad_patterns = ['var1', 'temp', 'aaa', 'xyz', 'test123']
            for pattern in bad_patterns:
                if pattern in content.lower():
                    return False
        return True
    
    @staticmethod
    def _rate_readability(content: Any) -> float:
        """评估可读性（模拟实现）"""
        if isinstance(content, str):
            lines = content.split('\n')
            avg_length = sum(len(line) for line in lines) / max(len(lines), 1)
            
            if avg_length < 60:
                return 8.5
            elif avg_length < 100:
                return 7.0
            else:
                return 5.0
        return 7.0
    
    @staticmethod
    def _check_error_handling(content: Any) -> bool:
        """检查错误处理（模拟实现）"""
        if isinstance(content, str):
            error_keywords = ['try', 'except', 'catch', 'throw', 'error', 'exception']
            for keyword in error_keywords:
                if keyword in content.lower():
                    return True
        return False
    
    @staticmethod
    def _rate_complexity(content: Any) -> float:
        """评估复杂度（模拟实现）"""
        if isinstance(content, str):
            nesting_level = content.count('{') + content.count('if ') + content.count('for ')
            if nesting_level < 5:
                return 9.0
            elif nesting_level < 10:
                return 7.0
            else:
                return 4.0
        return 7.0
    
    @staticmethod
    def _check_security(content: Any) -> bool:
        """检查安全性（模拟实现）"""
        if isinstance(content, str):
            dangerous_patterns = [
                "eval(",
                "exec(",
                "os.system(",
                "SELECT * FROM",
                "password = ",
                "secret ="
            ]
            for pattern in dangerous_patterns:
                if pattern in content:
                    return False
        return True
    
    @staticmethod
    def _rate_factual_accuracy(content: Any, context: Optional[Dict] = None) -> float:
        """评估事实准确性（模拟实现）"""
        if context and 'reference' in context:
            return 8.5
        return 7.0
    
    @staticmethod
    def _check_sources(content: Any) -> bool:
        """检查来源（模拟实现）"""
        if isinstance(content, str):
            source_indicators = ['来源', 'reference', '根据', '据', '引用']
            for indicator in source_indicators:
                if indicator in content:
                    return True
        return False
    
    @staticmethod
    def _rate_logical_consistency(content: Any) -> float:
        """评估逻辑一致性（模拟实现）"""
        return 7.5
    
    @staticmethod
    def _rate_completeness(content: Any) -> float:
        """评估完整性（模拟实现）"""
        if isinstance(content, str):
            word_count = len(content.split())
            if word_count > 500:
                return 9.0
            elif word_count > 200:
                return 7.5
            else:
                return 5.0
        return 6.0
    
    @staticmethod
    def _rate_intent_match(content: Any, context: Optional[Dict] = None) -> float:
        """评估意图匹配（模拟实现）"""
        if context and 'original_intent' in context:
            return 8.0
        return 6.5
    
    @staticmethod
    def _rate_feature_completeness(content: Any, context: Optional[Dict] = None) -> float:
        """评估功能完整性（模拟实现）"""
        return 7.0
    
    @staticmethod
    def _check_misinterpretation(content: Any, context: Optional[Dict] = None) -> bool:
        """检查误解（模拟实现）"""
        return True
    
    @staticmethod
    def _rate_user_value(content: Any, context: Optional[Dict] = None) -> float:
        """评估用户价值（模拟实现）"""
        return 7.5
    
    @classmethod
    def get_criteria_set(cls, set_id: str) -> Optional[EvaluationCriteriaSet]:
        """
        获取指定的评估标准集合
        
        Args:
            set_id: 标准集合ID
            
        Returns:
            评估标准集合，如果不存在则返回None
        """
        creators = {
            "code_quality": cls.create_code_quality_criteria,
            "fact_check": cls.create_fact_check_criteria,
            "intent_alignment": cls.create_intent_alignment_criteria
        }
        
        creator = creators.get(set_id)
        if creator:
            return creator()
        return None
