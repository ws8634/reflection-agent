"""
LLM 接口基类
定义LLM调用的标准接口，支持Mock和真实LLM的无缝切换
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Union
from dataclasses import dataclass, field


@dataclass
class LLMResponse:
    """LLM响应的标准化数据结构"""
    content: str
    model_name: str = "mock-llm"
    tokens_used: int = 0
    finish_reason: str = "stop"
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __str__(self) -> str:
        return self.content
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "content": self.content,
            "model_name": self.model_name,
            "tokens_used": self.tokens_used,
            "finish_reason": self.finish_reason,
            "metadata": self.metadata
        }


@dataclass
class ChatMessage:
    """聊天消息的标准化数据结构"""
    role: str  # "system", "user", "assistant"
    content: str
    name: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        result = {"role": self.role, "content": self.content}
        if self.name:
            result["name"] = self.name
        return result


class BaseLLM(ABC):
    """LLM接口基类 - 所有LLM实现（包括Mock和真实）都需要继承此类"""
    
    def __init__(self, model_name: str = "base-llm", **kwargs):
        self.model_name = model_name
        self.config = kwargs
    
    @abstractmethod
    def generate(
        self, 
        prompt: str, 
        **kwargs
    ) -> LLMResponse:
        """
        生成文本响应
        
        Args:
            prompt: 输入提示词
            **kwargs: 额外参数（temperature, max_tokens等）
            
        Returns:
            LLMResponse对象
        """
        pass
    
    @abstractmethod
    def chat(
        self, 
        messages: List[ChatMessage], 
        **kwargs
    ) -> LLMResponse:
        """
        多轮对话生成
        
        Args:
            messages: 消息历史列表
            **kwargs: 额外参数
            
        Returns:
            LLMResponse对象
        """
        pass
    
    def __call__(
        self, 
        input_data: Union[str, List[ChatMessage]], 
        **kwargs
    ) -> LLMResponse:
        """
        统一调用接口
        
        Args:
            input_data: 字符串或消息列表
            **kwargs: 额外参数
            
        Returns:
            LLMResponse对象
        """
        if isinstance(input_data, str):
            return self.generate(input_data, **kwargs)
        elif isinstance(input_data, list):
            return self.chat(input_data, **kwargs)
        else:
            raise ValueError(f"不支持的输入类型: {type(input_data)}")
