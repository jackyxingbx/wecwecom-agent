"""
日程同步服务
"""
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from models.database import db_config, get_db_session
from models.calendar import Calendar, CalendarEvent, CalendarStatistics
from services.wecom_client import wecom_client

logger = logging.getLogger(__name__)


class CalendarSyncService:
    """日程同步服务"""
    
    def __init__(self):
        self.client = wecom_client
        self.sync_stats = {
            'calendars_added': 0,
            'calendars_updated': 0,
            'events_added': 0,
            'events_updated': 0,
            'errors': []
        }
    
    def sync_all(self, days: int = 30) -> Dict:
        """同步所有日程数据"""
        self.sync_stats = {
            'calendars_added': 0,
            'calendars_updated': 0,
            'events_added': 0,
            'events_updated': 0,
            'errors': []
        }
        
        try:
            # 1. 同步日历
            self._sync_calendars()
            
            # 2. 同步日程事件
            self._sync_events(days)
            
            logger.info(f"日程同步完成: {self.sync_stats}")
            return {'success': True, 'stats': self.sync_stats}
            
        except Exception as e:
            logger.error(f"日程同步失败: {str(e)}")
            self.sync_stats['errors'].append(str(e))
            return {'success': False, 'error': str(e), 'stats': self.sync_stats}
    
    def _sync_calendars(self):
        """同步日历"""
        try:
            calendars = self.client.get_calendar_list()
            
            session = db_config._session_factory()
            try:
                for cal_data in calendars:
                    calendar_id = cal_data.get('calendar_id')
                    
                    existing = session.query(Calendar).filter_by(
                        calendar_id=calendar_id
                    ).first()
                    
                    if existing:
                        existing.cal_name = cal_data.get('cal_name', existing.cal_name)
                        existing.cal_type = cal_data.get('type', existing.cal_type)
                        existing.color = cal_data.get('color', '')
                        existing.summary = cal_data.get('summary', '')
                        existing.updated_at = datetime.now()
                        self.sync_stats['calendars_updated'] += 1
                    else:
                        new_cal = Calendar(
                            calendar_id=calendar_id,
                            cal_name=cal_data.get('cal_name'),
                            cal_type=cal_data.get('type', 'normal'),
                            organizer=cal_data.get('organizer'),
                            color=cal_data.get('color', ''),
                            is_default=cal_data.get('is_default', False),
                            summary=cal_data.get('summary', ''),
                            description=cal_data.get('description')
                        )
                        session.add(new_cal)
                        self.sync_stats['calendars_added'] += 1
                
                session.commit()
                logger.info(f"日历同步完成: 新增{self.sync_stats['calendars_added']}, 更新{self.sync_stats['calendars_updated']}")
                
            except Exception as e:
                session.rollback()
                raise e
            finally:
                session.close()
                
        except Exception as e:
            logger.error(f"日历同步失败: {str(e)}")
            self.sync_stats['errors'].append(f"日历同步失败: {str(e)}")
    
    def _sync_events(self, days: int):
        """同步日程事件"""
        try:
            # 获取时间范围
            end_time = int((datetime.now() + timedelta(days=days)).timestamp())
            start_time = int((datetime.now() - timedelta(days=days)).timestamp())
            
            with get_db_session() as session:
                calendars = session.query(Calendar).all()
            
            for cal in calendars:
                self._sync_calendar_events(cal.calendar_id, start_time, end_time)
            
        except Exception as e:
            logger.error(f"日程事件同步失败: {str(e)}")
            self.sync_stats['errors'].append(f"日程事件同步失败: {str(e)}")
    
    def _sync_calendar_events(self, calendar_id: str, start_time: int, end_time: int):
        """同步单个日历的事件"""
        try:
            events = self.client.get_calendar_event_list(calendar_id, start_time, end_time)
            
            session = db_config._session_factory()
            try:
                for event_data in events:
                    event_id = event_data.get('event_id')
                    
                    existing = session.query(CalendarEvent).filter_by(
                        event_id=event_id
                    ).first()
                    
                    # 处理时间
                    start_time_dt = datetime.fromtimestamp(
                        event_data.get('start_time', 0) / 1000
                    ) if event_data.get('start_time') else None
                    
                    end_time_dt = datetime.fromtimestamp(
                        event_data.get('end_time', 0) / 1000
                    ) if event_data.get('end_time') else None
                    
                    if existing:
                        existing.summary = event_data.get('summary', existing.summary)
                        existing.description = event_data.get('description', '')
                        existing.location = event_data.get('location', '')
                        existing.start_time = start_time_dt
                        existing.end_time = end_time_dt
                        existing.is_all_day = event_data.get('is_all_day', False)
                        existing.attendees = event_data.get('attendees', [])
                        existing.attendee_count = len(event_data.get('attendees', []))
                        existing.status = event_data.get('status', 1)
                        existing.event_type = event_data.get('event_type', '')
                        existing.updated_at = datetime.now()
                        self.sync_stats['events_updated'] += 1
                    else:
                        new_event = CalendarEvent(
                            event_id=event_id,
                            calendar_id=calendar_id,
                            summary=event_data.get('summary'),
                            description=event_data.get('description', ''),
                            location=event_data.get('location', ''),
                            start_time=start_time_dt,
                            end_time=end_time_dt,
                            is_all_day=event_data.get('is_all_day', False),
                            reminders=event_data.get('reminders', []),
                            organizer_userid=event_data.get('organizer', {}).get('userid', ''),
                            organizer_name=event_data.get('organizer', {}).get('name', ''),
                            attendees=event_data.get('attendees', []),
                            attendee_count=len(event_data.get('attendees', [])),
                            event_type=event_data.get('event_type', ''),
                            status=event_data.get('status', 1)
                        )
                        session.add(new_event)
                        self.sync_stats['events_added'] += 1
                
                session.commit()
                
            except Exception as e:
                session.rollback()
                raise e
            finally:
                session.close()
                
        except Exception as e:
            logger.error(f"事件同步失败: {str(e)}")
            self.sync_stats['errors'].append(f"事件同步失败: {str(e)}")
    
    def get_statistics(self, start_date: datetime, end_date: datetime,
                       user_id: Optional[str] = None,
                       event_type: Optional[str] = None) -> Dict:
        """获取日程统计数据"""
        with get_db_session() as session:
            query = session.query(
                CalendarEvent.event_type,
                func.count(CalendarEvent.id).label('total_count'),
                func.sum(
                    func.timestampdiff(
                        text('MINUTE'),
                        CalendarEvent.start_time,
                        CalendarEvent.end_time
                    )
                ).label('total_duration'),
                func.avg(
                    func.timestampdiff(
                        text('MINUTE'),
                        CalendarEvent.start_time,
                        CalendarEvent.end_time
                    )
                ).label('avg_duration')
            ).filter(
                CalendarEvent.start_time >= start_date,
                CalendarEvent.start_time <= end_date
            )
            
            if user_id:
                query = query.filter(CalendarEvent.organizer_userid == user_id)
            
            if event_type:
                query = query.filter(CalendarEvent.event_type == event_type)
            
            results = query.group_by(CalendarEvent.event_type).all()
            
            stats = []
            for r in results:
                stats.append({
                    'event_type': r.event_type or 'unknown',
'total_count': r.total_count or 0,
                    'total_duration': int(r.total_duration or 0),
                    'avg_duration': int(r.avg_duration or 0)
                })
            
            return {
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'statistics': stats
            }
    
    def get_event_list(self, calendar_id: Optional[str] = None,
                       start_date: Optional[datetime] = None,
                       end_date: Optional[datetime] = None,
                       user_id: Optional[str] = None,
                       page: int = 1, page_size: int = 50) -> Dict:
        """获取日程列表"""
        with get_db_session() as session:
            query = session.query(CalendarEvent)
            
            if calendar_id:
                query = query.filter(CalendarEvent.calendar_id == calendar_id)
            if start_date:
                query = query.filter(CalendarEvent.start_time >= start_date)
            if end_date:
                query = query.filter(CalendarEvent.end_time <= end_date)
            if user_id:
                query = query.filter(CalendarEvent.organizer_userid == user_id)
            
            total = query.count()
            events = query.order_by(CalendarEvent.start_time.desc())\
                .offset((page - 1) * page_size).limit(page_size).all()
            
            return {
                'total': total,
                'page': page,
                'page_size': page_size,
                'data': [e.to_dict() for e in events]
            }


# 创建全局同步服务实例
calendar_sync_service = CalendarSyncService()
