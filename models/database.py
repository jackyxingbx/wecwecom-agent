"""
数据库配置和连接管理模块
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, scoped_session
from contextlib import contextmanager
import yaml
import os

Base = declarative_base()


class DatabaseConfig:
    """数据库配置管理"""
    
    _instance = None
    _engine = None
    _session_factory = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._engine is None:
            self._load_config()
    
    def _load_config(self):
        """加载数据库配置"""
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), 
            'config', 
            'config.yaml'
        )
        
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        db_config = config.get('database', {})
        
        # 构建数据库连接URL
        self.db_url = (
            f"mysql+pymysql://{db_config.get('username', 'root')}:"
            f"{db_config.get('password', '')}@"
            f"{db_config.get('host', 'localhost')}:"
            f"{db_config.get('port', 3306)}/"
            f"{db_config.get('database', 'wecom_agent')}?charset="
            f"{db_config.get('charset', 'utf8mb4')}"
        )
        
        # 创建引擎
        self._engine = create_engine(
            self.db_url,
            pool_size=10,
            max_overflow=20,
            pool_recycle=3600,
            echo=False
        )
        
        # 创建会话工厂
        self._session_factory = sessionmaker(bind=self._engine)
    
    @property
    def engine(self):
        """获取数据库引擎"""
        return self._engine
    
    @property
    def session_factory(self):
        """获取会话工厂"""
        return self._session_factory
    
    @contextmanager
    def get_session(self):
        """获取数据库会话的上下文管理器"""
        session = self._session_factory()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def create_all(self):
        """创建所有表"""
        Base.metadata.create_all(self._engine)
    
    def drop_all(self):
        """删除所有表"""
        Base.metadata.drop_all(self._engine)


# 全局数据库配置实例
db_config = DatabaseConfig()


def get_db_session():
    """获取数据库会话"""
    return db_config.get_session()
