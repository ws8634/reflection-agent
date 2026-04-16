"""
LLM 模拟层
用于模拟LLM调用，支持预设响应、规则匹配等
"""

from .base import BaseLLM, LLMResponse, ChatMessage
from .mock_llm import MockLLM, ResponseRule

__all__ = [
    "BaseLLM",
    "LLMResponse",
    "ChatMessage",
    "MockLLM",
    "ResponseRule"
]
