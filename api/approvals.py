"""
审批API接口
"""
from flask import Blueprint, jsonify, request
from datetime import datetime, timedelta
from services.approval_sync import approval_sync_service
from utils.logger import get_logger

logger = get_logger('approvals_api')

approvals_bp = Blueprint('approvals', __name__, url_prefix='/api/approvals')


@approvals_bp.route('/sync', methods=['POST'])
def sync_approvals():
    """手动触发审批同步"""
    try:
        data = request.get_json() or {}
        days = data.get('days', 7)
        
        result = approval_sync_service.sync_approvals(days=days)
        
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
        logger.error(f"审批同步接口异常: {str(e)}")
        return jsonify({
            'code': 1,
            'message': f'同步失败: {str(e)}'
        }), 500


@approvals_bp.route('/templates', methods=['GET'])
def get_templates():
    """获取审批模板列表"""
    try:
        from models.database import get_db_session
        from models.approval import ApprovalTemplate
        
        with get_db_session() as session:
            templates = session.query(ApprovalTemplate).filter(
                ApprovalTemplate.is_use == True
            ).order_by(ApprovalTemplate.template_name).all()
        
        return jsonify({
            'code': 0,
            'message': 'success',
            'data': [t.to_dict() for t in templates]
        })
    except Exception as e:
        logger.error(f"获取审批模板失败: {str(e)}")
        return jsonify({
            'code': 1,
            'message': f'获取失败: {str(e)}'
        }), 500


@approvals_bp.route('/list', methods=['GET'])
def get_approvals():
    """获取审批列表"""
    try:
        status = request.args.get('status', type=int)
        template_id = request.args.get('template_id')
        
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        if start_date:
            start_date = datetime.fromisoformat(start_date)
        else:
            start_date = datetime.now() - timedelta(days=30)
        
        if end_date:
            end_date = datetime.fromisoformat(end_date)
        else:
            end_date = datetime.now()
        
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 50, type=int)
        
        result = approval_sync_service.get_approval_list(
            status=status,
            template_id=template_id,
            start_date=start_date,
            end_date=end_date,
            page=page,
            page_size=page_size
        )
        
        return jsonify({
            'code': 0,
            'message': 'success',
            'data': result
        })
    except Exception as e:
        logger.error(f"获取审批列表失败: {str(e)}")
        return jsonify({
            'code': 1,
            'message': f'获取失败: {str(e)}'
        }), 500


@approvals_bp.route('/<approval_id>', methods=['GET'])
def get_approval_detail(approval_id):
    """获取审批详情"""
    try:
        from models.database import get_db_session
        from models.approval import Approval
        
        with get_db_session() as session:
            approval = session.query(Approval).filter_by(
                approval_id=approval_id
            ).first()
            
            if approval:
                return jsonify({
                    'code': 0,
                    'message': 'success',
                    'data': {
                        'basic': approval.to_dict(),
                        'detail': approval.approval_detail,
                        'sp_record': approval.sp_record,
                        'comments': approval.comments
                    }
                })
            else:
                return jsonify({
                    'code': 1,
                    'message': '审批不存在'
                }), 404
    except Exception as e:
        logger.error(f"获取审批详情失败: {str(e)}")
        return jsonify({
            'code': 1,
            'message': f'获取失败: {str(e)}'
        }), 500


@approvals_bp.route('/statistics', methods=['GET'])
def get_statistics():
    """获取审批统计"""
    try:
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        if start_date:
            start_date = datetime.fromisoformat(start_date)
        else:
            start_date = datetime.now() - timedelta(days=30)
        
        if end_date:
            end_date = datetime.fromisoformat(end_date)
        else:
            end_date = datetime.now()
        
        template_id = request.args.get('template_id')
        department = request.args.get('department')
        
        result = approval_sync_service.get_statistics(
            start_date=start_date,
            end_date=end_date,
            template_id=template_id,
            department=department
        )
        
        return jsonify({
            'code': 0,
            'message': 'success',
            'data': result
        })
    except Exception as e:
        logger.error(f"获取审批统计失败: {str(e)}")
        return jsonify({
            'code': 1,
            'message': f'获取失败: {str(e)}'
        }), 500


@approvals_bp.route('/statistics/overview', methods=['GET'])
def get_overview():
    """获取审批概览统计"""
    try:
        from models.database import get_db_session
        from models.approval import Approval, ApprovalStatistics
        from sqlalchemy import func, text
        
        today = datetime.now().date()
        start_of_week = today - timedelta(days=today.weekday())
        start_of_month = today.replace(day=1)
        
        with get_db_session() as session:
            # 今日统计
            today_stats = session.query(
                func.count(Approval.id).label('total'),
                func.sum(func.if_(Approval.status == 2, 1, 0)).label('passed'),
                func.sum(func.if_(Approval.status == 3, 1, 0)).label('rejected'),
                func.sum(func.if_(Approval.status == 1, 1, 0)).label('pending')
            ).filter(
                func.date(Approval.apply_time) == today
            ).first()
            
            # 本周统计
            week_stats = session.query(
                func.count(Approval.id).label('total'),
                func.sum(func.if_(Approval.status == 2, 1, 0)).label('passed'),
                func.sum(func.if_(Approval.status == 3, 1, 0)).label('rejected'),
                func.avg(Approval.total_duration).label('avg_duration')
            ).filter(
                func.date(Approval.apply_time) >= start_of_week
            ).first()
            
            # 本月统计
            month_stats = session.query(
                func.count(Approval.id).label('total'),
                func.sum(func.if_(Approval.status == 2, 1, 0)).label('passed'),
                func.sum(func.if_(Approval.status == 3, 1, 0)).label('rejected'),
                func.avg(Approval.total_duration).label('avg_duration')
            ).filter(
                func.date(Approval.apply_time) >= start_of_month
            ).first()
        
        return jsonify({
            'code': 0,
            'message': 'success',
            'data': {
                'today': {
                    'total': today_stats.total or 0,
                    'passed': today_stats.passed or 0,
                    'rejected': today_stats.rejected or 0,
                    'pending': today_stats.pending or 0
                },
                'this_week': {
                    'total': week_stats.total or 0,
                    'passed': week_stats.passed or 0,
                    'rejected': week_stats.rejected or 0,
                    'avg_duration': int(week_stats.avg_duration or 0)
                },
                'this_month': {
                    'total': month_stats.total or 0,
                    'passed': month_stats.passed or 0,
                    'rejected': month_stats.rejected or 0,
                    'avg_duration': int(month_stats.avg_duration or 0)
                }
            }
        })
    except Exception as e:
        logger.error(f"获取审批概览失败: {str(e)}")
        return jsonify({
            'code': 1,
            'message': f'获取失败: {str(e)}'
        }), 500
