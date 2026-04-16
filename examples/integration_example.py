"""
与ai-native-agents系统的集成示例
展示如何将ReflectorAgent集成到现有系统中
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def example_1_basic_adapter():
    """
    示例1: 直接使用ReflectorAgentAdapter
    不需要注册到AgentRegistry，直接使用
    """
    print("=" * 60)
    print("示例1: 直接使用ReflectorAgentAdapter")
    print("=" * 60)
    
    from src.integration import ReflectorAgentAdapter
    
    adapter = ReflectorAgentAdapter(
        enable_ai_analysis=True,
        use_mock_llm=True
    )
    
    original_intent = """
    创建一个用户登录功能：
    1. 支持邮箱和密码登录
    2. 有邮箱格式验证
    3. 有密码长度验证（至少8位）
    4. 登录失败时有友好的错误提示
    """
    
    agent_output = """
    实现了手机号验证码登录功能：
    
    def login_with_phone(phone, code):
        if verify_code(phone, code):
            create_session()
            return "登录成功"
        return "验证码错误"
    """
    
    print("\n原始意图:")
    print(original_intent.strip())
    
    print("\nAgent产出 (有偏差):")
    print(agent_output.strip())
    
    print("\n--- 使用意图分析师角色评估 ---")
    result = adapter.evaluate_intent(
        original_intent=original_intent,
        agent_output=agent_output
    )
    
    if result.get('success'):
        data = result.get('data', {})
        print(f"\n✅ 评估完成!")
        print(f"   评分: {data.get('score'):.1f}/{data.get('max_score'):.1f}")
        print(f"   等级: {data.get('grade')}")
        print(f"   摘要: {data.get('summary')[:150]}...")
        
        priority_summary = data.get('priority_summary', {})
        print(f"\n   问题统计:")
        print(f"   - 严重: {priority_summary.get('critical', 0)}")
        print(f"   - 高: {priority_summary.get('high', 0)}")
        print(f"   - 中: {priority_summary.get('medium', 0)}")
        print(f"   - 低: {priority_summary.get('low', 0)}")
    else:
        print(f"\n❌ 评估失败: {result.get('message')}")
    
    print("\n" + "=" * 60)
    return result


def example_2_llm_client_wrapper():
    """
    示例2: 使用LLMClientWrapper包装现有LLMClient
    展示如何将ai-native-agents的LLMClient适配到ReflectorAgent
    """
    print("\n" + "=" * 60)
    print("示例2: LLMClientWrapper - 包装现有LLMClient")
    print("=" * 60)
    
    from src.integration import LLMClientWrapper
    from src.llm_mock import MockLLM
    
    mock_native_llm = MockLLM(model_name="mock-native-llm")
    
    wrapper = LLMClientWrapper(mock_native_llm)
    
    print("\n测试LLMClientWrapper:")
    response = wrapper.generate("你好，请介绍一下自己")
    
    print(f"模型名称: {wrapper.model_name}")
    print(f"响应内容: {response.content[:100]}...")
    print(f"Token使用: {response.tokens_used}")
    
    print("\n测试多轮对话:")
    from src.llm_mock import ChatMessage
    messages = [
        ChatMessage(role="system", content="你是一个助手"),
        ChatMessage(role="user", content="你好"),
    ]
    chat_response = wrapper.chat(messages)
    print(f"对话响应: {chat_response.content[:100]}...")
    
    print(f"\n调用次数: {wrapper.get_call_count()}")
    
    print("\n" + "=" * 60)
    return wrapper


def example_3_workflow():
    """
    示例3: 使用AgentEvaluationWorkflow评估多个Agent的产出
    展示如何同时评估意图Agent、代码扫描Agent、测试Agent的产出
    """
    print("\n" + "=" * 60)
    print("示例3: AgentEvaluationWorkflow - 多Agent协同评估")
    print("=" * 60)
    
    from src.integration import create_evaluation_pipeline
    
    original_intent = """
    创建一个安全的用户数据处理模块：
    
    需求：
    1. 从数据库查询用户信息
    2. 对输入参数进行严格验证
    3. 使用参数化查询防止SQL注入
    4. 添加完善的错误处理
    5. 编写单元测试覆盖关键路径
    """
    
    intent_output = """
    意图理解结果：
    - 用户需要一个用户数据查询功能
    - 需要数据库交互
    - 需要输入验证
    - 建议添加测试
    """
    
    code_output = """
    def get_user_data(user_id):
        conn = create_db_connection()
        cursor = conn.cursor()
        
        query = "SELECT * FROM users WHERE id = " + str(user_id)
        cursor.execute(query)
        
        return cursor.fetchone()
    """
    
    test_output = """
    测试用例：
    def test_get_user():
        result = get_user_data(1)
        assert result is not None
    """
    
    print("\n原始意图:")
    print(original_intent.strip())
    
    print("\n--- 执行多Agent评估工作流 ---")
    
    result = create_evaluation_pipeline(
        original_intent=original_intent,
        intent_output=intent_output,
        code_output=code_output,
        test_output=test_output,
        use_mock_llm=True
    )
    
    print(f"\n工作流ID: {result.workflow_id}")
    print(f"状态: {result.status.value}")
    print(f"最终决策: {result.final_decision.value}")
    
    print(f"\n执行摘要:")
    print(result.summary)
    
    print(f"\n--- 各步骤详情 ---")
    for step in result.steps:
        print(f"\n  步骤: {step.name}")
        print(f"  状态: {step.status.value}")
        if step.result:
            if hasattr(step.result, 'data') and step.result.data:
                score = step.result.data.get('score', 'N/A')
                grade = step.result.data.get('grade', 'N/A')
                print(f"  评分: {score}/100 (等级: {grade})")
    
    print("\n" + "=" * 60)
    return result


def example_4_agent_registry():
    """
    示例4: 注册到AgentRegistry
    展示如何将ReflectorAgent注册到ai-native-agents系统的注册中心
    """
    print("\n" + "=" * 60)
    print("示例4: 注册到AgentRegistry")
    print("=" * 60)
    
    from src.integration import ReflectorAgentRegistrar, register_reflector_agent
    
    print("\n方法1: 使用便捷函数注册")
    success = register_reflector_agent(use_mock_llm=True)
    if success:
        print("✓ 注册成功")
    else:
        print("✗ 注册失败（可能是AgentRegistry不可用）")
    
    print("\n方法2: 使用Registrar类注册")
    registrar = ReflectorAgentRegistrar(
        enable_ai_analysis=True,
        use_mock_llm=True
    )
    success = registrar.register()
    if success:
        print("✓ 注册成功")
        
        agent = registrar.get_agent()
        if agent:
            print(f"\n已注册的Agent信息:")
            print(f"  名称: {agent.name}")
            print(f"  支持的任务: {agent.supported_tasks}")
            print(f"  可用角色: {[r['name'] for r in agent.get_available_roles()]}")
    
    print("\n" + "=" * 60)
    return registrar


def example_5_role_selection():
    """
    示例5: 选择不同的角色进行评估
    展示如何使用不同的角色（意图分析师、高级软件工程师、事实核查员等）
    """
    print("\n" + "=" * 60)
    print("示例5: 选择不同的角色进行评估")
    print("=" * 60)
    
    from src.integration import ReflectorAgentAdapter
    from src import RoleFactory
    
    adapter = ReflectorAgentAdapter(use_mock_llm=True)
    
    print("\n可用角色:")
    roles = adapter.get_available_roles()
    for role in roles:
        print(f"  - {role['name']} (ID: {role['id']})")
        print(f"    描述: {role['description'][:80]}...")
        print(f"    评估维度数: {role['dimension_count']}")
    
    original_intent = """
    请实现一个安全的用户登录系统，要求：
    - 使用参数化查询防止SQL注入
    - 密码使用bcrypt加密
    - 添加登录尝试限制
    - 记录安全日志
    """
    
    code_output = """
    def login(username, password):
        query = f"SELECT * FROM users WHERE username = '{username}'"
        cursor.execute(query)
        user = cursor.fetchone()
        
        if user and user['password'] == password:
            return "登录成功"
        return "登录失败"
    """
    
    print("\n--- 使用不同角色评估同一段代码 ---")
    
    print("\n1. 使用意图分析师评估:")
    adapter.configure_mock_scenario("intent", "poor")
    result1 = adapter.evaluate_intent(original_intent, code_output)
    if result1.get('success'):
        print(f"   评分: {result1['data'].get('score')}/100")
        print(f"   等级: {result1['data'].get('grade')}")
    
    print("\n2. 使用高级软件工程师评估:")
    adapter.configure_mock_scenario("code", "poor")
    
    from src.integration import ReflectorTaskType
    
    result2 = adapter._do_execute(
        task=ReflectorTaskType.EVALUATE_CODE,
        input_data={
            "original_intent": original_intent,
            "agent_output": code_output,
            "agent_type": "code",
            "role_id": "senior_software_engineer"
        },
        context={}
    )
    if result2.get('success'):
        print(f"   评分: {result2['data'].get('score')}/100")
        print(f"   等级: {result2['data'].get('grade')}")
    
    print("\n" + "=" * 60)
    return adapter


def main():
    """
    运行所有集成示例
    """
    print("ReflectorAgent 与 ai-native-agents 系统集成示例")
    print("=" * 60)
    
    example_1_basic_adapter()
    
    example_2_llm_client_wrapper()
    
    example_3_workflow()
    
    example_4_agent_registry()
    
    example_5_role_selection()
    
    print("\n" + "=" * 60)
    print("所有集成示例运行完成！")
    print("=" * 60)
    
    print("""
下一步：
1. 将 reflection-agent 目录复制到 ai-native-agents/agents/ 目录下
2. 或在 ai-native-agents 的 Python 路径中添加 reflection-agent/src
3. 使用 register_reflector_agent() 注册到 AgentRegistry
4. 开始评估您现有的意图Agent、代码扫描Agent、测试Agent！
    """)


if __name__ == "__main__":
    main()
