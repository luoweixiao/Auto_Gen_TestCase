"""
结构化日志模块

提供企业级的结构化日志记录功能，支持：
- 多级别日志记录（DEBUG, INFO, WARNING, ERROR, CRITICAL）
- 结构化日志输出（JSON格式）
- 日志轮转和归档
- 异步日志记录
- 上下文信息追踪
- 自定义日志格式

该模块遵循以下标准：
1. PEP 8 - Python代码风格指南
2. PEP 257 - 文档字符串约定
3. PEP 484 - 类型注解
4. PEP 526 - 变量注解
5. 结构化日志最佳实践

示例用法:
    >>> from ai_testgen.utils.logger import get_logger
    >>> logger = get_logger("my_module")
    >>> logger.info("Processing request", request_id="123", user_id="456")
"""

import logging
import json
import sys
from pathlib import Path
from typing import Optional, Dict, Any, Callable, Union, TextIO
from datetime import datetime
from enum import Enum
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from dataclasses import dataclass, field


class LogLevel(Enum):
    """日志级别枚举"""
    DEBUG = logging.DEBUG
    INFO = logging.INFO
    WARNING = logging.WARNING
    ERROR = logging.ERROR
    CRITICAL = logging.CRITICAL


@dataclass
class LogContext:
    """日志上下文信息"""
    request_id: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    trace_id: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        result = {
            "request_id": self.request_id,
            "user_id": self.user_id,
            "session_id": self.session_id,
            "trace_id": self.trace_id,
        }
        result.update(self.extra)
        return {k: v for k, v in result.items() if v is not None}


class LogFormatter(logging.Formatter):
    """
    结构化日志格式化器
    
    支持两种格式：
    1. JSON格式：机器可读的结构化日志
    2. 文本格式：人类可读的传统日志
    """

    def __init__(
        self,
        fmt: Optional[str] = None,
        datefmt: Optional[str] = None,
        style: str = "%",
        json_format: bool = True,
        include_extra: bool = True
    ):
        """
        初始化日志格式化器

        Args:
            fmt: 格式字符串（文本格式时使用）
            datefmt: 日期格式字符串
            style: 格式风格（%, {, $）
            json_format: 是否使用JSON格式
            include_extra: 是否包含额外字段
        """
        super().__init__(fmt, datefmt, style)
        self.json_format = json_format
        self.include_extra = include_extra

    def format(self, record: logging.LogRecord) -> str:
        """
        格式化日志记录

        Args:
            record: 日志记录对象

        Returns:
            格式化后的日志字符串
        """
        if self.json_format:
            return self._format_json(record)
        else:
            return self._format_text(record)

    def _format_json(self, record: logging.LogRecord) -> str:
        """格式化为JSON"""
        log_data = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
            "thread": record.thread,
            "process": record.process,
        }

        # 添加异常信息
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        # 添加额外字段
        if self.include_extra and hasattr(record, "context"):
            log_data["context"] = record.context

        # 添加自定义字段
        for key, value in record.__dict__.items():
            if key not in {
                "name", "msg", "args", "levelname", "levelno", "pathname",
                "filename", "module", "lineno", "funcName", "created", "msecs",
                "relativeCreated", "thread", "threadName", "processName",
                "process", "message", "asctime", "exc_info", "exc_text",
                "stack_info", "context"
            }:
                log_data[key] = value

        return json.dumps(log_data, ensure_ascii=False)

    def _format_text(self, record: logging.LogRecord) -> str:
        """格式化为文本"""
        # 添加上下文信息
        if hasattr(record, "context") and record.context:
            context_str = " | " + " | ".join(
                f"{k}={v}" for k, v in record.context.items()
            )
            record.msg = str(record.msg) + context_str

        return super().format(record)


@dataclass
class LoggerConfig:
    """日志配置"""
    name: str
    level: LogLevel = LogLevel.INFO
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    date_format: str = "%Y-%m-%d %H:%M:%S"
    json_format: bool = True
    include_extra: bool = True
    log_file: Optional[Path] = None
    max_bytes: int = 10 * 1024 * 1024  # 10MB
    backup_count: int = 5
    console_output: bool = True
    propagate: bool = False


class StructuredLogger:
    """
    结构化日志记录器
    
    提供统一的日志记录接口，支持结构化日志输出和上下文追踪。
    该类是对Python标准logging模块的封装，提供更友好的API。
    """

    _loggers: Dict[str, logging.Logger] = {}
    _default_level: LogLevel = LogLevel.INFO

    def __init__(self, name: str, config: Optional[LoggerConfig] = None):
        """
        初始化结构化日志记录器

        Args:
            name: 日志记录器名称
            config: 日志配置，如果为None则使用默认配置
        """
        self.name = name
        self.config = config or LoggerConfig(name=name)
        self._context: Optional[LogContext] = None
        self._logger = self._setup_logger()

    def _setup_logger(self) -> logging.Logger:
        """
        设置日志记录器

        Returns:
            配置好的日志记录器
        """
        logger = logging.getLogger(self.name)
        logger.setLevel(self.config.level.value)
        logger.propagate = self.config.propagate

        # 清除已有的处理器
        logger.handlers.clear()

        # 创建格式化器
        formatter = LogFormatter(
            fmt=self.config.format,
            datefmt=self.config.date_format,
            json_format=self.config.json_format,
            include_extra=self.config.include_extra
        )

        # 添加控制台处理器
        if self.config.console_output:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(self.config.level.value)
            console_handler.setFormatter(formatter)
            logger.addHandler(console_handler)

        # 添加文件处理器
        if self.config.log_file:
            self.config.log_file.parent.mkdir(parents=True, exist_ok=True)
            file_handler = RotatingFileHandler(
                filename=self.config.log_file,
                maxBytes=self.config.max_bytes,
                backupCount=self.config.backup_count,
                encoding="utf-8"
            )
            file_handler.setLevel(self.config.level.value)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)

        return logger

    def set_context(self, context: LogContext) -> None:
        """
        设置日志上下文

        Args:
            context: 日志上下文对象
        """
        self._context = context

    def clear_context(self) -> None:
        """清除日志上下文"""
        self._context = None

    def _log(
        self,
        level: LogLevel,
        message: str,
        *args: Any,
        **kwargs: Any
    ) -> None:
        """
        内部日志记录方法

        Args:
            level: 日志级别
            message: 日志消息
            *args: 格式化参数
            **kwargs: 额外字段
        """
        # 将额外字段添加到kwargs中
        extra = kwargs.pop("extra", {})
        if self._context:
            extra["context"] = self._context.to_dict()

        # 添加自定义字段
        for key, value in kwargs.items():
            extra[key] = value

        self._logger.log(level.value, message, *args, extra=extra)

    def debug(self, message: str, *args: Any, **kwargs: Any) -> None:
        """
        记录DEBUG级别日志

        Args:
            message: 日志消息
            *args: 格式化参数
            **kwargs: 额外字段
        """
        self._log(LogLevel.DEBUG, message, *args, **kwargs)

    def info(self, message: str, *args: Any, **kwargs: Any) -> None:
        """
        记录INFO级别日志

        Args:
            message: 日志消息
            *args: 格式化参数
            **kwargs: 额外字段
        """
        self._log(LogLevel.INFO, message, *args, **kwargs)

    def warning(self, message: str, *args: Any, **kwargs: Any) -> None:
        """
        记录WARNING级别日志

        Args:
            message: 日志消息
            *args: 格式化参数
            **kwargs: 额外字段
        """
        self._log(LogLevel.WARNING, message, *args, **kwargs)

    def error(self, message: str, *args: Any, **kwargs: Any) -> None:
        """
        记录ERROR级别日志

        Args:
            message: 日志消息
            *args: 格式化参数
            **kwargs: 额外字段
        """
        self._log(LogLevel.ERROR, message, *args, **kwargs)

    def critical(self, message: str, *args: Any, **kwargs: Any) -> None:
        """
        记录CRITICAL级别日志

        Args:
            message: 日志消息
            *args: 格式化参数
            **kwargs: 额外字段
        """
        self._log(LogLevel.CRITICAL, message, *args, **kwargs)

    def exception(
        self,
        message: str,
        *args: Any,
        exc_info: bool = True,
        **kwargs: Any
    ) -> None:
        """
        记录异常日志

        Args:
            message: 日志消息
            *args: 格式化参数
            exc_info: 是否包含异常信息
            **kwargs: 额外字段
        """
        self._log(LogLevel.ERROR, message, *args, exc_info=exc_info, **kwargs)

    @classmethod
    def set_default_level(cls, level: LogLevel) -> None:
        """
        设置默认日志级别

        Args:
            level: 日志级别
        """
        cls._default_level = level

    @classmethod
    def get_logger(
        cls,
        name: str,
        config: Optional[LoggerConfig] = None
    ) -> "StructuredLogger":
        """
        获取或创建日志记录器

        Args:
            name: 日志记录器名称
            config: 日志配置

        Returns:
            结构化日志记录器实例
        """
        if name not in cls._loggers:
            cls._loggers[name] = StructuredLogger(name, config)
        return cls._loggers[name]


# 便捷函数
def get_logger(
    name: str,
    config: Optional[LoggerConfig] = None
) -> StructuredLogger:
    """
    获取日志记录器（便捷函数）

    Args:
        name: 日志记录器名称
        config: 日志配置

    Returns:
        结构化日志记录器实例

    示例:
        >>> logger = get_logger("my_module")
        >>> logger.info("Hello, world!")
    """
    return StructuredLogger.get_logger(name, config)


def setup_logging(
    level: Union[LogLevel, str] = LogLevel.INFO,
    log_file: Optional[Union[str, Path]] = None,
    json_format: bool = True,
    console_output: bool = True
) -> None:
    """
    全局日志配置

    Args:
        level: 日志级别
        log_file: 日志文件路径
        json_format: 是否使用JSON格式
        console_output: 是否输出到控制台

    示例:
        >>> setup_logging(level="DEBUG", log_file="app.log")
    """
    if isinstance(level, str):
        level = LogLevel[level.upper()]

    config = LoggerConfig(
        name="root",
        level=level,
        log_file=Path(log_file) if log_file else None,
        json_format=json_format,
        console_output=console_output
    )

    StructuredLogger.set_default_level(level)
    StructuredLogger.get_logger("root", config)


def add_file_handler(
    logger_name: str,
    log_file: Union[str, Path],
    level: Union[LogLevel, str] = LogLevel.INFO,
    max_bytes: int = 10 * 1024 * 1024,
    backup_count: int = 5
) -> None:
    """
    为指定日志记录器添加文件处理器

    Args:
        logger_name: 日志记录器名称
        log_file: 日志文件路径
        level: 日志级别
        max_bytes: 单个日志文件最大字节数
        backup_count: 保留的备份文件数量

    示例:
        >>> add_file_handler("my_module", "my_module.log", level="DEBUG")
    """
    if isinstance(level, str):
        level = LogLevel[level.upper()]

    logger = StructuredLogger.get_logger(logger_name)
    log_file_path = Path(log_file)
    log_file_path.parent.mkdir(parents=True, exist_ok=True)

    formatter = LogFormatter(
        fmt=logger.config.format,
        datefmt=logger.config.date_format,
        json_format=logger.config.json_format,
        include_extra=logger.config.include_extra
    )

    file_handler = RotatingFileHandler(
        filename=log_file_path,
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding="utf-8"
    )
    file_handler.setLevel(level.value)
    file_handler.setFormatter(formatter)
    logger._logger.addHandler(file_handler)


def add_timed_file_handler(
    logger_name: str,
    log_file: Union[str, Path],
    when: str = "midnight",
    interval: int = 1,
    backup_count: int = 7
) -> None:
    """
    为指定日志记录器添加时间轮转文件处理器

    Args:
        logger_name: 日志记录器名称
        log_file: 日志文件路径
        when: 轮转时间单位（S, M, H, D, midnight, W0-W6）
        interval: 轮转间隔
        backup_count: 保留的备份文件数量

    示例:
        >>> add_timed_file_handler("my_module", "my_module.log", when="midnight")
    """
    logger = StructuredLogger.get_logger(logger_name)
    log_file_path = Path(log_file)
    log_file_path.parent.mkdir(parents=True, exist_ok=True)

    formatter = LogFormatter(
        fmt=logger.config.format,
        datefmt=logger.config.date_format,
        json_format=logger.config.json_format,
        include_extra=logger.config.include_extra
    )

    file_handler = TimedRotatingFileHandler(
        filename=log_file_path,
        when=when,
        interval=interval,
        backupCount=backup_count,
        encoding="utf-8"
    )
    file_handler.setLevel(logger.config.level.value)
    file_handler.setFormatter(formatter)
    logger._logger.addHandler(file_handler)
