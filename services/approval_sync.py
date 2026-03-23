"""
审批同步服务
"""
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from sqlalchemy import func

from models.database import db_config, get_db_session
from models.approval import ApprovalTemplate, Approval, ApprovalStatistics
from services.wecom_client import wecom_client

logger = logging.getLogger(__name__)


class ApprovalSyncService:
    """审批同步服务"""
    
    def __init__(self):
        self.client = wecom_client
        self.sync_stats = {
            'templates_added': 0,
            'templates_updated': 0,
            'approvals_added': 0,
            'approvals_updated': 0,
            'errors': []
        }
    
    def sync_templates(self) -> Dict:
        """同步审批模板"""
        try:
            templates = self.client.get_approval_template_list()
            
            session = db_config._session_factory()
            try:
                for template_data in templates:
                    template_id = template_data.get('template_id')
                    
                    # 获取模板详情
                    template_detail = self.client.get_approval_template(template_id)
                    
                    existing = session.query(ApprovalTemplate).filter_by(
                        template_id=template_id
                    ).first()
                    
                    if existing:
                        existing.template_name = template_data.get('template_name')
                        existing.template_type = template_data.get('template_type')
                        existing.icon = template_data.get('icon')
                        existing.style = template_data.get('style')
                        if template_detail:
                            existing.config = template_detail.get('template')
                            existing.attributes = template_detail.get('attributes')
                        self.sync_stats['templates_updated'] += 1
                    else:
                        new_template = ApprovalTemplate(
                            template_id=template_id,
                            template_name=template_data.get('template_name'),
                            template_type=template_data.get('template_type'),
                            icon=template_data.get('icon'),
                            style=template_data.get('style'),
                            config=template_detail.get('template') if template_detail else None,
                            attributes=template_detail.get('attributes') if template_detail else None
                        )
                        session.add(new_template)
                        self.sync_stats['templates_added'] += 1
                
                session.commit()
                logger.info(f"审批模板同步完成: 新增{self.sync_stats['templates_added']}, 更新{self.sync_stats['templates_updated']}")
                return {'success': True, 'stats': self.sync_stats}
                
            except Exception as e:
                session.rollback()
                raise e
            finally:
                session.close()
                
        except Exception as e:
            logger.error(f"审批模板同步失败: {str(e)}")
            self.sync_stats['errors'].append(str(e))
            return {'success': False, 'error': str(e)}
    
    def sync_approvals(self, days: int = 7) -> Dict:
        """同步审批数据"""
        self.sync_stats = {
            'templates_added': 0,
            'templates_updated': 0,
            'approvals_added': 0,
            'approvals_updated': 0,
            'errors': []
        }
        
        try:
            # 1. 先同步模板
            self.sync_templates()
            
            # 2. 计算时间范围
            end_time = int(time.time())
            start_time = int((datetime.now() - timedelta(days=days)).timestamp())
            
            # 3. 分页获取审批列表
            cursor = 0
            has_more = True
            
            while has_more:
                result = self.client.get_approval_list(start_time, end_time, cursor)
                
                if result.get('errcode') != 0:
                    logger.error(f"获取审批列表失败: {result}")
                    break
                
                approvals = result.get('list', [])
                has_more = result.get('has_more', False)
                cursor = result.get('next_cursor', cursor + 100)
                
                if not approvals:
                    continue
                
                # 处理每条审批
                for approval_data in approvals:
                    self._process_approval(approval_data)
                
                logger.info(f"已处理 {cursor} 条审批记录")
            
            return {'success': True, 'stats': self.sync_stats}
            
        except Exception as e:
            logger.error(f"审批数据同步失败: {str(e)}")
            self.sync_stats['errors'].append(str(e))
            return {'success': False, 'error': str(e), 'stats': self.sync_stats}
    
    def _process_approval(self, approval_data: Dict):
        """处理单条审批数据"""
        approval_id = approval_data.get('approval_id')
        
        try:
            # 获取审批详情
            detail = self.client.get_approval_detail(approval_id)
            
            session = db_config._session_factory()
            try:
                existing = session.query(Approval).filter_by(
                    approval_id=approval_id
                ).first()
                
                # 计算处理时长
                apply_time = datetime.fromtimestamp(
                    approval_data.get('apply_time', 0)
                ) if approval_data.get('apply_time') else None
                
                finish_time = datetime.fromtimestamp(
                    approval_data.get('finish_time', 0)
                ) if approval_data.get('finish_time') else None
                
                total_duration = None
                if apply_time and finish_time:
                    total_duration = int((finish_time - apply_time).total_seconds() / 60)
                
                if existing:
                    existing.status = approval_data.get('sp_status', 1)
                    existing.finish_time = finish_time
                    existing.approval_detail = detail
                    existing.sp_record = detail.get('sp_record')
                    existing.sp_node_status = detail.get('sp_node_status')
                    existing.comments = detail.get('comments')
                    existing.total_duration = total_duration
                    existing.updated_at = datetime.now()
                    self.sync_stats['approvals_updated'] += 1
                else:
                    new_approval = Approval(
                        approval_id=approval_id,
                        template_id=approval_data.get('template_id'),
                        template_name=approval_data.get('template_name'),
                        serial_no=approval_data.get('serial_no'),
                        proposer_userid=approval_data.get('applyer', {}).get('userid', ''),
                        proposer_name=approval_data.get('applyer', {}).get('name', ''),
                        proposer_department=approval_data.get('applyer', {}).get('part', ''),
                        status=approval_data.get('sp_status', 1),
                        apply_time=apply_time,
                        finish_time=finish_time,
                        approval_detail=detail,
                        sp_record=detail.get('sp_record'),
                        sp_node_status=detail.get('sp_node_status'),
                        comments=detail.get('comments'),
                        total_duration=total_duration
                    )
                    session.add(new_approval)
                    self.sync_stats['approvals_added'] += 1
                
                session.commit()
                
            except Exception as e:
                session.rollback()
                raise e
            finally:
                session.close()
                
        except Exception as e:
            logger.error(f"处理审批 {approval_id} 失败: {str(e)}")
            self.sync_stats['errors'].append(f"{approval_id}: {str(e)}")
    
    def get_statistics(self, start_date: datetime, end_date: datetime,
                       template_id: Optional[str] = None,
                       department: Optional[str] = None) -> Dict:
        """获取审批统计数据"""
        with get_db_session() as session:
            query = session.query(
                Approval.template_id,
                Approval.template_name,
                func.count(Approval.id).label('total_count'),
                func.sum(func.if_(Approval.status == 2, 1, 0)).label('passed_count'),
                func.sum(func.if_(Approval.status == 3, 1, 0)).label('rejected_count'),
                func.sum(func.if_(Approval.status == 4, 1, 0)).label('revoked_count'),
                func.avg(Approval.total_duration).label('avg_duration')
            ).filter(
                Approval.apply_time >= start_date,
                Approval.apply_time <= end_date
            )
            
            if template_id:
                query = query.filter(Approval.template_id == template_id)
            
            if department:
                query = query.filter(Approval.proposer_department.like(f'%{department}%'))
            
            results = query.group_by(
                Approval.template_id,
                Approval.template_name
            ).all()
            
            stats = []
            for r in results:
                stats.append({
                    'template_id': r.template_id,
                    'template_name': r.template_name,
                    'total_count': r.total_count or 0,
                    'passed_count': r.passed_count or 0,
                    'rejected_count': r.rejected_count or 0,
                    'revoked_count': r.revoked_count or 0,
                    'avg_duration': int(r.avg_duration or 0),
                    'pass_rate': round((r.passed_count or 0) / max(r.total_count or 1, 1) * 100, 2)
                })
            
            return {
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'statistics': stats
            }
    
    def get_approval_list(self, status: Optional[int] = None,
                          template_id: Optional[str] = None,
                          start_date: Optional[datetime] = None,
                          end_date: Optional[datetime] = None,
                          page: int = 1, page_size: int = 50) -> Dict:
        """获取审批列表"""
        with get_db_session() as session:
            query = session.query(Approval)
            
            if status is not None:
                query = query.filter(Approval.status == status)
            if template_id:
                query = query.filter(Approval.template_id == template_id)
            if start_date:
                query = query.filter(Approval.apply_time >= start_date)
            if end_date:
                query = query.filter(Approval.apply_time <= end_date)
            
            total = query.count()
            approvals = query.order_by(Approval.apply_time.desc())\
                .offset((page - 1) * page_size).limit(page_size).all()
            
            return {
                'total': total,
                'page': page,
                'page_size': page_size,
                'data': [a.to_dict() for a in approvals]
            }


# 创建全局同步服务实例
approval_sync_service = ApprovalSyncService()
