"""
反馈生成器
生成结构化的评估反馈报告
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from ..criteria.criteria import CriterionResult, EvaluationResult
from ..roles.roles import Role, SeverityLevel


class FeedbackPriority(Enum):
    """反馈优先级枚举"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class FeedbackItem:
    """
    单个反馈项
    """
    id: str
    title: str
    description: str
    priority: FeedbackPriority
    category: str
    location: Optional[str] = None
    evidence: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)
    severity_level: SeverityLevel = SeverityLevel.MEDIUM
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "priority": self.priority.value,
            "category": self.category,
            "location": self.location,
            "evidence": self.evidence,
            "suggestions": self.suggestions,
            "severity_level": self.severity_level.value,
            "metadata": self.metadata
        }


@dataclass
class FeedbackReport:
    """
    完整的反馈报告
    """
    report_id: str
    timestamp: str
    role_name: str
    role_id: str
    
    overall_score: float
    max_score: float
    passed_count: int
    partial_count: int
    failed_count: int
    
    summary: str
    key_findings: List[str]
    feedback_items: List[FeedbackItem]
    improvement_suggestions: List[str]
    
    raw_results: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def get_grade(self) -> str:
        """
        根据总分获取等级评价
        
        Returns:
            等级字符串（A, B, C, D, F）
        """
        if self.max_score == 0:
            return "N/A"
        
        percentage = (self.overall_score / self.max_score) * 100
        
        if percentage >= 90:
            return "A"
        elif percentage >= 80:
            return "B"
        elif percentage >= 70:
            return "C"
        elif percentage >= 60:
            return "D"
        else:
            return "F"
    
    def get_priority_summary(self) -> Dict[str, int]:
        """
        按优先级统计反馈项
        
        Returns:
            各优先级的数量统计
        """
        summary = {
            "critical": 0,
            "high": 0,
            "medium": 0,
            "low": 0
        }
        
        for item in self.feedback_items:
            summary[item.priority.value] += 1
        
        return summary
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "report_id": self.report_id,
            "timestamp": self.timestamp,
            "role_name": self.role_name,
            "role_id": self.role_id,
            "overall_score": self.overall_score,
            "max_score": self.max_score,
            "grade": self.get_grade(),
            "passed_count": self.passed_count,
            "partial_count": self.partial_count,
            "failed_count": self.failed_count,
            "summary": self.summary,
            "key_findings": self.key_findings,
            "feedback_items": [item.to_dict() for item in self.feedback_items],
            "improvement_suggestions": self.improvement_suggestions,
            "priority_summary": self.get_priority_summary(),
            "raw_results": self.raw_results,
            "metadata": self.metadata
        }
    
    def to_markdown(self) -> str:
        """
        生成Markdown格式的报告
        
        Returns:
            Markdown字符串
        """
        lines = [
            f"# 评估报告",
            "",
            f"**报告ID**: {self.report_id}",
            f"**生成时间**: {self.timestamp}",
            f"**评审角色**: {self.role_name}",
            "",
            "## 总体评分",
            "",
            f"- **总分**: {self.overall_score:.1f}/{self.max_score:.1f}",
            f"- **等级**: {self.get_grade()}",
            f"- **通过项**: {self.passed_count}",
            f"- **部分通过**: {self.partial_count}",
            f"- **未通过**: {self.failed_count}",
            "",
        ]
        
        priority_summary = self.get_priority_summary()
        lines.extend([
            "## 问题统计",
            "",
            f"- 🔴 严重: {priority_summary['critical']}",
            f"- 🟠 高: {priority_summary['high']}",
            f"- 🟡 中: {priority_summary['medium']}",
            f"- 🟢 低: {priority_summary['low']}",
            "",
        ])
        
        lines.extend([
            "## 摘要",
            "",
            self.summary,
            "",
        ])
        
        if self.key_findings:
            lines.extend([
                "## 关键发现",
                "",
            ])
            for i, finding in enumerate(self.key_findings, 1):
                lines.append(f"{i}. {finding}")
            lines.append("")
        
        if self.feedback_items:
            lines.extend([
                "## 详细反馈",
                "",
            ])
            
            for item in self.feedback_items:
                priority_icon = {
                    "critical": "🔴",
                    "high": "🟠",
                    "medium": "🟡",
                    "low": "🟢"
                }.get(item.priority.value, "⚪")
                
                lines.extend([
                    f"### {priority_icon} {item.title}",
                    "",
                    f"**优先级**: {item.priority.value}",
                    f"**类别**: {item.category}",
                    "",
                    f"**描述**: {item.description}",
                    "",
                ])
                
                if item.location:
                    lines.append(f"**位置**: {item.location}")
                    lines.append("")
                
                if item.evidence:
                    lines.append("**证据**:")
                    for ev in item.evidence:
                        lines.append(f"- {ev}")
                    lines.append("")
                
                if item.suggestions:
                    lines.append("**建议**:")
                    for sug in item.suggestions:
                        lines.append(f"- {sug}")
                    lines.append("")
        
        if self.improvement_suggestions:
            lines.extend([
                "## 改进建议",
                "",
            ])
            for i, suggestion in enumerate(self.improvement_suggestions, 1):
                lines.append(f"{i}. {suggestion}")
            lines.append("")
        
        return "\n".join(lines)


class FeedbackGenerator:
    """
    反馈生成器
    将评估结果转换为结构化的反馈报告
    """
    
    def __init__(self):
        self._item_counter = 0
    
    def generate_report(
        self,
        results: List[CriterionResult],
        role: Role,
        overall_score: float,
        max_score: float = 100.0,
        context: Optional[Dict[str, Any]] = None
    ) -> FeedbackReport:
        """
        生成完整的反馈报告
        
        Args:
            results: 评估结果列表
            role: 评审者角色
            overall_score: 总体评分
            max_score: 满分
            context: 上下文信息
            
        Returns:
            反馈报告对象
        """
        passed_count = sum(1 for r in results if r.result == EvaluationResult.PASS)
        partial_count = sum(1 for r in results if r.result == EvaluationResult.PARTIAL)
        failed_count = sum(1 for r in results if r.result == EvaluationResult.FAIL)
        
        feedback_items = self._generate_feedback_items(results, role)
        
        summary = self._generate_summary(
            overall_score, max_score, passed_count, partial_count, failed_count
        )
        
        key_findings = self._extract_key_findings(results, feedback_items)
        
        improvement_suggestions = self._generate_improvement_suggestions(
            feedback_items, role
        )
        
        report_id = self._generate_report_id()
        
        report = FeedbackReport(
            report_id=report_id,
            timestamp=datetime.now().isoformat(),
            role_name=role.name,
            role_id=role.id,
            overall_score=overall_score,
            max_score=max_score,
            passed_count=passed_count,
            partial_count=partial_count,
            failed_count=failed_count,
            summary=summary,
            key_findings=key_findings,
            feedback_items=feedback_items,
            improvement_suggestions=improvement_suggestions,
            raw_results=[r.to_dict() for r in results]
        )
        
        return report
    
    def _generate_feedback_items(
        self,
        results: List[CriterionResult],
        role: Role
    ) -> List[FeedbackItem]:
        """
        从评估结果生成反馈项
        """
        items = []
        
        for result in results:
            if result.result in [EvaluationResult.FAIL, EvaluationResult.PARTIAL]:
                self._item_counter += 1
                
                priority = self._determine_priority(result)
                
                item = FeedbackItem(
                    id=f"FB-{self._item_counter:04d}",
                    title=f"{result.criterion_name} 问题",
                    description=result.details,
                    priority=priority,
                    category=result.criterion_id,
                    evidence=result.evidence,
                    suggestions=result.suggestions,
                    metadata=result.metadata
                )
                items.append(item)
        
        return items
    
    def _determine_priority(self, result: CriterionResult) -> FeedbackPriority:
        """
        根据评估结果确定优先级
        """
        if result.result == EvaluationResult.FAIL:
            score_ratio = result.score / result.max_score if result.max_score > 0 else 0
            if score_ratio < 0.3:
                return FeedbackPriority.CRITICAL
            elif score_ratio < 0.5:
                return FeedbackPriority.HIGH
            else:
                return FeedbackPriority.MEDIUM
        elif result.result == EvaluationResult.PARTIAL:
            return FeedbackPriority.MEDIUM
        else:
            return FeedbackPriority.LOW
    
    def _generate_summary(
        self,
        score: float,
        max_score: float,
        passed: int,
        partial: int,
        failed: int
    ) -> str:
        """
        生成评估摘要
        """
        percentage = (score / max_score) * 100 if max_score > 0 else 0
        
        if percentage >= 90:
            quality = "优秀"
        elif percentage >= 80:
            quality = "良好"
        elif percentage >= 70:
            quality = "一般"
        elif percentage >= 60:
            quality = "及格"
        else:
            quality = "需要改进"
        
        total = passed + partial + failed
        
        summary_parts = [
            f"本次评估总体评分为 {score:.1f}/{max_score:.1f} ({percentage:.1f}%)，",
            f"评级为「{quality}」。",
        ]
        
        if total > 0:
            summary_parts.append(
                f"共评估 {total} 项标准，其中 {passed} 项通过，"
                f"{partial} 项部分通过，{failed} 项未通过。"
            )
        
        if failed > 0:
            summary_parts.append(
                f"发现 {failed} 项需要立即关注的问题，"
                f"建议优先处理这些问题。"
            )
        elif partial > 0:
            summary_parts.append(
                f"有 {partial} 项存在部分问题，建议逐步改进。"
            )
        else:
            summary_parts.append(
                "所有评估项均通过，整体表现优秀。"
            )
        
        return " ".join(summary_parts)
    
    def _extract_key_findings(
        self,
        results: List[CriterionResult],
        feedback_items: List[FeedbackItem]
    ) -> List[str]:
        """
        提取关键发现
        """
        findings = []
        
        critical_items = [
            item for item in feedback_items 
            if item.priority in [FeedbackPriority.CRITICAL, FeedbackPriority.HIGH]
        ]
        
        for item in critical_items[:5]:
            findings.append(f"{item.title}: {item.description[:100]}...")
        
        return findings
    
    def _generate_improvement_suggestions(
        self,
        feedback_items: List[FeedbackItem],
        role: Role
    ) -> List[str]:
        """
        生成改进建议
        """
        suggestions = []
        
        critical_items = [
            item for item in feedback_items 
            if item.priority == FeedbackPriority.CRITICAL
        ]
        
        if critical_items:
            suggestions.append(
                "🔴 优先处理严重问题：建议立即修复发现的严重问题，"
                "这些问题可能影响系统的安全性、稳定性或核心功能。"
            )
        
        high_items = [
            item for item in feedback_items 
            if item.priority == FeedbackPriority.HIGH
        ]
        
        if high_items:
            suggestions.append(
                "🟠 处理高优先级问题：建议在近期修复高优先级问题，"
                "这些问题会显著影响质量。"
            )
        
        all_suggestions = []
        for item in feedback_items:
            all_suggestions.extend(item.suggestions)
        
        if all_suggestions:
            suggestions.extend(all_suggestions[:3])
        
        suggestions.append(
            "📋 建议建立持续改进机制：定期进行代码审查、"
            "建立质量门禁、持续监控关键指标。"
        )
        
        return suggestions
    
    def _generate_report_id(self) -> str:
        """生成报告ID"""
        import uuid
        return f"RPT-{uuid.uuid4().hex[:8].upper()}"
