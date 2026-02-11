"""
通义千问适配器（百炼API）

实现基于阿里云百炼API的通义千问模型调用。
支持：
- 单轮对话
- 多轮对话
- Token使用追踪
- 成本计算
"""

import time
from typing import Dict, Any, Optional
import requests

from .base_adapter import BaseAIAdapter, ChatResponse, APIError


class QwenAdapter(BaseAIAdapter):
    """
    通义千问模型适配器
    
    使用阿里云百炼API调用通义千问模型。
    支持qwen-turbo、qwen-plus、qwen-max等多种模型。
    """
    
    # 通义千问定价（元/千Token，2024年参考价格）
    PRICING = {
        "qwen-turbo": {"input": 0.008, "output": 0.008},
        "qwen-plus": {"input": 0.004, "output": 0.012},
        "qwen-max": {"input": 0.04, "output": 0.12},
        "qwen-max-longcontext": {"input": 0.04, "output": 0.12},
    }
    
    def __init__(
        self,
        api_key: str,
        model_name: str = "qwen-plus",
        api_url: Optional[str] = None,
        timeout: int = 60,
        **kwargs
    ):
        """
        初始化通义千问适配器
        
        Args:
            api_key: 阿里云API Key
            model_name: 模型名称，默认qwen-plus
            api_url: API地址，默认使用百炼兼容模式地址
            timeout: 请求超时时间（秒）
            **kwargs: 其他配置参数
        """
        api_url = api_url or "https://dashscope.aliyuncs.com/compatible-mode/v1"
        super().__init__(
            api_key=api_key,
            model_name=model_name,
            api_url=api_url,
            timeout=timeout,
            **kwargs
        )
        self.timeout = timeout
        
        # 验证配置
        if not self.validate_config():
            raise ValueError("通义千问适配器配置无效：api_key和model_name不能为空")
    
    def chat(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> ChatResponse:
        """
        调用通义千问进行单轮对话
        
        Args:
            prompt: 用户输入的提示词
            temperature: 温度参数，控制随机性（0.0-1.0）
            max_tokens: 最大生成Token数
            **kwargs: 其他模型特定参数
            
        Returns:
            ChatResponse对象，包含回复内容和元数据
            
        Raises:
            APIError: API调用失败时抛出
        """
        messages = [{"role": "user", "content": prompt}]
        return self.chat_with_messages(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )
    
    def chat_with_messages(
        self,
        messages: list[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> ChatResponse:
        """
        使用多轮对话格式调用通义千问
        
        Args:
            messages: 消息列表，每条消息包含role和content
                     role可选值: "system", "user", "assistant"
            temperature: 温度参数，控制随机性（0.0-1.0）
            max_tokens: 最大生成Token数
            **kwargs: 其他模型特定参数
            
        Returns:
            ChatResponse对象，包含回复内容和元数据
            
        Raises:
            APIError: API调用失败时抛出
        """
        # 构建请求参数
        payload = {
            "model": self.model_name,
            "messages": messages,
            "temperature": temperature,
        }
        
        if max_tokens:
            payload["max_tokens"] = max_tokens
        
        # 添加其他可选参数
        if "top_p" in kwargs:
            payload["top_p"] = kwargs["top_p"]
        if "presence_penalty" in kwargs:
            payload["presence_penalty"] = kwargs["presence_penalty"]
        if "frequency_penalty" in kwargs:
            payload["frequency_penalty"] = kwargs["frequency_penalty"]
        
        # 设置请求头
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        # 发送请求
        start_time = time.time()
        try:
            response = requests.post(
                f"{self.api_url}/chat/completions",
                json=payload,
                headers=headers,
                timeout=self.timeout
            )
            response.raise_for_status()
        except requests.exceptions.Timeout:
            raise APIError("请求超时，请检查网络连接或增加timeout参数")
        except requests.exceptions.RequestException as e:
            raise APIError(f"请求失败: {str(e)}")
        
        latency = time.time() - start_time
        
        # 解析响应
        try:
            data = response.json()
        except ValueError as e:
            raise APIError(f"响应解析失败: {str(e)}")
        
        # 检查API错误
        if "error" in data:
            error_info = data["error"]
            raise APIError(
                message=error_info.get("message", "未知错误"),
                status_code=response.status_code,
                error_code=error_info.get("code")
            )
        
        # 提取回复内容
        try:
            content = data["choices"][0]["message"]["content"]
            finish_reason = data["choices"][0].get("finish_reason")
            usage = data.get("usage", {})
        except (KeyError, IndexError) as e:
            raise APIError(f"响应格式错误: {str(e)}")
        
        # 构建响应对象
        chat_response = ChatResponse(
            content=content,
            model=data.get("model", self.model_name),
            usage=usage,
            finish_reason=finish_reason,
            latency=latency
        )
        
        return chat_response
    
    def calculate_cost(
        self,
        input_tokens: int,
        output_tokens: int
    ) -> float:
        """
        计算通义千问API调用成本
        
        Args:
            input_tokens: 输入Token数
            output_tokens: 输出Token数
            
        Returns:
            成本（单位：元）
        """
        pricing = self.PRICING.get(self.model_name)
        if not pricing:
            # 未知模型，使用默认定价
            pricing = {"input": 0.008, "output": 0.008}
        
        cost = (
            (input_tokens / 1000) * pricing["input"] +
            (output_tokens / 1000) * pricing["output"]
        )
        
        return round(cost, 6)
    
    def get_supported_models(self) -> list[str]:
        """
        获取支持的模型列表
        
        Returns:
            模型名称列表
        """
        return [
            "qwen-turbo",
            "qwen-plus",
            "qwen-max",
            "qwen-max-longcontext",
        ]
    
    def stream_chat(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ):
        """
        流式调用通义千问（生成器模式）
        
        Args:
            prompt: 用户输入的提示词
            temperature: 温度参数，控制随机性（0.0-1.0）
            max_tokens: 最大生成Token数
            **kwargs: 其他模型特定参数
            
        Yields:
            每次生成的内容片段
        """
        messages = [{"role": "user", "content": prompt}]
        yield from self.stream_chat_with_messages(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )
    
    def stream_chat_with_messages(
        self,
        messages: list[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ):
        """
        流式调用通义千问（多轮对话模式，生成器模式）
        
        Args:
            messages: 消息列表
            temperature: 温度参数，控制随机性（0.0-1.0）
            max_tokens: 最大生成Token数
            **kwargs: 其他模型特定参数
            
        Yields:
            每次生成的内容片段
        """
        # 构建请求参数
        payload = {
            "model": self.model_name,
            "messages": messages,
            "temperature": temperature,
            "stream": True,
        }
        
        if max_tokens:
            payload["max_tokens"] = max_tokens
        
        # 设置请求头
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        # 发送流式请求
        try:
            response = requests.post(
                f"{self.api_url}/chat/completions",
                json=payload,
                headers=headers,
                timeout=self.timeout,
                stream=True
            )
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            raise APIError(f"流式请求失败: {str(e)}")
        
        # 逐行解析响应
        for line in response.iter_lines():
            if line:
                line = line.decode('utf-8')
                if line.startswith('data: '):
                    data_str = line[6:]
                    if data_str == '[DONE]':
                        break
                    try:
                        import json
                        data = json.loads(data_str)
                        delta = data.get("choices", [{}])[0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            yield content
                    except (json.JSONDecodeError, KeyError, IndexError):
                        continue
