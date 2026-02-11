"""
AI适配器模块

提供多种AI模型的统一接口，支持：
- 基础适配器抽象类
- 通义千问适配器（百炼API）
- 百度千帆适配器（预留）
- 文档解析器（Word/PDF）
- XMind解析器
"""

from .base_adapter import BaseAIAdapter
from .qwen_adapter import QwenAdapter
from .qianfan_adapter import QianfanAdapter
from .doubao_adapter import DoubaoAdapter
from .glm_adapter import GlmAdapter
from .document_parser import DocumentParser
from .xmind_parser import XMindParser

__all__ = [
    "BaseAIAdapter",
    "QwenAdapter",
    "QianfanAdapter",
    "DoubaoAdapter",
    "GlmAdapter",
    "DocumentParser",
    "XMindParser",
]
