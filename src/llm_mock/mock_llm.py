"""
Mock LLM 实现
用于模拟LLM调用，支持预设响应、规则匹配和随机生成
"""

import re
import random
from typing import Any, Dict, List, Optional, Callable, Pattern, Union
from dataclasses import dataclass, field

from .base import BaseLLM, LLMResponse, ChatMessage


@dataclass
class ResponseRule:
    """
    响应规则 - 定义如何匹配输入并返回响应
    """
    pattern: Union[str, Pattern]  # 匹配模式（字符串或正则表达式）
    response: Union[str, Callable[[Any], str]]  # 响应内容或生成函数
    priority: int = 0  # 优先级，数字越大优先级越高
    is_regex: bool = False  # 是否为正则表达式
    metadata: Dict[str, Any] = field(default_factory=dict)


class MockLLM(BaseLLM):
    """
    Mock LLM 实现类
    
    功能特性：
    1. 预设响应库：预定义常见场景的响应
    2. 规则匹配：基于输入内容匹配对应响应
    3. 随机生成：支持随机生成评估结果（用于测试）
    4. 接口兼容：与BaseLLM接口完全兼容，可无缝切换真实LLM
    """
    
    def __init__(
        self, 
        model_name: str = "mock-llm",
        enable_random: bool = False,
        random_seed: Optional[int] = None,
        **kwargs
    ):
        super().__init__(model_name=model_name, **kwargs)
        self.enable_random = enable_random
        self.random_seed = random_seed
        
        if random_seed is not None:
            random.seed(random_seed)
        
        # 规则列表（按优先级排序）
        self.rules: List[ResponseRule] = []
        
        # 预设响应库
        self.preset_responses: Dict[str, str] = self._init_preset_responses()
        
        # 调用历史（用于调试和测试）
        self.call_history: List[Dict[str, Any]] = []
        
        # 注册默认规则
        self._register_default_rules()
    
    def _init_preset_responses(self) -> Dict[str, str]:
        """初始化预设响应库"""
        return {
            "code_quality_good": """
## 代码质量评估

### 总体评分：85/100

### 优点：
1. 代码结构清晰，模块划分合理
2. 命名规范，符合PEP8标准
3. 关键逻辑有注释说明

### 问题发现：
1. **错误处理不足**（严重程度：中）
   - 位置：文件处理函数中
   - 问题：缺少对文件不存在的异常处理
   - 建议：添加try-except块捕获FileNotFoundError

2. **类型注解缺失**（严重程度：低）
   - 位置：多个函数参数
   - 问题：函数参数和返回值缺少类型注解
   - 建议：为所有公共函数添加类型提示

### 改进建议：
- 添加完善的错误处理机制
- 补充类型注解提升代码可维护性
- 考虑添加单元测试覆盖关键路径
""",
            
            "code_quality_poor": """
## 代码质量评估

### 总体评分：45/100

### 优点：
1. 基本功能能够运行

### 问题发现：
1. **安全漏洞**（严重程度：高）
   - 位置：SQL查询构建
   - 问题：直接使用字符串拼接SQL，存在SQL注入风险
   - 建议：使用参数化查询或ORM框架

2. **代码重复**（严重程度：高）
   - 位置：多处相同的验证逻辑
   - 问题：相同的代码重复出现3次以上
   - 建议：抽取公共方法，遵循DRY原则

3. **命名不规范**（严重程度：中）
   - 位置：变量和函数命名
   - 问题：使用单字母变量名、拼音命名
   - 建议：使用有意义的英文命名，遵循命名规范

### 改进建议：
- 立即修复SQL注入等安全问题
- 重构重复代码，提升代码质量
- 进行代码审查，建立编码规范
""",
            
            "fact_check_accurate": """
## 事实核查报告

### 总体可信度：高（90%）

### 核查结果：
1. **陈述1**："Python是由Guido van Rossum创建的"
   - 核查结果：✅ 准确
   - 来源：Python官方文档、Guido个人博客

2. **陈述2**："Python 3.0发布于2008年"
   - 核查结果：✅ 准确
   - 来源：Python版本历史记录

3. **陈述3**："Python支持函数式编程"
   - 核查结果：✅ 准确
   - 来源：Python语言参考、权威技术文档

### 结论：
所有经过核查的陈述均为事实准确，信息来源可靠。
""",
            
            "fact_check_inaccurate": """
## 事实核查报告

### 总体可信度：低（30%）

### 核查结果：
1. **陈述1**："Python是由Microsoft开发的"
   - 核查结果：❌ 错误
   - 正确信息：Python由Guido van Rossum创建，并非Microsoft开发
   - 来源：Python官方文档

2. **陈述2**："Python不支持面向对象编程"
   - 核查结果：❌ 错误
   - 正确信息：Python从设计之初就支持面向对象编程
   - 来源：Python语言规范

3. **陈述3**："Python的缩进只是可选的风格"
   - 核查结果：❌ 错误
   - 正确信息：Python的缩进是语法的一部分，强制执行
   - 来源：PEP 8风格指南

### 结论：
多个关键陈述存在事实错误，建议重新核实信息来源。
""",
            
            "test_coverage_good": """
## 测试覆盖率评估

### 总体评分：92/100

### 覆盖率统计：
- 行覆盖率：92%
- 分支覆盖率：88%
- 函数覆盖率：95%

### 优势：
1. 核心业务逻辑覆盖率高（95%+）
2. 边界条件测试充分
3. 异常场景有覆盖

### 建议：
1. 补充一些边缘输入的测试用例
2. 考虑添加性能测试和集成测试
""",
            
            "intent_alignment_good": """
## 意图一致性评估

### 总体评分：88/100

### 原始意图：
"创建一个用户登录功能，支持邮箱和密码登录"

### 产出分析：
1. ✅ 功能完整性：实现了邮箱密码登录
2. ✅ 输入验证：添加了邮箱格式验证
3. ✅ 错误处理：包含登录失败的提示

### 差距分析：
- 实现了核心需求
- 可以考虑添加：密码强度检查、登录尝试限制等增强功能

### 结论：
产出与原始意图高度一致，满足核心需求。
""",
            
            "intent_alignment_poor": """
## 意图一致性评估

### 总体评分：35/100

### 原始意图：
"创建一个用户登录功能，支持邮箱和密码登录"

### 产出分析：
1. ❌ 功能偏差：实现的是手机号验证码登录，而非邮箱密码登录
2. ⚠️ 功能缺失：缺少密码登录的完整流程
3. ⚠️ 界面不一致：与需求描述的界面布局差异较大

### 差距分析：
- 核心功能理解错误：将邮箱密码登录理解为手机号登录
- 缺少需求确认环节
- 实现与原始意图存在显著偏差

### 改进建议：
1. 重新理解原始需求
2. 与需求方确认关键功能点
3. 按照原始意图重新实现登录功能
""",
            
            "default_evaluation": """
## 综合评估报告

### 评估概要：
本次评估基于提供的内容进行多维度分析。

### 主要发现：
1. 内容结构相对完整
2. 部分细节可以进一步优化
3. 建议添加更多实际案例支撑

### 改进建议：
- 增强内容的深度和广度
- 添加具体的数据和案例
- 优化整体结构和逻辑
"""
        }
    
    def _register_default_rules(self):
        """注册默认的响应规则"""
        default_rules = [
            ResponseRule(
                pattern=r"(代码质量|code.*quality|review.*code)",
                response=lambda m: self.preset_responses["code_quality_good"],
                priority=10,
                is_regex=True
            ),
            ResponseRule(
                pattern=r"(事实核查|fact.*check|accuracy|准确)",
                response=lambda m: self.preset_responses["fact_check_accurate"],
                priority=10,
                is_regex=True
            ),
            ResponseRule(
                pattern=r"(测试|test.*coverage|单元测试)",
                response=lambda m: self.preset_responses["test_coverage_good"],
                priority=10,
                is_regex=True
            ),
            ResponseRule(
                pattern=r"(意图|intent.*alignment|一致|差距)",
                response=lambda m: self.preset_responses["intent_alignment_good"],
                priority=10,
                is_regex=True
            ),
        ]
        
        for rule in default_rules:
            self.add_rule(rule)
    
    def add_rule(self, rule: ResponseRule):
        """添加响应规则"""
        self.rules.append(rule)
        # 按优先级排序（高优先级在前）
        self.rules.sort(key=lambda x: x.priority, reverse=True)
    
    def add_simple_rule(
        self, 
        pattern: str, 
        response: str, 
        priority: int = 0,
        is_regex: bool = False
    ):
        """添加简单规则（便捷方法）"""
        rule = ResponseRule(
            pattern=pattern,
            response=response,
            priority=priority,
            is_regex=is_regex
        )
        self.add_rule(rule)
    
    def _match_rule(self, input_text: str) -> Optional[ResponseRule]:
        """匹配输入文本对应的规则"""
        for rule in self.rules:
            if rule.is_regex:
                # 正则表达式匹配
                if re.search(rule.pattern, input_text, re.IGNORECASE):
                    return rule
            else:
                # 简单字符串包含匹配
                if str(rule.pattern).lower() in input_text.lower():
                    return rule
        return None
    
    def _generate_response(self, input_text: str, **kwargs) -> str:
        """生成响应内容"""
        # 1. 尝试匹配规则
        matched_rule = self._match_rule(input_text)
        
        if matched_rule:
            # 执行匹配到的响应
            if callable(matched_rule.response):
                return matched_rule.response(input_text)
            else:
                return str(matched_rule.response)
        
        # 2. 如果启用随机模式，随机选择响应
        if self.enable_random:
            return self._generate_random_response(input_text)
        
        # 3. 返回默认响应
        return self.preset_responses["default_evaluation"]
    
    def _generate_random_response(self, input_text: str) -> str:
        """随机生成响应（用于测试场景）"""
        responses = list(self.preset_responses.values())
        return random.choice(responses)
    
    def generate(self, prompt: str, **kwargs) -> LLMResponse:
        """
        实现BaseLLM的generate方法
        
        Args:
            prompt: 输入提示词
            **kwargs: 额外参数
            
        Returns:
            LLMResponse对象
        """
        # 记录调用历史
        self.call_history.append({
            "type": "generate",
            "input": prompt,
            "kwargs": kwargs,
            "timestamp": self._get_timestamp()
        })
        
        # 生成响应
        content = self._generate_response(prompt, **kwargs)
        
        # 计算模拟的token数量
        tokens_used = self._estimate_tokens(prompt) + self._estimate_tokens(content)
        
        return LLMResponse(
            content=content.strip(),
            model_name=self.model_name,
            tokens_used=tokens_used,
            finish_reason="stop",
            metadata={
                "mock_mode": True,
                "rules_applied": len(self.rules),
                "random_enabled": self.enable_random
            }
        )
    
    def chat(self, messages: List[ChatMessage], **kwargs) -> LLMResponse:
        """
        实现BaseLLM的chat方法
        
        Args:
            messages: 消息历史列表
            **kwargs: 额外参数
            
        Returns:
            LLMResponse对象
        """
        # 记录调用历史
        self.call_history.append({
            "type": "chat",
            "input": [m.to_dict() for m in messages],
            "kwargs": kwargs,
            "timestamp": self._get_timestamp()
        })
        
        # 将消息列表转换为文本进行匹配
        combined_text = "\n".join([
            f"[{m.role}]: {m.content}" 
            for m in messages
        ])
        
        # 生成响应
        content = self._generate_response(combined_text, **kwargs)
        
        # 计算模拟的token数量
        total_text = combined_text + content
        tokens_used = self._estimate_tokens(total_text)
        
        return LLMResponse(
            content=content.strip(),
            model_name=self.model_name,
            tokens_used=tokens_used,
            finish_reason="stop",
            metadata={
                "mock_mode": True,
                "message_count": len(messages),
                "random_enabled": self.enable_random
            }
        )
    
    def _estimate_tokens(self, text: str) -> int:
        """
        估算token数量（模拟）
        简单按字符数估算：英文约4字符/1token，中文约2字符/1token
        """
        if not text:
            return 0
        
        # 简单估算
        char_count = len(text)
        chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
        other_chars = char_count - chinese_chars
        
        estimated = (chinese_chars // 2) + (other_chars // 4)
        return max(estimated, 1)
    
    def _get_timestamp(self) -> str:
        """获取时间戳"""
        from datetime import datetime
        return datetime.now().isoformat()
    
    def clear_history(self):
        """清空调用历史"""
        self.call_history = []
    
    def get_call_count(self) -> int:
        """获取调用次数"""
        return len(self.call_history)
    
    def configure_for_scenario(self, scenario: str, quality: str = "good"):
        """
        为特定场景配置Mock LLM
        
        Args:
            scenario: 场景类型 ("code", "fact", "test", "intent")
            quality: 质量级别 ("good", "poor")
        """
        scenario_map = {
            "code": {
                "good": "code_quality_good",
                "poor": "code_quality_poor"
            },
            "fact": {
                "good": "fact_check_accurate",
                "poor": "fact_check_inaccurate"
            },
            "test": {
                "good": "test_coverage_good",
                "poor": "test_coverage_good"  # 目前只有good版本
            },
            "intent": {
                "good": "intent_alignment_good",
                "poor": "intent_alignment_poor"
            }
        }
        
        key = scenario_map.get(scenario, {}).get(quality)
        if key and key in self.preset_responses:
            # 添加一个高优先级规则，强制返回该场景的响应
            self.add_simple_rule(
                pattern="",  # 匹配任何内容
                response=self.preset_responses[key],
                priority=100,
                is_regex=False
            )
