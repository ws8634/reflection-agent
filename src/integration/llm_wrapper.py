"""
LLM客户端包装器
将ai-native-agents的LLMClient适配到ReflectorAgent的BaseLLM接口
"""

from typing import Any, Dict, List, Optional

from ..llm_mock.base import BaseLLM, LLMResponse, ChatMessage


class LLMClientWrapper(BaseLLM):
    """
    LLMClient包装器
    
    将ai-native-agents系统的LLMClient适配到ReflectorAgent的BaseLLM接口，
    实现无缝集成。
    
    使用示例：
        >>> from common.llm.llm_client import LLMClient
        >>> from src.integration import LLMClientWrapper
        >>> 
        >>> native_client = LLMClient(backend="kimi")
        >>> wrapped_llm = LLMClientWrapper(native_client)
        >>> 
        >>> response = wrapped_llm.generate("你好")
        >>> print(response.content)
    """
    
    def __init__(
        self,
        native_llm_client: Any,
        model_name: Optional[str] = None
    ):
        """
        初始化包装器
        
        Args:
            native_llm_client: ai-native-agents系统的LLMClient实例
            model_name: 模型名称（可选，默认从native_client获取）
        """
        self._native_client = native_llm_client
        
        actual_model_name = model_name
        if actual_model_name is None:
            actual_model_name = getattr(native_llm_client, 'model', 'unknown-model')
        
        super().__init__(model_name=actual_model_name)
        
        self._call_history: List[Dict[str, Any]] = []
    
    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> LLMResponse:
        """
        生成文本响应
        
        Args:
            prompt: 用户提示
            system_prompt: 系统提示
            temperature: 温度参数
            max_tokens: 最大token数
            **kwargs: 其他参数
            
        Returns:
            LLMResponse对象
        """
        self._call_history.append({
            "type": "generate",
            "prompt": prompt,
            "system_prompt": system_prompt,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "kwargs": kwargs
        })
        
        generate_kwargs = {}
        if system_prompt is not None:
            generate_kwargs["system_prompt"] = system_prompt
        if temperature is not None:
            generate_kwargs["temperature"] = temperature
        if max_tokens is not None:
            generate_kwargs["max_tokens"] = max_tokens
        
        agent_name = kwargs.get("agent_name", "ReflectorAgent")
        
        try:
            content = self._native_client.generate(
                prompt=prompt,
                agent_name=agent_name,
                **generate_kwargs
            )
            
            tokens_used = self._estimate_tokens(prompt) + self._estimate_tokens(content)
            
            return LLMResponse(
                content=content,
                model_name=self.model_name,
                tokens_used=tokens_used,
                finish_reason="stop",
                metadata={
                    "wrapped": True,
                    "native_backend": getattr(self._native_client, 'backend', 'unknown'),
                    "temperature": temperature,
                    "max_tokens": max_tokens
                }
            )
            
        except Exception as e:
            return LLMResponse(
                content=f"LLM调用失败: {str(e)}",
                model_name=self.model_name,
                tokens_used=0,
                finish_reason="error",
                metadata={
                    "wrapped": True,
                    "error": str(e)
                }
            )
    
    def chat(
        self,
        messages: List[ChatMessage],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> LLMResponse:
        """
        多轮对话生成
        
        注意：LLMClient的generate方法也支持system_prompt，
        这里我们将消息列表转换为prompt + system_prompt的形式。
        
        Args:
            messages: 消息历史列表
            temperature: 温度参数
            max_tokens: 最大token数
            **kwargs: 其他参数
            
        Returns:
            LLMResponse对象
        """
        self._call_history.append({
            "type": "chat",
            "messages": [m.to_dict() for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens
        })
        
        system_prompt = None
        user_messages = []
        
        for msg in messages:
            if msg.role == "system":
                system_prompt = msg.content
            elif msg.role == "user":
                user_messages.append(msg.content)
            elif msg.role == "assistant":
                user_messages.append(f"[助手回复]: {msg.content}")
        
        combined_prompt = "\n\n".join(user_messages) if user_messages else ""
        
        return self.generate(
            prompt=combined_prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )
    
    def _estimate_tokens(self, text: str) -> int:
        """
        估算token数量（模拟）
        """
        if not text:
            return 0
        
        char_count = len(text)
        chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
        other_chars = char_count - chinese_chars
        
        estimated = (chinese_chars // 2) + (other_chars // 4)
        return max(estimated, 1)
    
    def get_call_count(self) -> int:
        """获取调用次数"""
        return len(self._call_history)
    
    def get_native_client(self) -> Any:
        """获取原始的LLMClient实例"""
        return self._native_client
