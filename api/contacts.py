"""
通讯录API接口
"""
from flask import Blueprint, jsonify, request
from services.contact_sync import contact_sync_service
from utils.logger import get_logger

logger = get_logger('contacts_api')

contacts_bp = Blueprint('contacts', __name__, url_prefix='/api/contacts')


@contacts_bp.route('/sync', methods=['POST'])
def sync_contacts():
    """手动触发通讯录同步"""
    try:
        result = contact_sync_service.sync_all()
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
        logger.error(f"通讯录同步接口异常: {str(e)}")
        return jsonify({
            'code': 1,
            'message': f'同步失败: {str(e)}'
        }), 500


@contacts_bp.route('/departments', methods=['GET'])
def get_departments():
    """获取部门列表"""
    try:
        tree = request.args.get('tree', 'false').lower() == 'true'
        
        if tree:
            data = contact_sync_service.get_department_tree()
        else:
            from models.database import get_db_session
            from models.contact import Department
            with get_db_session() as session:
                depts = session.query(Department).order_by(Department.order).all()
                data = [d.to_dict() for d in depts]
        
        return jsonify({
            'code': 0,
            'message': 'success',
            'data': data
        })
    except Exception as e:
        logger.error(f"获取部门列表失败: {str(e)}")
        return jsonify({
            'code': 1,
            'message': f'获取失败: {str(e)}'
        }), 500


@contacts_bp.route('/contacts', methods=['GET'])
def get_contacts():
    """获取成员列表"""
    try:
        department_id = request.args.get('department_id', type=int)
        is_leave = request.args.get('is_leave')
        if is_leave is not None:
            is_leave = is_leave.lower() == 'true'
        
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 50, type=int)
        
        result = contact_sync_service.get_contact_list(
            department_id=department_id,
            is_leave=is_leave,
            page=page,
            page_size=page_size
        )
        
        return jsonify({
            'code': 0,
            'message': 'success',
            'data': result
        })
    except Exception as e:
        logger.error(f"获取成员列表失败: {str(e)}")
        return jsonify({
            'code': 1,
            'message': f'获取失败: {str(e)}'
        }), 500


@contacts_bp.route('/contacts/<userid>', methods=['GET'])
def get_contact_detail(userid):
    """获取成员详情"""
    try:
        from models.database import get_db_session
        from models.contact import Contact
        
        with get_db_session() as session:
            contact = session.query(Contact).filter_by(userid=userid).first()
            
            if contact:
                return jsonify({
                    'code': 0,
                    'message': 'success',
                    'data': contact.to_dict()
                })
            else:
                return jsonify({
                    'code': 1,
                    'message': '成员不存在'
                }), 404
    except Exception as e:
        logger.error(f"获取成员详情失败: {str(e)}")
        return jsonify({
'code': 1,
            'message': f'获取失败: {str(e)}'
        }), 500


@contacts_bp.route('/statistics', methods=['GET'])
def get_contact_statistics():
    """获取通讯录统计"""
    try:
        from models.database import get_db_session
        from models.contact import Contact, Department
        from sqlalchemy import func
        
        with get_db_session() as session:
            # 总人数
            total = session.query(func.count(Contact.id)).scalar()
            
            # 在职人数
            active = session.query(func.count(Contact.id)).filter(
                Contact.is_leave == False
            ).scalar()
            
            # 离职人数
            inactive = session.query(func.count(Contact.id)).filter(
                Contact.is_leave == True
            ).scalar()
            
            # 部门数量
            dept_count = session.query(func.count(Department.id)).scalar()
            
            # 各部门人数
            dept_stats = session.query(
                Department.name,
                func.count(Contact.id).label('count')
            ).join(
                Contact, Department.id == Contact.department_id
            ).group_by(Department.id, Department.name).all()
        
        return jsonify({
            'code': 0,
            'message': 'success',
            'data': {
                'total': total or 0,
                'active': active or 0,
                'inactive': inactive or 0,
                'department_count': dept_count or 0,
                'department_stats': [{'name': s[0], 'count': s[1]} for s in dept_stats]
            }
        })
    except Exception as e:
        logger.error(f"获取通讯录统计失败: {str(e)}")
        return jsonify({
            'code': 1,
            'message': f'获取失败: {str(e)}'
        }), 500
