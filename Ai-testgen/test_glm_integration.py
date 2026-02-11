"""
智谱GLM模型集成测试

测试智谱GLM模型适配器的功能，包括：
- 单轮对话
- 多轮对话
- Token使用追踪
- 成本计算
- 错误处理
"""

import os
import sys
import unittest
from unittest.mock import patch, MagicMock
from typing import Dict, List

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from adapters.glm_adapter import GlmAdapter
from adapters.base_adapter import ChatResponse, APIError


class TestGlmAdapter(unittest.TestCase):
    """
    智谱GLM模型适配器测试类
    """

    def setUp(self):
        """
        设置测试环境
        """
        self.api_key = "test-api-key"
        self.model_name = "glm-4"
        self.api_url = "https://open.bigmodel.cn/api/messages"
        
        # 创建适配器实例
        self.adapter = GlmAdapter(
            api_key=self.api_key,
            model_name=self.model_name,
            api_url=self.api_url
        )

    def test_init(self):
        """
        测试适配器初始化
        """
        # 测试正常初始化
        adapter = GlmAdapter(
            api_key=self.api_key,
            model_name=self.model_name,
            api_url=self.api_url
        )
        self.assertEqual(adapter.api_key, self.api_key)
        self.assertEqual(adapter.model_name, self.model_name)
        self.assertEqual(adapter.api_url, self.api_url)

        # 测试缺少api_key
        with self.assertRaises(ValueError):
            GlmAdapter(
                api_key="",
                model_name=self.model_name,
                api_url=self.api_url
            )

        # 测试缺少model_name
        with self.assertRaises(ValueError):
            GlmAdapter(
                api_key=self.api_key,
                model_name="",
                api_url=self.api_url
            )

    @patch('requests.post')
    def test_chat(self, mock_post):
        """
        测试单轮对话
        """
        # 模拟API响应
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "id": "chatcmpl-123",
            "object": "chat.completion",
            "created": 1677825464,
            "model": self.model_name,
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": "这是一个测试回复"
                    },
                    "finish_reason": "stop"
                }
            ],
            "usage": {
                "prompt_tokens": 10,
                "completion_tokens": 20,
                "total_tokens": 30
            }
        }
        mock_post.return_value = mock_response

        # 测试chat方法
        response = self.adapter.chat("你好，测试一下")
        
        # 验证响应
        self.assertIsInstance(response, ChatResponse)
        self.assertEqual(response.content, "这是一个测试回复")
        self.assertEqual(response.model, self.model_name)
        self.assertEqual(response.usage["prompt_tokens"], 10)
        self.assertEqual(response.usage["completion_tokens"], 20)

        # 验证API调用
        mock_post.assert_called_once()
        call_args = mock_post.call_args
        self.assertEqual(call_args[0][0], f"{self.api_url}/chat/completions")
        self.assertEqual(call_args[1]["json"]["model"], self.model_name)
        self.assertEqual(call_args[1]["json"]["messages"], [
            {"role": "user", "content": "你好，测试一下"}
        ])

    @patch('requests.post')
    def test_chat_with_messages(self, mock_post):
        """
        测试多轮对话
        """
        # 模拟API响应
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "id": "chatcmpl-123",
            "object": "chat.completion",
            "created": 1677825464,
            "model": self.model_name,
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": "我是智谱AI的GLM模型"
                    },
                    "finish_reason": "stop"
                }
            ],
            "usage": {
                "prompt_tokens": 20,
                "completion_tokens": 15,
                "total_tokens": 35
            }
        }
        mock_post.return_value = mock_response

        # 测试多轮对话
        messages = [
            {"role": "system", "content": "你是一个测试助手"},
            {"role": "user", "content": "你是谁？"}
        ]
        response = self.adapter.chat_with_messages(messages)
        
        # 验证响应
        self.assertIsInstance(response, ChatResponse)
        self.assertEqual(response.content, "我是智谱AI的GLM模型")
        self.assertEqual(response.usage["prompt_tokens"], 20)
        self.assertEqual(response.usage["completion_tokens"], 15)

        # 验证API调用
        mock_post.assert_called_once()
        call_args = mock_post.call_args
        self.assertEqual(call_args[1]["json"]["messages"], messages)

    def test_calculate_cost(self):
        """
        测试成本计算
        """
        # 测试glm-4模型成本计算
        input_tokens = 1000
        output_tokens = 500
        cost = self.adapter.calculate_cost(input_tokens, output_tokens)
        
        # glm-4模型定价：输入0.002元/千Token，输出0.006元/千Token
        expected_cost = (1000 / 1000) * 0.002 + (500 / 1000) * 0.006
        self.assertAlmostEqual(cost, expected_cost, places=6)

        # 测试未知模型成本计算（使用默认值）
        adapter_unknown = GlmAdapter(
            api_key=self.api_key,
            model_name="unknown-model"
        )
        cost_unknown = adapter_unknown.calculate_cost(input_tokens, output_tokens)
        self.assertAlmostEqual(cost_unknown, expected_cost, places=6)

    def test_get_supported_models(self):
        """
        测试获取支持的模型列表
        """
        supported_models = self.adapter.get_supported_models()
        self.assertIsInstance(supported_models, list)
        self.assertIn("glm-4", supported_models)
        self.assertIn("glm-4-flash", supported_models)
        self.assertIn("glm-4-plus", supported_models)
        self.assertIn("glm-4-vision", supported_models)

    @patch('requests.post')
    def test_api_error(self, mock_post):
        """
        测试API错误处理
        """
        # 模拟API错误响应
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.json.return_value = {
            "error": {
                "message": "Invalid API key",
                "code": 401
            }
        }
        mock_post.return_value = mock_response

        # 测试API错误
        with self.assertRaises(APIError) as context:
            self.adapter.chat("你好")
        
        self.assertIn("Invalid API key", str(context.exception))

    @patch('requests.post')
    def test_request_exception(self, mock_post):
        """
        测试请求异常处理
        """
        # 模拟请求异常
        mock_post.side_effect = Exception("Connection error")

        # 测试请求异常
        with self.assertRaises(APIError) as context:
            self.adapter.chat("你好")
        
        self.assertIn("请求失败", str(context.exception))

    @patch('requests.post')
    def test_stream_chat(self, mock_post):
        """
        测试流式对话
        """
        # 模拟流式响应
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.iter_lines.return_value = [
            b'data: {"id":"chatcmpl-123","object":"chat.completion.chunk","created":1677825464,"model":"glm-4","choices":[{"index":0,"delta":{"content":"\\u4f60"},"finish_reason":null]}',
            b'data: {"id":"chatcmpl-123","object":"chat.completion.chunk","created":1677825464,"model":"glm-4","choices":[{"index":0,"delta":{"content":"\\u597d"},"finish_reason":null}]}',
            b'data: {"id":"chatcmpl-123","object":"chat.completion.chunk","created":1677825464,"model":"glm-4","choices":[{"index":0,"delta":{},"finish_reason":"stop"}]}',
            b'data: [DONE]'
        ]
        mock_post.return_value = mock_response

        # 测试流式对话
        chunks = list(self.adapter.stream_chat("你好"))
        self.assertEqual(len(chunks), 2)
        self.assertEqual(chunks[0], "你")
        self.assertEqual(chunks[1], "好")


if __name__ == "__main__":
    unittest.main()
