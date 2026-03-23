"""
审批数据模型
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, JSON, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base


class ApprovalTemplate(Base):
    """审批模板表"""
    __tablename__ = 'wecom_approval_templates'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    template_id = Column(String(64), unique=True, nullable=False, index=True, comment='模板ID')
    template_name = Column(String(200), nullable=False, comment='模板名称')
    template_type = Column(String(50), comment='模板类型')
    icon = Column(String(100), comment='图标')
    style = Column(Integer, default=1, comment='样式')
    config = Column(JSON, comment='模板配置')
    attributes = Column(JSON, comment='模板属性')
    is_use = Column(Boolean, default=True, comment='是否启用')
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 关系
    approvals = relationship('Approval', back_populates='template', lazy='dynamic')
    
    def to_dict(self):
        return {
            'id': self.id,
            'template_id': self.template_id,
            'template_name': self.template_name,
            'template_type': self.template_type,
            'is_use': self.is_use
        }


class Approval(Base):
    """审批记录表"""
    __tablename__ = 'wecom_approvals'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    approval_id = Column(String(64), unique=True, nullable=False, index=True, comment='审批单ID')
    template_id = Column(String(64), ForeignKey('wecom_approval_templates.template_id'), comment='模板ID')
    template_name = Column(String(200), comment='模板名称')
    serial_no = Column(String(64), comment='审批单号')
    
    # 发起人信息
    proposer_userid = Column(String(64), nullable=False, comment='申请人UserID')
    proposer_name = Column(String(100), comment='申请人姓名')
    proposer_department = Column(String(200), comment='申请人部门')
    
    # 审批流程状态
    status = Column(Integer, default=1, comment='审批状态: 1-审批中 2-已通过 3-已拒绝 4-已撤销 5-已删除')
    sp_status = Column(Integer, default=0, comment='审批状态')
    
    # 时间相关
    apply_time = Column(DateTime, comment='申请时间')
    notify_time = Column(DateTime, comment='提醒时间')
    finish_time = Column(DateTime, comment='完成时间')
    
    # 审批详情
    approval_detail = Column(JSON, comment='审批详情(JSON格式存储)')
    sp_record = Column(JSON, comment='审批记录')
    sp_node_status = Column(JSON, comment='节点审批状态')
    
    # 审批意见
    comments = Column(JSON, comment='审批评论')
    
    # 统计数据
    total_duration = Column(Integer, comment='总耗时(分钟)')
    
    # 同步相关
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    sync_time = Column(DateTime, default=datetime.now, comment='最后同步时间')
    
    # 关系
    template = relationship('ApprovalTemplate', back_populates='approvals')
    
    def to_dict(self):
        return {
            'id': self.id,
            'approval_id': self.approval_id,
            'template_name': self.template_name,
            'proposer_name': self.proposer_name,
            'status': self.status,
            'apply_time': self.apply_time.isoformat() if self.apply_time else None,
            'finish_time': self.finish_time.isoformat() if self.finish_time else None
        }


class ApprovalStatistics(Base):
    """审批统计数据表(用于统计报表)"""
    __tablename__ = 'wecom_approval_statistics'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # 统计维度
    stat_date = Column(DateTime, nullable=False, index=True, comment='统计日期')
    stat_type = Column(String(50), comment='统计类型: daily/monthly/yearly')
    
    # 模板维度
    template_id = Column(String(64), comment='模板ID')
    template_name = Column(String(200), comment='模板名称')
    
    # 部门维度
    department_id = Column(Integer, comment='部门ID')
    department_name = Column(String(100), comment='部门名称')
    
    # 统计数据
    total_count = Column(Integer, default=0, comment='总申请数')
    passed_count = Column(Integer, default=0, comment='通过数')
    rejected_count = Column(Integer, default=0, comment='拒绝数')
    revoked_count = Column(Integer, default=0, comment='撤销数')
    pending_count = Column(Integer, default=0, comment='待审批数')
    
    # 平均处理时间
    avg_duration = Column(Integer, comment='平均处理时间(分钟)')
    max_duration = Column(Integer, comment='最长处理时间(分钟)')
    min_duration = Column(Integer, comment='最短处理时间(分钟)')
    
    # 扩展数据
    extra_data = Column(JSON, comment='扩展统计数据')
    
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
