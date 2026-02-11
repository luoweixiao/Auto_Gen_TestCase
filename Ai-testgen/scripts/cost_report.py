#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI TestGen 月度成本分析脚本

该脚本用于生成月度成本报告，分析API调用成本、模型使用情况、成本趋势等。
支持导出多种格式的报告（JSON、CSV、Excel、HTML）。

功能特性：
- 读取成本数据并按月聚合
- 分析各模型的使用情况和成本分布
- 生成成本趋势图表
- 导出多种格式的报告
- 支持自定义查询参数

使用示例：
    # 生成当前月份的成本报告
    python scripts/cost_report.py

    # 生成指定月份的成本报告
    python scripts/cost_report.py --month 2024-01

    # 导出Excel格式的报告
    python scripts/cost_report.py --format excel --output report.xlsx

    # 生成带图表的HTML报告
    python scripts/cost_report.py --format html --with-charts

作者：AI TestGen Team
版本：1.0.0
"""

import argparse
import json
import sys
from dataclasses import dataclass, field
from datetime import datetime, date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from collections import defaultdict

try:
    import pandas as pd
    import plotly.graph_objects as go
    import plotly.express as px
    from plotly.subplots import make_subplots
except ImportError:
    pd = None
    go = None
    px = None
    make_subplots = None


# =============================================================================
# 数据模型
# =============================================================================

@dataclass
class CostDataPoint:
    """
    成本数据点
    
    表示单次API调用的成本记录
    
    Attributes:
        timestamp: 调用时间戳
        model: 模型名称
        prompt_tokens: 输入token数量
        completion_tokens: 输出token数量
        total_tokens: 总token数量
        cost: 成本（元）
        request_id: 请求ID（可选）
        user_id: 用户ID（可选）
    """
    timestamp: datetime
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost: Decimal
    request_id: Optional[str] = None
    user_id: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CostDataPoint":
        """
        从字典创建成本数据点
        
        Args:
            data: 包含成本数据的字典
            
        Returns:
            CostDataPoint 实例
        """
        return cls(
            timestamp=datetime.fromisoformat(data["timestamp"]) if isinstance(data["timestamp"], str) else data["timestamp"],
            model=data["model"],
            prompt_tokens=data["prompt_tokens"],
            completion_tokens=data["completion_tokens"],
            total_tokens=data["total_tokens"],
            cost=Decimal(str(data["cost"])),
            request_id=data.get("request_id"),
            user_id=data.get("user_id")
        )

    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典
        
        Returns:
            包含成本数据的字典
        """
        return {
            "timestamp": self.timestamp.isoformat(),
            "model": self.model,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
            "cost": float(self.cost),
            "request_id": self.request_id,
            "user_id": self.user_id
        }


@dataclass
class MonthlyCostSummary:
    """
    月度成本汇总
    
    表示一个月的成本统计汇总数据
    
    Attributes:
        year: 年份
        month: 月份
        total_cost: 总成本
        total_tokens: 总token数
        total_requests: 总请求数
        model_breakdown: 各模型成本明细
        daily_breakdown: 每日成本明细
        hourly_breakdown: 每日小时成本明细
        user_breakdown: 各用户成本明细
    """
    year: int
    month: int
    total_cost: Decimal
    total_tokens: int
    total_requests: int
    model_breakdown: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    daily_breakdown: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    hourly_breakdown: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    user_breakdown: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典
        
        Returns:
            包含月度成本汇总的字典
        """
        return {
            "year": self.year,
            "month": self.month,
            "total_cost": float(self.total_cost),
            "total_tokens": self.total_tokens,
            "total_requests": self.total_requests,
            "model_breakdown": self.model_breakdown,
            "daily_breakdown": self.daily_breakdown,
            "hourly_breakdown": self.hourly_breakdown,
            "user_breakdown": self.user_breakdown
        }


@dataclass
class CostTrend:
    """
    成本趋势
    
    表示成本随时间变化的趋势数据
    
    Attributes:
        period_start: 周期开始时间
        period_end: 周期结束时间
        daily_costs: 每日成本列表
        growth_rate: 增长率
        forecast: 预测成本
    """
    period_start: datetime
    period_end: datetime
    daily_costs: List[Tuple[date, Decimal]]
    growth_rate: Optional[float] = None
    forecast: Optional[Decimal] = None

    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典
        
        Returns:
            包含成本趋势的字典
        """
        return {
            "period_start": self.period_start.isoformat(),
            "period_end": self.period_end.isoformat(),
            "daily_costs": [(d.isoformat(), float(c)) for d, c in self.daily_costs],
            "growth_rate": self.growth_rate,
            "forecast": float(self.forecast) if self.forecast else None
        }


# =============================================================================
# 数据加载器
# =============================================================================

class CostDataLoader:
    """
    成本数据加载器
    
    负责从各种数据源加载成本数据
    """
    
    def __init__(self, data_dir: Path):
        """
        初始化成本数据加载器
        
        Args:
            data_dir: 数据存储目录
        """
        self.data_dir = Path(data_dir)
        self.cost_data: List[CostDataPoint] = []

    def load_from_json(self, file_path: Path) -> List[CostDataPoint]:
        """
        从JSON文件加载成本数据
        
        Args:
            file_path: JSON文件路径
            
        Returns:
            成本数据点列表
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"数据文件不存在: {file_path}")
        
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        if isinstance(data, list):
            return [CostDataPoint.from_dict(item) for item in data]
        elif isinstance(data, dict) and "records" in data:
            return [CostDataPoint.from_dict(item) for item in data["records"]]
        else:
            raise ValueError("无效的JSON数据格式")

    def load_from_csv(self, file_path: Path) -> List[CostDataPoint]:
        """
        从CSV文件加载成本数据
        
        Args:
            file_path: CSV文件路径
            
        Returns:
            成本数据点列表
        """
        if pd is None:
            raise ImportError("需要安装pandas库: pip install pandas")
        
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"数据文件不存在: {file_path}")
        
        df = pd.read_csv(file_path)
        
        cost_data = []
        for _, row in df.iterrows():
            cost_data.append(CostDataPoint(
                timestamp=pd.to_datetime(row["timestamp"]).to_pydatetime(),
                model=row["model"],
                prompt_tokens=int(row["prompt_tokens"]),
                completion_tokens=int(row["completion_tokens"]),
                total_tokens=int(row["total_tokens"]),
                cost=Decimal(str(row["cost"])),
                request_id=row.get("request_id"),
                user_id=row.get("user_id")
            ))
        
        return cost_data

    def load_from_directory(self, directory: Path) -> List[CostDataPoint]:
        """
        从目录加载所有成本数据文件
        
        Args:
            directory: 数据目录路径
            
        Returns:
            成本数据点列表
        """
        directory = Path(directory)
        if not directory.exists():
            raise FileNotFoundError(f"数据目录不存在: {directory}")
        
        all_data = []
        
        # 加载JSON文件
        for json_file in directory.glob("**/*.json"):
            try:
                data = self.load_from_json(json_file)
                all_data.extend(data)
            except Exception as e:
                print(f"警告：加载 {json_file} 失败: {e}")
        
        # 加载CSV文件
        for csv_file in directory.glob("**/*.csv"):
            try:
                data = self.load_from_csv(csv_file)
                all_data.extend(data)
            except Exception as e:
                print(f"警告：加载 {csv_file} 失败: {e}")
        
        return all_data

    def load_monthly_data(self, year: int, month: int) -> List[CostDataPoint]:
        """
        加载指定月份的成本数据
        
        Args:
            year: 年份
            month: 月份
            
        Returns:
            该月份的成本数据点列表
        """
        # 构建月份目录路径
        month_dir = self.data_dir / f"costs" / f"{year:04d}" / f"{month:02d}"
        
        if month_dir.exists():
            return self.load_from_directory(month_dir)
        
        # 如果没有按月组织的目录，从所有数据中筛选
        all_data = self.load_from_directory(self.data_dir)
        
        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1)
        else:
            end_date = datetime(year, month + 1, 1)
        
        filtered_data = [
            data for data in all_data
            if start_date <= data.timestamp < end_date
        ]
        
        return filtered_data


# =============================================================================
# 成本分析器
# =============================================================================

class CostAnalyzer:
    """
    成本分析器
    
    负责分析成本数据并生成统计报告
    """
    
    def __init__(self, cost_data: List[CostDataPoint]):
        """
        初始化成本分析器
        
        Args:
            cost_data: 成本数据点列表
        """
        self.cost_data = cost_data

    def analyze_monthly_summary(self, year: int, month: int) -> MonthlyCostSummary:
        """
        分析月度成本汇总
        
        Args:
            year: 年���
            month: 月份
            
        Returns:
            月度成本汇总对象
        """
        # 筛选指定月份的数据
        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1)
        else:
            end_date = datetime(year, month + 1, 1)
        
        month_data = [
            data for data in self.cost_data
            if start_date <= data.timestamp < end_date
        ]
        
        if not month_data:
            return MonthlyCostSummary(
                year=year,
                month=month,
                total_cost=Decimal("0"),
                total_tokens=0,
                total_requests=0
            )
        
        # 计算总成本
        total_cost = sum(data.cost for data in month_data)
        total_tokens = sum(data.total_tokens for data in month_data)
        total_requests = len(month_data)
        
        # 按模型分组
        model_data = defaultdict(list)
        for data in month_data:
            model_data[data.model].append(data)
        
        model_breakdown = {}
        for model, data_list in model_data.items():
            model_cost = sum(d.cost for d in data_list)
            model_tokens = sum(d.total_tokens for d in data_list)
            model_requests = len(data_list)
            
            model_breakdown[model] = {
                "total_cost": float(model_cost),
                "total_tokens": model_tokens,
                "total_requests": model_requests,
                "average_cost_per_request": float(model_cost / model_requests) if model_requests > 0 else 0,
                "average_tokens_per_request": model_tokens / model_requests if model_requests > 0 else 0,
                "cost_percentage": float(model_cost / total_cost * 100) if total_cost > 0 else 0
            }
        
        # 按日期分组
        daily_data = defaultdict(list)
        for data in month_data:
            day_key = data.timestamp.date()
            daily_data[day_key].append(data)
        
        daily_breakdown = {}
        for day, data_list in sorted(daily_data.items()):
            day_cost = sum(d.cost for d in data_list)
            day_tokens = sum(d.total_tokens for d in data_list)
            day_requests = len(data_list)
            
            daily_breakdown[day.isoformat()] = {
                "total_cost": float(day_cost),
                "total_tokens": day_tokens,
                "total_requests": day_requests,
                "average_cost_per_request": float(day_cost / day_requests) if day_requests > 0 else 0
            }
        
        # 按小时分组
        hourly_data = defaultdict(list)
        for data in month_data:
            hour_key = data.timestamp.strftime("%Y-%m-%d %H:00")
            hourly_data[hour_key].append(data)
        
        hourly_breakdown = {}
        for hour, data_list in sorted(hourly_data.items()):
            hour_cost = sum(d.cost for d in data_list)
            hour_tokens = sum(d.total_tokens for d in data_list)
            hour_requests = len(data_list)
            
            hourly_breakdown[hour] = {
                "total_cost": float(hour_cost),
                "total_tokens": hour_tokens,
                "total_requests": hour_requests
            }
        
        # 按用户分组
        user_data = defaultdict(list)
        for data in month_data:
            if data.user_id:
                user_data[data.user_id].append(data)
        
        user_breakdown = {}
        for user_id, data_list in user_data.items():
            user_cost = sum(d.cost for d in data_list)
            user_tokens = sum(d.total_tokens for d in data_list)
            user_requests = len(data_list)
            
            user_breakdown[user_id] = {
                "total_cost": float(user_cost),
                "total_tokens": user_tokens,
                "total_requests": user_requests,
                "average_cost_per_request": float(user_cost / user_requests) if user_requests > 0 else 0
            }
        
        return MonthlyCostSummary(
            year=year,
            month=month,
            total_cost=total_cost,
            total_tokens=total_tokens,
            total_requests=total_requests,
            model_breakdown=model_breakdown,
            daily_breakdown=daily_breakdown,
            hourly_breakdown=hourly_breakdown,
            user_breakdown=user_breakdown
        )

    def analyze_cost_trend(self, days: int = 30) -> CostTrend:
        """
        分析成本趋势
        
        Args:
            days: 分析天数
            
        Returns:
            成本趋势对象
        """
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        # 筛选时间范围内的数据
        period_data = [
            data for data in self.cost_data
            if start_date <= data.timestamp < end_date
        ]
        
        # 按日期分组
        daily_costs = defaultdict(lambda: Decimal("0"))
        for data in period_data:
            day_key = data.timestamp.date()
            daily_costs[day_key] += data.cost
        
        # 排序并转换为列表
        daily_cost_list = [
            (day, daily_costs[day])
            for day in sorted(daily_costs.keys())
        ]
        
        # 计算增长率
        growth_rate = None
        if len(daily_cost_list) >= 2:
            first_cost = daily_cost_list[0][1]
            last_cost = daily_cost_list[-1][1]
            if first_cost > 0:
                growth_rate = float((last_cost - first_cost) / first_cost * 100)
        
        # 简单预测（基于最近7天的平均值）
        forecast = None
        if len(daily_cost_list) >= 7:
            recent_avg = sum(c for _, c in daily_cost_list[-7:]) / 7
            days_in_month = 30
            forecast = recent_avg * days_in_month
        
        return CostTrend(
            period_start=start_date,
            period_end=end_date,
            daily_costs=daily_cost_list,
            growth_rate=growth_rate,
            forecast=forecast
        )


# =============================================================================
# 报告生成器
# =============================================================================

class ReportGenerator:
    """
    报告生成器
    
    负责生成各种格式的成本报告
    """
    
    def __init__(self, summary: MonthlyCostSummary, trend: Optional[CostTrend] = None):
        """
        初始化报告生成器
        
        Args:
            summary: 月度成本汇总
            trend: 成本趋势（可选）
        """
        self.summary = summary
        self.trend = trend

    def generate_text_report(self) -> str:
        """
        生成文本格式的报告
        
        Returns:
            文本报告字符串
        """
        lines = []
        lines.append("=" * 80)
        lines.append("AI TestGen 月度成本报告")
        lines.append("=" * 80)
        lines.append("")
        
        # 基本信息
        lines.append("【基本信息】")
        lines.append(f"报告月份: {self.summary.year:04d}年{self.summary.month:02d}月")
        lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("")
        
        # 总体统计
        lines.append("【总体统计】")
        lines.append(f"总成本: ¥{float(self.summary.total_cost):.4f}")
        lines.append(f"总Token数: {self.summary.total_tokens:,}")
        lines.append(f"总请求数: {self.summary.total_requests:,}")
        if self.summary.total_requests > 0:
            lines.append(f"平均每次请求成本: ¥{float(self.summary.total_cost) / self.summary.total_requests:.4f}")
            lines.append(f"平均每次请求Token数: {self.summary.total_tokens / self.summary.total_requests:.2f}")
        lines.append("")
        
        # 模型成本明细
        lines.append("【模型成本明细】")
        for model, stats in sorted(
            self.summary.model_breakdown.items(),
            key=lambda x: x[1]["total_cost"],
            reverse=True
        ):
            lines.append(f"  {model}:")
            lines.append(f"    - 成本: ¥{stats['total_cost']:.4f} ({stats['cost_percentage']:.2f}%)")
            lines.append(f"    - 请求数: {stats['total_requests']:,}")
            lines.append(f"    - Token数: {stats['total_tokens']:,}")
            lines.append(f"    - 平均成本: ¥{stats['average_cost_per_request']:.4f}")
        lines.append("")
        
        # 每日成本趋势
        lines.append("【每日成本趋势】")
        lines.append(f"{'日期':<12} {'成本(元)':<12} {'请求数':<10} {'平均成本':<12}")
        lines.append("-" * 50)
        for day, stats in sorted(self.summary.daily_breakdown.items()):
            lines.append(
                f"{day:<12} ¥{stats['total_cost']:<11.4f} "
                f"{stats['total_requests']:<10} ¥{stats['average_cost_per_request']:<11.4f}"
            )
        lines.append("")
        
        # 用户成本明细
        if self.summary.user_breakdown:
            lines.append("【用户成本明细】")
            for user_id, stats in sorted(
                self.summary.user_breakdown.items(),
                key=lambda x: x[1]["total_cost"],
                reverse=True
            ):
                lines.append(f"  {user_id}:")
                lines.append(f"    - 成本: ¥{stats['total_cost']:.4f}")
                lines.append(f"    - 请求数: {stats['total_requests']:,}")
                lines.append(f"    - Token数: {stats['total_tokens']:,}")
            lines.append("")
        
        # 成本趋势
        if self.trend:
            lines.append("【成本趋势分析】")
            lines.append(f"分析周期: {self.trend.period_start.strftime('%Y-%m-%d')} 至 {self.trend.period_end.strftime('%Y-%m-%d')}")
            if self.trend.growth_rate is not None:
                lines.append(f"增长率: {self.trend.growth_rate:+.2f}%")
            if self.trend.forecast is not None:
                lines.append(f"月度预测成本: ¥{float(self.trend.forecast):.4f}")
            lines.append("")
        
        lines.append("=" * 80)
        
        return "\n".join(lines)

    def generate_json_report(self) -> str:
        """
        生成JSON格式的报告
        
        Returns:
            JSON报告字符串
        """
        report_data = {
            "report_type": "monthly_cost",
            "generated_at": datetime.now().isoformat(),
            "summary": self.summary.to_dict(),
            "trend": self.trend.to_dict() if self.trend else None
        }
        
        return json.dumps(report_data, ensure_ascii=False, indent=2)

    def generate_csv_report(self) -> str:
        """
        生成CSV格式的报告
        
        Returns:
            CSV报告字符串
        """
        if pd is None:
            raise ImportError("需要安装pandas库: pip install pandas")
        
        # 每日成本数据
        daily_data = []
        for day, stats in self.summary.daily_breakdown.items():
            daily_data.append({
                "date": day,
                "total_cost": stats["total_cost"],
                "total_tokens": stats["total_tokens"],
                "total_requests": stats["total_requests"],
                "average_cost_per_request": stats["average_cost_per_request"]
            })
        
        df = pd.DataFrame(daily_data)
        return df.to_csv(index=False)

    def generate_excel_report(self, output_path: Path) -> None:
        """
        生成Excel格式的报告
        
        Args:
            output_path: 输出文件路径
        """
        if pd is None:
            raise ImportError("需要安装pandas和openpyxl库: pip install pandas openpyxl")
        
        output_path = Path(output_path)
        
        with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
            # 概览数据
            overview_data = {
                "指标": ["总成本", "总Token数", "总请求数", "平均每次请求成本", "平均每次请求Token数"],
                "值": [
                    float(self.summary.total_cost),
                    self.summary.total_tokens,
                    self.summary.total_requests,
                    float(self.summary.total_cost) / self.summary.total_requests if self.summary.total_requests > 0 else 0,
                    self.summary.total_tokens / self.summary.total_requests if self.summary.total_requests > 0 else 0
                ]
            }
            pd.DataFrame(overview_data).to_excel(writer, sheet_name="概览", index=False)
            
            # 模型成本明细
            model_data = []
            for model, stats in self.summary.model_breakdown.items():
                model_data.append({
                    "模型": model,
                    "成本": stats["total_cost"],
                    "请求数": stats["total_requests"],
                    "Token数": stats["total_tokens"],
                    "平均成本": stats["average_cost_per_request"],
                    "成本占比": stats["cost_percentage"]
                })
            pd.DataFrame(model_data).to_excel(writer, sheet_name="模型明细", index=False)
            
            # 每日成本明细
            daily_data = []
            for day, stats in self.summary.daily_breakdown.items():
                daily_data.append({
                    "日期": day,
                    "成本": stats["total_cost"],
                    "请求数": stats["total_requests"],
                    "Token数": stats["total_tokens"],
                    "平均成本": stats["average_cost_per_request"]
                })
            pd.DataFrame(daily_data).to_excel(writer, sheet_name="每日明细", index=False)
            
            # 用户成本明细
            if self.summary.user_breakdown:
                user_data = []
                for user_id, stats in self.summary.user_breakdown.items():
                    user_data.append({
                        "用户ID": user_id,
                        "成本": stats["total_cost"],
                        "请求数": stats["total_requests"],
                        "Token数": stats["total_tokens"],
                        "平均成本": stats["average_cost_per_request"]
                    })
                pd.DataFrame(user_data).to_excel(writer, sheet_name="用户明细", index=False)

    def generate_html_report(self, with_charts: bool = False) -> str:
        """
        生成HTML格式的报告
        
        Args:
            with_charts: 是否包含图表
            
        Returns:
            HTML报告字符串
        """
        html_parts = []
        
        # HTML头部
        html_parts.append("""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI TestGen 月度成本报告</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            background-color: white;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        h1 {
            color: #2c3e50;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
        }
        h2 {
            color: #34495e;
            margin-top: 30px;
            border-left: 4px solid #3498db;
            padding-left: 10px;
        }
        .summary {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }
        .summary-card {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
        }
        .summary-card h3 {
            margin: 0 0 10px 0;
            font-size: 14px;
            opacity: 0.9;
        }
        .summary-card .value {
            font-size: 28px;
            font-weight: bold;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
            background-color: white;
        }
        th, td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }
        th {
            background-color: #3498db;
            color: white;
            font-weight: bold;
        }
        tr:hover {
            background-color: #f5f5f5;
        }
        .chart-container {
            margin: 30px 0;
            padding: 20px;
            background-color: white;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .footer {
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #ddd;
            text-align: center;
            color: #7f8c8d;
            font-size: 14px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>AI TestGen 月度成本报告</h1>
        <p>报告月份: {year:04d}年{month:02d}月 | 生成时间: {generated_time}</p>
""".format(
            year=self.summary.year,
            month=self.summary.month,
            generated_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        ))
        
        # 总体统计
        html_parts.append("""
        <h2>总体统计</h2>
        <div class="summary">
            <div class="summary-card">
                <h3>总成本</h3>
                <div class="value">¥{total_cost:.4f}</div>
            </div>
            <div class="summary-card">
                <h3>总Token数</h3>
                <div class="value">{total_tokens:,}</div>
            </div>
            <div class="summary-card">
                <h3>总请求数</h3>
                <div class="value">{total_requests:,}</div>
            </div>
            <div class="summary-card">
                <h3>平均成本</h3>
                <div class="value">¥{avg_cost:.4f}</div>
            </div>
        </div>
""".format(
            total_cost=float(self.summary.total_cost),
            total_tokens=self.summary.total_tokens,
            total_requests=self.summary.total_requests,
            avg_cost=float(self.summary.total_cost) / self.summary.total_requests if self.summary.total_requests > 0 else 0
        ))
        
        # 模型成本明细
        html_parts.append("""
        <h2>模型成本明细</h2>
        <table>
            <thead>
                <tr>
                    <th>模型</th>
                    <th>成本</th>
                    <th>请求数</th>
                    <th>Token数</th>
                    <th>平均成本</th>
                    <th>占比</th>
                </tr>
            </thead>
            <tbody>
""".format())
        
        for model, stats in sorted(
            self.summary.model_breakdown.items(),
            key=lambda x: x[1]["total_cost"],
            reverse=True
        ):
            html_parts.append(f"""
                <tr>
                    <td>{model}</td>
                    <td>¥{stats['total_cost']:.4f}</td>
                    <td>{stats['total_requests']:,}</td>
                    <td>{stats['total_tokens']:,}</td>
                    <td>¥{stats['average_cost_per_request']:.4f}</td>
                    <td>{stats['cost_percentage']:.2f}%</td>
                </tr>
""")
        
        html_parts.append("""
            </tbody>
        </table>
""")
        
        # 图表
        if with_charts and go is not None:
            html_parts.append(self._generate_charts_html())
        
        # 页脚
        html_parts.append("""
        <div class="footer">
            <p>由 AI TestGen 自动生成 | Powered by CodeArts Agent</p>
        </div>
    </div>
</body>
</html>
""")
        
        return "".join(html_parts)

    def _generate_charts_html(self) -> str:
        """
        生成图表HTML
        
        Returns:
            图表HTML字符串
        """
        if go is None or px is None or make_subplots is None:
            return ""
        
        charts_html = []
        
        # 每日成本趋势图
        if self.summary.daily_breakdown:
            daily_data = []
            for day, stats in sorted(self.summary.daily_breakdown.items()):
                daily_data.append({
                    "date": day,
                    "cost": stats["total_cost"],
                    "requests": stats["total_requests"]
                })
            
            df = pd.DataFrame(daily_data)
            
            fig = make_subplots(
                rows=2, cols=1,
                subplot_titles=('每日成本趋势', '每日请求数趋势'),
                vertical_spacing=0.15
            )
            
            fig.add_trace(
                go.Scatter(
                    x=df["date"],
                    y=df["cost"],
                    mode='lines+markers',
                    name='成本',
                    line=dict(color='#3498db', width=2)
                ),
                row=1, col=1
            )
            
            fig.add_trace(
                go.Bar(
                    x=df["date"],
                    y=df["requests"],
                    name='请求数',
                    marker_color='#2ecc71'
                ),
                row=2, col=1
            )
            
            fig.update_layout(
                height=600,
                showlegend=False,
                title_text="成本与请求趋势"
            )
            
            charts_html.append(f"""
        <h2>成本趋势图表</h2>
        <div class="chart-container">
            {fig.to_html(full_html=False, include_plotlyjs='cdn')}
        </div>
""")
        
        # 模型成本分布饼图
        if self.summary.model_breakdown:
            model_data = []
            for model, stats in self.summary.model_breakdown.items():
                model_data.append({
                    "model": model,
                    "cost": stats["total_cost"]
                })
            
            df = pd.DataFrame(model_data)
            
            fig = px.pie(
                df,
                values='cost',
                names='model',
                title='模型成本分布',
                color_discrete_sequence=px.colors.sequential.Blues
            )
            
            charts_html.append(f"""
        <div class="chart-container">
            {fig.to_html(full_html=False, include_plotlyjs='cdn')}
        </div>
""")
        
        return "".join(charts_html)


# =============================================================================
# 主程序
# =============================================================================

def parse_arguments() -> argparse.Namespace:
    """
    解析命令行参数
    
    Returns:
        解析后的参数命名空间
    """
    parser = argparse.ArgumentParser(
        description="AI TestGen 月度成本分析脚本",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s                              # 生成当前月份的报告
  %(prog)s --month 2024-01              # 生成2024年1月的报告
  %(prog)s --format json --output report.json
  %(prog)s --format excel --output report.xlsx
  %(prog)s --format html --with-charts
  %(prog)s --data-dir ./data/costs
        """
    )
    
    parser.add_argument(
        "--month",
        type=str,
        default=None,
        help="指定月份（格式：YYYY-MM），默认为当前月份"
    )
    
    parser.add_argument(
        "--data-dir",
        type=str,
        default="./data/costs",
        help="成本数据目录（默认：./data/costs）"
    )
    
    parser.add_argument(
        "--format",
        type=str,
        choices=["text", "json", "csv", "excel", "html"],
        default="text",
        help="报告格式（默认：text）"
    )
    
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="输出文件路径（默认：标准输出）"
    )
    
    parser.add_argument(
        "--with-charts",
        action="store_true",
        help="HTML报告包含图表（需要安装plotly）"
    )
    
    parser.add_argument(
        "--trend-days",
        type=int,
        default=30,
        help="趋势分析天数（默认：30）"
    )
    
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="显示详细输出"
    )
    
    return parser.parse_args()


def main() -> int:
    """
    主函数
    
    Returns:
        退出码
    """
    args = parse_arguments()
    
    # 确定月份
    if args.month:
        try:
            year, month = map(int, args.month.split("-"))
        except ValueError:
            print(f"错误：无效的月份格式: {args.month}，请使用 YYYY-MM 格式")
            return 1
    else:
        today = date.today()
        year = today.year
        month = today.month
    
    if args.verbose:
        print(f"分析月份: {year:04d}-{month:02d}")
        print(f"数据目录: {args.data_dir}")
        print(f"报告格式: {args.format}")
    
    try:
        # 加载数据
        if args.verbose:
            print("\n加载成本数据...")
        
        loader = CostDataLoader(Path(args.data_dir))
        cost_data = loader.load_monthly_data(year, month)
        
        if args.verbose:
            print(f"加载了 {len(cost_data)} 条成本记录")
        
        if not cost_data:
            print(f"警告：未找到 {year:04d}-{month:02d} 的成本数据")
            # 仍然生成空报告
        else:
            if args.verbose:
                print(f"时间范围: {min(d.timestamp for d in cost_data)} 至 {max(d.timestamp for d in cost_data)}")
        
        # 分析数据
        if args.verbose:
            print("\n分析成本数据...")
        
        analyzer = CostAnalyzer(cost_data)
        summary = analyzer.analyze_monthly_summary(year, month)
        trend = analyzer.analyze_cost_trend(args.trend_days)
        
        # 生成报告
        if args.verbose:
            print("\n生成报告...")
        
        generator = ReportGenerator(summary, trend)
        
        if args.format == "text":
            report = generator.generate_text_report()
        elif args.format == "json":
            report = generator.generate_json_report()
        elif args.format == "csv":
            report = generator.generate_csv_report()
        elif args.format == "excel":
            output_path = Path(args.output) if args.output else Path(f"cost_report_{year:04d}_{month:02d}.xlsx")
            generator.generate_excel_report(output_path)
            print(f"报告已保存到: {output_path}")
            return 0
        elif args.format == "html":
            report = generator.generate_html_report(with_charts=args.with_charts)
        else:
            print(f"错误：不支持的报告格式: {args.format}")
            return 1
        
        # 输出报告
        if args.output:
            output_path = Path(args.output)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(report)
            print(f"报告已保存到: {output_path}")
        else:
            print(report)
        
        return 0
        
    except FileNotFoundError as e:
        print(f"错误：{e}")
        return 1
    except Exception as e:
        print(f"错误：生成报告时发生异常: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
