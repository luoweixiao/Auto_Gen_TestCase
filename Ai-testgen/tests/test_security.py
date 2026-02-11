"""
安全模块测试

测试脱敏、审计、密钥管理功能
"""
import pytest
import json
import tempfile
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, List

from security.sanitizer import (
    DataSanitizer,
    SanitizationRule,
    SanitizationResult,
    SensitiveDataType
)
from security.auditor import (
    AuditLogger,
    AuditEvent,
    AuditActionType,
    AuditLogLevel,
    AuditLogConfig,
    FileLogStorage
)
from security.vault import (
    SecureVault,
    VaultItem,
    VaultConfig,
    KeyType,
    KeyStatus,
    FernetEncryptionProvider
)


# ==============================================================================
# 脱敏模块测试
# ==============================================================================

class TestDataSanitizer:
    """
    数据脱敏引擎测试类
    
    测试脱敏规则匹配、文本脱敏、字典脱敏等功能
    """
    
    @pytest.fixture
    def sanitizer(self) -> DataSanitizer:
        """
        创建脱敏器实例
        
        Returns:
            DataSanitizer实例
        """
        return DataSanitizer(enable_logging=False)
    
    @pytest.fixture
    def custom_rule(self) -> SanitizationRule:
        """
        自定义脱敏规则
        
        Returns:
            SanitizationRule实例
        """
        return SanitizationRule(
            name="custom_secret",
            pattern=r'(?i)secret\s*[:=]\s*["\']?[A-Za-z0-9]{10,}["\']?',
            replacement='[自定义密钥已脱敏]',
            enabled=True,
            data_type=SensitiveDataType.CUSTOM,
            priority=200
        )
    
    def test_default_rules_loaded(self, sanitizer: DataSanitizer):
        """
        测试默认规则加载
        
        验证脱敏器是否正确加载了所有默认规则。
        
        Args:
            sanitizer: 脱敏器实例
        """
        rules = sanitizer.get_rules()
        
        # 验证默认规则数量
        assert len(rules) >= 10, "应至少加载10条默认规则"
        
        # 验证关键规则存在
        rule_names = [rule.name for rule in rules]
        assert "id_card" in rule_names, "应包含身份证号规则"
        assert "phone" in rule_names, "应包含手机号规则"
        assert "email" in rule_names, "应包含邮箱规则"
        assert "api_key" in rule_names, "应包含API密钥规则"
        assert "token" in rule_names, "应包含Token规则"
    
    def test_sanitize_id_card(self, sanitizer: DataSanitizer):
        """
        测试身份证号脱敏
        
        验证身份证号是否被正确识别和脱敏。
        
        Args:
            sanitizer: 脱敏器实例
        """
        text = "用户张三的身份证号是110101199001011234"
        result = sanitizer.sanitize(text)
        
        assert result.has_changes, "身份证号应被脱敏"
        assert "[身份证号已脱敏]" in result.sanitized_text, "应包含脱敏标识"
        assert "110101199001011234" not in result.sanitized_text, "原始身份证号应被移除"
        assert result.match_counts.get("id_card", 0) == 1, "应匹配1次身份证号"
    
    def test_sanitize_phone(self, sanitizer: DataSanitizer):
        """
        测试手机号脱敏
        
        验证手机号是否被正确识别和脱敏。
        
        Args:
            sanitizer: 脱敏器实例
        """
        text = "联��电话：13800138000，备用电话：13900139000"
        result = sanitizer.sanitize(text)
        
        assert result.has_changes, "手机号应被脱敏"
        assert "[手机号已脱敏]" in result.sanitized_text, "应包含脱敏标识"
        assert "13800138000" not in result.sanitized_text, "原始手机号应被移除"
        assert result.match_counts.get("phone", 0) == 2, "应匹配2次手机号"
    
    def test_sanitize_email(self, sanitizer: DataSanitizer):
        """
        测试邮箱脱敏
        
        验证邮箱地址是否被正确识别和脱敏。
        
        Args:
            sanitizer: 脱敏器实例
        """
        text = "邮箱地址：zhangsan@example.com"
        result = sanitizer.sanitize(text)
        
        assert result.has_changes, "邮箱应被脱敏"
        assert "[邮箱已脱敏]" in result.sanitized_text, "应包含脱敏标识"
        assert "zhangsan@example.com" not in result.sanitized_text, "原始邮箱应被移除"
        assert result.match_counts.get("email", 0) == 1, "应匹配1次邮箱"
    
    def test_sanitize_bank_card(self, sanitizer: DataSanitizer):
        """
        测试银行卡号脱敏
        
        验证银行卡号是否被正确识别和脱敏。
        
        Args:
            sanitizer: 脱敏器实例
        """
        text = "银行卡号：6222021234567890123"
        result = sanitizer.sanitize(text)
        
        assert result.has_changes, "银行卡号应被脱敏"
        assert "[银行卡号已脱敏]" in result.sanitized_text, "应包含脱敏标识"
        assert "6222021234567890123" not in result.sanitized_text, "原始银行卡号应被移除"
    
    def test_sanitize_api_key(self, sanitizer: DataSanitizer):
        """
        测试API密钥脱敏
        
        验证API密钥是否被正确识别和脱敏。
        
        Args:
            sanitizer: 脱敏器实例
        """
        text = "API密钥：sk_abc123def456ghi789jkl012mno345pqr678"
        result = sanitizer.sanitize(text)
        
        assert result.has_changes, "API密钥应被脱敏"
        assert "[API密钥已脱敏]" in result.sanitized_text, "应包含脱敏标识"
        assert result.match_counts.get("api_key", 0) >= 1, "应匹配API密钥"
    
    def test_sanitize_token(self, sanitizer: DataSanitizer):
        """
        测试Token脱敏
        
        验证Token是否被正确识别和脱敏。
        
        Args:
            sanitizer: 脱敏器实例
        """
        text = "Token：Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"
        result = sanitizer.sanitize(text)
        
        assert result.has_changes, "Token应被脱敏"
        assert "[Token已脱敏]" in result.sanitized_text, "应包含脱敏标识"
        assert result.match_counts.get("token", 0) >= 1, "应匹配Token"
    
    def test_sanitize_internal_ip(self, sanitizer: DataSanitizer):
        """
        测试内网IP脱敏
        
        验证内网IP地址是否被正确识别和脱敏。
        
        Args:
            sanitizer: 脱敏器实例
        """
        text = "服务器IP：192.168.1.100，数据库：10.0.0.50"
        result = sanitizer.sanitize(text)
        
        assert result.has_changes, "内网IP应被脱敏"
        assert "[内网IP已脱敏]" in result.sanitized_text, "应包含脱敏标识"
        assert result.match_counts.get("internal_ip", 0) >= 1, "应匹配内网IP"
    
    def test_sanitize_multiple_sensitive_data(self, sanitizer: DataSanitizer, sample_sensitive_text: str):
        """
        测试多种敏感数据同时脱敏
        
        验证包含多种敏感信息的文本是否被正确处理。
        
        Args:
            sanitizer: 脱敏器实例
            sample_sensitive_text: 包含多种敏感信息的示例文本
        """
        result = sanitizer.sanitize(sample_sensitive_text)
        
        assert result.has_changes, "应有脱敏变化"
        assert result.total_matches >= 5, "应匹配至少5处敏感信息"
        
        # 验证各类敏感信息都被脱敏
        assert "[身份证号已脱敏]" in result.sanitized_text
        assert "[手机号已脱敏]" in result.sanitized_text
        assert "[邮箱已脱敏]" in result.sanitized_text
        assert "[银行卡号已脱敏]" in result.sanitized_text
    
    def test_sanitize_empty_text(self, sanitizer: DataSanitizer):
        """
        测试空文本脱敏
        
        验证空文本的处理是否正确。
        
        Args:
            sanitizer: 脱敏器实例
        """
        result = sanitizer.sanitize("")
        
        assert not result.has_changes, "空文本不应有变化"
        assert result.sanitized_text == "", "结果应为空字符串"
        assert result.total_matches == 0, "匹配次数应为0"
    
    def test_sanitize_no_sensitive_data(self, sanitizer: DataSanitizer):
        """
        测试无敏感信息文本脱敏
        
        验证不包含敏感信息的文本处理是否正确。
        
        Args:
            sanitizer: 脱敏器实例
        """
        text = "这是一段普通的文本，不包含任何敏感信息。"
        result = sanitizer.sanitize(text)
        
        assert not result.has_changes, "无敏感信息的文本不应有变化"
        assert result.sanitized_text == text, "结果应与原文相同"
        assert result.total_matches == 0, "匹配次数应为0"
    
    def test_sanitize_dict(self, sanitizer: DataSanitizer):
        """
        测试字典数据脱敏
        
        验证字典中的敏感信息是否被正确脱敏。
        
        Args:
            sanitizer: 脱敏器实例
        """
        data = {
            "username": "testuser",
            "phone": "13800138000",
            "email": "test@example.com",
            "nested": {
                "id_card": "110101199001011234"
            }
        }
        
        result = sanitizer.sanitize_dict(data)
        
        assert result["username"] == "testuser", "普通字段应保持不变"
        assert "[手机号已脱敏]" in result["phone"], "手机号应被脱敏"
        assert "[邮箱已脱敏]" in result["email"], "邮箱应被脱敏"
        assert "[身份证号已脱敏]" in result["nested"]["id_card"], "嵌套字典的敏感信息应被脱敏"
    
    def test_sanitize_dict_with_skip_keys(self, sanitizer: DataSanitizer):
        """
        测试字典数据脱敏（跳过指定键）
        
        验证跳过指定键的功能是否正常工作。
        
        Args:
            sanitizer: 脱敏器实例
        """
        data = {
            "username": "testuser",
            "phone": "13800138000",
            "test_phone": "13900139000"
        }
        
        result = sanitizer.sanitize_dict(data, skip_keys=["test_phone"])
        
        assert "[手机号已脱敏]" in result["phone"], "phone应被脱敏"
        assert result["test_phone"] == "13900139000", "test_phone应保持不变"
    
    def test_check_sensitive_data(self, sanitizer: DataSanitizer, sample_sensitive_text: str):
        """
        测试敏感数据检查
        
        验证检查功能是否正确识别敏感信息。
        
        Args:
            sanitizer: 脱敏器实例
            sample_sensitive_text: 包含敏感信息的示例文本
        """
        matches = sanitizer.check_sensitive_data(sample_sensitive_text)
        
        assert len(matches) > 0, "应检测到敏感信息"
        
        # 验证返回的是元组列表
        assert all(isinstance(m, tuple) and len(m) == 2 for m in matches), "应为(规则名, 匹配次数)的元组"
        
        # 验证匹配次数大于0
        for rule_name, count in matches:
            assert count > 0, f"规则 {rule_name} 的匹配次数应大于0"
    
    def test_add_custom_rule(self, sanitizer: DataSanitizer, custom_rule: SanitizationRule):
        """
        测试添加自定义规则
        
        验证自定义规则是否被正确添加和应用。
        
        Args:
            sanitizer: 脱敏器实例
            custom_rule: 自定义脱敏规则
        """
        sanitizer.add_rule(custom_rule)
        
        text = "密钥：secret_abcdef123456"
        result = sanitizer.sanitize(text)
        
        assert result.has_changes, "自定义规则应生效"
        assert "[自定义密钥已脱敏]" in result.sanitized_text, "应使用自定义脱敏标识"
    
    def test_remove_rule(self, sanitizer: DataSanitizer):
        """
        测试移除规则
        
        验证规则移除功能是否正常工作。
        
        Args:
            sanitizer: 脱敏器实例
        """
        # 先验证规则存在
        text = "手机号：13800138000"
        result_before = sanitizer.sanitize(text)
        assert result_before.has_changes, "规则应生效"
        
        # 移除规则
        removed = sanitizer.remove_rule("phone")
        assert removed, "应成功移除规则"
        
        # 验证规则已移除
        result_after = sanitizer.sanitize(text)
        assert not result_after.has_changes, "规则应不再生效"
    
    def test_enable_disable_rule(self, sanitizer: DataSanitizer):
        """
        测试启用/禁用规则
        
        验证规则的启用和禁用功能是否正常工作。
        
        Args:
            sanitizer: 脱敏器实例
        """
        text = "手机号：13800138000"
        
        # 禁用规则
        sanitizer.disable_rule("phone")
        result_disabled = sanitizer.sanitize(text)
        assert not result_disabled.has_changes, "禁用后规则不应生效"
        
        # 启用规则
        sanitizer.enable_rule("phone")
        result_enabled = sanitizer.sanitize(text)
        assert result_enabled.has_changes, "启用后规则应生效"
    
    def test_sanitize_result_properties(self, sanitizer: DataSanitizer):
        """
        测试脱敏结果属性
        
        验证SanitizationResult的属性是否正确。
        
        Args:
            sanitizer: 脱敏器实例
        """
        text = "手机号：13800138000"
        result = sanitizer.sanitize(text)
        
        assert isinstance(result, SanitizationResult), "应返回SanitizationResult对象"
        assert result.original_text == text, "原始文本应正确"
        assert isinstance(result.sanitized_text, str), "脱敏文本应为字符串"
        assert isinstance(result.applied_rules, list), "应用规则应为列表"
        assert isinstance(result.match_counts, dict), "匹配次数应为字典"
        assert isinstance(result.timestamp, datetime), "时间戳应为datetime对象"
    
    def test_priority_ordering(self, sanitizer: DataSanitizer):
        """
        测试规则优先级排序
        
        验证规则是否按优先级正确排序。
        
        Args:
            sanitizer: 脱敏器实例
        """
        rules = sanitizer.get_rules()
        
        # 验证规则按优先级升序排列
        priorities = [rule.priority for rule in rules]
        assert priorities == sorted(priorities), "规则应按优先级排序"


# ==============================================================================
# 审计模块测试
# ==============================================================================

class TestAuditLogger:
    """
    审计日志记录器测试类
    
    测试审计事件的记录、查询、统计等功能
    """
    
    @pytest.fixture
    def audit_config(self, temp_dir: Path) -> AuditLogConfig:
        """
        创建审计日志配置
        
        Args:
            temp_dir: 临时目录路径
            
        Returns:
            AuditLogConfig实例
        """
        log_file = temp_dir / "audit.log"
        return AuditLogConfig(
            enabled=True,
            log_file_path=log_file,
            max_file_size_mb=1,
            max_backup_files=3,
            log_level="DEBUG",
            sanitize_sensitive_data=False,
            enable_async_logging=False,
            enable_database_storage=False,
            retention_days=90
        )
    
    @pytest.fixture
    def audit_logger(self, audit_config: AuditLogConfig) -> AuditLogger:
        """
        创建审计日志记录器
        
        Args:
            audit_config: 审计日志配置
            
        Returns:
            AuditLogger实例
        """
        return AuditLogger(config=audit_config)
    
    def test_log_api_call(self, audit_logger: AuditLogger):
        """
        测试记录API调用
        
        验证API调用事件的记录是否正确。
        
        Args:
            audit_logger: 审计日志记录器
        """
        event = audit_logger.log_api_call(
            endpoint="/api/v1/generate",
            method="POST",
            request_data={"requirement_id": "REQ-001"},
            response_data={"status": "success"},
            status_code=200,
            duration_ms=1234.5,
            user_id="user_001",
            ip_address="192.168.1.100"
        )
        
        assert event is not None, "应成功记录事件"
        assert event.action_type == AuditActionType.API_CALL, "操作类型应为API调用"
        assert event.endpoint == "/api/v1/generate", "端点应正确"
        assert event.method == "POST", "方法应正确"
        assert event.status_code == 200, "状态码应正确"
        assert event.duration_ms == 1234.5, "时长应正确"
        assert event.user_id == "user_001", "用户ID应正确"
        assert event.ip_address == "192.168.1.100", "IP地址应正确"
    
    def test_log_security_event(self, audit_logger: AuditLogger):
        """
        测试记录安全事件
        
        验证安全事件的记录是否正确。
        
        Args:
            audit_logger: 审计日志记录器
        """
        event = audit_logger.log_security_event(
            event_type="unauthorized_access",
            description="检测到未授权访问尝试",
            user_id="user_002",
            ip_address="192.168.1.200",
            severity=AuditLogLevel.WARNING
        )
        
        assert event is not None, "应成功记录事件"
        assert event.action_type == AuditActionType.SECURITY_EVENT, "操作类型应为安全事件"
        assert event.log_level == AuditLogLevel.WARNING, "日志级别应为WARNING"
        assert "unauthorized_access" in event.additional_info.get("event_type", ""), "应包含事件类型"
        assert "未授权访问" in event.additional_info.get("description", ""), "应包含事件描述"
    
    def test_log_with_different_levels(self, audit_logger: AuditLogger):
        """
        测试不同日志级别的记录
        
        验证不同级别的事件是否被正确分类。
        
        Args:
            audit_logger: 审计日志记录器
        """
        # INFO级别
        event_info = audit_logger.log_api_call(
            endpoint="/api/v1/test",
            method="GET",
            status_code=200,
            log_level=AuditLogLevel.INFO
        )
        assert event_info.log_level == AuditLogLevel.INFO
        
        # WARNING级别
        event_warning = audit_logger.log_api_call(
            endpoint="/api/v1/test",
            method="GET",
            status_code=400,
            log_level=AuditLogLevel.WARNING
        )
        assert event_warning.log_level == AuditLogLevel.WARNING
        
        # ERROR级别
        event_error = audit_logger.log_api_call(
            endpoint="/api/v1/test",
            method="GET",
            status_code=500,
            log_level=AuditLogLevel.ERROR
        )
        assert event_error.log_level == AuditLogLevel.ERROR
    
    def test_query_events(self, audit_logger: AuditLogger):
        """
        测试查询审计事件
        
        验证事件查询功能是否正常工作。
        
        Args:
            audit_logger: 审计日志记录器
        """
        # 记录几个事件
        audit_logger.log_api_call(
            endpoint="/api/v1/generate",
            method="POST",
            user_id="user_001",
            status_code=200
        )
        
        audit_logger.log_api_call(
            endpoint="/api/v1/analyze",
            method="POST",
            user_id="user_002",
            status_code=200
        )
        
        # 查询所有事件
        all_events = audit_logger.query(limit=10)
        assert len(all_events) >= 2, "应至少查询到2个事件"
        
        # 按用户ID查询
        user_events = audit_logger.query(user_id="user_001", limit=10)
        assert len(user_events) >= 1, "应查询到user_001的事件"
        assert all(e.user_id == "user_001" for e in user_events), "所有事件应属于user_001"
    
    def test_query_by_action_type(self, audit_logger: AuditLogger):
        """
        测试按操作类型查询
        
        验证按操作类型筛选的功能是否正常。
        
        Args:
            audit_logger: 审计日志记录器
        """
        # 记录不同类型的事件
        audit_logger.log_api_call(
            endpoint="/api/v1/test",
            method="GET",
            status_code=200
        )
        
        audit_logger.log_security_event(
            event_type="test_event",
            description="测试安全事件"
        )
        
        # 查询API调用事件
        api_events = audit_logger.query(action_type=AuditActionType.API_CALL, limit=10)
        assert len(api_events) >= 1, "应查询到API调用事件"
        assert all(e.action_type == AuditActionType.API_CALL for e in api_events), "所有事件应为API调用"
    
    def test_get_statistics(self, audit_logger: AuditLogger):
        """
        测试获取统计信息
        
        验证统计信息计算是否正确。
        
        Args:
            audit_logger: 审计日志记录器
        """
        # 记录多个事件
        for i in range(5):
            audit_logger.log_api_call(
                endpoint=f"/api/v1/test{i}",
                method="POST",
                user_id=f"user_{i % 2}",  # 交替使用user_0和user_1
                status_code=200,
                duration_ms=1000 + i * 100
            )
        
        # 获取统计信息
        stats = audit_logger.get_statistics()
        
        assert "total_events" in stats, "应包含总事件数"
        assert "action_type_counts" in stats, "应包含操作类型统计"
        assert "user_call_counts" in stats, "应包含用户调用统计"
        assert stats["total_events"] >= 5, "总事件数应至少为5"
    
    def test_audit_event_serialization(self, audit_logger: AuditLogger):
        """
        测试审计事件序列化
        
        验证事件对象的序列化功能是否正常。
        
        Args:
            audit_logger: 审计日志记录器
        """
        event = audit_logger.log_api_call(
            endpoint="/api/v1/test",
            method="GET",
            status_code=200
        )
        
        # 测试to_dict方法
        event_dict = event.to_dict()
        assert isinstance(event_dict, dict), "应返回字典"
        assert "event_id" in event_dict, "应包含事件ID"
        assert "action_type" in event_dict, "应包含操作类型"
        assert "timestamp" in event_dict, "应包含时间戳"
        
        # 测试to_json方法
        event_json = event.to_json()
        assert isinstance(event_json, str), "应返回JSON字符串"
        parsed = json.loads(event_json)
        assert parsed["event_id"] == event.event_id, "JSON应包含正确的事件ID"
    
    def test_disabled_audit_logger(self, temp_dir: Path):
        """
        测试禁用的审计日志记录器
        
        验证禁用状态下是否不记录事件。
        
        Args:
            temp_dir: 临时目录路径
        """
        config = AuditLogConfig(
            enabled=False,
            log_file_path=temp_dir / "audit.log"
        )
        logger = AuditLogger(config=config)
        
        event = logger.log_api_call(
            endpoint="/api/v1/test",
            method="GET",
            status_code=200
        )
        
        assert event is None, "禁用状态下应返回None"
    
    def test_audit_log_config_defaults(self):
        """
        测试审计日志配置默认值
        
        验证配置的默认值是否正确。
        """
        config = AuditLogConfig()
        
        assert config.enabled is True, "默认应启用"
        assert config.log_level == "INFO", "默认日志级别应为INFO"
        assert config.sanitize_sensitive_data is True, "默认应启用脱敏"
        assert config.enable_async_logging is True, "默认应启用异步日志"
        assert config.retention_days == 90, "默认保留天数应为90"


# ==============================================================================
# 密钥管理模块测试
# ==============================================================================

class TestSecureVault:
    """
    安全密钥保险库测试类
    
    测试密钥的存储、检索、轮换等功能
    """
    
    @pytest.fixture
    def vault_config(self, temp_dir: Path) -> VaultConfig:
        """
        创建保险库配置
        
        Args:
            temp_dir: 临时目录路径
            
        Returns:
            VaultConfig实例
        """
        return VaultConfig(
            vault_file_path=temp_dir / "test_vault.enc",
            master_key_env_var="TEST_VAULT_MASTER_KEY",
            enable_auto_rotation=True,
            default_rotation_days=90,
            enable_access_logging=True,
            max_key_versions=5,
            enable_backup=True,
            backup_dir=temp_dir / "vault_backups"
        )
    
    @pytest.fixture
    def vault(self, vault_config: VaultConfig) -> SecureVault:
        """
        创建保险库实例
        
        Args:
            vault_config: 保险库配置
            
        Returns:
            SecureVault实例
        """
        return SecureVault(config=vault_config)
    
    def test_store_key(self, vault: SecureVault):
        """
        测试存储密钥
        
        验证密钥是否被正确存储。
        
        Args:
            vault: 保险库实例
        """
        item = vault.store_key(
            key_name="test_api_key",
            key_value="sk_test_1234567890",
            key_type=KeyType.API_KEY,
            description="测试API密钥",
            tags=["test", "api"],
            user="test_user"
        )
        
        assert item is not None, "应成功存储密钥"
        assert item.key_name == "test_api_key", "密钥名称应正确"
        assert item.key_type == KeyType.API_KEY, "密钥类型应正确"
        assert item.status == KeyStatus.ACTIVE, "状态应为活跃"
        assert item.description == "测试API密钥", "描述应正确"
        assert "test" in item.tags, "标签���正确"
        assert not item.is_expired, "不应过期"
        assert item.key_id.startswith("KEY-"), "密钥ID应以KEY-开头"
    
    def test_retrieve_key(self, vault: SecureVault):
        """
        测试检索密钥
        
        验证密钥是否被正确检索和解密。
        
        Args:
            vault: 保险库实例
        """
        original_value = "secret_key_123456"
        
        # 存储密钥
        item = vault.store_key(
            key_name="test_secret",
            key_value=original_value,
            key_type=KeyType.SECRET_KEY
        )
        
        # 检索密钥
        retrieved_value = vault.retrieve_key(item.key_id)
        
        assert retrieved_value is not None, "应成功检索密钥"
        assert retrieved_value == original_value, "检索的值应与原始值相同"
    
    def test_retrieve_nonexistent_key(self, vault: SecureVault):
        """
        测试检索不存在的密钥
        
        验证检索不存在的密钥时的行为。
        
        Args:
            vault: 保险库实例
        """
        value = vault.retrieve_key("KEY-NONEXISTENT")
        assert value is None, "应返回None"
    
    def test_get_key_info(self, vault: SecureVault):
        """
        测试获取密钥信息
        
        验证密钥信息（不包含值）的获取是否正确。
        
        Args:
            vault: 保险库实例
        """
        item = vault.store_key(
            key_name="test_key",
            key_value="secret_value",
            key_type=KeyType.API_KEY
        )
        
        info = vault.get_key_info(item.key_id)
        
        assert info is not None, "应成功获取密钥信息"
        assert info.key_id == item.key_id, "密钥ID应正确"
        assert info.key_name == "test_key", "密钥名称应正确"
        assert info.key_type == KeyType.API_KEY, "密钥类型应正确"
        assert info.encrypted_value != "secret_value", "不应包含明文密钥值"
    
    def test_list_keys(self, vault: SecureVault):
        """
        测试列出密钥
        
        验证密钥列表的获取是否正确。
        
        Args:
            vault: 保险库实例
        """
        # 存储多个密钥
        vault.store_key("api_key_1", "value1", KeyType.API_KEY)
        vault.store_key("secret_1", "value2", KeyType.SECRET_KEY)
        vault.store_key("api_key_2", "value3", KeyType.API_KEY)
        
        # 列出所有密钥
        all_keys = vault.list_keys()
        assert len(all_keys) >= 3, "应至少有3个密钥"
        
        # 按类型筛选
        api_keys = vault.list_keys(key_type=KeyType.API_KEY)
        assert len(api_keys) >= 2, "应至少有2个API密钥"
        assert all(k.key_type == KeyType.API_KEY for k in api_keys), "所有密钥应为API_KEY类型"
        
        # 按状态筛选
        active_keys = vault.list_keys(status=KeyStatus.ACTIVE)
        assert len(active_keys) >= 3, "所有新密钥应为ACTIVE状态"
    
    def test_update_key(self, vault: SecureVault):
        """
        测试更新密钥
        
        验证密钥更新功能是否正常工作。
        
        Args:
            vault: 保险库实例
        """
        item = vault.store_key(
            key_name="test_key",
            key_value="original_value",
            key_type=KeyType.API_KEY,
            description="原始描述"
        )
        
        # 更新密钥
        success = vault.update_key(
            key_id=item.key_id,
            key_value="new_value",
            description="新描述",
            tags=["updated"],
            user="test_user"
        )
        
        assert success, "应成功更新密钥"
        
        # 验证更新
        retrieved_value = vault.retrieve_key(item.key_id)
        assert retrieved_value == "new_value", "密钥值应已更新"
        
        info = vault.get_key_info(item.key_id)
        assert info.description == "新描述", "描述应已更新"
        assert "updated" in info.tags, "标签应已更新"
    
    def test_delete_key(self, vault: SecureVault):
        """
        测试删除密钥
        
        验证密钥删除功能是否正常工作。
        
        Args:
            vault: 保险库实例
        """
        item = vault.store_key(
            key_name="test_key",
            key_value="value",
            key_type=KeyType.API_KEY
        )
        
        # 删除密钥
        success = vault.delete_key(item.key_id, user="test_user")
        assert success, "应成功删除密钥"
        
        # 验证删除
        retrieved_value = vault.retrieve_key(item.key_id)
        assert retrieved_value is None, "密钥应已被删除"
        
        info = vault.get_key_info(item.key_id)
        assert info is None, "密钥信息应已被删除"
    
    def test_rotate_key(self, vault: SecureVault):
        """
        测试轮换密钥
        
        验证密钥轮换功能是否正常工作。
        
        Args:
            vault: 保险库实例
        """
        item = vault.store_key(
            key_name="test_key",
            key_value="original_value",
            key_type=KeyType.API_KEY,
            rotation_days=30
        )
        
        # 轮换密钥
        success = vault.rotate_key(item.key_id, user="test_user")
        assert success, "应成功轮换密钥"
        
        # 验证轮换
        new_value = vault.retrieve_key(item.key_id)
        assert new_value != "original_value", "密钥值应已改变"
        
        info = vault.get_key_info(item.key_id)
        assert info.last_rotated_at is not None, "应有轮换时间"
        assert info.needs_rotation is False, "轮换后不应立即需要再次轮换"
    
    def test_revoke_key(self, vault: SecureVault):
        """
        测试撤销密钥
        
        验证密钥撤销功能是否正常工作。
        
        Args:
            vault: 保险库实例
        """
        item = vault.store_key(
            key_name="test_key",
            key_value="value",
            key_type=KeyType.API_KEY
        )
        
        # 撤销密钥
        success = vault.revoke_key(item.key_id, user="test_user")
        assert success, "应成功撤销密钥"
        
        # 验证撤销
        info = vault.get_key_info(item.key_id)
        assert info is not None, "密钥信息应仍存在"
        assert info.status == KeyStatus.REVOKED, "状态应为已撤销"
        
        # 撤销后应无法检索
        retrieved_value = vault.retrieve_key(item.key_id)
        assert retrieved_value is None, "撤销后应无法检索密钥值"
    
    def test_key_expiration(self, vault: SecureVault):
        """
        测试密钥过期
        
        验证密钥过期功能是否正常工作。
        
        Args:
            vault: 保险库实例
        """
        item = vault.store_key(
            key_name="test_key",
            key_value="value",
            key_type=KeyType.API_KEY,
            expires_in_days=1
        )
        
        # 新密钥不应过期
        assert not item.is_expired, "新密钥不应过期"
        
        # 手动设置过期时间
        from datetime import datetime, timedelta
        item.expires_at = datetime.now() - timedelta(days=1)
        
        # 过期后应无法检索
        retrieved_value = vault.retrieve_key(item.key_id)
        assert retrieved_value is None, "过期密钥应无法检索"
    
    def test_check_rotation_needed(self, vault: SecureVault):
        """
        测试检查需要轮换的密钥
        
        验证轮换检查功能是否正常工作。
        
        Args:
            vault: 保险库实例
        """
        # 存储一个需要轮换的密钥
        item = vault.store_key(
            key_name="test_key",
            key_value="value",
            key_type=KeyType.API_KEY,
            rotation_days=1
        )
        
        # 手动设置上次轮换时间为很久以前
        from datetime import datetime, timedelta
        item.last_rotated_at = datetime.now() - timedelta(days=2)
        
        # 检查需要轮换的密钥
        keys_to_rotate = vault.check_rotation_needed()
        assert len(keys_to_rotate) >= 1, "应至少有一个密钥需要轮换"
    
    def test_auto_rotate_keys(self, vault: SecureVault):
        """
        测试自动轮换密钥
        
        验证自动轮换功能是否正常工作。
        
        Args:
            vault: 保险库实例
        """
        # 存储需要轮换的密钥
        item = vault.store_key(
            key_name="test_key",
            key_value="value",
            key_type=KeyType.API_KEY,
            rotation_days=1
        )
        
        # 手动设置上次轮换时间
        from datetime import datetime, timedelta
        item.last_rotated_at = datetime.now() - timedelta(days=2)
        
        # 执行自动轮换
        rotated_count = vault.auto_rotate_keys()
        assert rotated_count >= 1, "应至少轮换一个密钥"
    
    def test_generate_password(self, vault: SecureVault):
        """
        测试生成密码
        
        验证密码生成功能是否正常工作。
        
        Args:
            vault: 保险库实例
        """
        password = vault.generate_password(length=16, include_symbols=True)
        
        assert len(password) == 16, "密码长度应为16"
        assert password.isalnum() or any(c in password for c in "!@#$%^&*()"), "密码应符合要求"
    
    def test_generate_api_key(self, vault: SecureVault):
        """
        测试生成API密钥
        
        验证API密钥生成功能是否正常工作。
        
        Args:
            vault: 保险库实例
        """
        api_key = vault.generate_api_key(prefix="sk")
        
        assert api_key.startswith("sk_"), "API密钥应以指定前缀开头"
        assert len(api_key) > 10, "API密钥应有足够长度"
    
    def test_get_access_log(self, vault: SecureVault):
        """
        测试获取访问日志
        
        验证访问日志的获取是否正确。
        
        Args:
            vault: 保险库实例
        """
        # 执行一些操作
        item = vault.store_key("test_key", "value", KeyType.API_KEY, user="user1")
        vault.retrieve_key(item.key_id, user="user2")
        
        # 获取访问日志
        logs = vault.get_access_log(limit=10)
        
        assert len(logs) >= 2, "应至少有2条访问日志"
        assert all("action" in log and "key_id" in log for log in logs), "日志应包含必要字段"
    
    def test_export_keys(self, vault: SecureVault):
        """
        测试导出密钥
        
        验证密钥导出功能是否正常工作。
        
        Args:
            vault: 保险库实例
        """
        vault.store_key("key1", "value1", KeyType.API_KEY)
        vault.store_key("key2", "value2", KeyType.SECRET_KEY)
        
        # 导出不含值的密钥信息
        export = vault.export_keys(include_values=False)
        
        assert "exported_at" in export, "应包含导出时间"
        assert "total_keys" in export, "应包含密钥总数"
        assert "keys" in export, "应包含密钥列表"
        assert export["total_keys"] >= 2, "应至少有2个密钥"
        
        # 验证不包含密钥值
        for key_info in export["keys"]:
            assert "encrypted_value" not in key_info or not key_info.get("encrypted_value"), "不应包含密钥值"


class TestEncryptionProvider:
    """
    加密提供者测试类
    
    测试Fernet加密提供者的功能
    """
    
    def test_encrypt_decrypt(self):
        """
        测试加密和解密
        
        验证加密和解密功能是否正常工作。
        """
        provider = FernetEncryptionProvider("test_master_key_1234567890")
        
        original_data = "这是一段需要加密的敏感数据"
        
        # 加密
        encrypted = provider.encrypt(original_data)
        assert encrypted != original_data, "加密后的数据应与原文不同"
        assert isinstance(encrypted, str), "加密结果应为字符串"
        
        # 解密
        decrypted = provider.decrypt(encrypted)
        assert decrypted == original_data, "解密后的数据应与原文相同"
    
    def test_generate_key(self):
        """
        测试生成密钥
        
        验证密钥生成功能是否正常工作。
        """
        provider = FernetEncryptionProvider()
        key = provider.generate_key()
        
        assert isinstance(key, str), "密钥应为字符串"
        assert len(key) > 20, "密钥应有足够长度"
    
    def test_different_master_keys(self):
        """
        测试不同主密钥
        
        验证使用不同主密钥加密的数据无法互相解密。
        """
        provider1 = FernetEncryptionProvider("master_key_1")
        provider2 = FernetEncryptionProvider("master_key_2")
        
        data = "test_data"
        encrypted = provider1.encrypt(data)
        
        # 使用不同的密钥解密应该失败
        with pytest.raises(Exception):
            provider2.decrypt(encrypted)
