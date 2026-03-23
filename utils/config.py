"""
配置管理模块
"""
import yaml
import os
from typing import Any, Optional
from functools import lru_cache


class Config:
    """配置管理类"""
    
    _instance = None
    _config = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._config is None:
            self._load_config()
    
    def _load_config(self, config_path: Optional[str] = None):
        """加载配置文件"""
        if config_path is None:
            config_path = os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                'config',
                'config.yaml'
            )
        
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                self._config = yaml.safe_load(f)
        else:
            self._config = self._get_default_config()
    
    def _get_default_config(self) -> dict:
        """获取默认配置"""
        return {
            'app': {
                'name': '企业微信代开发应用',
                'version': '1.0.0',
                'debug': True,
                'host': '0.0.0.0',
                'port': 8080
            },
            'database': {
                'host': 'localhost',
                'port': 3306,
                'username': 'root',
                'password': '',
                'database': 'wecom_agent',
                'charset': 'utf8mb4'
            },
            'wecom': {
                'corp_id': '',
                'agent_id': '',
                'secret': '',
                'token': '',
                'encoding_aes_key': ''
            },
            'notification': {
                'wecom_webhook': '',
                'email': {
                    'enabled': False,
                    'smtp_host': '',
                    'smtp_port': 587,
                    'username': '',
                    'password': ''
                }
            },
            'sync': {
                'contact_sync_interval': 60,
                'approval_sync_interval': 30,
                'calendar_sync_interval': 15
            },
            'logging': {
                'level': 'INFO',
                'file': 'logs/wecom_agent.log'
            }
        }
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置项
        
        Args:
            key: 配置键，支持点号分隔，如 'database.host'
            default: 默认值
        
        Returns:
            配置值
        """
        keys = key.split('.')
        value = self._config
        
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
            
            if value is None:
                return default
        
        return value
    
    def set(self, key: str, value: Any):
        """
        设置配置项
        
        Args:
            key: 配置键，支持点号分隔
            value: 配置值
        """
        keys = key.split('.')
        config = self._config
        
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        config[keys[-1]] = value
    
    @property
    def app(self) -> dict:
        """获取应用配置"""
        return self._config.get('app', {})
    
    @property
    def database(self) -> dict:
        """获取数据库配置"""
        return self._config.get('database', {})
    
    @property
    def wecom(self) -> dict:
        """获取企业微信配置"""
        return self._config.get('wecom', {})
    
    @property
    def notification(self) -> dict:
        """获取通知配置"""
        return self._config.get('notification', {})
    
    @property
    def sync(self) -> dict:
        """获取同步配置"""
        return self._config.get('sync', {})
    
    @property
    def logging_config(self) -> dict:
        """获取日志配置"""
        return self._config.get('logging', {})


# 全局配置实例
config = Config()
