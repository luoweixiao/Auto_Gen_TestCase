"""
环境配置模块
支持密钥管理、模型配置、成本控制
"""
import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """应用配置类"""

    # ========== 基础配置 ==========
    APP_NAME: str = "AI TestGen"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = Field(default=False, description="调试模式")
    ENVIRONMENT: str = Field(default="production", description="运行环境")

    # ========== AI模型配置 ==========
    # 通义千问配置
    QWEN_API_KEY: Optional[str] = Field(default=None, description="通义千问API密钥")
    QWEN_API_URL: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        description="通义千问API地址"
    )
    QWEN_MODEL: str = Field(default="qwen-plus", description="通义千问模型名称")

    # 百度千帆配置（预留）
    QIANFAN_API_KEY: Optional[str] = Field(default=None, description="百度千帆API密钥")
    QIANFAN_SECRET_KEY: Optional[str] = Field(default=None, description="百度千帆Secret Key")
    QIANFAN_MODEL: str = Field(default="ERNIE-Bot-4", description="百度千帆模型名称")

    # 豆包大模型配置
    DOBAO_API_KEY: Optional[str] = Field(default=None, description="豆包大模型API密钥")
    DOBAO_API_URL: str = Field(
        default="https://ark.cn-beijing.volces.com/api/v3",
        description="豆包大模型API地址"
    )
    DOBAO_MODEL: str = Field(default="ep-20260208064308-xqxcp", description="豆包大模型名称")

    # 智谱GLM配置
    GLM_API_KEY: Optional[str] = Field(default=None, description="智谱GLM模型API密钥")
    GLM_API_URL: str = Field(
        default="https://open.bigmodel.cn/api/messages",
        description="智谱GLM模型API地址"
    )
    GLM_MODEL: str = Field(default="glm-4", description="智谱GLM模型名称")

    # ========== 成本控制配置 ==========
    MAX_TOKENS_PER_REQUEST: int = Field(default=4000, description="单次请求最大Token数")
    MAX_COST_PER_DAY: float = Field(default=100.0, description="每日最大成本（元）")
    COST_ALERT_THRESHOLD: float = Field(default=80.0, description="成本告警阈值（元）")

    # ========== 安全配置 ==========
    ENABLE_SANITIZATION: bool = Field(default=True, description="启用脱敏")
    ENABLE_AUDIT_LOG: bool = Field(default=True, description="启用审计日志")
    ALLOWED_IPS: list[str] = Field(default=[], description="允许访问的IP列表")

    # ========== 日志配置 ==========
    LOG_LEVEL: str = Field(default="INFO", description="日志级别")
    LOG_FILE: str = Field(default="logs/app.log", description="日志文件路径")

    # ========== 存储配置 ==========
    DATA_DIR: Path = Field(default=Path("data"), description="数据存储目录")
    CACHE_DIR: Path = Field(default=Path(".cache"), description="缓存目录")

    # ========== API配置 ==========
    API_HOST: str = Field(default="0.0.0.0", description="API监听地址")
    API_PORT: int = Field(default=8000, description="API监听端口")
    API_PREFIX: str = Field(default="/api/v1", description="API路由前缀")

    class Config:
        """配置加载选项"""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


# 全局配置实例
settings = Settings()


def get_settings() -> Settings:
    """获取配置实例"""
    return settings
