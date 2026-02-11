"""
Prometheus监控指标模块

提供企业级的监控指标收集功能，支持：
- Counter（计数器）：单调递增的计数器
- Gauge（仪表盘）：可增可减的数值
- Histogram（直方图）：数值分布统计
- Summary（摘要）：数值分位数统计
- 自定义标签和维度
- 指标导出和序列化
- 线程安全的指标收集

该模块遵循以下标准：
1. PEP 8 - Python代码风格指南
2. PEP 257 - 文档字符串约定
3. PEP 484 - 类型注解
4. PEP 526 - 变量注解
5. Prometheus指标最佳实践

示例用法:
    >>> from ai_testgen.utils.metrics import MetricsCollector
    >>> metrics = MetricsCollector()
    >>> counter = metrics.counter("api_requests_total", "Total API requests")
    >>> counter.inc()
    >>> gauge = metrics.gauge("active_connections", "Active connections")
    >>> gauge.set(10)
"""

import threading
import time
from typing import Optional, Dict, List, Any, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict
from datetime import datetime
import json


class MetricType(Enum):
    """指标类型枚举"""
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    SUMMARY = "summary"


@dataclass
class MetricLabel:
    """指标标签"""
    name: str
    value: str
    description: Optional[str] = None

    def __str__(self) -> str:
        """返回标签的字符串表示"""
        return f'{self.name}="{self.value}"'


@dataclass
class MetricConfig:
    """指标配置"""
    name: str
    description: str
    metric_type: MetricType
    labels: List[str] = field(default_factory=list)
    buckets: Optional[List[float]] = None
    quantiles: Optional[List[float]] = None
    max_age: Optional[float] = None
    age_buckets: Optional[int] = None


class BaseMetric:
    """指标基类"""

    def __init__(self, config: MetricConfig):
        """
        初始化指标

        Args:
            config: 指标配置
        """
        self.config = config
        self._lock = threading.Lock()
        self._created_at = datetime.now()

    @property
    def name(self) -> str:
        """获取指标名称"""
        return self.config.name

    @property
    def description(self) -> str:
        """获取指标描述"""
        return self.config.description

    @property
    def metric_type(self) -> MetricType:
        """获取指标类型"""
        return self.config.metric_type

    def export(self) -> Dict[str, Any]:
        """
        导出指标数据

        Returns:
            指标数据字典
        """
        raise NotImplementedError

    def reset(self) -> None:
        """重置指标"""
        raise NotImplementedError


class Counter(BaseMetric):
    """
    计数器指标

    计数器是一个只能递增的数值，用于记录事件发生的次数。
    典型用例：请求总数、错误总数、处理任务数等。
    """

    def __init__(self, config: MetricConfig):
        """
        初始化计数器

        Args:
            config: 指标配置
        """
        super().__init__(config)
        self._value: Dict[str, float] = defaultdict(float)

    def inc(self, value: float = 1.0, labels: Optional[Dict[str, str]] = None) -> None:
        """
        递增计数器

        Args:
            value: 递增值，必须大于等于0
            labels: 标签键值对

        Raises:
            ValueError: 如果value小于0
        """
        if value < 0:
            raise ValueError("Counter can only be incremented by non-negative values")

        label_key = self._get_label_key(labels)
        with self._lock:
            self._value[label_key] += value

    def get(self, labels: Optional[Dict[str, str]] = None) -> float:
        """
        获取当前值

        Args:
            labels: 标签键值对

        Returns:
            当前计数值
        """
        label_key = self._get_label_key(labels)
        with self._lock:
            return self._value.get(label_key, 0.0)

    def _get_label_key(self, labels: Optional[Dict[str, str]] = None) -> str:
        """
        生成标签键

        Args:
            labels: 标签键值对

        Returns:
            标签键字符串
        """
        if not labels:
            return ""

        # 验证标签
        for key in labels.keys():
            if key not in self.config.labels:
                raise ValueError(f"Label '{key}' is not defined in metric configuration")

        # 按配置顺序生成键
        label_values = [str(labels.get(key, "")) for key in self.config.labels]
        return ",".join(label_values)

    def export(self) -> Dict[str, Any]:
        """
        导出指标数据

        Returns:
            指标数据字典
        """
        with self._lock:
            result = {
                "name": self.name,
                "help": self.description,
                "type": self.config.metric_type.value,
                "values": []
            }

            for label_key, value in self._value.items():
                labels = self._parse_label_key(label_key)
                result["values"].append({
                    "labels": labels,
                    "value": value
                })

            return result

    def _parse_label_key(self, label_key: str) -> Dict[str, str]:
        """
        解析标签键

        Args:
            label_key: 标签键字符串

        Returns:
            标签字典
        """
        if not label_key:
            return {}

        values = label_key.split(",")
        labels = {}
        for key, value in zip(self.config.labels, values):
            labels[key] = value
        return labels

    def reset(self) -> None:
        """重置计数器"""
        with self._lock:
            self._value.clear()


class Gauge(BaseMetric):
    """
    仪表盘指标

    仪表盘是可以增减的数值，用于记录当前状态。
    典型用例：当前连接数、内存使用量、队列长度等。
    """

    def __init__(self, config: MetricConfig):
        """
        初始化仪表盘

        Args:
            config: 指标配置
        """
        super().__init__(config)
        self._value: Dict[str, float] = defaultdict(float)

    def set(self, value: float, labels: Optional[Dict[str, str]] = None) -> None:
        """
        设置值

        Args:
            value: 要设置的值
            labels: 标签键值对
        """
        label_key = self._get_label_key(labels)
        with self._lock:
            self._value[label_key] = value

    def inc(self, value: float = 1.0, labels: Optional[Dict[str, str]] = None) -> None:
        """
        递增值

        Args:
            value: 递增值
            labels: 标签键值对
        """
        label_key = self._get_label_key(labels)
        with self._lock:
            self._value[label_key] += value

    def dec(self, value: float = 1.0, labels: Optional[Dict[str, str]] = None) -> None:
        """
        递减值

        Args:
            value: 递减值
            labels: 标签键值对
        """
        label_key = self._get_label_key(labels)
        with self._lock:
            self._value[label_key] -= value

    def get(self, labels: Optional[Dict[str, str]] = None) -> float:
        """
        获取当前值

        Args:
            labels: 标签键值对

        Returns:
            当前值
        """
        label_key = self._get_label_key(labels)
        with self._lock:
            return self._value.get(label_key, 0.0)

    def _get_label_key(self, labels: Optional[Dict[str, str]] = None) -> str:
        """
        生成标签键

        Args:
            labels: 标签键值对

        Returns:
            标签键字符串
        """
        if not labels:
            return ""

        # 验证标签
        for key in labels.keys():
            if key not in self.config.labels:
                raise ValueError(f"Label '{key}' is not defined in metric configuration")

        # 按配置顺序生成键
        label_values = [str(labels.get(key, "")) for key in self.config.labels]
        return ",".join(label_values)

    def export(self) -> Dict[str, Any]:
        """
        导出指标数据

        Returns:
            指标数据字典
        """
        with self._lock:
            result = {
                "name": self.name,
                "help": self.description,
                "type": self.config.metric_type.value,
                "values": []
            }

            for label_key, value in self._value.items():
                labels = self._parse_label_key(label_key)
                result["values"].append({
                    "labels": labels,
                    "value": value
                })

            return result

    def _parse_label_key(self, label_key: str) -> Dict[str, str]:
        """
        解析标签键

        Args:
            label_key: 标签键字符串

        Returns:
            标签字典
        """
        if not label_key:
            return {}

        values = label_key.split(",")
        labels = {}
        for key, value in zip(self.config.labels, values):
            labels[key] = value
        return labels

    def reset(self) -> None:
        """重置仪表盘"""
        with self._lock:
            self._value.clear()


class Histogram(BaseMetric):
    """
    直方图指标

    直方图用于记录数值的分布情况，将数值分配到预定义的桶中。
    典型用例：请求延迟分布、响应大小分布等。
    """

    def __init__(self, config: MetricConfig):
        """
        初始化直方图

        Args:
            config: 指标配置
        """
        super().__init__(config)
        self._buckets = config.buckets or [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0]
        self._buckets.sort()
        self._observations: Dict[str, List[float]] = defaultdict(list)
        self._sum: Dict[str, float] = defaultdict(float)
        self._count: Dict[str, int] = defaultdict(int)

    def observe(self, value: float, labels: Optional[Dict[str, str]] = None) -> None:
        """
        观察一个值

        Args:
            value: 要观察的值
            labels: 标签键值对
        """
        label_key = self._get_label_key(labels)
        with self._lock:
            self._observations[label_key].append(value)
            self._sum[label_key] += value
            self._count[label_key] += 1

    def get_buckets(self, labels: Optional[Dict[str, str]] = None) -> Dict[str, float]:
        """
        获取桶计数

        Args:
            labels: 标签键值对

        Returns:
            桶计数字典
        """
        label_key = self._get_label_key(labels)
        with self._lock:
            observations = self._observations.get(label_key, [])
            bucket_counts = {}

            count = 0
            for bucket in self._buckets:
                count += sum(1 for obs in observations if obs <= bucket)
                bucket_counts[f"le_{bucket}"] = count

            # 添加+Inf桶
            bucket_counts["le_+Inf"] = len(observations)

            return bucket_counts

    def get_sum(self, labels: Optional[Dict[str, str]] = None) -> float:
        """
        获取观测值总和

        Args:
            labels: 标签键值对

        Returns:
            观测值总和
        """
        label_key = self._get_label_key(labels)
        with self._lock:
            return self._sum.get(label_key, 0.0)

    def get_count(self, labels: Optional[Dict[str, str]] = None) -> int:
        """
        获取观测值总数

        Args:
            labels: 标签键值对

        Returns:
            观测值总数
        """
        label_key = self._get_label_key(labels)
        with self._lock:
            return self._count.get(label_key, 0)

    def _get_label_key(self, labels: Optional[Dict[str, str]] = None) -> str:
        """
        生成标签键

        Args:
            labels: 标签键值对

        Returns:
            标签键字符串
        """
        if not labels:
            return ""

        # 验证标签
        for key in labels.keys():
            if key not in self.config.labels:
                raise ValueError(f"Label '{key}' is not defined in metric configuration")

        # 按配置顺序生成键
        label_values = [str(labels.get(key, "")) for key in self.config.labels]
        return ",".join(label_values)

    def export(self) -> Dict[str, Any]:
        """
        导出指标数据

        Returns:
            指标数据字典
        """
        with self._lock:
            result = {
                "name": self.name,
                "help": self.description,
                "type": self.config.metric_type.value,
                "values": []
            }

            for label_key in self._observations.keys():
                labels = self._parse_label_key(label_key)
                buckets = self.get_buckets(labels)
                sum_value = self.get_sum(labels)
                count_value = self.get_count(labels)

                result["values"].append({
                    "labels": labels,
                    "buckets": buckets,
                    "sum": sum_value,
                    "count": count_value
                })

            return result

    def _parse_label_key(self, label_key: str) -> Dict[str, str]:
        """
        解析标签键

        Args:
            label_key: 标签键字符串

        Returns:
            标签字典
        """
        if not label_key:
            return {}

        values = label_key.split(",")
        labels = {}
        for key, value in zip(self.config.labels, values):
            labels[key] = value
        return labels

    def reset(self) -> None:
        """重置直方图"""
        with self._lock:
            self._observations.clear()
            self._sum.clear()
            self._count.clear()


class Summary(BaseMetric):
    """
    摘要指标

    摘要用于记录数值的分位数统计信息。
    典型用例：请求延迟的P50、P95、P99分位数等。
    """

    def __init__(self, config: MetricConfig):
        """
        初始化摘要

        Args:
            config: 指标配置
        """
        super().__init__(config)
        self._quantiles = config.quantiles or [0.5, 0.9, 0.95, 0.99]
        self._max_age = config.max_age or 600  # 默认10分钟
        self._age_buckets = config.age_buckets or 5
        self._observations: Dict[str, List[float]] = defaultdict(list)

    def observe(self, value: float, labels: Optional[Dict[str, str]] = None) -> None:
        """
        观察一个值

        Args:
            value: 要观察的值
            labels: 标签键值对
        """
        label_key = self._get_label_key(labels)
        with self._lock:
            self._observations[label_key].append(value)

    def get_quantiles(self, labels: Optional[Dict[str, str]] = None) -> Dict[str, float]:
        """
        获取分位数统计

        Args:
            labels: 标签键值对

        Returns:
            分位数字典
        """
        label_key = self._get_label_key(labels)
        with self._lock:
            observations = self._observations.get(label_key, [])
            if not observations:
                return {}

            sorted_obs = sorted(observations)
            quantiles = {}

            for q in self._quantiles:
                index = int(len(sorted_obs) * q)
                if index >= len(sorted_obs):
                    index = len(sorted_obs) - 1
                quantiles[f"quantile_{q}"] = sorted_obs[index]

            return quantiles

    def get_sum(self, labels: Optional[Dict[str, str]] = None) -> float:
        """
        获取观测值总和

        Args:
            labels: 标签键值对

        Returns:
            观测值总和
        """
        label_key = self._get_label_key(labels)
        with self._lock:
            observations = self._observations.get(label_key, [])
            return sum(observations)

    def get_count(self, labels: Optional[Dict[str, str]] = None) -> int:
        """
        获取观测值总数

        Args:
            labels: 标签键值对

        Returns:
            观测值总数
        """
        label_key = self._get_label_key(labels)
        with self._lock:
            return len(self._observations.get(label_key, []))

    def _get_label_key(self, labels: Optional[Dict[str, str]] = None) -> str:
        """
        生成标签键

        Args:
            labels: 标签键值对

        Returns:
            标签键字符串
        """
        if not labels:
            return ""

        # 验证标签
        for key in labels.keys():
            if key not in self.config.labels:
                raise ValueError(f"Label '{key}' is not defined in metric configuration")

        # 按配置顺序生成键
        label_values = [str(labels.get(key, "")) for key in self.config.labels]
        return ",".join(label_values)

    def export(self) -> Dict[str, Any]:
        """
        导出指标数据

        Returns:
            指标数据字典
        """
        with self._lock:
            result = {
                "name": self.name,
                "help": self.description,
                "type": self.config.metric_type.value,
                "values": []
            }

            for label_key in self._observations.keys():
                labels = self._parse_label_key(label_key)
                quantiles = self.get_quantiles(labels)
                sum_value = self.get_sum(labels)
                count_value = self.get_count(labels)

                result["values"].append({
                    "labels": labels,
                    "quantiles": quantiles,
                    "sum": sum_value,
                    "count": count_value
                })

            return result

    def _parse_label_key(self, label_key: str) -> Dict[str, str]:
        """
        解析标签键

        Args:
            label_key: 标签键字符串

        Returns:
            标签字典
        """
        if not label_key:
            return {}

        values = label_key.split(",")
        labels = {}
        for key, value in zip(self.config.labels, values):
            labels[key] = value
        return labels

    def reset(self) -> None:
        """重置摘要"""
        with self._lock:
            self._observations.clear()


@dataclass
class MetricsConfig:
    """指标收集器配置"""
    namespace: Optional[str] = None
    subsystem: Optional[str] = None
    default_labels: Dict[str, str] = field(default_factory=dict)
    enable_export: bool = True
    export_format: str = "json"


class MetricsCollector:
    """
    指标收集器

    管理所有监控指标的注册、收集和导出。
    提供线程安全的指标操作接口。
    """

    def __init__(self, config: Optional[MetricsConfig] = None):
        """
        初始化指标收集器

        Args:
            config: 指标收集器配置
        """
        self.config = config or MetricsConfig()
        self._metrics: Dict[str, BaseMetric] = {}
        self._lock = threading.Lock()
        self._created_at = datetime.now()

    def register(self, metric: BaseMetric) -> None:
        """
        注册指标

        Args:
            metric: 要注册的指标

        Raises:
            ValueError: 如果指标名称已存在
        """
        with self._lock:
            if metric.name in self._metrics:
                raise ValueError(f"Metric '{metric.name}' is already registered")
            self._metrics[metric.name] = metric

    def unregister(self, name: str) -> None:
        """
        注销指标

        Args:
            name: 指标名称
        """
        with self._lock:
            self._metrics.pop(name, None)

    def get_metric(self, name: str) -> Optional[BaseMetric]:
        """
        获取指标

        Args:
            name: 指标名称

        Returns:
            指标对象，如果不存在则返回None
        """
        with self._lock:
            return self._metrics.get(name)

    def list_metrics(self) -> List[str]:
        """
        列出所有已注册的指标名称

        Returns:
            指标名称列表
        """
        with self._lock:
            return list(self._metrics.keys())

    def counter(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None
    ) -> Counter:
        """
        创建或获取计数器指标

        Args:
            name: 指标名称
            description: 指标描述
            labels: 标签列表

        Returns:
            计数器指标
        """
        metric = self.get_metric(name)
        if metric is None:
            config = MetricConfig(
                name=name,
                description=description,
                metric_type=MetricType.COUNTER,
                labels=labels or []
            )
            metric = Counter(config)
            self.register(metric)
        elif not isinstance(metric, Counter):
            raise ValueError(f"Metric '{name}' is not a Counter")
        return metric

    def gauge(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None
    ) -> Gauge:
        """
        创建或获取仪表盘指标

        Args:
            name: 指标名称
            description: 指标描述
            labels: 标签列表

        Returns:
            仪表盘指标
        """
        metric = self.get_metric(name)
        if metric is None:
            config = MetricConfig(
                name=name,
                description=description,
                metric_type=MetricType.GAUGE,
                labels=labels or []
            )
            metric = Gauge(config)
            self.register(metric)
        elif not isinstance(metric, Gauge):
            raise ValueError(f"Metric '{name}' is not a Gauge")
        return metric

    def histogram(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None,
        buckets: Optional[List[float]] = None
    ) -> Histogram:
        """
        创建或获取直方图指标

        Args:
            name: 指标名称
            description: 指标描述
            labels: 标签列表
            buckets: 桶边界列表

        Returns:
            直方图指标
        """
        metric = self.get_metric(name)
        if metric is None:
            config = MetricConfig(
                name=name,
                description=description,
                metric_type=MetricType.HISTOGRAM,
                labels=labels or [],
                buckets=buckets
            )
            metric = Histogram(config)
            self.register(metric)
        elif not isinstance(metric, Histogram):
            raise ValueError(f"Metric '{name}' is not a Histogram")
        return metric

    def summary(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None,
        quantiles: Optional[List[float]] = None
    ) -> Summary:
        """
        创建或获取摘要指标

        Args:
            name: 指标名称
            description: 指标描述
            labels: 标签列表
            quantiles: 分位数列表

        Returns:
            摘要指标
        """
        metric = self.get_metric(name)
        if metric is None:
            config = MetricConfig(
                name=name,
                description=description,
                metric_type=MetricType.SUMMARY,
                labels=labels or [],
                quantiles=quantiles
            )
            metric = Summary(config)
            self.register(metric)
        elif not isinstance(metric, Summary):
            raise ValueError(f"Metric '{name}' is not a Summary")
        return metric

    def export(self, format: str = "json") -> str:
        """
        导出所有指标

        Args:
            format: 导出格式（json, prometheus）

        Returns:
            序列化的指标数据
        """
        with self._lock:
            metrics_data = []
            for metric in self._metrics.values():
                metrics_data.append(metric.export())

            result = {
                "namespace": self.config.namespace,
                "subsystem": self.config.subsystem,
                "default_labels": self.config.default_labels,
                "metrics": metrics_data,
                "exported_at": datetime.now().isoformat()
            }

            if format == "json":
                return json.dumps(result, ensure_ascii=False, indent=2)
            elif format == "prometheus":
                return self._to_prometheus_format(metrics_data)
            else:
                raise ValueError(f"Unsupported format: {format}")

    def _to_prometheus_format(self, metrics_data: List[Dict[str, Any]]) -> str:
        """
        转换为Prometheus文本格式

        Args:
            metrics_data: 指标数据列表

        Returns:
            Prometheus格式文本
        """
        lines = []

        # 添加命名空间和子系统前缀
        prefix = ""
        if self.config.namespace:
            prefix += self.config.namespace
        if self.config.subsystem:
            prefix += "_" + self.config.subsystem if prefix else self.config.subsystem
        if prefix:
            prefix += "_"

        for metric_data in metrics_data:
            name = prefix + metric_data["name"]
            lines.append(f"# HELP {name} {metric_data['help']}")
            lines.append(f"# TYPE {name} {metric_data['type']}")

            for value_data in metric_data["values"]:
                # 构建标签字符串
                labels = []
                for key, value in value_data.get("labels", {}).items():
                    labels.append(f'{key}="{value}"')
                for key, value in self.config.default_labels.items():
                    if key not in value_data.get("labels", {}):
                        labels.append(f'{key}="{value}"')

                label_str = "{" + ", ".join(labels) + "}" if labels else ""

                # 根据指标类型输出不同的行
                if metric_data["type"] == "counter":
                    lines.append(f"{name}{label_str} {value_data['value']}")
                elif metric_data["type"] == "gauge":
                    lines.append(f"{name}{label_str} {value_data['value']}")
                elif metric_data["type"] == "histogram":
                    lines.append(f"{name}_bucket{label_str} {value_data['buckets']['le_+Inf']}")
                    lines.append(f"{name}_sum{label_str} {value_data['sum']}")
                    lines.append(f"{name}_count{label_str} {value_data['count']}")
                elif metric_data["type"] == "summary":
                    for q, v in value_data.get("quantiles", {}).items():
                        lines.append(f"{name}{label_str}{{{q}}} {v}")
                    lines.append(f"{name}_sum{label_str} {value_data['sum']}")
                    lines.append(f"{name}_count{label_str} {value_data['count']}")

            lines.append("")  # 空行分隔

        return "\n".join(lines)

    def reset_all(self) -> None:
        """重置所有指标"""
        with self._lock:
            for metric in self._metrics.values():
                metric.reset()

    def get_stats(self) -> Dict[str, Any]:
        """
        获取收集器统计信息

        Returns:
            统计信息字典
        """
        with self._lock:
            return {
                "total_metrics": len(self._metrics),
                "metric_types": {
                    metric_type.value: sum(
                        1 for m in self._metrics.values()
                        if m.metric_type == metric_type
                    )
                    for metric_type in MetricType
                },
                "metric_names": list(self._metrics.keys()),
                "created_at": self._created_at.isoformat()
            }
