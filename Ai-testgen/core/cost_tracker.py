"""
API成本实时追踪器
追踪和管理API调用的成本
"""
import time
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, field


@dataclass
class CostRecord:
    """成本记录"""
    timestamp: datetime
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost: float
    request_id: Optional[str] = None


class CostTracker:
    """成本追踪器"""

    # 模型定价（元/千tokens，示例价格，实际价格需根据API提供商调整）
    PRICING = {
        "qwen-plus": {
            "input": 0.004,  # 输入价格
            "output": 0.012  # 输出价格
        },
        "qwen-turbo": {
            "input": 0.0008,
            "output": 0.002
        },
        "qwen-max": {
            "input": 0.04,
            "output": 0.12
        },
        "ernie-bot-4": {
            "input": 0.12,
            "output": 0.12
        },
        "ernie-bot-turbo": {
            "input": 0.008,
            "output": 0.008
        }
    }

    def __init__(self, daily_limit: float = 100.0):
        """
        初始化成本追踪器

        Args:
            daily_limit: 每日成本限制（元）
        """
        self.daily_limit = daily_limit
        self.records: List[CostRecord] = []
        self.session_start = datetime.now()

    def track(
        self,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        request_id: Optional[str] = None
    ) -> float:
        """
        追踪一次API调用的成本

        Args:
            model: 模型名称
            prompt_tokens: 输入tokens数
            completion_tokens: 输出tokens数
            request_id: 请求ID

        Returns:
            本次调用的成本
        """
        # 计算成本
        cost = self._calculate_cost(model, prompt_tokens, completion_tokens)

        # 创建记录
        record = CostRecord(
            timestamp=datetime.now(),
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            cost=cost,
            request_id=request_id
        )

        # 添加记录
        self.records.append(record)

        return cost

    def _calculate_cost(self, model: str, prompt_tokens: int, completion_tokens: int) -> float:
        """
        计算成本

        Args:
            model: 模型名称
            prompt_tokens: 输入tokens数
            completion_tokens: 输出tokens数

        Returns:
            成本（元）
        """
        pricing = self.PRICING.get(model, {"input": 0.0, "output": 0.0})

        input_cost = (prompt_tokens / 1000) * pricing["input"]
        output_cost = (completion_tokens / 1000) * pricing["output"]

        return round(input_cost + output_cost, 4)

    def get_current_cost(self) -> Dict[str, any]:
        """
        获取当前成本统计

        Returns:
            成本统计信息
        """
        if not self.records:
            return {
                "total_tokens": 0,
                "total_cost": 0.0,
                "record_count": 0,
                "average_cost_per_request": 0.0,
                "average_tokens_per_request": 0.0
            }

        total_tokens = sum(r.total_tokens for r in self.records)
        total_cost = sum(r.cost for r in self.records)
        record_count = len(self.records)

        return {
            "total_tokens": total_tokens,
            "total_cost": round(total_cost, 4),
            "record_count": record_count,
            "average_cost_per_request": round(total_cost / record_count, 4),
            "average_tokens_per_request": round(total_tokens / record_count, 2)
        }

    def get_daily_cost(self) -> Dict[str, any]:
        """
        获取今日成本统计

        Returns:
            今日成本统计信息
        """
        today = datetime.now().date()
        today_records = [r for r in self.records if r.timestamp.date() == today]

        if not today_records:
            return {
                "date": today,
                "total_tokens": 0,
                "total_cost": 0.0,
                "record_count": 0,
                "remaining_budget": self.daily_limit,
                "budget_usage_rate": 0.0
            }

        total_tokens = sum(r.total_tokens for r in today_records)
        total_cost = sum(r.cost for r in today_records)
        record_count = len(today_records)

        return {
            "date": today,
            "total_tokens": total_tokens,
            "total_cost": round(total_cost, 4),
            "record_count": record_count,
            "remaining_budget": round(self.daily_limit - total_cost, 4),
            "budget_usage_rate": round((total_cost / self.daily_limit) * 100, 2)
        }

    def get_model_cost(self, model: str) -> Dict[str, any]:
        """
        获取指定模型的成本统计

        Args:
            model: 模型名称

        Returns:
            模型成本统计信息
        """
        model_records = [r for r in self.records if r.model == model]

        if not model_records:
            return {
                "model": model,
                "total_tokens": 0,
                "total_cost": 0.0,
                "record_count": 0,
                "average_cost_per_request": 0.0
            }

        total_tokens = sum(r.total_tokens for r in model_records)
        total_cost = sum(r.cost for r in model_records)
        record_count = len(model_records)

        return {
            "model": model,
            "total_tokens": total_tokens,
            "total_cost": round(total_cost, 4),
            "record_count": record_count,
            "average_cost_per_request": round(total_cost / record_count, 4)
        }

    def get_all_models_cost(self) -> List[Dict[str, any]]:
        """获取所有模型的成本统计"""
        models = set(r.model for r in self.records)
        return [self.get_model_cost(model) for model in models]

    def check_daily_limit(self) -> bool:
        """
        检查是否超出每日成本限制

        Returns:
            True表示未超出，False表示已超出
        """
        daily_cost = self.get_daily_cost()
        return daily_cost["total_cost"] < self.daily_limit

    def get_cost_history(self, hours: int = 24) -> List[Dict[str, any]]:
        """
        获取指定时间范围内的成本历史

        Args:
            hours: 时间范围（小时）

        Returns:
            成本历史记录
        """
        cutoff_time = datetime.now() - timedelta(hours=hours)
        recent_records = [r for r in self.records if r.timestamp >= cutoff_time]

        return [
            {
                "timestamp": r.timestamp.isoformat(),
                "model": r.model,
                "prompt_tokens": r.prompt_tokens,
                "completion_tokens": r.completion_tokens,
                "total_tokens": r.total_tokens,
                "cost": r.cost,
                "request_id": r.request_id
            }
            for r in recent_records
        ]

    def get_cost_trend(self, hours: int = 24) -> Dict[str, any]:
        """
        获取成本趋势

        Args:
            hours: 时间范围（��时）

        Returns:
            成本趋势信息
        """
        cutoff_time = datetime.now() - timedelta(hours=hours)
        recent_records = [r for r in self.records if r.timestamp >= cutoff_time]

        if not recent_records:
            return {
                "period_hours": hours,
                "total_cost": 0.0,
                "hourly_average": 0.0,
                "peak_hour": None,
                "peak_cost": 0.0
            }

        total_cost = sum(r.cost for r in recent_records)
        hourly_average = total_cost / hours

        # 计算每小时成本
        hourly_costs = {}
        for r in recent_records:
            hour_key = r.timestamp.strftime("%Y-%m-%d %H:00")
            if hour_key not in hourly_costs:
                hourly_costs[hour_key] = 0.0
            hourly_costs[hour_key] += r.cost

        # 找出峰值
        peak_hour = max(hourly_costs, key=hourly_costs.get) if hourly_costs else None
        peak_cost = hourly_costs.get(peak_hour, 0.0) if peak_hour else 0.0

        return {
            "period_hours": hours,
            "total_cost": round(total_cost, 4),
            "hourly_average": round(hourly_average, 4),
            "peak_hour": peak_hour,
            "peak_cost": round(peak_cost, 4),
            "hourly_breakdown": hourly_costs
        }

    def reset(self):
        """重置成本追踪器"""
        self.records.clear()
        self.session_start = datetime.now()

    def export_report(self) -> str:
        """
        导出成本报告

        Returns:
            成本报告字符串
        """
        current_cost = self.get_current_cost()
        daily_cost = self.get_daily_cost()
        cost_trend = self.get_cost_trend()

        report = f"""
成本报告
{'=' * 50}

会话统计:
- 会话开始时间: {self.session_start.strftime('%Y-%m-%d %H:%M:%S')}
- 总调用次数: {current_cost['record_count']}
- 总Token数: {current_cost['total_tokens']}
- 总成本: ¥{current_cost['total_cost']}
- 平均每次调用成本: ¥{current_cost['average_cost_per_request']}
- 平均每次调用Token数: {current_cost['average_tokens_per_request']}

今日统计:
- 日期: {daily_cost['date']}
- 今日调用次数: {daily_cost['record_count']}
- 今日Token数: {daily_cost['total_tokens']}
- 今日成本: ¥{daily_cost['total_cost']}
- 剩余预算: ¥{daily_cost['remaining_budget']}
- 预算使用率: {daily_cost['budget_usage_rate']}%

成本趋势 (最近24小时):
- 总成本: ¥{cost_trend['total_cost']}
- 每小时平均: ¥{cost_trend['hourly_average']}
- 峰值时段: {cost_trend['peak_hour'] if cost_trend['peak_hour'] else '无'}
- 峰值成本: ¥{cost_trend['peak_cost']}

模型成本明细:
"""
        for model_cost in self.get_all_models_cost():
            report += f"""
- {model_cost['model']}:
  - 调用次数: {model_cost['record_count']}
  - Token数: {model_cost['total_tokens']}
  - 成本: ¥{model_cost['total_cost']}
  - 平均成本: ¥{model_cost['average_cost_per_request']}
"""

        return report
