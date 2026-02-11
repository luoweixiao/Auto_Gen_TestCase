"""
安全模块初始化文件

该模块提供了企业级的安全功能，包括：
- 敏感信息动态脱敏
- API调用审计日志
- 密钥安全管理
"""

from .sanitizer import DataSanitizer, SanitizationRule, SanitizationResult
from .auditor import AuditLogger, AuditEvent, AuditLogConfig
from .vault import SecureVault, VaultItem, VaultConfig

__all__ = [
    # 脱敏模块
    "DataSanitizer",
    "SanitizationRule",
    "SanitizationResult",
    
    # 审计模块
    "AuditLogger",
    "AuditEvent",
    "AuditLogConfig",
    
    # 密钥管理模块
    "SecureVault",
    "VaultItem",
    "VaultConfig",
]
