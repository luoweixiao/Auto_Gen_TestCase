"""
AI模型抽象基类

定义所有AI适配器的统一接口，支持：
- 统一的chat方法接口
- Token使用追踪
- 成本计算
- 错误处理
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class ChatResponse:
    """AI聊天响应数据类"""
    
    content: str
    """回复内容"""
    
    model: str
    """使用的模型名称"""
    
    usage: Optional[Dict[str, int]] = None
    """Token使用情况"""
    
    finish_reason: Optional[str] = None
    """结束原因"""
    
    latency: Optional[float] = None
    """响应延迟（秒）"""
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "content": self.content,
            "model": self.model,
            "usage": self.usage,
            "finish_reason": self.finish_reason,
            "latency": self.latency
        }


class BaseAIAdapter(ABC):
    """
    AI模型抽象基类
    
    所有AI适配器必须继承此类并实现chat方法。
    提供统一的接口用于调用不同的AI模型。
    """
    
    def __init__(
        self,
        api_key: str,
        model_name: str,
        api_url: Optional[str] = None,
        **kwargs
    ):
        """
        初始化AI适配器
        
        Args:
            api_key: API密钥
            model_name: 模型名称
            api_url: API地址（可选）
            **kwargs: 其他配置参数
        """
        self.api_key = api_key
        self.model_name = model_name
        self.api_url = api_url
        self.config = kwargs
        
    @abstractmethod
    def chat(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> ChatResponse:
        """
        调用AI模型进行对话
        
        Args:
            prompt: 用户输入的提示词
            temperature: 温度参数，控制随机性（0.0-1.0）
            max_tokens: 最大生成Token数
            **kwargs: 其他模型特定参数
            
        Returns:
            ChatResponse对象，包含回复内容和元数据
            
        Raises:
            NotImplementedError: 子类必须实现此方法
            APIError: API调用失败时抛出
        """
        pass
    
    @abstractmethod
    def chat_with_messages(
        self,
        messages: list[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> ChatResponse:
        """
        使用多轮对话格式调用AI模型
        
        Args:
            messages: 消息列表，每条消息包含role和content
                     例如: [{"role": "user", "content": "你好"}]
            temperature: 温度参数，控制随机性（0.0-1.0）
            max_tokens: 最大生成Token数
            **kwargs: 其他模型特定参数
            
        Returns:
            ChatResponse对象，包含回复内容和元数据
            
        Raises:
            NotImplementedError: 子类必须实现此方法
            APIError: API调用失败时抛出
        """
        pass
    
    def calculate_cost(
        self,
        input_tokens: int,
        output_tokens: int
    ) -> float:
        """
        计算API调用成本
        
        默认实现返回0，子类应根据实际定价重写此方法。
        
        Args:
            input_tokens: 输入Token数
            output_tokens: 输出Token数
            
        Returns:
            成本（单位：元）
        """
        return 0.0
    
    def validate_config(self) -> bool:
        """
        验证配置是否有效
        
        Returns:
            配置是否有效
        """
        if not self.api_key:
            return False
        if not self.model_name:
            return False
        return True
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        获取模型信息
        
        Returns:
            包含模型信息的字典
        """
        return {
            "model_name": self.model_name,
            "api_url": self.api_url,
            "config": self.config
        }
    
    def __repr__(self) -> str:
        """字符串表示"""
        return f"{self.__class__.__name__}(model={self.model_name})"


class APIError(Exception):
    """API调用异常"""
    
    def __init__(
        self,
        message: str,
        status_code: Optional[int] = None,
        error_code: Optional[str] = None
    ):
        """
        初始化API异常
        
        Args:
            message: 错误消息
            status_code: HTTP状态码
            error_code: API错误码
        """
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
    
    def __repr__(self) -> str:
        """字符串表示"""
        if self.status_code:
            return f"APIError(status={self.status_code}, code={self.error_code}, message={self.message})"
        return f"APIError(message={self.message})"
