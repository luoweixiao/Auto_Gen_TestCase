# Utils 工具模块

企业级Python工具模块，提供结构化日志记录和Prometheus监控指标收集功能。

## 模块概述

本模块包含两个核心功能：

1. **结构化日志** - 支持JSON格式输出、上下文追踪、日志轮转
2. **监控指标** - 支持Counter、Gauge、Histogram、Summary四种指标类型

## 文件说明

### `__init__.py`
模块初始化文件，导出所有公共接口。

### `logger.py` (527行)
结构化日志模块，提供以下功能：
- 多级别日志记录（DEBUG, INFO, WARNING, ERROR, CRITICAL）
- JSON和文本两种输出格式
- 日志上下文追踪（request_id, user_id等）
- 日志轮转和归档
- 自定义日志格式

### `metrics.py` (1028行)
Prometheus监控指标模块，提供以下功能：
- Counter（计数器）：单调递增的计数器
- Gauge（仪表盘）：可增可减的数值
- Histogram（直方图）：数值分布统计
- Summary（摘要）：数值分位数统计
- 自定义标签和维度
- JSON和Prometheus两种导出格式
- 线程安全的指标收集

## 快速开始

### 日志使用示例

```python
from ai_testgen.utils import get_logger, LogContext

# 获取日志记录器
logger = get_logger("my_module")

# 设置上下文
context = LogContext(
    request_id="req-123",
    user_id="user-456"
)
logger.set_context(context)

# 记录日志
logger.info("Processing request", action="create", resource="user")

# 清除上下文
logger.clear_context()
```

### 指标使用示例

```python
from ai_testgen.utils import MetricsCollector

# 创建指标收集器
metrics = MetricsCollector()

# 创建计数器
counter = metrics.counter(
    name="api_requests_total",
    description="Total API requests",
    labels=["method", "endpoint"]
)
counter.inc(labels={"method": "GET", "endpoint": "/api/users"})

# 创建仪表盘
gauge = metrics.gauge(
    name="active_connections",
    description="Active connections"
)
gauge.set(10)

# 创建直方图
histogram = metrics.histogram(
    name="request_duration_seconds",
    description="Request duration in seconds"
)
histogram.observe(0.5)

# 导出指标
json_data = metrics.export(format="json")
prometheus_data = metrics.export(format="prometheus")
```

## API 文档

### 日志模块

#### `get_logger(name: str, config: Optional[LoggerConfig] = None) -> StructuredLogger`
获取或创建日志记录器。

#### `setup_logging(level: Union[LogLevel, str], log_file: Optional[Path], json_format: bool, console_output: bool) -> None`
全局日志配置。

#### `StructuredLogger`
结构化日志记录器类，提供以下方法：
- `debug(message, **kwargs)` - 记录DEBUG级别日志
- `info(message, **kwargs)` - 记录INFO级别日志
- `warning(message, **kwargs)` - 记录WARNING级别日志
- `error(message, **kwargs)` - 记录ERROR级别日志
- `critical(message, **kwargs)` - 记录CRITICAL级别日志
- `exception(message, **kwargs)` - 记录异常日志
- `set_context(context: LogContext)` - 设置日志上下文
- `clear_context()` - 清除日志上下文

### 指标模块

#### `MetricsCollector`
指标收集器类，提供以下方法：
- `counter(name, description, labels)` - 创建或获取计数器
- `gauge(name, description, labels)` - 创建或获取仪表盘
- `histogram(name, description, labels, buckets)` - 创建或获取直方图
- `summary(name, description, labels, quantiles)` - 创建或获取摘要
- `export(format)` - 导出所有指标
- `get_stats()` - 获取收集器统计信息
- `reset_all()` - 重置所有指标

#### `Counter`
计数器指标类，提供以下方法：
- `inc(value=1.0, labels=None)` - 递增计数器
- `get(labels=None)` - 获取当前值

#### `Gauge`
仪表盘指标类，提供以下方法：
- `set(value, labels=None)` - 设置值
- `inc(value=1.0, labels=None)` - 递增值
- `dec(value=1.0, labels=None)` - 递减值
- `get(labels=None)` - 获取当前值

#### `Histogram`
直方图指标类，提供以下方法：
- `observe(value, labels=None)` - 观察一个值
- `get_buckets(labels=None)` - 获取桶计数
- `get_sum(labels=None)` - 获取观测值总和
- `get_count(labels=None)` - 获取观测值总数

#### `Summary`
摘要指标类，提供以下方法：
- `observe(value, labels=None)` - 观察一个值
- `get_quantiles(labels=None)` - 获取分位数统计
- `get_sum(labels=None)` - 获取观测值总和
- `get_count(labels=None)` - 获取观测值总数

## 设计特点

1. **企业级标准**：遵循PEP 8、PEP 257、PEP 484等Python标准
2. **类型安全**：完整的类型注解和文档字符串
3. **线程安全**：所有指标操作都是线程安全的
4. **高性能**：最小化锁竞争，支持高并发场景
5. **易用性**：提供简单直观的API接口
6. **可扩展性**：支持自定义配置和扩展

## 依赖项

- Python 3.7+
- 标准库：logging, json, threading, datetime, collections, dataclasses, enum, pathlib, typing

无需额外安装第三方库。

## 测试

运行测试文件验证功能：

```bash
python -m ai_testgen.utils.test_utils
```

## 版本信息

当前版本：1.0.0

## 许可证

本模块遵循项目的许可证协议。
