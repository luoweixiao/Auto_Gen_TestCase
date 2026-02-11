"""
密钥安全管理模块

该模块提供了企业级的密钥安全管理功能，支持：
- 密钥的安全存储和检索
- 密钥加密和解密
- 密钥访问控制
- 密钥轮换和过期管理
"""

import os
import json
import hashlib
import secrets
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from abc import ABC, abstractmethod
import threading
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


class KeyType(Enum):
    """密钥类型枚举"""
    API_KEY = "api_key"  # API密钥
    SECRET_KEY = "secret_key"  # 密钥
    TOKEN = "token"  # 令牌
    CERTIFICATE = "certificate"  # 证书
    PASSWORD = "password"  # 密码
    CUSTOM = "custom"  # 自定义


class KeyStatus(Enum):
    """密钥状态枚举"""
    ACTIVE = "active"  # 活跃
    INACTIVE = "inactive"  # 非活跃
    EXPIRED = "expired"  # 已过期
    REVOKED = "revoked"  # 已撤销


@dataclass
class VaultItem:
    """保险库项目"""
    
    key_id: str
    """密钥ID"""
    
    key_name: str
    """密钥名称"""
    
    key_type: KeyType
    """密钥类型"""
    
    encrypted_value: str
    """加密后的密钥值"""
    
    status: KeyStatus
    """密钥状态"""
    
    created_at: datetime
    """创建时间"""
    
    updated_at: datetime
    """更新时间"""
    
    expires_at: Optional[datetime] = None
    """过期时间"""
    
    description: Optional[str] = None
    """描述"""
    
    tags: List[str] = field(default_factory=list)
    """标签列表"""
    
    metadata: Dict[str, Any] = field(default_factory=dict)
    """元数据"""
    
    rotation_days: Optional[int] = None
    """轮换周期（天）"""
    
    last_rotated_at: Optional[datetime] = None
    """上次轮换时间"""
    
    @property
    def is_expired(self) -> bool:
        """是否已过期"""
        if self.expires_at is None:
            return False
        return datetime.now() > self.expires_at
    
    @property
    def needs_rotation(self) -> bool:
        """是否需要轮换"""
        if self.rotation_days is None or self.last_rotated_at is None:
            return False
        next_rotation = self.last_rotated_at + timedelta(days=self.rotation_days)
        return datetime.now() > next_rotation
    
    def to_dict(self, include_value: bool = False) -> Dict[str, Any]:
        """
        转换为字典
        
        Args:
            include_value: 是否包含密钥值（仅用于导出，实际使用时应为False）
            
        Returns:
            字典
        """
        data = {
            "key_id": self.key_id,
            "key_name": self.key_name,
            "key_type": self.key_type.value,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "description": self.description,
            "tags": self.tags,
            "metadata": self.metadata,
            "rotation_days": self.rotation_days,
            "last_rotated_at": self.last_rotated_at.isoformat() if self.last_rotated_at else None,
            "is_expired": self.is_expired,
            "needs_rotation": self.needs_rotation
        }
        
        if include_value:
            data["encrypted_value"] = self.encrypted_value
        
        return data


@dataclass
class VaultConfig:
    """保险库配置"""
    
    vault_file_path: Path = field(default_factory=lambda: Path(".vault/vault.enc"))
    """保险库文件路径"""
    
    master_key_env_var: str = "VAULT_MASTER_KEY"
    """主密钥环境变量名"""
    
    enable_auto_rotation: bool = True
    """是否启用自动轮换"""
    
    default_rotation_days: int = 90
    """默认轮换周期（天）"""
    
    enable_access_logging: bool = True
    """是否启用访问日志"""
    
    max_key_versions: int = 5
    """最大密钥版本数"""
    
    enable_backup: bool = True
    """是否启用备份"""
    
    backup_dir: Path = field(default_factory=lambda: Path(".vault/backups"))
    """备份目录"""


class EncryptionProvider(ABC):
    """加密提供者抽象基类"""
    
    @abstractmethod
    def encrypt(self, data: str) -> str:
        """
        加密数据
        
        Args:
            data: 待加密的数据
            
        Returns:
            加密后的数据
        """
        pass
    
    @abstractmethod
    def decrypt(self, encrypted_data: str) -> str:
        """
        解密数据
        
        Args:
            encrypted_data: 加密的数据
            
        Returns:
            解密后的数据
        """
        pass
    
    @abstractmethod
    def generate_key(self) -> str:
        """
        生成加密密钥
        
        Returns:
            密钥字符串
        """
        pass


class FernetEncryptionProvider(EncryptionProvider):
    """Fernet加密提供者"""
    
    def __init__(self, master_key: Optional[str] = None):
        """
        初始化Fernet加密提供者
        
        Args:
            master_key: 主密钥，如果为None则生成新密钥
        """
        if master_key:
            # 使用主密钥派生Fernet密钥
            self._fernet_key = self._derive_key(master_key)
        else:
            # 生成新的Fernet密钥
            self._fernet_key = Fernet.generate_key()
        
        self._fernet = Fernet(self._fernet_key)
    
    def _derive_key(self, master_key: str) -> bytes:
        """
        从主密钥派生Fernet密钥
        
        Args:
            master_key: 主密钥
            
        Returns:
            Fernet密钥
        """
        # 使用PBKDF2派生密钥
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b'ai_testgen_vault_salt',  # 固定盐值用于一致性
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(master_key.encode()))
        return key
    
    def encrypt(self, data: str) -> str:
        """
        加密数据
        
        Args:
            data: 待加密的数据
            
        Returns:
            加密后的数据（Base64编码）
        """
        encrypted = self._fernet.encrypt(data.encode())
        return base64.b64encode(encrypted).decode()
    
    def decrypt(self, encrypted_data: str) -> str:
        """
        解密数据
        
        Args:
            encrypted_data: 加密的数据（Base64编码）
            
        Returns:
            解密后的数据
        """
        encrypted = base64.b64decode(encrypted_data.encode())
        decrypted = self._fernet.decrypt(encrypted)
        return decrypted.decode()
    
    def generate_key(self) -> str:
        """
        生成新的Fernet密钥
        
        Returns:
            密钥字符串（Base64编码）
        """
        return Fernet.generate_key().decode()


class SecureVault:
    """
    安全密钥保险库
    
    提供密钥的安全存储、检索和管理功能。
    """
    
    def __init__(self, config: Optional[VaultConfig] = None):
        """
        初始化安全保险库
        
        Args:
            config: 保险库配置
        """
        self.config = config or VaultConfig()
        self._keys: Dict[str, VaultItem] = {}
        self._encryption_provider: Optional[EncryptionProvider] = None
        self._lock = threading.RLock()
        self._access_log: List[Dict[str, Any]] = []
        
        # 确保保险库目录存在
        self.config.vault_file_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 加载保险库
        self._load_vault()
    
    def _get_encryption_provider(self) -> EncryptionProvider:
        """
        获取加密提供者
        
        Returns:
            加密提供者实例
        """
        if self._encryption_provider is None:
            # 从环境变量获取主密钥
            master_key = os.environ.get(self.config.master_key_env_var)
            
            if not master_key:
                # 如果没有主密钥，生成一个临时密钥（仅用于开发环境）
                # 在生产环境中应该从安全的地方获取主密钥
                print(f"警告: 未找到环境变量 {self.config.master_key_env_var}，使用临时密钥")
                master_key = secrets.token_urlsafe(32)
            
            self._encryption_provider = FernetEncryptionProvider(master_key)
        
        return self._encryption_provider
    
    def _generate_key_id(self) -> str:
        """
        生成密钥ID
        
        Returns:
            密钥ID
        """
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        random_str = secrets.token_hex(4)
        return f"KEY-{timestamp}-{random_str}"
    
    def _log_access(self, action: str, key_id: str, user: Optional[str] = None):
        """
        记录访问日志
        
        Args:
            action: 操作类型
            key_id: 密钥ID
            user: 用户
        """
        if not self.config.enable_access_logging:
            return
        
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "action": action,
            "key_id": key_id,
            "user": user or "system"
        }
        
        self._access_log.append(log_entry)
        
        # 限制日志大小
        if len(self._access_log) > 1000:
            self._access_log = self._access_log[-1000:]
    
    def _load_vault(self):
        """加载保险库数据"""
        if not self.config.vault_file_path.exists():
            return
        
        try:
            with open(self.config.vault_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            encryption_provider = self._get_encryption_provider()
            
            for key_data in data.get('keys', []):
                vault_item = VaultItem(
                    key_id=key_data['key_id'],
                    key_name=key_data['key_name'],
                    key_type=KeyType(key_data['key_type']),
                    encrypted_value=key_data['encrypted_value'],
                    status=KeyStatus(key_data['status']),
                    created_at=datetime.fromisoformat(key_data['created_at']),
                    updated_at=datetime.fromisoformat(key_data['updated_at']),
                    expires_at=datetime.fromisoformat(key_data['expires_at']) if key_data.get('expires_at') else None,
                    description=key_data.get('description'),
                    tags=key_data.get('tags', []),
                    metadata=key_data.get('metadata', {}),
                    rotation_days=key_data.get('rotation_days'),
                    last_rotated_at=datetime.fromisoformat(key_data['last_rotated_at']) if key_data.get('last_rotated_at') else None
                )
                self._keys[vault_item.key_id] = vault_item
                
        except Exception as e:
            print(f"加载保险库失败: {e}")
    
    def _save_vault(self):
        """保存保险库数据"""
        try:
            data = {
                "version": "1.0",
                "created_at": datetime.now().isoformat(),
                "keys": [item.to_dict(include_value=True) for item in self._keys.values()]
            }
            
            with open(self.config.vault_file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                
            # 创建备份
            if self.config.enable_backup:
                self._create_backup()
                
        except Exception as e:
            print(f"保存保险库失败: {e}")
    
    def _create_backup(self):
        """创建备份"""
        try:
            self.config.backup_dir.mkdir(parents=True, exist_ok=True)
            
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_file = self.config.backup_dir / f"vault_backup_{timestamp}.enc"
            
            import shutil
            shutil.copy2(self.config.vault_file_path, backup_file)
            
            # 清理旧备份（保留最近10个）
            backups = sorted(self.config.backup_dir.glob("vault_backup_*.enc"))
            if len(backups) > 10:
                for old_backup in backups[:-10]:
                    old_backup.unlink()
                    
        except Exception as e:
            print(f"创建备份失败: {e}")
    
    def store_key(
        self,
        key_name: str,
        key_value: str,
        key_type: KeyType = KeyType.CUSTOM,
        description: Optional[str] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        rotation_days: Optional[int] = None,
        expires_in_days: Optional[int] = None,
        user: Optional[str] = None
    ) -> VaultItem:
        """
        存储密钥
        
        Args:
            key_name: 密钥名称
            key_value: 密钥值
            key_type: 密钥类型
            description: 描述
            tags: 标签列表
            metadata: 元数据
            rotation_days: 轮换周期（天）
            expires_in_days: 过期天数
            user: 操作用户
            
        Returns:
            保险库项目
        """
        with self._lock:
            encryption_provider = self._get_encryption_provider()
            
            # 生成密钥ID
            key_id = self._generate_key_id()
            
            # 加密密钥值
            encrypted_value = encryption_provider.encrypt(key_value)
            
            # 计算过期时间
            expires_at = None
            if expires_in_days:
                expires_at = datetime.now() + timedelta(days=expires_in_days)
            
            # 创建保险库项目
            now = datetime.now()
            vault_item = VaultItem(
                key_id=key_id,
                key_name=key_name,
                key_type=key_type,
                encrypted_value=encrypted_value,
                status=KeyStatus.ACTIVE,
                created_at=now,
                updated_at=now,
                expires_at=expires_at,
                description=description,
                tags=tags or [],
                metadata=metadata or {},
                rotation_days=rotation_days or self.config.default_rotation_days,
                last_rotated_at=now
            )
            
            self._keys[key_id] = vault_item
            self._log_access("store", key_id, user)
            self._save_vault()
            
            return vault_item
    
    def retrieve_key(self, key_id: str, user: Optional[str] = None) -> Optional[str]:
        """
        检索密钥值
        
        Args:
            key_id: 密钥ID
            user: 操作用户
            
        Returns:
            密钥值，如果不存在则返回None
        """
        with self._lock:
            vault_item = self._keys.get(key_id)
            
            if not vault_item:
                return None
            
            # 检查密钥状态
            if vault_item.status != KeyStatus.ACTIVE:
                print(f"密钥 {key_id} 状态为 {vault_item.status.value}，无法访问")
                return None
            
            # 检查是否过期
            if vault_item.is_expired:
                print(f"密钥 {key_id} 已过期")
                return None
            
            encryption_provider = self._get_encryption_provider()
            key_value = encryption_provider.decrypt(vault_item.encrypted_value)
            
            self._log_access("retrieve", key_id, user)
            
            return key_value
    
    def get_key_info(self, key_id: str) -> Optional[VaultItem]:
        """
        获取密钥信息（不包含密钥值）
        
        Args:
            key_id: 密钥ID
            
        Returns:
            保险库项目，如果不存在则返回None
        """
        return self._keys.get(key_id)
    
    def list_keys(
        self,
        key_type: Optional[KeyType] = None,
        status: Optional[KeyStatus] = None,
        tags: Optional[List[str]] = None
    ) -> List[VaultItem]:
        """
        列出密钥
        
        Args:
            key_type: 密钥类型过滤
            status: 状态过滤
            tags: 标签过滤
            
        Returns:
            保险库项目列表
        """
        keys = list(self._keys.values())
        
        if key_type:
            keys = [k for k in keys if k.key_type == key_type]
        
        if status:
            keys = [k for k in keys if k.status == status]
        
        if tags:
            keys = [k for k in keys if any(tag in k.tags for tag in tags)]
        
        return keys
    
    def update_key(
        self,
        key_id: str,
        key_value: Optional[str] = None,
        description: Optional[str] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        status: Optional[KeyStatus] = None,
        user: Optional[str] = None
    ) -> bool:
        """
        更新密钥
        
        Args:
            key_id: 密钥ID
            key_value: 新的密钥值
            description: 新的描述
            tags: 新的标签列表
            metadata: 新的元数据
            status: 新的状态
            user: 操作用户
            
        Returns:
            是否成功更新
        """
        with self._lock:
            vault_item = self._keys.get(key_id)
            
            if not vault_item:
                return False
            
            encryption_provider = self._get_encryption_provider()
            
            # 更新密钥值
            if key_value is not None:
                vault_item.encrypted_value = encryption_provider.encrypt(key_value)
            
            # 更新其他字段
            if description is not None:
                vault_item.description = description
            
            if tags is not None:
                vault_item.tags = tags
            
            if metadata is not None:
                vault_item.metadata = metadata
            
            if status is not None:
                vault_item.status = status
            
            vault_item.updated_at = datetime.now()
            
            self._log_access("update", key_id, user)
            self._save_vault()
            
            return True
    
    def delete_key(self, key_id: str, user: Optional[str] = None) -> bool:
        """
        删除密钥
        
        Args:
            key_id: 密钥ID
            user: 操作用户
            
        Returns:
            是否成功删除
        """
        with self._lock:
            if key_id in self._keys:
                del self._keys[key_id]
                self._log_access("delete", key_id, user)
                self._save_vault()
                return True
            return False
    
    def rotate_key(self, key_id: str, new_key_value: Optional[str] = None, user: Optional[str] = None) -> bool:
        """
        轮换密钥
        
        Args:
            key_id: 密钥ID
            new_key_value: 新的密钥值（如果为None则自动生成）
            user: 操作用户
            
        Returns:
            是否成功轮换
        """
        with self._lock:
            vault_item = self._keys.get(key_id)
            
            if not vault_item:
                return False
            
            # 生成新的密钥值
            if new_key_value is None:
                if vault_item.key_type == KeyType.API_KEY:
                    new_key_value = secrets.token_urlsafe(32)
                elif vault_item.key_type == KeyType.SECRET_KEY:
                    new_key_value = secrets.token_hex(32)
                elif vault_item.key_type == KeyType.TOKEN:
                    new_key_value = secrets.token_urlsafe(48)
                else:
                    new_key_value = secrets.token_urlsafe(32)
            
            # 更新密钥
            encryption_provider = self._get_encryption_provider()
            vault_item.encrypted_value = encryption_provider.encrypt(new_key_value)
            vault_item.updated_at = datetime.now()
            vault_item.last_rotated_at = datetime.now()
            
            self._log_access("rotate", key_id, user)
            self._save_vault()
            
            return True
    
    def revoke_key(self, key_id: str, user: Optional[str] = None) -> bool:
        """
        撤销密钥
        
        Args:
            key_id: 密钥ID
            user: 操作用户
            
        Returns:
            是否成功撤销
        """
        return self.update_key(key_id, status=KeyStatus.REVOKED, user=user)
    
    def check_rotation_needed(self) -> List[VaultItem]:
        """
        检查需要轮换的密钥
        
        Returns:
            需要轮换的密钥列表
        """
        return [key for key in self._keys.values() if key.needs_rotation]
    
    def auto_rotate_keys(self) -> int:
        """
        自动轮换需要轮换的密钥
        
        Returns:
            轮换的密钥数量
        """
        if not self.config.enable_auto_rotation:
            return 0
        
        keys_to_rotate = self.check_rotation_needed()
        rotated_count = 0
        
        for key in keys_to_rotate:
            if self.rotate_key(key.key_id):
                rotated_count += 1
        
        return rotated_count
    
    def get_access_log(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        获取访问日志
        
        Args:
            limit: 返回数量限制
            
        Returns:
            访问日志列表
        """
        return self._access_log[-limit:]
    
    def export_keys(self, include_values: bool = False) -> Dict[str, Any]:
        """
        导出密钥信息
        
        Args:
            include_values: 是否包含密钥值
            
        Returns:
            密钥信息字典
        """
        return {
            "exported_at": datetime.now().isoformat(),
            "total_keys": len(self._keys),
            "keys": [item.to_dict(include_value=include_values) for item in self._keys.values()]
        }
    
    def generate_password(self, length: int = 16, include_symbols: bool = True) -> str:
        """
        生成随机密码
        
        Args:
            length: 密码长度
            include_symbols: 是否包含特殊符号
            
        Returns:
            随机密码
        """
        alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
        if include_symbols:
            alphabet += "!@#$%^&*()_+-=[]{}|;:,.<>?"
        
        return ''.join(secrets.choice(alphabet) for _ in range(length))
    
    def generate_api_key(self, prefix: str = "sk") -> str:
        """
        生成API密钥
        
        Args:
            prefix: 密钥前缀
            
        Returns:
            API密钥
        """
        random_part = secrets.token_urlsafe(32)
        return f"{prefix}_{random_part}"
