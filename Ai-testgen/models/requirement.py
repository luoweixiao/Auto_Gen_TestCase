"""
需求数据模型
定义需求相关的数据结构
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum


class RequirementType(str, Enum):
    """需求类型枚举"""
    FUNCTIONAL = "functional"  # 功能需求
    NON_FUNCTIONAL = "non_functional"  # 非功能需求
    INTERFACE = "interface"  # 接口需求
    DATA = "data"  # 数据需求
    UI = "ui"  # UI需求


class RequirementPriority(str, Enum):
    """需求优先级枚举"""
    P0 = "P0"  # 最高优先级
    P1 = "P1"  # 高优先级
    P2 = "P2"  # 中优先级
    P3 = "P3"  # 低优先级


class RequirementStatus(str, Enum):
    """需求状态枚举"""
    DRAFT = "draft"  # 草稿
    REVIEW = "review"  # 评审中
    APPROVED = "approved"  # 已批准
    IMPLEMENTED = "implemented"  # 已实现
    CANCELLED = "cancelled"  # 已取消


class Requirement(BaseModel):
    """需求基础模型"""
    id: str = Field(..., description="需求ID")
    title: str = Field(..., min_length=1, max_length=200, description="需求标题")
    description: str = Field(..., min_length=1, description="需求描述")
    requirement_type: RequirementType = Field(default=RequirementType.FUNCTIONAL, description="需求类型")
    priority: RequirementPriority = Field(default=RequirementPriority.P1, description="需求优先级")
    status: RequirementStatus = Field(default=RequirementStatus.DRAFT, description="需求状态")

    # 业务规则
    business_rules: List[str] = Field(default_factory=list, description="业务规则列表")

    # 前置条件和后置条件
    preconditions: List[str] = Field(default_factory=list, description="前置条件")
    postconditions: List[str] = Field(default_factory=list, description="后置条件")

    # 异常场景
    exception_scenarios: List[str] = Field(default_factory=list, description="异常场景列表")

    # 测试关注点
    test_focus_areas: List[str] = Field(default_factory=list, description="测试关注点")

    # 元数据
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.now, description="更新时间")
    created_by: Optional[str] = Field(default=None, description="创建人")
    tags: List[str] = Field(default_factory=list, description="标签列表")

    # 扩展字段
    metadata: Dict[str, Any] = Field(default_factory=dict, description="扩展元数据")

    class Config:
        json_schema_extra = {
            "example": {
                "id": "REQ-001",
                "title": "用户登录功能",
                "description": "实现用户通过用户名和密码登录系统",
                "requirement_type": "functional",
                "priority": "P0",
                "status": "approved",
                "business_rules": [
                    "用户名长度为4-20个字符",
                    "密码长度为6-20个字符",
                    "连续输错密码5次锁定账户"
                ],
                "preconditions": ["用户已注册"],
                "postconditions": ["用户成功登录系统"],
                "exception_scenarios": ["用户名不存在", "密码错误", "账户被锁定"],
                "test_focus_areas": ["正常登录", "密码错误", "账户锁定", "并发登录"],
                "created_by": "张三",
                "tags": ["登录", "认证"]
            }
        }


class RequirementAnalysis(BaseModel):
    """需求分析结果模型"""
    requirement_id: str = Field(..., description="需求ID")
    analysis_result: Dict[str, Any] = Field(..., description="分析结果")

    # 提取的关键信息
    summary: str = Field(..., description="需求概述")
    features: List[str] = Field(default_factory=list, description="功能点列表")
    business_rules: List[str] = Field(default_factory=list, description="业务规则")
    preconditions: List[str] = Field(default_factory=list, description="前置条件")
    postconditions: List[str] = Field(default_factory=list, description="后置条件")
    exception_scenarios: List[str] = Field(default_factory=list, description="异常场景")
    test_focus_areas: List[str] = Field(default_factory=list, description="测试关注点")

    # 分析元数据
    analyzed_at: datetime = Field(default_factory=datetime.now, description="分析时间")
    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0, description="置信度分数")

    class Config:
        json_schema_extra = {
            "example": {
                "requirement_id": "REQ-001",
                "summary": "用户登录功能需求",
                "features": ["用户名密码登录", "记住密码", "自动登录"],
                "business_rules": ["用户名长度4-20字符", "密码长度6-20字符"],
                "preconditions": ["用户已注册"],
                "postconditions": ["用户成功登录"],
                "exception_scenarios": ["用户名不存在", "密码错误"],
                "test_focus_areas": ["正常登录", "异常登录", "边界测试"],
                "confidence_score": 0.95
            }
        }


class RequirementBatch(BaseModel):
    """批量需求模型"""
    requirements: List[Requirement] = Field(default_factory=list, description="需求列表")
    total_count: int = Field(default=0, description="总数量")
    batch_id: str = Field(..., description="批次ID")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")

    class Config:
        json_schema_extra = {
            "example": {
                "requirements": [],
                "total_count": 0,
                "batch_id": "BATCH-20240101-001"
            }
        }
