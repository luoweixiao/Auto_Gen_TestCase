"""
调用审计日志模块

该模块提供了企业级的API调用审计功能，支持：
- 记录所有API调用的详细信息
- 支持多种日志存储后端
- 敏感信息过滤
- 审计日志查询和分析
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from abc import ABC, abstractmethod
import threading
import hashlib


class AuditActionType(Enum):
    """审计操作类型枚举"""
    API_CALL = "api_call"  # API调用
    AUTHENTICATION = "authentication"  # 认证操作
    AUTHORIZATION = "authorization"  # 授权操作
    DATA_ACCESS = "data_access"  # 数据访问
    DATA_MODIFICATION = "data_modification"  # 数据修改
    CONFIG_CHANGE = "config_change"  # 配置变更
    SYSTEM_ERROR = "system_error"  # 系统错误
    SECURITY_EVENT = "security_event"  # 安全事件


class AuditLogLevel(Enum):
    """审计日志级别"""
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


@dataclass
class AuditEvent:
    """审计事件"""
    
    event_id: str
    """事件ID"""
    
    action_type: AuditActionType
    """操作类型"""
    
    user_id: Optional[str]
    """用户ID"""
    
    ip_address: Optional[str]
    """IP地址"""
    
    endpoint: Optional[str]
    """API端点"""
    
    method: Optional[str]
    """HTTP方法"""
    
    request_data: Optional[Dict[str, Any]]
    """请求数据"""
    
    response_data: Optional[Dict[str, Any]]
    """响应数据"""
    
    status_code: Optional[int]
    """HTTP状态码"""
    
    duration_ms: Optional[float]
    """执行时长（毫秒）"""
    
    log_level: AuditLogLevel
    """日志级别"""
    
    timestamp: datetime = field(default_factory=datetime.now)
    """时间戳"""
    
    additional_info: Dict[str, Any] = field(default_factory=dict)
    """附加信息"""
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "event_id": self.event_id,
            "action_type": self.action_type.value,
            "user_id": self.user_id,
            "ip_address": self.ip_address,
            "endpoint": self.endpoint,
            "method": self.method,
            "request_data": self.request_data,
            "response_data": self.response_data,
            "status_code": self.status_code,
            "duration_ms": self.duration_ms,
            "log_level": self.log_level.value,
            "timestamp": self.timestamp.isoformat(),
            "additional_info": self.additional_info
        }
    
    def to_json(self) -> str:
        """转换为JSON字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)


@dataclass
class AuditLogConfig:
    """审计日志配置"""
    
    enabled: bool = True
    """是否启用审计日志"""
    
    log_file_path: Path = field(default_factory=lambda: Path("logs/audit.log"))
    """日志文件路径"""
    
    max_file_size_mb: int = 100
    """单个日志文件最大大小（MB）"""
    
    max_backup_files: int = 10
    """最大备份文件数量"""
    
    log_level: str = "INFO"
    """日志级别"""
    
    sanitize_sensitive_data: bool = True
    """是否脱敏敏感数据"""
    
    enable_async_logging: bool = True
    """是否启用异步日志"""
    
    enable_database_storage: bool = False
    """是否启用数据库存储"""
    
    database_connection_string: Optional[str] = None
    """数据库连接字符串"""
    
    retention_days: int = 90
    """日志保留天数"""


class LogStorageBackend(ABC):
    """日志存储后端抽象基类"""
    
    @abstractmethod
    def store(self, event: AuditEvent) -> bool:
        """
        存储审计事件
        
        Args:
            event: 审计事件对象
            
        Returns:
            是否成功存储
        """
        pass
    
    @abstractmethod
    def query(
        self,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        user_id: Optional[str] = None,
        action_type: Optional[AuditActionType] = None,
        limit: int = 100
    ) -> List[AuditEvent]:
        """
        查询审计事件
        
        Args:
            start_time: 开始时间
            end_time: 结束时间
            user_id: 用户ID
            action_type: 操作类型
            limit: 返回数量限制
            
        Returns:
            审计事件列表
        """
        pass
    
    @abstractmethod
    def clear_old_logs(self, retention_days: int) -> int:
        """
        清理过期日志
        
        Args:
            retention_days: 保留天数
            
        Returns:
            清理的日志数量
        """
        pass


class FileLogStorage(LogStorageBackend):
    """文件日志存储后端"""
    
    def __init__(self, config: AuditLogConfig):
        """
        初始化文件日志存储
        
        Args:
            config: 审计日志配置
        """
        self.config = config
        self.log_file_path = config.log_file_path
        
        # 确保日志目录存在
        self.log_file_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 配置日志记录器
        self.logger = logging.getLogger("audit_logger")
        self.logger.setLevel(getattr(logging, config.log_level))
        
        # 文件处理器
        from logging.handlers import RotatingFileHandler
        file_handler = RotatingFileHandler(
            self.log_file_path,
            maxBytes=config.max_file_size_mb * 1024 * 1024,
            backupCount=config.max_backup_files,
            encoding='utf-8'
        )
        file_handler.setLevel(getattr(logging, config.log_level))
        
        # 格式化器
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        
        # 清除现有处理器并添加新处理器
        self.logger.handlers.clear()
        self.logger.addHandler(file_handler)
    
    def store(self, event: AuditEvent) -> bool:
        """
        存储审计事件到文件
        
        Args:
            event: 审计事件对象
            
        Returns:
            是否成功存储
        """
        try:
            log_message = f"[{event.event_id}] {event.to_json()}"
            self.logger.info(log_message)
            return True
        except Exception as e:
            self.logger.error(f"存储审计事件失败: {e}")
            return False
    
    def query(
        self,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        user_id: Optional[str] = None,
        action_type: Optional[AuditActionType] = None,
        limit: int = 100
    ) -> List[AuditEvent]:
        """
        查询审计事件
        
        Args:
            start_time: 开始时间
            end_time: 结束时间
            user_id: 用户ID
            action_type: 操作类型
            limit: 返回数量限制
            
        Returns:
            审计事件列表
        """
        events = []
        
        try:
            if not self.log_file_path.exists():
                return events
            
            with open(self.log_file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    try:
                        # 解析日志行
                        # 格式: 时间戳 - logger名称 - 级别 - 消息
                        parts = line.split(' - ', 3)
                        if len(parts) >= 4:
                            json_str = parts[3].strip()
                            event_data = json.loads(json_str)
                            
                            # 过滤条件
                            event_time = datetime.fromisoformat(event_data['timestamp'])
                            if start_time and event_time < start_time:
                                continue
                            if end_time and event_time > end_time:
                                continue
                            if user_id and event_data.get('user_id') != user_id:
                                continue
                            if action_type and event_data.get('action_type') != action_type.value:
                                continue
                            
                            # 重建事件对象
                            event = AuditEvent(
                                event_id=event_data['event_id'],
                                action_type=AuditActionType(event_data['action_type']),
                                user_id=event_data.get('user_id'),
                                ip_address=event_data.get('ip_address'),
                                endpoint=event_data.get('endpoint'),
                                method=event_data.get('method'),
                                request_data=event_data.get('request_data'),
                                response_data=event_data.get('response_data'),
                                status_code=event_data.get('status_code'),
                                duration_ms=event_data.get('duration_ms'),
                                log_level=AuditLogLevel(event_data['log_level']),
                                timestamp=datetime.fromisoformat(event_data['timestamp']),
                                additional_info=event_data.get('additional_info', {})
                            )
                            events.append(event)
                            
                            if len(events) >= limit:
                                break
                    except (json.JSONDecodeError, KeyError, ValueError):
                        continue
                        
        except Exception as e:
            print(f"查询审计日志失败: {e}")
        
        return events
    
    def clear_old_logs(self, retention_days: int) -> int:
        """
        清理过期日志
        
        Args:
            retention_days: 保留天数
            
        Returns:
            清理的日志数量
        """
        # 文件存储使用轮转机制，自动清理
        # 这里返回0表示使用了自动轮转
        return 0


class DatabaseLogStorage(LogStorageBackend):
    """数据库日志存储后端"""
    
    def __init__(self, config: AuditLogConfig):
        """
        初始化数据库日志存储
        
        Args:
            config: 审计日志配置
        """
        self.config = config
        self.connection_string = config.database_connection_string
        self._connection = None
    
    def _get_connection(self):
        """获取数据库连接"""
        if self._connection is None:
            # 这里应该实现实际的数据库连接
            # 简化实现，返回None
            pass
        return self._connection
    
    def store(self, event: AuditEvent) -> bool:
        """
        存储审计事件到数据库
        
        Args:
            event: 审计事件对象
            
        Returns:
            是否成功存储
        """
        # 简化实现，返回True
        return True
    
    def query(
        self,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        user_id: Optional[str] = None,
        action_type: Optional[AuditActionType] = None,
        limit: int = 100
    ) -> List[AuditEvent]:
        """
        查询审计事件
        
        Args:
            start_time: 开始时间
            end_time: 结束时间
            user_id: 用户ID
            action_type: 操作类型
            limit: 返回数量限制
            
        Returns:
            审计事件列表
        """
        # 简化实现，返回空列表
        return []
    
    def clear_old_logs(self, retention_days: int) -> int:
        """
        清理过期日志
        
        Args:
            retention_days: 保留天数
            
        Returns:
            清理的日志数量
        """
        # 简化实现，返回0
        return 0


class AuditLogger:
    """
    审计日志记录器
    
    提供统一的审计日志记录接口，支持多种存储后端。
    """
    
    def __init__(self, config: Optional[AuditLogConfig] = None):
        """
        初始化审计日志记录器
        
        Args:
            config: 审计日志配置
        """
        self.config = config or AuditLogConfig()
        self.storage_backends: List[LogStorageBackend] = []
        
        # 初始化存储后端
        self._init_storage_backends()
        
        # 线程锁
        self._lock = threading.Lock()
        
        # 脱敏器（可选）
        self._sanitizer = None
    
    def _init_storage_backends(self):
        """初始化存储后端"""
        # 文件存储后端
        self.storage_backends.append(FileLogStorage(self.config))
        
        # 数据库存储后端（如果启用）
        if (self.config.enable_database_storage and 
            self.config.database_connection_string):
            self.storage_backends.append(DatabaseLogStorage(self.config))
    
    def set_sanitizer(self, sanitizer):
        """
        设置脱敏器
        
        Args:
            sanitizer: 脱敏器对象
        """
        self._sanitizer = sanitizer
    
    def _generate_event_id(self) -> str:
        """
        生成事件ID
        
        Returns:
            事件ID
        """
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        random_str = hashlib.md5(str(datetime.now().timestamp()).encode()).hexdigest()[:8]
        return f"EVT-{timestamp}-{random_str}"
    
    def _sanitize_data(self, data: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """
        脱敏敏感数据
        
        Args:
            data: 待脱敏的数据
            
        Returns:
            脱敏后的数据
        """
        if not data or not self._sanitizer or not self.config.sanitize_sensitive_data:
            return data
        
        # 将字典转换为JSON字符串进行脱敏
        json_str = json.dumps(data, ensure_ascii=False)
        result = self._sanitizer.sanitize(json_str)
        
        # 将脱敏后的字符串转换回字典
        try:
            return json.loads(result.sanitized_text)
        except json.JSONDecodeError:
            return data
    
    def log(
        self,
        action_type: Union[AuditActionType, str],
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        endpoint: Optional[str] = None,
        method: Optional[str] = None,
        request_data: Optional[Dict[str, Any]] = None,
        response_data: Optional[Dict[str, Any]] = None,
        status_code: Optional[int] = None,
        duration_ms: Optional[float] = None,
        log_level: Union[AuditLogLevel, str] = AuditLogLevel.INFO,
        additional_info: Optional[Dict[str, Any]] = None
    ) -> AuditEvent:
        """
        记录审计事件
        
        Args:
            action_type: 操作类型
            user_id: 用户ID
            ip_address: IP地址
            endpoint: API端点
            method: HTTP方法
            request_data: 请求数据
            response_data: 响应数据
            status_code: HTTP状态码
            duration_ms: 执行时长（毫秒）
            log_level: 日志级别
            additional_info: 附加信息
            
        Returns:
            审计事件对象
        """
        if not self.config.enabled:
            return None
        
        # 转换枚举类型
        if isinstance(action_type, str):
            action_type = AuditActionType(action_type)
        if isinstance(log_level, str):
            log_level = AuditLogLevel(log_level)
        
        # 生成事件ID
        event_id = self._generate_event_id()
        
        # 脱敏敏感数据
        sanitized_request_data = self._sanitize_data(request_data)
        sanitized_response_data = self._sanitize_data(response_data)
        
        # 创建审计事件
        event = AuditEvent(
            event_id=event_id,
            action_type=action_type,
            user_id=user_id,
            ip_address=ip_address,
            endpoint=endpoint,
            method=method,
            request_data=sanitized_request_data,
            response_data=sanitized_response_data,
            status_code=status_code,
            duration_ms=duration_ms,
            log_level=log_level,
            additional_info=additional_info or {}
        )
        
        # 存储事件
        if self.config.enable_async_logging:
            # 异步存储
            import threading
            thread = threading.Thread(target=self._store_event, args=(event,))
            thread.daemon = True
            thread.start()
        else:
            # 同步存储
            self._store_event(event)
        
        return event
    
    def _store_event(self, event: AuditEvent):
        """
        存储事件到所有后端
        
        Args:
            event: 审计事件对象
        """
        with self._lock:
            for backend in self.storage_backends:
                try:
                    backend.store(event)
                except Exception as e:
                    print(f"存储审计事件失败: {e}")
    
    def log_api_call(
        self,
        endpoint: str,
        method: str,
        request_data: Optional[Dict[str, Any]] = None,
        response_data: Optional[Dict[str, Any]] = None,
        status_code: Optional[int] = None,
        duration_ms: Optional[float] = None,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None
    ) -> AuditEvent:
        """
        记录API调用
        
        Args:
            endpoint: API端点
            method: HTTP方法
            request_data: 请求数据
            response_data: 响应数据
            status_code: HTTP状态码
            duration_ms: 执行时长（毫秒）
            user_id: 用户ID
            ip_address: IP地址
            
        Returns:
            审计事件对象
        """
        # 确定日志级别
        log_level = AuditLogLevel.INFO
        if status_code and status_code >= 400:
            log_level = AuditLogLevel.WARNING
        if status_code and status_code >= 500:
            log_level = AuditLogLevel.ERROR
        
        return self.log(
            action_type=AuditActionType.API_CALL,
            endpoint=endpoint,
            method=method,
            request_data=request_data,
            response_data=response_data,
            status_code=status_code,
            duration_ms=duration_ms,
            user_id=user_id,
            ip_address=ip_address,
            log_level=log_level
        )
    
    def log_security_event(
        self,
        event_type: str,
        description: str,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        severity: Union[AuditLogLevel, str] = AuditLogLevel.WARNING
    ) -> AuditEvent:
        """
        记录安全事件
        
        Args:
            event_type: 事件类型
            description: 事件描述
            user_id: 用户ID
            ip_address: IP地址
            severity: 严重级别
            
        Returns:
            审计事件对象
        """
        return self.log(
            action_type=AuditActionType.SECURITY_EVENT,
            user_id=user_id,
            ip_address=ip_address,
            log_level=severity,
            additional_info={
                "event_type": event_type,
                "description": description
            }
        )
    
    def query(
        self,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        user_id: Optional[str] = None,
        action_type: Optional[AuditActionType] = None,
        limit: int = 100
    ) -> List[AuditEvent]:
        """
        查询审计日志
        
        Args:
            start_time: 开始时间
            end_time: 结束时间
            user_id: 用户ID
            action_type: 操作类型
            limit: 返回数量限制
            
        Returns:
            审计事件列表
        """
        # 使用第一个存储后端进行查询
        if self.storage_backends:
            return self.storage_backends[0].query(
                start_time=start_time,
                end_time=end_time,
                user_id=user_id,
                action_type=action_type,
                limit=limit
            )
        return []
    
    def clear_old_logs(self) -> int:
        """
        清理过期日志
        
        Returns:
            清理的日志数量
        """
        total_cleared = 0
        for backend in self.storage_backends:
            total_cleared += backend.clear_old_logs(self.config.retention_days)
        return total_cleared
    
    def get_statistics(
        self,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        获取审计日志统计信息
        
        Args:
            start_time: 开始时间
            end_time: 结束时间
            
        Returns:
            统计信息字典
        """
        events = self.query(start_time=start_time, end_time=end_time, limit=10000)
        
        # 统计各操作类型的数量
        action_type_counts = {}
        # 统计各用户的调用次数
        user_call_counts = {}
        # 统计状态码分布
        status_code_counts = {}
        # 统计平均响应时间
        durations = []
        
        for event in events:
            # 操作类型统计
            action = event.action_type.value
            action_type_counts[action] = action_type_counts.get(action, 0) + 1
            
            # 用户调用统计
            if event.user_id:
                user_call_counts[event.user_id] = user_call_counts.get(event.user_id, 0) + 1
            
            # 状态码统计
            if event.status_code:
                status_code_counts[event.status_code] = status_code_counts.get(event.status_code, 0) + 1
            
            # 响应时间统计
            if event.duration_ms:
                durations.append(event.duration_ms)
        
        return {
            "total_events": len(events),
            "action_type_counts": action_type_counts,
            "user_call_counts": user_call_counts,
            "status_code_counts": status_code_counts,
            "avg_duration_ms": sum(durations) / len(durations) if durations else 0,
            "max_duration_ms": max(durations) if durations else 0,
            "min_duration_ms": min(durations) if durations else 0
        }
