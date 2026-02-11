"""
工具模块测试文件

用于验证logger和metrics模块的基本功能
"""

from .logger import get_logger, LogLevel, LogContext, setup_logging
from .metrics import MetricsCollector


def test_logger():
    """测试日志功能"""
    # 获取日志记录器
    logger = get_logger("test_module")
    
    # 设置上下文
    context = LogContext(
        request_id="test-123",
        user_id="user-456"
    )
    logger.set_context(context)
    
    # 记录不同级别的日志
    logger.debug("This is a debug message")
    logger.info("This is an info message")
    logger.warning("This is a warning message")
    logger.error("This is an error message")
    
    # 清除上下文
    logger.clear_context()
    logger.info("Message without context")
    
    print("Logger test passed!")


def test_metrics():
    """测试指标功能"""
    # 创建指标收集器
    metrics = MetricsCollector()
    
    # 创建计数器
    counter = metrics.counter(
        name="api_requests_total",
        description="Total API requests",
        labels=["method", "endpoint"]
    )
    counter.inc(labels={"method": "GET", "endpoint": "/api/users"})
    counter.inc(labels={"method": "POST", "endpoint": "/api/users"})
    
    # 创建仪表盘
    gauge = metrics.gauge(
        name="active_connections",
        description="Active connections"
    )
    gauge.set(10)
    gauge.inc(5)
    gauge.dec(3)
    
    # 创建直方图
    histogram = metrics.histogram(
        name="request_duration_seconds",
        description="Request duration in seconds"
    )
    for i in [0.1, 0.2, 0.5, 1.0, 2.5]:
        histogram.observe(i)
    
    # 创建摘要
    summary = metrics.summary(
        name="response_size_bytes",
        description="Response size in bytes"
    )
    for i in [100, 200, 500, 1000, 5000]:
        summary.observe(i)
    
    # 导出指标
    print("\n=== JSON Format ===")
    print(metrics.export(format="json"))
    
    print("\n=== Prometheus Format ===")
    print(metrics.export(format="prometheus"))
    
    print("\n=== Stats ===")
    print(metrics.get_stats())
    
    print("Metrics test passed!")


if __name__ == "__main__":
    test_logger()
    test_metrics()
