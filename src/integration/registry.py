"""
Agent注册模块
将ReflectorAgent注册到ai-native-agents系统的AgentRegistry
"""

from typing import Optional, Dict, Any
from pathlib import Path
import sys

_parent_dir = Path(__file__).resolve().parent.parent.parent.parent.parent.parent
_agents_dir = _parent_dir / "Agent" / "ai-native-agents"
if str(_agents_dir) not in sys.path:
    sys.path.insert(0, str(_agents_dir))

try:
    from common.models.agent_registry import AgentRegistry
    _HAS_REGISTRY = True
except ImportError:
    _HAS_REGISTRY = False
    AgentRegistry = None

from .reflector_adapter import ReflectorAgentAdapter


class ReflectorAgentRegistrar:
    """
    ReflectorAgent注册器
    
    负责将ReflectorAgent注册到ai-native-agents系统的AgentRegistry中。
    
    使用示例：
        >>> from src.integration import ReflectorAgentRegistrar
        >>> 
        >>> # 注册ReflectorAgent（使用Mock LLM，用于测试）
        >>> registrar = ReflectorAgentRegistrar(use_mock_llm=True)
        >>> registrar.register()
        >>> 
        >>> # 从Registry获取Agent
        >>> from common.models.agent_registry import AgentRegistry
        >>> registry = AgentRegistry()
        >>> reflector = registry.get_agent("ReflectorAgent")
    """
    
    def __init__(
        self,
        enable_ai_analysis: bool = True,
        config_path: str = "./config.yaml",
        use_mock_llm: bool = False,
        custom_llm: Optional[Any] = None
    ):
        """
        初始化注册器
        
        Args:
            enable_ai_analysis: 是否启用AI分析
            config_path: 配置文件路径
            use_mock_llm: 是否使用Mock LLM
            custom_llm: 自定义LLM实例
        """
        self.enable_ai_analysis = enable_ai_analysis
        self.config_path = config_path
        self.use_mock_llm = use_mock_llm
        self.custom_llm = custom_llm
        
        self._agent_instance: Optional[ReflectorAgentAdapter] = None
    
    def register(self, as_class: bool = False) -> bool:
        """
        注册ReflectorAgent到AgentRegistry
        
        Args:
            as_class: 是否以类的方式注册（延迟实例化）
            
        Returns:
            bool: 是否注册成功
        """
        if not _HAS_REGISTRY:
            print("警告: AgentRegistry不可用，无法注册")
            return False
        
        try:
            registry = AgentRegistry()
            
            if as_class:
                def create_agent():
                    return ReflectorAgentAdapter(
                        enable_ai_analysis=self.enable_ai_analysis,
                        config_path=self.config_path,
                        use_mock_llm=self.use_mock_llm,
                        custom_llm=self.custom_llm
                    )
                
                class DynamicReflectorAgent:
                    def __init__(self):
                        self._real_agent = None
                    
                    def __getattr__(self, name):
                        if self._real_agent is None:
                            self._real_agent = create_agent()
                        return getattr(self._real_agent, name)
                    
                    @property
                    def name(self):
                        return "ReflectorAgent"
                    
                    @property
                    def supported_tasks(self):
                        from .reflector_adapter import ReflectorTaskType
                        return ReflectorTaskType.get_all_types()
                
                registry.register_class(DynamicReflectorAgent)
            else:
                if self._agent_instance is None:
                    self._agent_instance = ReflectorAgentAdapter(
                        enable_ai_analysis=self.enable_ai_analysis,
                        config_path=self.config_path,
                        use_mock_llm=self.use_mock_llm,
                        custom_llm=self.custom_llm
                    )
                
                registry.register(self._agent_instance)
            
            print(f"✓ ReflectorAgent已注册到AgentRegistry")
            return True
            
        except Exception as e:
            print(f"✗ 注册失败: {e}")
            return False
    
    def unregister(self) -> bool:
        """
        从AgentRegistry注销ReflectorAgent
        
        Returns:
            bool: 是否注销成功
        """
        if not _HAS_REGISTRY:
            return False
        
        try:
            registry = AgentRegistry()
            registry.unregister("ReflectorAgent")
            print("✓ ReflectorAgent已从AgentRegistry注销")
            return True
        except Exception as e:
            print(f"✗ 注销失败: {e}")
            return False
    
    def get_agent(self) -> Optional[ReflectorAgentAdapter]:
        """
        获取已创建的Agent实例
        
        Returns:
            Optional[ReflectorAgentAdapter]: Agent实例
        """
        return self._agent_instance


def register_reflector_agent(
    enable_ai_analysis: bool = True,
    config_path: str = "./config.yaml",
    use_mock_llm: bool = True,
    as_class: bool = False
) -> bool:
    """
    便捷函数：注册ReflectorAgent
    
    Args:
        enable_ai_analysis: 是否启用AI分析
        config_path: 配置文件路径
        use_mock_llm: 是否使用Mock LLM（默认True，便于测试）
        as_class: 是否以类的方式注册
        
    Returns:
        bool: 是否注册成功
    """
    registrar = ReflectorAgentRegistrar(
        enable_ai_analysis=enable_ai_analysis,
        config_path=config_path,
        use_mock_llm=use_mock_llm
    )
    return registrar.register(as_class=as_class)
