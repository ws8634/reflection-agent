"""
基本使用示例
展示如何使用ReflectorAgent评估其他Agent的产出
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import (
    ReflectorAgent,
    EvaluationConfig,
    RoleFactory,
    MockLLM
)


def example_evaluate_intent_agent():
    """
    示例1: 评估意图Agent的产出
    场景：评估一个意图Agent是否正确理解了用户的原始需求
    """
    print("=" * 60)
    print("示例1: 评估意图Agent的产出")
    print("=" * 60)
    
    original_intent = """
    我需要一个用户登录功能，具体要求：
    1. 支持邮箱和密码登录
    2. 有邮箱格式验证
    3. 有密码长度验证（至少8位）
    4. 登录失败时有友好的错误提示
    5. 登录成功后跳转到主页
    """
    
    agent_output = """
    我为您创建了一个用户登录系统：

    功能实现：
    1. 手机号验证码登录 - 用户输入手机号和收到的验证码即可登录
    2. 验证码有效期5分钟
    3. 登录成功后显示欢迎界面
    4. 支持记住登录状态

    代码示例：
    def login_with_phone(phone, code):
        if verify_code(phone, code):
            create_session()
            return "登录成功"
        return "验证码错误"
    """
    
    llm = MockLLM(model_name="mock-evaluator", enable_random=False)
    
    config = EvaluationConfig(
        role_id="intent_analyst",
        enable_llm_evaluation=True,
        enable_rule_based_evaluation=True
    )
    
    agent = ReflectorAgent(llm=llm, config=config)
    
    print("\n原始意图:")
    print(original_intent.strip())
    
    print("\n" + "-" * 40 + "\n")
    
    print("Agent产出:")
    print(agent_output.strip())
    
    print("\n" + "-" * 40 + "\n")
    
    print("正在执行评估...")
    
    report = agent.evaluate(
        original_intent=original_intent,
        agent_output=agent_output,
        agent_type="intent"
    )
    
    print("\n评估完成！")
    print("\n" + "=" * 60)
    print("评估报告摘要")
    print("=" * 60)
    
    print(f"\n总体评分: {report.overall_score:.1f}/{report.max_score:.1f}")
    print(f"等级: {report.get_grade()}")
    print(f"评审角色: {report.role_name}")
    
    print(f"\n通过项: {report.passed_count}")
    print(f"部分通过: {report.partial_count}")
    print(f"未通过: {report.failed_count}")
    
    print(f"\n摘要: {report.summary}")
    
    if report.feedback_items:
        print(f"\n发现的问题 ({len(report.feedback_items)} 项):")
        for item in report.feedback_items:
            priority_icon = {
                "critical": "🔴",
                "high": "🟠",
                "medium": "🟡",
                "low": "🟢"
            }.get(item.priority.value, "⚪")
            print(f"  {priority_icon} [{item.priority.value.upper()}] {item.title}")
            print(f"     - {item.description}")
    
    print("\n改进建议:")
    for i, suggestion in enumerate(report.improvement_suggestions, 1):
        print(f"  {i}. {suggestion}")
    
    print("\n" + "=" * 60)
    
    return report


def example_evaluate_code_quality():
    """
    示例2: 使用高级软件工程师角色评估代码质量
    """
    print("\n" + "=" * 60)
    print("示例2: 评估代码质量（高级软件工程师角色）")
    print("=" * 60)
    
    original_intent = """
    请创建一个安全的用户数据处理函数，要求：
    1. 从数据库查询用户信息
    2. 对输入参数进行验证
    3. 有适当的错误处理
    4. 返回格式化的用户数据
    """
    
    agent_output = """
    def get_user_data(user_id):
        conn = create_connection()
        cursor = conn.cursor()
        
        query = "SELECT * FROM users WHERE id = " + str(user_id)
        cursor.execute(query)
        
        result = cursor.fetchone()
        
        user = {
            "id": result[0],
            "name": result[1],
            "email": result[2]
        }
        
        return user
    """
    
    llm = MockLLM(model_name="mock-code-reviewer")
    llm.configure_for_scenario(scenario="code", quality="poor")
    
    config = EvaluationConfig(
        role_id="senior_software_engineer",
        enable_llm_evaluation=True,
        enable_rule_based_evaluation=True
    )
    
    agent = ReflectorAgent(llm=llm, config=config)
    
    print("\n待评估代码:")
    print(agent_output.strip())
    
    print("\n正在执行代码质量评估...")
    
    report = agent.evaluate(
        original_intent=original_intent,
        agent_output=agent_output,
        agent_type="code"
    )
    
    print(f"\n总体评分: {report.overall_score:.1f}/{report.max_score:.1f}")
    print(f"等级: {report.get_grade()}")
    print(f"评审角色: {report.role_name}")
    
    print(f"\n摘要: {report.summary}")
    
    print("\n" + "=" * 60)
    
    return report


def example_custom_role():
    """
    示例3: 创建自定义角色进行评估
    """
    print("\n" + "=" * 60)
    print("示例3: 使用自定义角色进行评估")
    print("=" * 60)
    
    from src import EvaluationDimension, SeverityLevel
    
    custom_role = RoleFactory.create_custom_role(
        role_id="security_auditor",
        name="安全审计员",
        description="你是一位专业的安全审计员，专注于发现代码中的安全漏洞和潜在风险。",
        dimensions=[
            EvaluationDimension(
                id="injection_risk",
                name="注入风险",
                description="检查是否存在SQL注入、XSS等注入漏洞",
                weight=2.0,
                severity_level=SeverityLevel.CRITICAL,
                check_items=[
                    "是否使用参数化查询",
                    "是否对用户输入进行验证",
                    "是否存在动态SQL拼接"
                ]
            ),
            EvaluationDimension(
                id="data_protection",
                name="数据保护",
                description="检查敏感数据是否被适当保护",
                weight=1.5,
                severity_level=SeverityLevel.HIGH,
                check_items=[
                    "密码是否加密存储",
                    "敏感数据是否脱敏",
                    "是否存在日志泄露敏感信息"
                ]
            )
        ],
        focus_areas=["安全漏洞", "数据保护", "最佳实践"]
    )
    
    print(f"已创建自定义角色: {custom_role.name}")
    print(f"角色描述: {custom_role.description}")
    
    print(f"\n评估维度 ({len(custom_role.evaluation_dimensions)} 个):")
    for dim in custom_role.evaluation_dimensions:
        print(f"  - {dim.name} (权重: {dim.weight}, 严重程度: {dim.severity_level.value})")
    
    print("\n" + "=" * 60)
    
    return custom_role


def main():
    """
    运行所有示例
    """
    print("ReflectorAgent 通用评审者智能体 - 使用示例")
    print("=" * 60)
    
    example_evaluate_intent_agent()
    
    example_evaluate_code_quality()
    
    example_custom_role()
    
    print("\n" + "=" * 60)
    print("所有示例运行完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
