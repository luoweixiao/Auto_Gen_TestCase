"""
配置层初始化模块
"""
from .settings import settings
from .prompts import get_prompt_template

__all__ = ["settings", "get_prompt_template"]
