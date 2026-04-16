"""
ReflectorAgent 测试用例
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import unittest
from src import (
    ReflectorAgent,
    EvaluationConfig,
    RoleFactory,
    MockLLM,
    FeedbackReport,
    EvaluationPhase
)


class TestReflectorAgent(unittest.TestCase):
    """ReflectorAgent 测试类"""
    
    def setUp(self):
        """测试前初始化"""
        self.llm = MockLLM(model_name="test-mock")
        self.config = EvaluationConfig(
            role_id="intent_analyst",
            enable_llm_evaluation=True,
            enable_rule_based_evaluation=True
        )
        self.agent = ReflectorAgent(llm=self.llm, config=self.config)
    
    def test_initialization(self):
        """测试初始化"""
        self.assertIsInstance(self.agent, ReflectorAgent)
        self.assertIsNotNone(self.agent.llm)
        self.assertIsNotNone(self.agent.config)
    
    def test_evaluate_returns_feedback_report(self):
        """测试evaluate方法返回FeedbackReport"""
        original_intent = "创建一个用户登录功能"
        agent_output = "实现了用户登录功能"
        
        report = self.agent.evaluate(
            original_intent=original_intent,
            agent_output=agent_output,
            agent_type="intent"
        )
        
        self.assertIsInstance(report, FeedbackReport)
    
    def test_evaluate_with_different_agent_types(self):
        """测试不同Agent类型的评估"""
        test_cases = [
            ("code", "代码输出"),
            ("intent", "意图输出"),
            ("fact", "事实内容"),
            ("test", "测试代码"),
            ("general", "一般输出")
        ]
        
        for agent_type, output in test_cases:
            with self.subTest(agent_type=agent_type):
                report = self.agent.evaluate(
                    original_intent=f"测试{agent_type}意图",
                    agent_output=output,
                    agent_type=agent_type
                )
                self.assertIsInstance(report, FeedbackReport)
    
    def test_evaluate_with_different_roles(self):
        """测试使用不同角色进行评估"""
        roles_to_test = [
            "intent_analyst",
            "senior_software_engineer",
            "fact_checker",
            "test_engineer"
        ]
        
        original_intent = "创建一个安全的用户数据处理函数"
        agent_output = "def get_user(id): return query_db(id)"
        
        for role_id in roles_to_test:
            with self.subTest(role_id=role_id):
                config = EvaluationConfig(role_id=role_id)
                agent = ReflectorAgent(llm=self.llm, config=config)
                
                report = agent.evaluate(
                    original_intent=original_intent,
                    agent_output=agent_output,
                    agent_type="code"
                )
                
                self.assertEqual(report.role_id, role_id)
                self.assertIsInstance(report, FeedbackReport)
    
    def test_evaluation_history(self):
        """测试评估历史记录"""
        initial_history = self.agent.get_evaluation_history()
        self.assertEqual(len(initial_history), 0)
        
        self.agent.evaluate(
            original_intent="意图1",
            agent_output="输出1",
            agent_type="intent"
        )
        
        self.agent.evaluate(
            original_intent="意图2",
            agent_output="输出2",
            agent_type="code"
        )
        
        history = self.agent.get_evaluation_history()
        self.assertEqual(len(history), 2)
    
    def test_clear_history(self):
        """测试清空历史记录"""
        self.agent.evaluate(
            original_intent="测试意图",
            agent_output="测试输出",
            agent_type="intent"
        )
        
        self.assertGreater(len(self.agent.get_evaluation_history()), 0)
        
        self.agent.clear_history()
        
        self.assertEqual(len(self.agent.get_evaluation_history()), 0)
    
    def test_feedback_report_structure(self):
        """测试反馈报告的结构"""
        report = self.agent.evaluate(
            original_intent="创建登录功能",
            agent_output="实现了登录功能",
            agent_type="intent"
        )
        
        self.assertIsInstance(report.report_id, str)
        self.assertIsInstance(report.timestamp, str)
        self.assertIsInstance(report.role_name, str)
        self.assertIsInstance(report.overall_score, float)
        self.assertIsInstance(report.max_score, float)
        self.assertIsInstance(report.passed_count, int)
        self.assertIsInstance(report.partial_count, int)
        self.assertIsInstance(report.failed_count, int)
        self.assertIsInstance(report.summary, str)
        self.assertIsInstance(report.key_findings, list)
        self.assertIsInstance(report.feedback_items, list)
        self.assertIsInstance(report.improvement_suggestions, list)
    
    def test_feedback_report_grade(self):
        """测试反馈报告的等级计算"""
        report = self.agent.evaluate(
            original_intent="测试",
            agent_output="测试输出",
            agent_type="intent"
        )
        
        grade = report.get_grade()
        self.assertIn(grade, ["A", "B", "C", "D", "F", "N/A"])
    
    def test_feedback_report_to_dict(self):
        """测试反馈报告的to_dict方法"""
        report = self.agent.evaluate(
            original_intent="测试",
            agent_output="测试输出",
            agent_type="intent"
        )
        
        result = report.to_dict()
        
        self.assertIn("report_id", result)
        self.assertIn("timestamp", result)
        self.assertIn("role_name", result)
        self.assertIn("overall_score", result)
        self.assertIn("grade", result)
        self.assertIn("summary", result)
        self.assertIn("priority_summary", result)
    
    def test_feedback_report_to_markdown(self):
        """测试反馈报告的to_markdown方法"""
        report = self.agent.evaluate(
            original_intent="测试",
            agent_output="测试输出",
            agent_type="intent"
        )
        
        markdown = report.to_markdown()
        
        self.assertIsInstance(markdown, str)
        self.assertIn("# 评估报告", markdown)
        self.assertIn("## 总体评分", markdown)
    
    def test_configure_for_scenario(self):
        """测试场景配置"""
        self.agent.configure_for_scenario(scenario="code", quality="poor")
        
        report = self.agent.evaluate(
            original_intent="创建安全函数",
            agent_output="def func(): pass",
            agent_type="code"
        )
        
        self.assertIsInstance(report, FeedbackReport)
    
    def test_evaluation_config_defaults(self):
        """测试评估配置的默认值"""
        config = EvaluationConfig()
        
        self.assertEqual(config.role_id, "intent_analyst")
        self.assertIsNone(config.criteria_set_id)
        self.assertTrue(config.enable_llm_evaluation)
        self.assertTrue(config.enable_rule_based_evaluation)
        self.assertEqual(config.max_iterations, 3)
        self.assertTrue(config.require_improvement_suggestions)
        self.assertIsInstance(config.context, dict)


if __name__ == "__main__":
    unittest.main()
