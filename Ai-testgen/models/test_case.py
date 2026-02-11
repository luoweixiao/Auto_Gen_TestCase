"""
测试用例数据模型
定义测试用例相关的数据结构
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from enum import Enum


class TestCasePriority(str, Enum):
    """测试用例优先级枚举"""
    P0 = "P0"  # 阻断性缺陷，必须立即修复
    P1 = "P1"  # 严重缺陷，需要尽快修复
    P2 = "P2"  # 一般缺陷，可以延后修复
    P3 = "P3"  # 轻微缺陷，可以暂不修复


class TestCaseType(str, Enum):
    """测试用例类型枚举"""
    FUNCTIONAL = "functional"  # 功能测试
    UI = "ui"  # UI测试
    API = "api"  # API测试
    PERFORMANCE = "performance"  # 性能测试
    SECURITY = "security"  # 安全测试
    COMPATIBILITY = "compatibility"  # 兼容性测试
    USABILITY = "usability"  # 易用性测试


class TestCaseStatus(str, Enum):
    """测试用例状态枚举"""
    DRAFT = "draft"  # 草稿
    READY = "ready"  # 准备就绪
    RUNNING = "running"  # 执行中
    PASSED = "passed"  # 通过
    FAILED = "failed"  # 失败
    BLOCKED = "blocked"  # 阻塞
    SKIPPED = "skipped"  # 跳过


class TestCaseStep(BaseModel):
    """测试步骤模型"""
    step_number: int = Field(..., ge=1, description="步骤序号")
    action: str = Field(..., min_length=1, description="操作描述")
    expected_result: str = Field(..., min_length=1, description="预期结果")
    actual_result: Optional[str] = Field(default=None, description="实际结果")
    status: Optional[TestCaseStatus] = Field(default=None, description="步骤状态")
    screenshot: Optional[str] = Field(default=None, description="截图路径")
    notes: Optional[str] = Field(default=None, description="备注")

    class Config:
        json_schema_extra = {
            "example": {
                "step_number": 1,
                "action": "输入用户名和密码",
                "expected_result": "系统验证用户名和密码",
                "actual_result": None,
                "status": None
            }
        }


class TestCase(BaseModel):
    """测试用例标准模型"""
    # 基本信息
    case_id: str = Field(..., description="用例编号")
    title: str = Field(..., min_length=1, max_length=200, description="用例标题")
    description: Optional[str] = Field(default=None, description="用例描述")

    # 分类信息
    priority: TestCasePriority = Field(default=TestCasePriority.P1, description="优先级")
    case_type: TestCaseType = Field(default=TestCaseType.FUNCTIONAL, description="用例类型")
    module: Optional[str] = Field(default=None, description="所属模块")
    feature: Optional[str] = Field(default=None, description="所属功能点")

    # 关联信息
    requirement_id: Optional[str] = Field(default=None, description="关联需求ID")
    requirement_title: Optional[str] = Field(default=None, description="关联需求标题")

    # 测试条件
    preconditions: List[str] = Field(default_factory=list, description="前置条件")
    test_data: Dict[str, Any] = Field(default_factory=dict, description="测试数据")
    test_environment: Optional[str] = Field(default=None, description="测试环境")

    # 测试步骤
    test_steps: List[TestCaseStep] = Field(default_factory=list, description="测试步骤")
    postconditions: List[str] = Field(default_factory=list, description="后置条件")

    # 执行信息
    status: TestCaseStatus = Field(default=TestCaseStatus.DRAFT, description="执行状态")
    assignee: Optional[str] = Field(default=None, description="执行人")
    estimated_time: Optional[int] = Field(default=None, description="预估时间（分钟）")
    actual_time: Optional[int] = Field(default=None, description="实际时间（分钟）")

    # 结果信息
    result: Optional[str] = Field(default=None, description="执行结果描述")
    defects: List[str] = Field(default_factory=list, description="关联缺陷ID列表")

    # 标签和元数据
    tags: List[str] = Field(default_factory=list, description="标签列表")
    is_automated: bool = Field(default=False, description="是否自动化")
    automation_script: Optional[str] = Field(default=None, description="自动化脚本路径")

    # 时间戳
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.now, description="更新时间")
    executed_at: Optional[datetime] = Field(default=None, description="执行时间")
    created_by: Optional[str] = Field(default=None, description="创建人")

    # 扩展字段
    metadata: Dict[str, Any] = Field(default_factory=dict, description="扩展元数据")

    @field_validator("test_steps")
    @classmethod
    def validate_test_steps(cls, v: List[TestCaseStep]) -> List[TestCaseStep]:
        """验证测试步骤"""
        if not v:
            raise ValueError("测试用例必须包含至少一个测试步骤")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "case_id": "TC001",
                "title": "用户正常登录",
                "description": "验证用户使用正确的用户名和密码能够成功登录",
                "priority": "P0",
                "case_type": "functional",
                "module": "用户管理",
                "feature": "登录功能",
                "requirement_id": "REQ-001",
                "requirement_title": "用户登录功能",
                "preconditions": ["用户已注册", "用户状态正常"],
                "test_data": {
                    "username": "testuser",
                    "password": "123456"
                },
                "test_steps": [
                    {
                        "step_number": 1,
                        "action": "打开登录页面",
                        "expected_result": "登录页面正常显示"
                    },
                    {
                        "step_number": 2,
                        "action": "输入用户名：testuser",
                        "expected_result": "用户名输入框显示testuser"
                    },
                    {
                        "step_number": 3,
                        "action": "输入密码：123456",
                        "expected_result": "密码输入框显示掩码"
                    },
                    {
                        "step_number": 4,
                        "action": "点击登录按钮",
                        "expected_result": "登录成功，跳转到首页"
                    }
                ],
                "postconditions": ["用户成功登录"],
                "status": "draft",
                "estimated_time": 5,
                "tags": ["登录", "冒烟测试"],
                "is_automated": False
            }
        }


class TestCaseSuite(BaseModel):
    """测试用例集模型"""
    suite_id: str = Field(..., description="用例集ID")
    suite_name: str = Field(..., min_length=1, description="用例集名称")
    description: Optional[str] = Field(default=None, description="用例集描述")

    test_cases: List[TestCase] = Field(default_factory=list, description="测试用例列表")
    total_count: int = Field(default=0, description="用例总数")

    # 统计信息
    passed_count: int = Field(default=0, description="通过数量")
    failed_count: int = Field(default=0, description="失败数量")
    blocked_count: int = Field(default=0, description="阻塞数量")
    skipped_count: int = Field(default=0, description="跳过数量")

    # 元数据
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.now, description="更新时间")
    created_by: Optional[str] = Field(default=None, description="创建人")
    tags: List[str] = Field(default_factory=list, description="标签列表")

    class Config:
        json_schema_extra = {
            "example": {
                "suite_id": "TS-001",
                "suite_name": "用户模块测试用例集",
                "description": "包含用户模块所有测试用例",
                "test_cases": [],
                "total_count": 0,
                "tags": ["用户模块"]
            }
        }


class TestCaseGenerationResult(BaseModel):
    """测试用例生成结果模型"""
    generation_id: str = Field(..., description="生成批次ID")
    requirement_id: str = Field(..., description="需求ID")

    test_cases: List[TestCase] = Field(default_factory=list, description="生成的测试用例")
    total_count: int = Field(default=0, description="生成数量")

    # 生成统计
    normal_cases: int = Field(default=0, description="正常场景用例数")
    exception_cases: int = Field(default=0, description="异常场景用例数")
    boundary_cases: int = Field(default=0, description="边界场景用例数")

    # 成本信息
    tokens_used: int = Field(default=0, description="使用的Token数")
    cost: float = Field(default=0.0, description="成本（元）")

    # 元数据
    generated_at: datetime = Field(default_factory=datetime.now, description="生成时间")
    model_used: Optional[str] = Field(default=None, description="使用的模型")
    generation_time: float = Field(default=0.0, description="生成耗时（秒）")

    class Config:
        json_schema_extra = {
            "example": {
                "generation_id": "GEN-20240101-001",
                "requirement_id": "REQ-001",
                "test_cases": [],
                "total_count": 0,
                "normal_cases": 0,
                "exception_cases": 0,
                "boundary_cases": 0,
                "tokens_used": 0,
                "cost": 0.0,
                "model_used": "qwen-plus"
            }
        }

