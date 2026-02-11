"""
工具模块初始化文件

该模块提供了企业级的工具类，包括：
- 结构化日志记录器
- Prometheus监控指标收集器

本模块遵循以下设计原则：
1. 单一职责：每个工具类只负责一个功能领域
2. 易用性：提供简单直观的API接口
3. 可扩展性：支持自定义配置和扩展
4. 性能优化：异步支持，减少I/O阻塞
5. 类型安全：完整的类型注解和文档字符串

示例用法:
    >>> from ai_testgen.utils import get_logger, MetricsCollector
    >>> logger = get_logger("my_module")
    >>> metrics = MetricsCollector()
"""

from .logger import (
    StructuredLogger,
    LogLevel,
    LogFormatter,
    get_logger,
    setup_logging
)
from .metrics import (
    MetricsCollector,
    Counter,
    Gauge,
    Histogram,
    Summary,
    MetricType,
    MetricLabel,
    MetricsConfig
)

__all__ = [
    # 日志模块
    "StructuredLogger",
    "LogLevel",
    "LogFormatter",
    "get_logger",
    "setup_logging",
    
    # 监控指标模块
    "MetricsCollector",
    "Counter",
    "Gauge",
    "Histogram",
    "Summary",
    "MetricType",
    "MetricLabel",
    "MetricsConfig",
]

__version__ = "1.0.0"
