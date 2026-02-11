"""
pytest配置文件

提供测试fixtures和全局配置
"""
import os
import sys
import json
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from unittest.mock import Mock, MagicMock, patch
import pytest

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


# ==============================================================================
# 路径和目录fixtures
# ==============================================================================

@pytest.fixture
def project_root_path() -> Path:
    """
    项目根目录路径
    
    Returns:
        项目根目录的Path对象
    """
    return project_root


@pytest.fixture
def temp_dir() -> Path:
    """
    临时目录fixture
    
    每个测试用例都会获得一个独立的临时目录，
    测试结束后会自动清理。
    
    Returns:
        临时目录的Path对象
    """
    temp_path = Path(tempfile.mkdtemp())
    yield temp_path
    # 清理临时目录
    if temp_path.exists():
        shutil.rmtree(temp_path)


@pytest.fixture
def temp_file(temp_dir: Path) -> Path:
    """
    临时文件fixture
    
    Returns:
        临时文件的Path对象
    """
    temp_file_path = temp_dir / "temp_file.txt"
    temp_file_path.write_text("test content", encoding='utf-8')
    return temp_file_path


# ==============================================================================
# 配置fixtures
# ==============================================================================

@pytest.fixture
def mock_settings():
    """
    模拟配置对象
    
    提供测试用的配置数据，避免依赖实际的环境变量。
    
    Returns:
        Mock的Settings对象
    """
    settings_mock = Mock()
    settings_mock.APP_NAME = "AI TestGen Test"
    settings_mock.APP_VERSION = "1.0.0"
    settings_mock.DEBUG = True
    settings_mock.ENVIRONMENT = "test"
    settings_mock.QWEN_API_KEY = "test_api_key_12345"
    settings_mock.QWEN_API_URL = "https://test-api.example.com"
    settings_mock.QWEN_MODEL = "qwen-test"
    settings_mock.QIANFAN_API_KEY = None
    settings_mock.QIANFAN_SECRET_KEY = None
    settings_mock.QIANFAN_MODEL = "ERNIE-Bot-4"
    settings_mock.MAX_TOKENS_PER_REQUEST = 4000
    settings_mock.MAX_COST_PER_DAY = 100.0
    settings_mock.COST_ALERT_THRESHOLD = 80.0
    settings_mock.ENABLE_SANITIZATION = True
    settings_mock.ENABLE_AUDIT_LOG = True
    settings_mock.ALLOWED_IPS = []
    settings_mock.LOG_LEVEL = "DEBUG"
    settings_mock.LOG_FILE = "logs/test.log"
    settings_mock.DATA_DIR = Path("data/test")
    settings_mock.CACHE_DIR = Path(".cache/test")
    settings_mock.API_HOST = "127.0.0.1"
    settings_mock.API_PORT = 8000
    settings_mock.API_PREFIX = "/api/v1"
    return settings_mock


# ==============================================================================
# 需求模型fixtures
# ==============================================================================

@pytest.fixture
def sample_requirement() -> Dict[str, Any]:
    """
    示例需求数据
    
    Returns:
        包含示例需求信息的字典
    """
    return {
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
        "exception_scenarios": [
            "用户名不存在",
            "密码错误",
            "账户被锁定"
        ],
        "test_focus_areas": [
            "正常登录",
            "密码错误",
            "账户锁定",
            "并发登录"
        ],
        "created_by": "张三",
        "tags": ["登录", "认证"]
    }


@pytest.fixture
def sample_requirement_analysis() -> Dict[str, Any]:
    """
    示例需求分析结果
    
    Returns:
        包含需求分析结果的字典
    """
    return {
        "requirement_id": "REQ-001",
        "summary": "用户登录功能需求，支持用户名密码认证",
        "features": [
            "用户名密码登录",
            "记住密码",
            "自动登录"
        ],
        "business_rules": [
            "用户名长度4-20字符",
            "密码长度6-20字符",
            "连续错误5次锁定"
        ],
        "preconditions": ["用户已注册"],
        "postconditions": ["用户成功登录"],
        "exception_scenarios": [
            "用户名不存在",
            "密码错误",
            "账户被锁定"
        ],
        "test_focus_areas": [
            "正常登录",
            "异常登录",
            "边界测试"
        ],
        "confidence_score": 0.95
    }


# ==============================================================================
# 测试用例模型fixtures
# ==============================================================================

@pytest.fixture
def sample_test_case() -> Dict[str, Any]:
    """
    示例测试用例数据
    
    Returns:
        包含测试用例信息的字典
    """
    return {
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


@pytest.fixture
def sample_test_cases() -> List[Dict[str, Any]]:
    """
    示例测试用例列表
    
    Returns:
        包含多个测试用例的列表
    """
    return [
        {
            "case_id": "TC001",
            "title": "用户正常登录",
            "priority": "P0",
            "test_steps": [
                {"step_number": 1, "action": "打开登录页面", "expected_result": "页面正常显示"},
                {"step_number": 2, "action": "输入用户名密码", "expected_result": "输入成功"},
                {"step_number": 3, "action": "点击登录", "expected_result": "登录成功"}
            ]
        },
        {
            "case_id": "TC002",
            "title": "用户密码错误",
            "priority": "P1",
            "test_steps": [
                {"step_number": 1, "action": "打开登录页面", "expected_result": "页面正常显示"},
                {"step_number": 2, "action": "输入错误密码", "expected_result": "输入成功"},
                {"step_number": 3, "action": "点击登录", "expected_result": "提示密码错误"}
            ]
        },
        {
            "case_id": "TC003",
            "title": "用户名不存在",
            "priority": "P1",
            "test_steps": [
                {"step_number": 1, "action": "打开登录页面", "expected_result": "页面正常显示"},
                {"step_number": 2, "action": "输入不存在的用户名", "expected_result": "输入成功"},
                {"step_number": 3, "action": "点击登录", "expected_result": "提示用户名不存在"}
            ]
        }
    ]


# ==============================================================================
# AI适配器fixtures
# ==============================================================================

@pytest.fixture
def mock_ai_adapter():
    """
    模拟AI适配器
    
    提供模拟的AI模型响应，避免实际调用API。
    
    Returns:
        Mock的BaseAIAdapter对象
    """
    adapter_mock = Mock()
    adapter_mock.api_key = "test_api_key"
    adapter_mock.model_name = "qwen-test"
    adapter_mock.api_url = "https://test-api.example.com"
    
    # 模拟chat方法
    def mock_chat(prompt: str, temperature: float = 0.7, max_tokens: int = None, **kwargs):
        """模拟AI聊天响应"""
        from adapters.base_adapter import ChatResponse
        
        # 根据prompt返回不同的响应
        if "测试用例生成" in prompt:
            response_content = json.dumps({
                "test_cases": [
                    {
                        "case_id": "TC001",
                        "title": "用户正常登录",
                        "priority": "P0",
                        "preconditions": ["用户已注册"],
                        "test_steps": [
                            {"step": 1, "action": "打开登录页面", "expected": "页面正常显示"},
                            {"step": 2, "action": "输入用户名密码", "expected": "输入成功"},
                            {"step": 3, "action": "点击登录按钮", "expected": "登录成功"}
                        ],
                        "postconditions": ["用户成功登录"],
                        "tags": ["登录", "冒烟测试"]
                    }
                ]
            }, ensure_ascii=False)
        else:
            response_content = "这是一个模拟的AI响应"
        
        return ChatResponse(
            content=response_content,
            model="qwen-test",
            usage={"prompt_tokens": 100, "completion_tokens": 200, "total_tokens": 300},
            finish_reason="stop",
            latency=0.5
        )
    
    adapter_mock.chat = mock_chat
    adapter_mock.chat_with_messages = mock_chat
    adapter_mock.calculate_cost = Mock(return_value=0.01)
    adapter_mock.validate_config = Mock(return_value=True)
    
    return adapter_mock


# ==============================================================================
# 安全模块fixtures
# ==============================================================================

@pytest.fixture
def sample_sensitive_text() -> str:
    """
    示例包含敏感信息的文本
    
    Returns:
        包含各种敏感信息的文本
    """
    return """
    用户信息：
    姓名：张三
    身份证号：110101199001011234
    手机号：13800138000
    邮箱：zhangsan@example.com
    银行卡号：6222021234567890123
    
    系统配置：
    API密钥：sk_abc123def456ghi789jkl012mno345pqr678
    Token：Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ
    数据库连接：mongodb://user:password123@localhost:27017/testdb
    
    内网IP：192.168.1.100
    统一社会信用代码：91110000123456789X
    """


@pytest.fixture
def sample_audit_event_data() -> Dict[str, Any]:
    """
    示例审计事件数据
    
    Returns:
        包含审计事件信息的字典
    """
    return {
        "action_type": "api_call",
        "user_id": "user_001",
        "ip_address": "192.168.1.100",
        "endpoint": "/api/v1/generate",
        "method": "POST",
        "request_data": {
            "requirement_id": "REQ-001",
            "strategy": "standard"
        },
        "response_data": {
            "status": "success",
            "test_cases_count": 5
        },
        "status_code": 200,
        "duration_ms": 1234.5,
        "log_level": "INFO"
    }


@pytest.fixture
def mock_vault_config(temp_dir: Path):
    """
    模拟保险库配置
    
    Args:
        temp_dir: 临时目录路径
        
    Returns:
        VaultConfig对象
    """
    from security.vault import VaultConfig
    
    vault_file = temp_dir / "test_vault.enc"
    backup_dir = temp_dir / "vault_backups"
    
    return VaultConfig(
        vault_file_path=vault_file,
        master_key_env_var="TEST_VAULT_MASTER_KEY",
        enable_auto_rotation=True,
        default_rotation_days=90,
        enable_access_logging=True,
        max_key_versions=5,
        enable_backup=True,
        backup_dir=backup_dir
    )


# ==============================================================================
# 工具fixtures
# ==============================================================================

@pytest.fixture
def mock_logger():
    """
    模拟日志记录器
    
    Returns:
        Mock的logger对象
    """
    logger_mock = Mock()
    logger_mock.debug = Mock()
    logger_mock.info = Mock()
    logger_mock.warning = Mock()
    logger_mock.error = Mock()
    logger_mock.critical = Mock()
    return logger_mock


@pytest.fixture
def time_now() -> datetime:
    """
    当前时间
    
    Returns:
        当前时间的datetime对象
    """
    return datetime.now()


@pytest.fixture
def time_yesterday(time_now: datetime) -> datetime:
    """
    昨天
    
    Args:
        time_now: 当前时间
        
    Returns:
        昨天的datetime对象
    """
    return time_now - timedelta(days=1)


@pytest.fixture
def time_tomorrow(time_now: datetime) -> datetime:
    """
    明天
    
    Args:
        time_now: 当前时间
        
    Returns:
        明天的datetime对象
    """
    return time_now + timedelta(days=1)


# ==============================================================================
# 环境变量fixtures
# ==============================================================================

@pytest.fixture(autouse=True)
def mock_environment_variables():
    """
    自动应用的环境变量mock
    
    在所有测试中自动设置测试环境变量，
    避免依赖实际的环境配置。
    """
    original_env = os.environ.copy()
    
    # 设置测试���境变量
    os.environ.setdefault('PYTHONPATH', str(project_root))
    os.environ.setdefault('ENVIRONMENT', 'test')
    os.environ.setdefault('DEBUG', 'True')
    os.environ.setdefault('TEST_VAULT_MASTER_KEY', 'test_master_key_1234567890abcdef')
    
    yield
    
    # 恢复原始环境变量
    os.environ.clear()
    os.environ.update(original_env)


# ==============================================================================
# pytest配置
# ==============================================================================

def pytest_configure(config):
    """
    pytest配置函数
    
    在测试开始前执行，用于配置pytest。
    
    Args:
        config: pytest配置对象
    """
    # 添加自定义标记
    config.addinivalue_line(
        "markers", "unit: 标记单元测试"
    )
    config.addinivalue_line(
        "markers", "integration: 标记集成测试"
    )
    config.addinivalue_line(
        "markers", "slow: 标记慢速测试"
    )
    config.addinivalue_line(
        "markers", "security: 标记安全相关测试"
    )
    config.addinivalue_line(
        "markers", "sanitization: 标记脱敏相关测试"
    )
    config.addinivalue_line(
        "markers", "vault: 标记密钥库相关测试"
    )


@pytest.fixture(autouse=True)
def reset_modules():
    """
    自动重置模块状态
    
    在每个测试前后重置模块状态，
    避免测试之间的状态污染。
    """
    yield
    # 这里可以添加模块重置逻辑


# ==============================================================================
# 跳过测试的条件
# ==============================================================================

def pytest_collection_modifyitems(config, items):
    """
    修改测试收集结果
    
    根据条件自动跳过某些测试。
    
    Args:
        config: pytest配置对象
        items: 测试项列表
    """
    # 跳过需要实际API密钥的测试
    skip_no_api_key = pytest.mark.skip(
        reason="需要实际API密钥，设置QWEN_API_KEY环境变量以运行此测试"
    )
    
    for item in items:
        # 检查是否标记为需要API密钥
        if "requires_api_key" in item.keywords:
            if not os.environ.get("QWEN_API_KEY"):
                item.add_marker(skip_no_api_key)
