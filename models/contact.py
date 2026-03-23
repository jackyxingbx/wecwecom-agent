"""
通讯录数据模型
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base


class Department(Base):
    """部门表"""
    __tablename__ = 'wecom_departments'
    
    id = Column(Integer, primary_key=True, autoincrement=True, comment='部门ID')
    department_id = Column(Integer, unique=True, nullable=False, index=True, comment='企业微信部门ID')
    name = Column(String(100), nullable=False, comment='部门名称')
    parent_id = Column(Integer, default=0, comment='父部门ID')
    order = Column(Integer, default=0, comment='排序')
    department_leader = Column(JSON, comment='部门负责人')
    extension = Column(JSON, comment='扩展字段')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')
    sync_status = Column(Boolean, default=True, comment='同步状态')
    
    # 关系
    members = relationship('Contact', back_populates='department', lazy='dynamic')
    
    def to_dict(self):
        return {
            'id': self.id,
            'department_id': self.department_id,
            'name': self.name,
            'parent_id': self.parent_id,
            'order': self.order,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class Contact(Base):
    """通讯录成员表"""
    __tablename__ = 'wecom_contacts'
    
    id = Column(Integer, primary_key=True, autoincrement=True, comment='自增ID')
    userid = Column(String(64), unique=True, nullable=False, index=True, comment='成员UserID')
    name = Column(String(100), nullable=False, comment='成员名称')
    department_ids = Column(JSON, comment='所属部门ID列表')
    position = Column(String(100), comment='职位')
    mobile = Column(String(20), comment='手机号')
    email = Column(String(100), comment='邮箱')
    weixinid = Column(String(100), comment='微信号')
    avatar = Column(String(500), comment='头像URL')
    thumb_avatar = Column(String(500), comment='头像缩略图')
    telephone = Column(String(50), comment='座机')
    alias = Column(String(100), comment='别名')
    is_leave = Column(Boolean, default=False, comment='是否离职')
    activate_status = Column(Integer, default=0, comment='激活状态')
    employment_type = Column(String(20), comment='人员类型')
    external_position = Column(String(100), comment='对外职务')
    address = Column(String(200), comment='地址')
    extattr = Column(JSON, comment='扩展属性')
    
    # 外键关联
    department_id = Column(Integer, ForeignKey('wecom_departments.id'), comment='主部门ID')
    
    # 关系
    department = relationship('Department', back_populates='members')
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')
    sync_status = Column(Boolean, default=True, comment='同步状态')
    
    def to_dict(self):
        return {
            'id': self.id,
            'userid': self.userid,
            'name': self.name,
            'department_id': self.department_id,
            'position': self.position,
            'mobile': self.mobile,
            'email': self.email,
            'is_leave': self.is_leave,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class ContactTag(Base):
    """成员标签表"""
    __tablename__ = 'wecom_contact_tags'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tag_id = Column(Integer, unique=True, nullable=False, index=True, comment='标签ID')
    tag_name = Column(String(100), nullable=False, comment='标签名称')
    tag_type = Column(String(20), default='personal', comment='标签类型')
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
