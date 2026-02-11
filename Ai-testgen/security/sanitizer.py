"""
动态脱敏引擎模块

该模块提供了企业级的数据脱敏功能，支持：
- 基于配置的规则匹配和替换
- 多种敏感数据类型的识别和脱敏
- 脱敏结果的可追溯性
- 自定义脱敏规则
"""

import re
import json
import yaml
from pathlib import Path
from typing import Dict, List, Any, Optional, Pattern, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class SensitiveDataType(Enum):
    """敏感数据类型枚举"""
    ID_CARD = "id_card"  # 身份证号
    PHONE = "phone"  # 手机号
    EMAIL = "email"  # 邮箱
    BANK_CARD = "bank_card"  # 银行卡号
    CREDIT_CODE = "credit_code"  # 统一社会信用代码
    INTERNAL_IP = "internal_ip"  # 内网IP
    API_KEY = "api_key"  # API密钥
    TOKEN = "token"  # Token
    DB_CONNECTION = "db_connection"  # 数据库连接字符串
    PASSWORD = "password"  # 密码
    CUSTOM = "custom"  # 自定义


@dataclass
class SanitizationRule:
    """脱敏规则配置"""
    
    name: str
    """规则名称"""
    
    pattern: str
    """正则表达式模式"""
    
    replacement: str
    """替换文本"""
    
    enabled: bool = True
    """是否启用"""
    
    data_type: SensitiveDataType = SensitiveDataType.CUSTOM
    """数据类型"""
    
    priority: int = 100
    """优先级（数字越小优先级越高）"""
    
    compiled_pattern: Optional[Pattern] = field(default=None, init=False)
    """编译后的正则表达式"""
    
    def __post_init__(self):
        """初始化后处理"""
        try:
            self.compiled_pattern = re.compile(self.pattern, re.IGNORECASE)
        except re.error as e:
            raise ValueError(f"无效的正则表达式 '{self.pattern}': {e}")
    
    def matches(self, text: str) -> bool:
        """
        检查文本是否匹配该规则
        
        Args:
            text: 待检查的文本
            
        Returns:
            是否匹配
        """
        if not self.enabled or self.compiled_pattern is None:
            return False
        return self.compiled_pattern.search(text) is not None
    
    def sanitize(self, text: str) -> Tuple[str, int]:
        """
        对文本进行脱敏处理
        
        Args:
            text: 待脱敏的文本
            
        Returns:
            (脱敏后的文本, 匹配次数)
        """
        if not self.enabled or self.compiled_pattern is None:
            return text, 0
        
        matches = self.compiled_pattern.findall(text)
        sanitized_text = self.compiled_pattern.sub(self.replacement, text)
        
        return sanitized_text, len(matches)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "name": self.name,
            "pattern": self.pattern,
            "replacement": self.replacement,
            "enabled": self.enabled,
            "data_type": self.data_type.value,
            "priority": self.priority
        }


@dataclass
class SanitizationResult:
    """脱敏结果"""
    
    original_text: str
    """原始文本"""
    
    sanitized_text: str
    """脱敏后的文本"""
    
    applied_rules: List[str]
    """应用的规则名称列表"""
    
    match_counts: Dict[str, int]
    """各规则的匹配次数"""
    
    timestamp: datetime = field(default_factory=datetime.now)
    """脱敏时间戳"""
    
    @property
    def has_changes(self) -> bool:
        """是否有脱敏变化"""
        return self.original_text != self.sanitized_text
    
    @property
    def total_matches(self) -> int:
        """总匹配次数"""
        return sum(self.match_counts.values())
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "original_text": self.original_text,
            "sanitized_text": self.sanitized_text,
            "has_changes": self.has_changes,
            "applied_rules": self.applied_rules,
            "match_counts": self.match_counts,
            "total_matches": self.total_matches,
            "timestamp": self.timestamp.isoformat()
        }


class DataSanitizer:
    """
    数据脱敏引擎
    
    提供基于规则的数据脱敏功能，支持从配置文件加载规则。
    """
    
    # 预定义的默认规则
    DEFAULT_RULES = {
        SensitiveDataType.ID_CARD: {
            "name": "id_card",
            "pattern": r'\b[1-9]\d{5}(18|19|20)\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])\d{3}[\dXx]\b',
            "replacement": '[身份证号已脱敏]',
            "data_type": SensitiveDataType.ID_CARD,
            "priority": 10
        },
        SensitiveDataType.PHONE: {
            "name": "phone",
            "pattern": r'\b1[3-9]\d{9}\b',
            "replacement": '[手机号已脱敏]',
            "data_type": SensitiveDataType.PHONE,
            "priority": 20
        },
        SensitiveDataType.EMAIL: {
            "name": "email",
            "pattern": r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            "replacement": '[邮箱已脱敏]',
            "data_type": SensitiveDataType.EMAIL,
            "priority": 30
        },
        SensitiveDataType.BANK_CARD: {
            "name": "bank_card",
            "pattern": r'\b\d{16,19}\b',
            "replacement": '[银行卡号已脱敏]',
            "data_type": SensitiveDataType.BANK_CARD,
            "priority": 40
        },
        SensitiveDataType.CREDIT_CODE: {
            "name": "credit_code",
            "pattern": r'\b[0-9A-HJ-NPQRTUWXY]{2}\d{6}[0-9A-HJ-NPQRTUWXY]{10}\b',
            "replacement": '[统一社会信用代码已脱敏]',
            "data_type": SensitiveDataType.CREDIT_CODE,
            "priority": 50
        },
        SensitiveDataType.INTERNAL_IP: {
            "name": "internal_ip",
            "pattern": r'\b(10\.|172\.(1[6-9]|2[0-9]|3[0-1])\.|192\.168\.)\d{1,3}\.\d{1,3}\b',
            "replacement": '[内网IP已脱敏]',
            "data_type": SensitiveDataType.INTERNAL_IP,
            "priority": 60
        },
        SensitiveDataType.API_KEY: {
            "name": "api_key",
            "pattern": r'(?i)(api[_-]?key|apikey|access[_-]?key)\s*[:=]\s*["\']?[A-Za-z0-9_\-]{20,}["\']?',
            "replacement": '[API密钥已脱敏]',
            "data_type": SensitiveDataType.API_KEY,
            "priority": 70
        },
        SensitiveDataType.TOKEN: {
            "name": "token",
            "pattern": r'(?i)(token|bearer)\s*[:=]\s*["\']?[A-Za-z0-9_\-\.]{20,}["\']?',
            "replacement": '[Token已脱敏]',
            "data_type": SensitiveDataType.TOKEN,
            "priority": 80
        },
        SensitiveDataType.DB_CONNECTION: {
            "name": "db_connection",
            "pattern": r'(?i)(mongodb|mysql|postgresql|mssql)://[^:]+:[^@]+@[^/]+',
            "replacement": '[数据库连接已脱敏]',
            "data_type": SensitiveDataType.DB_CONNECTION,
            "priority": 90
        },
        SensitiveDataType.PASSWORD: {
            "name": "password",
            "pattern": r'(?i)(password|passwd|pwd)\s*[:=]\s*["\']?[^\s"\']{6,}["\']?',
            "replacement": '[密码已脱敏]',
            "data_type": SensitiveDataType.PASSWORD,
            "priority": 100
        }
    }
    
    def __init__(
        self,
        config_path: Optional[Path] = None,
        enable_logging: bool = True
    ):
        """
        初始化脱敏引擎
        
        Args:
            config_path: 配置文件路径（YAML格式）
            enable_logging: 是否启用日志记录
        """
        self.enable_logging = enable_logging
        self.rules: Dict[str, SanitizationRule] = {}
        self._load_default_rules()
        
        if config_path and config_path.exists():
            self.load_rules_from_file(config_path)
    
    def _load_default_rules(self):
        """加载默认规则"""
        for rule_config in self.DEFAULT_RULES.values():
            rule = SanitizationRule(**rule_config)
            self.rules[rule.name] = rule
    
    def load_rules_from_file(self, config_path: Path):
        """
        从配置文件加载规则
        
        Args:
            config_path: 配置文件路径
        """
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            if not config:
                return
            
            sanitization_rules = config.get('sanitization_rules', {})
            
            # 加载个人身份信息规则
            personal_info = sanitization_rules.get('personal_info', {})
            for rule_name, rule_data in personal_info.items():
                if rule_data.get('enabled', True):
                    rule = SanitizationRule(
                        name=rule_name,
                        pattern=rule_data['pattern'],
                        replacement=rule_data['replacement'],
                        enabled=rule_data.get('enabled', True),
                        data_type=SensitiveDataType(rule_name)
                    )
                    self.rules[rule_name] = rule
            
            # 加载企业敏感信息规则
            enterprise_info = sanitization_rules.get('enterprise_info', {})
            for rule_name, rule_data in enterprise_info.items():
                if rule_data.get('enabled', True):
                    rule = SanitizationRule(
                        name=rule_name,
                        pattern=rule_data['pattern'],
                        replacement=rule_data['replacement'],
                        enabled=rule_data.get('enabled', True),
                        data_type=SensitiveDataType(rule_name)
                    )
                    self.rules[rule_name] = rule
            
            # 加载技术敏感信息规则
            technical_info = sanitization_rules.get('technical_info', {})
            for rule_name, rule_data in technical_info.items():
                if rule_data.get('enabled', True):
                    rule = SanitizationRule(
                        name=rule_name,
                        pattern=rule_data['pattern'],
                        replacement=rule_data['replacement'],
                        enabled=rule_data.get('enabled', True),
                        data_type=SensitiveDataType(rule_name)
                    )
                    self.rules[rule_name] = rule
            
            # 加载自定义规则
            custom_rules = sanitization_rules.get('custom_rules', [])
            for rule_data in custom_rules:
                if rule_data.get('enabled', True):
                    rule = SanitizationRule(
                        name=rule_data['name'],
                        pattern=rule_data['pattern'],
                        replacement=rule_data['replacement'],
                        enabled=rule_data.get('enabled', True),
                        data_type=SensitiveDataType.CUSTOM
                    )
                    self.rules[rule.name] = rule
            
            if self.enable_logging:
                print(f"从配置文件加载了 {len(self.rules)} 条脱敏规则")
                
        except Exception as e:
            print(f"加载配置文件失败: {e}")
    
    def add_rule(self, rule: SanitizationRule):
        """
        添加脱敏规则
        
        Args:
            rule: 脱敏规则对象
        """
        self.rules[rule.name] = rule
        if self.enable_logging:
            print(f"已添加脱敏规则: {rule.name}")
    
    def remove_rule(self, rule_name: str) -> bool:
        """
        移除脱敏规则
        
        Args:
            rule_name: 规则名称
            
        Returns:
            是否成功移除
        """
        if rule_name in self.rules:
            del self.rules[rule_name]
            if self.enable_logging:
                print(f"已移除脱敏规则: {rule_name}")
            return True
        return False
    
    def enable_rule(self, rule_name: str):
        """
        启用规则
        
        Args:
            rule_name: 规则名称
        """
        if rule_name in self.rules:
            self.rules[rule_name].enabled = True
    
    def disable_rule(self, rule_name: str):
        """
        禁用规则
        
        Args:
            rule_name: 规则名称
        """
        if rule_name in self.rules:
            self.rules[rule_name].enabled = False
    
    def get_rules(self) -> List[SanitizationRule]:
        """
        获取所有规则（按优先级排序）
        
        Returns:
            规则列表
        """
        return sorted(
            [rule for rule in self.rules.values() if rule.enabled],
            key=lambda r: r.priority
        )
    
    def sanitize(self, text: str) -> SanitizationResult:
        """
        对文本进行脱敏处理
        
        Args:
            text: 待脱敏的文本
            
        Returns:
            脱敏结果对象
        """
        if not text:
            return SanitizationResult(
                original_text=text,
                sanitized_text=text,
                applied_rules=[],
                match_counts={}
            )
        
        sanitized_text = text
        applied_rules = []
        match_counts = {}
        
        # 按优先级顺序应用规则
        for rule in self.get_rules():
            if rule.matches(sanitized_text):
                sanitized_text, count = rule.sanitize(sanitized_text)
                if count > 0:
                    applied_rules.append(rule.name)
                    match_counts[rule.name] = count
                    
                    if self.enable_logging:
                        print(f"规则 '{rule.name}' 匹配了 {count} 次")
        
        return SanitizationResult(
            original_text=text,
            sanitized_text=sanitized_text,
            applied_rules=applied_rules,
            match_counts=match_counts
        )
    
    def sanitize_dict(self, data: Dict[str, Any], skip_keys: List[str] = None) -> Dict[str, Any]:
        """
        对字典数据进行脱敏处理
        
        Args:
            data: 待脱敏的字典
            skip_keys: 跳过脱敏的键名列表
            
        Returns:
            脱敏后的字典
        """
        skip_keys = skip_keys or []
        result = {}
        
        for key, value in data.items():
            if key in skip_keys:
                result[key] = value
                continue
            
            if isinstance(value, str):
                sanitization_result = self.sanitize(value)
                result[key] = sanitization_result.sanitized_text
            elif isinstance(value, dict):
                result[key] = self.sanitize_dict(value, skip_keys)
            elif isinstance(value, list):
                result[key] = [
                    self.sanitize(item).sanitized_text if isinstance(item, str) else item
                    for item in value
                ]
            else:
                result[key] = value
        
        return result
    
    def check_sensitive_data(self, text: str) -> List[Tuple[str, int]]:
        """
        检查文本中的敏感数据（不进行脱敏）
        
        Args:
            text: 待检查的文本
            
        Returns:
            匹配的规则名称和匹配次数列表
        """
        matches = []
        
        for rule in self.get_rules():
            if rule.matches(text):
                count = len(rule.compiled_pattern.findall(text))
                matches.append((rule.name, count))
        
        return matches
    
    def get_rule(self, rule_name: str) -> Optional[SanitizationRule]:
        """
        获取指定规则
        
        Args:
            rule_name: 规则名称
            
        Returns:
            规则对象，如果不存在则返回None
        """
        return self.rules.get(rule_name)
    
    def export_rules(self, format: str = "yaml") -> str:
        """
        导出规则配置
        
        Args:
            format: 导出格式（yaml或json）
            
        Returns:
            配置字符串
        """
        rules_config = {
            "sanitization_rules": {
                "personal_info": {},
                "enterprise_info": {},
                "technical_info": {},
                "custom_rules": []
            }
        }
        
        for rule in self.rules.values():
            rule_dict = rule.to_dict()
            data_type = rule.data_type
            
            if data_type in [
                SensitiveDataType.ID_CARD, SensitiveDataType.PHONE,
                SensitiveDataType.EMAIL, SensitiveDataType.BANK_CARD
            ]:
                rules_config["sanitization_rules"]["personal_info"][rule.name] = rule_dict
            elif data_type in [
                SensitiveDataType.CREDIT_CODE, SensitiveDataType.INTERNAL_IP
            ]:
                rules_config["sanitization_rules"]["enterprise_info"][rule.name] = rule_dict
            elif data_type in [
                SensitiveDataType.API_KEY, SensitiveDataType.TOKEN,
                SensitiveDataType.DB_CONNECTION, SensitiveDataType.PASSWORD
            ]:
                rules_config["sanitization_rules"]["technical_info"][rule.name] = rule_dict
            else:
                rules_config["sanitization_rules"]["custom_rules"].append(rule_dict)
        
        if format == "json":
            return json.dumps(rules_config, ensure_ascii=False, indent=2)
        else:
            return yaml.dump(rules_config, allow_unicode=True, default_flow_style=False)
