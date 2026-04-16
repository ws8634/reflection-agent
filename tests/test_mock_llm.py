"""
Mock LLM 测试用例
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import unittest
from src.llm_mock import MockLLM, BaseLLM, LLMResponse, ChatMessage, ResponseRule


class TestMockLLM(unittest.TestCase):
    """Mock LLM 测试类"""
    
    def setUp(self):
        """测试前初始化"""
        self.mock_llm = MockLLM(model_name="test-mock")
    
    def test_inheritance(self):
        """测试MockLLM继承自BaseLLM"""
        self.assertIsInstance(self.mock_llm, BaseLLM)
    
    def test_generate_returns_llm_response(self):
        """测试generate方法返回LLMResponse"""
        response = self.mock_llm.generate("测试提示词")
        self.assertIsInstance(response, LLMResponse)
        self.assertIsInstance(response.content, str)
        self.assertEqual(response.model_name, "test-mock")
    
    def test_chat_returns_llm_response(self):
        """测试chat方法返回LLMResponse"""
        messages = [
            ChatMessage(role="system", content="你是一个助手"),
            ChatMessage(role="user", content="你好")
        ]
        response = self.mock_llm.chat(messages)
        self.assertIsInstance(response, LLMResponse)
    
    def test_call_method_with_string(self):
        """测试__call__方法处理字符串"""
        response = self.mock_llm("测试输入")
        self.assertIsInstance(response, LLMResponse)
    
    def test_call_method_with_messages(self):
        """测试__call__方法处理消息列表"""
        messages = [ChatMessage(role="user", content="测试")]
        response = self.mock_llm(messages)
        self.assertIsInstance(response, LLMResponse)
    
    def test_add_simple_rule(self):
        """测试添加简单规则"""
        self.mock_llm.add_simple_rule(
            pattern="测试",
            response="这是测试响应",
            priority=10
        )
        
        response = self.mock_llm.generate("这是一个测试输入")
        self.assertIn("测试", response.content)
    
    def test_regex_rule_matching(self):
        """测试正则表达式规则匹配"""
        self.mock_llm.add_simple_rule(
            pattern=r"hello|hi",
            response="你好！",
            priority=10,
            is_regex=True
        )
        
        response = self.mock_llm.generate("Hello, how are you?")
        self.assertIn("你好", response.content)
    
    def test_priority_ordering(self):
        """测试规则优先级"""
        self.mock_llm.add_simple_rule(
            pattern="测试",
            response="低优先级响应",
            priority=1
        )
        self.mock_llm.add_simple_rule(
            pattern="测试",
            response="高优先级响应",
            priority=100
        )
        
        response = self.mock_llm.generate("测试")
        self.assertIn("高优先级", response.content)
    
    def test_call_history_tracking(self):
        """测试调用历史记录"""
        initial_count = self.mock_llm.get_call_count()
        
        self.mock_llm.generate("测试1")
        self.mock_llm.generate("测试2")
        
        self.assertEqual(self.mock_llm.get_call_count(), initial_count + 2)
    
    def test_clear_history(self):
        """测试清空历史记录"""
        self.mock_llm.generate("测试")
        self.assertGreater(self.mock_llm.get_call_count(), 0)
        
        self.mock_llm.clear_history()
        self.assertEqual(self.mock_llm.get_call_count(), 0)
    
    def test_token_estimation(self):
        """测试token估算"""
        text = "这是一段测试文本"
        tokens = self.mock_llm._estimate_tokens(text)
        self.assertGreater(tokens, 0)
    
    def test_configure_for_scenario(self):
        """测试场景配置"""
        self.mock_llm.configure_for_scenario(scenario="code", quality="good")
        
        response = self.mock_llm.generate("评估代码质量")
        self.assertGreater(len(response.content), 0)
    
    def test_random_mode(self):
        """测试随机模式"""
        random_llm = MockLLM(enable_random=True, random_seed=42)
        response1 = random_llm.generate("测试1")
        response2 = random_llm.generate("测试2")
        
        self.assertIsInstance(response1, LLMResponse)
        self.assertIsInstance(response2, LLMResponse)
    
    def test_llm_response_to_dict(self):
        """测试LLMResponse的to_dict方法"""
        response = LLMResponse(
            content="测试内容",
            model_name="test-model",
            tokens_used=100,
            finish_reason="stop"
        )
        
        result = response.to_dict()
        self.assertEqual(result["content"], "测试内容")
        self.assertEqual(result["model_name"], "test-model")
        self.assertEqual(result["tokens_used"], 100)
    
    def test_chat_message_to_dict(self):
        """测试ChatMessage的to_dict方法"""
        message = ChatMessage(
            role="user",
            content="你好",
            name="test_user"
        )
        
        result = message.to_dict()
        self.assertEqual(result["role"], "user")
        self.assertEqual(result["content"], "你好")
        self.assertEqual(result["name"], "test_user")
    
    def test_response_rule_creation(self):
        """测试ResponseRule创建"""
        rule = ResponseRule(
            pattern="测试",
            response="响应",
            priority=5,
            is_regex=False
        )
        
        self.assertEqual(rule.pattern, "测试")
        self.assertEqual(rule.priority, 5)


if __name__ == "__main__":
    unittest.main()
