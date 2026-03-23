"""
通讯录同步服务
"""
import logging
from datetime import datetime
from typing import List, Dict, Optional
from sqlalchemy.exc import SQLAlchemyError

from models.database import db_config, get_db_session
from models.contact import Department, Contact, ContactTag
from services.wecom_client import wecom_client

logger = logging.getLogger(__name__)


class ContactSyncService:
    """通讯录同步服务"""
    
    def __init__(self):
        self.client = wecom_client
        self.sync_stats = {
            'departments_added': 0,
            'departments_updated': 0,
            'contacts_added': 0,
            'contacts_updated': 0,
            'errors': []
        }
    
    def sync_all(self) -> Dict:
        """同步所有通讯录数据"""
        self.sync_stats = {
            'departments_added': 0,
            'departments_updated': 0,
            'contacts_added': 0,
            'contacts_updated': 0,
            'errors': []
        }
        
        try:
            # 1. 同步部门
            self._sync_departments()
            
            # 2. 同步成员
            self._sync_contacts()
            
            logger.info(f"通讯录同步完成: {self.sync_stats}")
            return {'success': True, 'stats': self.sync_stats}
            
        except Exception as e:
            logger.error(f"通讯录同步失败: {str(e)}")
            self.sync_stats['errors'].append(str(e))
            return {'success': False, 'stats': self.sync_stats, 'error': str(e)}
    
    def _sync_departments(self):
        """同步部门数据"""
        try:
            # 从企业微信获取部门列表
            departments = self.client.get_department_list()
            
            session = db_config._session_factory()
            try:
                for dept_data in departments:
                    existing = session.query(Department).filter_by(
                        department_id=dept_data.get('id')
                    ).first()
                    
                    if existing:
                        # 更新现有部门
                        existing.name = dept_data.get('name', existing.name)
                        existing.parent_id = dept_data.get('parentid', 0)
                        existing.order = dept_data.get('order', 0)
                        existing.updated_at = datetime.now()
                        self.sync_stats['departments_updated'] += 1
                    else:
                        # 创建新部门
                        new_dept = Department(
                            department_id=dept_data.get('id'),
                            name=dept_data.get('name'),
                            parent_id=dept_data.get('parentid', 0),
                            order=dept_data.get('order', 0),
                            department_leader=dept_data.get('department_leader'),
                            extension=dept_data.get('extension')
                        )
                        session.add(new_dept)
                        self.sync_stats['departments_added'] += 1
                
                session.commit()
                logger.info(f"部门同步完成: 新增{self.sync_stats['departments_added']}, 更新{self.sync_stats['departments_updated']}")
                
            except Exception as e:
                session.rollback()
                raise e
            finally:
                session.close()
                
        except Exception as e:
            logger.error(f"部门同步失败: {str(e)}")
            self.sync_stats['errors'].append(f"部门同步失败: {str(e)}")
    
    def _sync_contacts(self):
        """同步成员数据"""
        try:
            # 获取所有部门
            with get_db_session() as session:
                departments = session.query(Department).all()
            
            session = db_config._session_factory()
            try:
                for dept in departments:
                    # 获取部门下的成员
                    users = self.client.get_department_users(dept.department_id)
                    
                    for user_data in users:
                        userid = user_data.get('userid')
                        
                        # 获取完整成员信息
                        full_user = self.client.get_user_detail(userid)
                        if not full_user:
                            continue
                        
                        existing = session.query(Contact).filter_by(
                            userid=userid
                        ).first()
                        
                        if existing:
                            # 更新现有成员
                            existing.name = full_user.get('name', existing.name)
                            existing.department_id = dept.id
                            existing.department_ids = full_user.get('department', [])
                            existing.position = full_user.get('position', '')
                            existing.mobile = full_user.get('mobile', '')
                            existing.email = full_user.get('email', '')
                            existing.weixinid = full_user.get('weixinid', '')
                            existing.avatar = full_user.get('avatar', '')
                            existing.thumb_avatar = full_user.get('thumb_avatar', '')
                            existing.telephone = full_user.get('telephone', '')
                            existing.is_leave = full_user.get('is_leave', False)
                            existing.activate_status = full_user.get('activate_status', 0)
                            existing.updated_at = datetime.now()
                            self.sync_stats['contacts_updated'] += 1
                        else:
                            # 创建新成员
                            new_contact = Contact(
                                userid=userid,
                                name=full_user.get('name'),
                                department_id=dept.id,
                                department_ids=full_user.get('department', []),
                                position=full_user.get('position'),
                                mobile=full_user.get('mobile'),
                                email=full_user.get('email'),
                                weixinid=full_user.get('weixinid'),
                                avatar=full_user.get('avatar'),
                                thumb_avatar=full_user.get('thumb_avatar'),
                                telephone=full_user.get('telephone'),
                                is_leave=full_user.get('is_leave', False),
                                activate_status=full_user.get('activate_status', 0),
                                extattr=full_user.get('extattr')
                            )
                            session.add(new_contact)
                            self.sync_stats['contacts_added'] += 1
                
                session.commit()
                logger.info(f"成员同步完成: 新增{self.sync_stats['contacts_added']}, 更新{self.sync_stats['contacts_updated']}")
                
            except Exception as e:
                session.rollback()
                raise e
            finally:
                session.close()
                
        except Exception as e:
            logger.error(f"成员同步失败: {str(e)}")
            self.sync_stats['errors'].append(f"成员同步失败: {str(e)}")
    
    def get_department_tree(self) -> List[Dict]:
        """获取部门树形结构"""
        with get_db_session() as session:
            departments = session.query(Department).order_by(Department.order).all()
            
            # 构建树形结构
            dept_dict = {d.department_id: d.to_dict() for d in departments}
            root_depts = []
            
            for dept in departments:
                dept_info = dept_dict[dept.department_id]
                dept_info['children'] = []
                
                if dept.parent_id == 0 or dept.parent_id not in dept_dict:
                    root_depts.append(dept_info)
                else:
                    parent = dept_dict.get(dept.parent_id)
                    if parent:
                        parent['children'].append(dept_info)
            
            return root_depts
    
    def get_contact_list(self, department_id: Optional[int] = None,
                         is_leave: Optional[bool] = None,
                         page: int = 1, page_size: int = 50) -> Dict:
        """获取成员列表"""
        with get_db_session() as session:
            query = session.query(Contact)
            
            if department_id:
                query = query.filter(Contact.department_id == department_id)
            
            if is_leave is not None:
                query = query.filter(Contact.is_leave == is_leave)
            
            total = query.count()
            contacts = query.offset((page - 1) * page_size).limit(page_size).all()
            
            return {
                'total': total,
                'page': page,
                'page_size': page_size,
                'data': [c.to_dict() for c in contacts]
            }


# 创建全局同步服务实例
contact_sync_service = ContactSyncService()
