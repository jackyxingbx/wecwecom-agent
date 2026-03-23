"""
日程数据模型
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, JSON, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base


class Calendar(Base):
    """日历表"""
    __tablename__ = 'wecom_calendars'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    calendar_id = Column(String(64), unique=True, nullable=False, index=True, comment='日历ID')
    cal_name = Column(String(200), nullable=False, comment='日历名称')
    cal_type = Column(String(20), default='normal', comment='日历类型: normal/group')
    organizer = Column(String(64), comment='组织者UserID')
    color = Column(String(20), comment='日历颜色')
    is_default = Column(Boolean, default=False, comment='是否默认日历')
    is_shared = Column(Boolean, default=False, comment='是否共享')
    summary = Column(String(200), comment='日历摘要')
    description = Column(Text, comment='日历描述')
    
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    sync_time = Column(DateTime, default=datetime.now)
    
    # 关系
    events = relationship('CalendarEvent', back_populates='calendar', lazy='dynamic')
    
    def to_dict(self):
        return {
            'id': self.id,
            'calendar_id': self.calendar_id,
            'cal_name': self.cal_name,
            'cal_type': self.cal_type,
            'is_default': self.is_default
        }


class CalendarEvent(Base):
    """日程事件表"""
    __tablename__ = 'wecom_calendar_events'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # 日程ID和类型
    event_id = Column(String(64), unique=True, nullable=False, index=True, comment='日程ID')
    calendar_id = Column(String(64), ForeignKey('wecom_calendars.calendar_id'), comment='所属日历ID')
    
    # 日程基本信息
    summary = Column(String(500), nullable=False, comment='日程标题')
    description = Column(Text, comment='日程描述')
    location = Column(String(500), comment='地点')
    
    # 时间信息
    start_time = Column(DateTime, nullable=False, comment='开始时间')
    end_time = Column(DateTime, nullable=False, comment='结束时间')
    is_all_day = Column(Boolean, default=False, comment='是否全天')
    reminders = Column(JSON, comment='提醒设置')
    
    # 参与者
    organizer_userid = Column(String(64), comment='组织者UserID')
    organizer_name = Column(String(100), comment='组织者姓名')
    attendees = Column(JSON, comment='参与人列表')
    attendee_count = Column(Integer, default=0, comment='参与人数')
    
    # 日程类型
    event_type = Column(String(50), comment='日程类型: meeting/appointment/reminder etc.')
    sub_type = Column(String(50), comment='子类型')
    
    # 状态
    status = Column(Integer, default=1, comment='状态: 0-默认 1-确认 2-待定 3-取消')
    can_invite_self = Column(Boolean, default=True, comment='是否可以自行邀请')
    need_push = Column(Boolean, default=True, comment='是否需要推送')
    
    # 来源
    source = Column(String(50), default='api', comment='来源: api/calendar/card')
    real_cal_id = Column(String(64), comment='真实日历ID')
    
    # 扩展
    ext_id = Column(String(64), comment='外部ID')
    ext_field = Column(JSON, comment='扩展字段')
    
    # 同步信息
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    sync_time = Column(DateTime, default=datetime.now)
    
    # 关系
    calendar = relationship('Calendar', back_populates='events')
    
    def to_dict(self):
        return {
            'id': self.id,
            'event_id': self.event_id,
            'summary': self.summary,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'location': self.location,
            'organizer_name': self.organizer_name,
            'attendee_count': self.attendee_count
        }


class CalendarStatistics(Base):
    """日程统计数据表"""
    __tablename__ = 'wecom_calendar_statistics'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # 统计维度
    stat_date = Column(DateTime, nullable=False, index=True, comment='统计日期')
    stat_type = Column(String(50), comment='统计类型')
    
    # 人员维度
    user_id = Column(String(64), comment='用户ID')
    user_name = Column(String(100), comment='用户姓名')
    department_id = Column(Integer, comment='部门ID')
    department_name = Column(String(100), comment='部门名称')
    
    # 日程类型统计
    event_type = Column(String(50), comment='日程类型')
    
    # 统计数据
    total_count = Column(Integer, default=0, comment='总日程数')
    meeting_count = Column(Integer, default=0, comment='会议数')
    total_duration = Column(Integer, default=0, comment='总时长(分钟)')
    avg_duration = Column(Integer, default=0, comment='平均时长(分钟)')
    participant_count = Column(Integer, default=0, comment='参与人次')
    
    # 工作时间统计
    working_hours = Column(Integer, default=0, comment='工作时长(小时)')
    
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
