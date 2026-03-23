"""
日程API接口
"""
from flask import Blueprint, jsonify, request
from datetime import datetime, timedelta
from services.calendar_sync import calendar_sync_service
from utils.logger import get_logger

logger = get_logger('calendars_api')

calendars_bp = Blueprint('calendars', __name__, url_prefix='/api/calendars')


@calendars_bp.route('/sync', methods=['POST'])
def sync_calendars():
    """手动触日程同步"""
    try:
        data = request.get_json() or {}
        days = data.get('days', 30)
        
        result = calendar_sync_service.sync_all(days=days)
        
        if result.get('success'):
            return jsonify({
                'code': 0,
                'message': '同步成功',
                'data': result.get('stats')
            })
        else:
            return jsonify({
                'code': 1,
                'message': '同步失败',
                'error': result.get('error')
            }), 500
    except Exception as e:
        logger.error(f"日程同步接口异常: {str(e)}")
        return jsonify({
            'code': 1,
            'message': f'同步失败: {str(e)}'
        }), 500


@calendars_bp.route('/list', methods=['GET'])
def get_calendars():
    """获取日历列表"""
    try:
        from models.database import get_db_session
        from models.calendar import Calendar
        
        with get_db_session() as session:
            calendars = session.query(Calendar).order_by(Calendar.is_default.desc()).all()
        
        return jsonify({
            'code': 0,
            'message': 'success',
            'data': [c.to_dict() for c in calendars]
        })
    except Exception as e:
        logger.error(f"获取日历列表失败: {str(e)}")
        return jsonify({
            'code': 1,
            'message': f'获取失败: {str(e)}'
        }), 500


@calendars_bp.route('/events', methods=['GET'])
def get_events():
    """获取日程列表"""
    try:
        calendar_id = request.args.get('calendar_id')
        user_id = request.args.get('user_id')
        
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        if start_date:
            start_date = datetime.fromisoformat(start_date)
        else:
            start_date = datetime.now() - timedelta(days=7)
        
        if end_date:
            end_date = datetime.fromisoformat(end_date)
        else:
            end_date = datetime.now() + timedelta(days=30)
        
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 50, type=int)
        
        result = calendar_sync_service.get_event_list(
            calendar_id=calendar_id,
            start_date=start_date,
            end_date=end_date,
            user_id=user_id,
            page=page,
            page_size=page_size
        )
        
        return jsonify({
            'code': 0,
            'message': 'success',
            'data': result
        })
    except Exception as e:
        logger.error(f"获取日程列表失败: {str(e)}")
        return jsonify({
            'code': 1,
            'message': f'获取失败: {str(e)}'
        }), 500


@calendars_bp.route('/events/<event_id>', methods=['GET'])
def get_event_detail(event_id):
    """获取日程详情"""
    try:
        from models.database import get_db_session
        from models.calendar import CalendarEvent
        
        with get_db_session() as session:
            event = session.query(CalendarEvent).filter_by(event_id=event_id).first()
            
            if event:
                return jsonify({
                    'code': 0,
                    'message': 'success',
                    'data': event.to_dict()
                })
            else:
                return jsonify({
                    'code': 1,
                    'message': '日程不存在'
                }), 404
    except Exception as e:
        logger.error(f"获取日程详情失败: {str(e)}")
        return jsonify({
            'code': 1,
            'message': f'获取失败: {str(e)}'
        }), 500


@calendars_bp.route('/statistics', methods=['GET'])
def get_statistics():
    """获取日程统计"""
    try:
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        user_id = request.args.get('user_id')
        event_type = request.args.get('event_type')
        
        if start_date:
            start_date = datetime.fromisoformat(start_date)
        else:
            start_date = datetime.now() - timedelta(days=30)
        
        if end_date:
            end_date = datetime.fromisoformat(end_date)
        else:
            end_date = datetime.now()
        
        result = calendar_sync_service.get_statistics(
            start_date=start_date,
            end_date=end_date,
            user_id=user_id,
            event_type=event_type
        )
        
        return jsonify({
            'code': 0,
            'message': 'success',
            'data': result
        })
    except Exception as e:
        logger.error(f"获取日程统计失败: {str(e)}")
        return jsonify({
            'code': 1,
            'message': f'获取失败: {str(e)}'
        }), 500


@calendars_bp.route('/statistics/overview', methods=['GET'])
def get_overview():
    """获取日程概览统计"""
    try:
        from models.database import get_db_session
        from models.calendar import CalendarEvent
        from sqlalchemy import func, text
        
        today = datetime.now().date()
        start_of_week = today - timedelta(days=today.weekday())
        start_of_month = today.replace(day=1)
        
        with get_db_session() as session:
            # 今日统计
            today_stats = session.query(
                func.count(CalendarEvent.id).label('total'),
                func.sum(
                    func.timestampdiff(
                        text('MINUTE'),
                        CalendarEvent.start_time,
                        CalendarEvent.end_time
                    )
                ).label('total_duration')
            ).filter(
                func.date(CalendarEvent.start_time) == today
            ).first()
            
            # 本周统计
            week_stats = session.query(
                func.count(CalendarEvent.id).label('total'),
                func.sum(
                    func.timestampdiff(
                        text('MINUTE'),
                        CalendarEvent.start_time,
                        CalendarEvent.end_time
                    )
                ).label('total_duration')
            ).filter(
                func.date(CalendarEvent.start_time) >= start_of_week
            ).first()
            
            # 本月统计
            month_stats = session.query(
                func.count(CalendarEvent.id).label('total'),
                func.sum(
                    func.timestampdiff(
                        text('MINUTE'),
                        CalendarEvent.start_time,
                        CalendarEvent.end_time
                    )
                ).label('total_duration')
            ).filter(
                func.date(CalendarEvent.start_time) >= start_of_month
            ).first()
        
        return jsonify({
            'code': 0,
            'message': 'success',
            'data': {
                'today': {
                    'total': today_stats.total or 0,
                    'total_duration': int(today_stats.total_duration or 0)
                },
                'this_week': {
                    'total': week_stats.total or 0,
                    'total_duration': int(week_stats.total_duration or 0)
                },
                'this_month': {
                    'total': month_stats.total or 0,
                    'total_duration': int(month_stats.total_duration or 0)
                }
            }
        })
    except Exception as e:
        logger.error(f"获取日程概览失败: {str(e)}")
        return jsonify({
            'code': 1,
            'message': f'获取失败: {str(e)}'
        }), 500


@calendars_bp.route('/upcoming', methods=['GET'])
def get_upcoming_events():
    """获取即将到来的日程"""
    try:
        from models.database import get_db_session
        from models.calendar import CalendarEvent
        from sqlalchemy import func
        
        hours = request.args.get('hours', 24, type=int)
        limit = request.args.get('limit', 10, type=int)
        
        now = datetime.now()
        end_time = now + timedelta(hours=hours)
        
        with get_db_session() as session:
            events = session.query(CalendarEvent).filter(
                CalendarEvent.start_time >= now,
                CalendarEvent.start_time <= end_time,
                CalendarEvent.status != 3  # 排除已取消
            ).order_by(CalendarEvent.start_time).limit(limit).all()
        
        return jsonify({
            'code': 0,
            'message': 'success',
            'data': [e.to_dict() for e in events]
        })
    except Exception as e:
        logger.error(f"获取即将到来的日程失败: {str(e)}")
        return jsonify({
            'code': 1,
            'message': f'获取失败: {str(e)}'
        }), 500
