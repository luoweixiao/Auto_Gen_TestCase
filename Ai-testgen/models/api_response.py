"""
统一响应模型
定义API接口的统一响应格式
"""
from typing import Optional, Any, List, Dict, Generic, TypeVar
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum

T = TypeVar('T')


class ResponseCode(str, Enum):
    """响应状态码枚举"""
    SUCCESS = "200"  # 成功
    BAD_REQUEST = "400"  # 请求参数错误
    UNAUTHORIZED = "401"  # 未授权
    FORBIDDEN = "403"  # 禁止访问
    NOT_FOUND = "404"  # 资源不存在
    INTERNAL_ERROR = "500"  # 内部错误
    SERVICE_UNAVAILABLE = "503"  # 服务不可用
    RATE_LIMIT_EXCEEDED = "429"  # 请求过多


class ResponseStatus(str, Enum):
    """响应状态枚举"""
    SUCCESS = "success"
    ERROR = "error"
    WARNING = "warning"


class ApiResponse(BaseModel, Generic[T]):
    """通用API响应模型"""
    code: str = Field(default=ResponseCode.SUCCESS, description="响应状态码")
    message: str = Field(default="操作成功", description="响应消息")
    status: ResponseStatus = Field(default=ResponseStatus.SUCCESS, description="响应状态")
    data: Optional[T] = Field(default=None, description="响应数据")
    timestamp: datetime = Field(default_factory=datetime.now, description="响应时间")
    request_id: Optional[str] = Field(default=None, description="请求ID")

    class Config:
        json_schema_extra = {
            "example": {
                "code": "200",
                "message": "操作成功",
                "status": "success",
                "data": None,
                "timestamp": "2024-01-01T00:00:00",
                "request_id": "req_123456"
            }
        }


class ErrorResponse(BaseModel):
    """错误响应模型"""
    code: str = Field(..., description="错误码")
    message: str = Field(..., description="错误消息")
    status: ResponseStatus = Field(default=ResponseStatus.ERROR, description="响应状态")
    error_type: Optional[str] = Field(default=None, description="错误类型")
    details: Optional[Dict[str, Any]] = Field(default=None, description="错误详情")
    stack_trace: Optional[str] = Field(default=None, description="堆栈跟踪（仅开发环境）")
    timestamp: datetime = Field(default_factory=datetime.now, description="错误时间")
    request_id: Optional[str] = Field(default=None, description="请求ID")

    class Config:
        json_schema_extra = {
            "example": {
                "code": "400",
                "message": "请求参数错误",
                "status": "error",
                "error_type": "ValidationError",
                "details": {
                    "field": "username",
                    "reason": "用户名长度不能小于4个字符"
                },
                "stack_trace": None,
                "timestamp": "2024-01-01T00:00:00",
                "request_id": "req_123456"
            }
        }


class PaginatedResponse(BaseModel, Generic[T]):
    """分页响应模型"""
    code: str = Field(default=ResponseCode.SUCCESS, description="响应状态码")
    message: str = Field(default="操作成功", description="响应消息")
    status: ResponseStatus = Field(default=ResponseStatus.SUCCESS, description="响应状态")

    # 分页信息
    data: List[T] = Field(default_factory=list, description="数据列表")
    total: int = Field(default=0, description="总记录数")
    page: int = Field(default=1, description="当前页码")
    page_size: int = Field(default=10, description="每页大小")
    total_pages: int = Field(default=0, description="总页数")

    # 额外信息
    has_next: bool = Field(default=False, description="是否有下一页")
    has_prev: bool = Field(default=False, description="是否有上一页")
    timestamp: datetime = Field(default_factory=datetime.now, description="响应时间")
    request_id: Optional[str] = Field(default=None, description="请求ID")

    class Config:
        json_schema_extra = {
            "example": {
                "code": "200",
                "message": "操作成功",
                "status": "success",
                "data": [],
                "total": 100,
                "page": 1,
                "page_size": 10,
                "total_pages": 10,
                "has_next": True,
                "has_prev": False,
                "timestamp": "2024-01-01T00:00:00",
                "request_id": "req_123456"
            }
        }


class BatchResponse(BaseModel):
    """批量操作响应模型"""
    code: str = Field(default=ResponseCode.SUCCESS, description="响应状态码")
    message: str = Field(default="批量操作完成", description="响应消息")
    status: ResponseStatus = Field(default=ResponseStatus.SUCCESS, description="响应状态")

    # 批量操作结果
    batch_id: str = Field(..., description="批次ID")
    total_count: int = Field(default=0, description="总数")
    success_count: int = Field(default=0, description="成功数")
    failed_count: int = Field(default=0, description="失败数")

    # 详细结果
    success_items: List[str] = Field(default_factory=list, description="成功的项目ID列表")
    failed_items: List[Dict[str, Any]] = Field(default_factory=list, description="失败的项目列表")

    # 元数据
    timestamp: datetime = Field(default_factory=datetime.now, description="响应时间")
    request_id: Optional[str] = Field(default=None, description="请求ID")

    class Config:
        json_schema_extra = {
            "example": {
                "code": "200",
                "message": "批量操作完成",
                "status": "success",
                "batch_id": "BATCH-20240101-001",
                "total_count": 10,
                "success_count": 8,
                "failed_count": 2,
                "success_items": ["item1", "item2"],
                "failed_items": [
                    {"id": "item3", "error": "参数错误"},
                    {"id": "item4", "error": "数据已存在"}
                ],
                "timestamp": "2024-01-01T00:00:00",
                "request_id": "req_123456"
            }
        }


class HealthCheckResponse(BaseModel):
    """健康检查响应模型"""
    status: str = Field(default="healthy", description="健康状态")
    version: str = Field(..., description="版本号")
    timestamp: datetime = Field(default_factory=datetime.now, description="检查时间")

    # 服务状态
    services: Dict[str, str] = Field(default_factory=dict, description="各服务状态")

    # 系统信息
    system: Dict[str, Any] = Field(default_factory=dict, description="系统信息")

    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "version": "1.0.0",
                "timestamp": "2024-01-01T00:00:00",
                "services": {
                    "database": "healthy",
                    "redis": "healthy",
                    "ai_service": "healthy"
                },
                "system": {
                    "cpu_usage": 30.5,
                    "memory_usage": 45.2,
                    "disk_usage": 60.0
                }
            }
        }
