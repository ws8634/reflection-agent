"""
角色系统
定义不同的评审者角色
"""

from .roles import (
    Role,
    RoleFactory,
    EvaluationDimension,
    SeverityLevel
)

__all__ = [
    "Role",
    "RoleFactory",
    "EvaluationDimension",
    "SeverityLevel"
]
