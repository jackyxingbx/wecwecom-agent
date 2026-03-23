"""
统计报告生成器
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from sqlalchemy import func

from models.database import get_db_session
from models.contact import Contact, Department
from models.approval import Approval, ApprovalStatistics
from models.calendar import CalendarEvent
from notifications.notifier import notification_service

logger = logging.getLogger(__name__)


class ReportGenerator:
    """统计报告生成器"""
    
    def __init__(self):
        self.notifier = notification_service
    
    def generate_daily_report(self, send_notification: bool = True) -> Dict:
        """
        生成日报
        
        Args:
            send_notification: 是否发送通知
        
        Returns:
            报告内容
        """
        today = datetime.now().date()
        start_time = datetime.combine(today, datetime.min.time())
        end_time = datetime.combine(today, datetime.max.time())
        
        report = {
            'title': f'企业微信数据日报 - {today.strftime("%Y年%m月%d日")}',
            'date': today.isoformat(),
            'type': 'daily',
            'contacts': self._get_contact_stats(start_time, end_time),
            'approvals': self._get_approval_stats(start_time, end_time),
            'calendars': self._get_calendar_stats(start_time, end_time),
            'generated_at': datetime.now().isoformat()
        }
        
        # 发送通知
        if send_notification:
            self._send_report_notification(report)
        
        logger.info(f"日报生成完成: {report['title']}")
        return report
    
    def generate_weekly_report(self, send_notification: bool = True) -> Dict:
        """
        生成周报
        
        Args:
            send_notification: 是否发送通知
        
        Returns:
            报告内容
        """
        today = datetime.now().date()
        start_of_week = today - timedelta(days=today.weekday())
        end_time = datetime.combine(today, datetime.max.time())
        
        start_time = datetime.combine(start_of_week, datetime.min.time())
        
        report = {
            'title': f'企业微信数据周报 - {start_of_week.strftime("%Y年%m月%d日")} 至 {today.strftime("%Y年%m月%d日")}',
            'start_date': start_time.isoformat(),
            'end_date': end_time.isoformat(),
            'type': 'weekly',
            'contacts': self._get_contact_stats(start_time, end_time),
            'approvals': self._get_approval_stats(start_time, end_time),
            'calendars': self._get_calendar_stats(start_time, end_time),
            'generated_at': datetime.now().isoformat()
        }
        
        # 发送通知
        if send_notification:
            self._send_report_notification(report)
        
        logger.info(f"周报生成完成: {report['title']}")
        return report
    
    def generate_monthly_report(self, send_notification: bool = True) -> Dict:
        """
        生成月报
        
        Args:
            send_notification: 是否发送通知
        
        Returns:
            报告内容
        """
        today = datetime.now().date()
        start_of_month = today.replace(day=1)
        
        start_time = datetime.combine(start_of_month, datetime.min.time())
        end_time = datetime.combine(today, datetime.max.time())
        
        report = {
            'title': f'企业微信数据月报 - {today.strftime("%Y年%m月")}',
            'start_date': start_time.isoformat(),
            'end_date': end_time.isoformat(),
            'type': 'monthly',
            'contacts': self._get_contact_stats(start_time, end_time),
            'approvals': self._get_approval_stats(start_time, end_time),
            'calendars': self._get_calendar_stats(start_time, end_time),
            'generated_at': datetime.now().isoformat()
        }
        
        # 发送通知
        if send_notification:
            self._send_report_notification(report)
        
        logger.info(f"月报生成完成: {report['title']}")
        return report
    
    def _get_contact_stats(self, start_time: datetime, end_time: datetime) -> Dict:
        """获取通讯录统计数据"""
        with get_db_session() as session:
            # 期间新增成员
            new_contacts = session.query(func.count(Contact.id)).filter(
                Contact.created_at >= start_time,
                Contact.created_at <= end_time
            ).scalar()
            
            # 期间离职成员
            new_leaves = session.query(func.count(Contact.id)).filter(
                Contact.updated_at >= start_time,
                Contact.updated_at <= end_time,
                Contact.is_leave == True
            ).scalar()
            
            # 当前总人数
            total_contacts = session.query(func.count(Contact.id)).scalar()
            
            # 在职人数
            active_contacts = session.query(func.count(Contact.id)).filter(
                Contact.is_leave == False
            ).scalar()
            
            # 部门数量
            dept_count = session.query(func.count(Department.id)).scalar()
        
        return {
            'new_contacts': new_contacts or 0,
            'new_leaves': new_leaves or 0,
            'total_contacts': total_contacts or 0,
            'active_contacts': active_contacts or 0,
            'department_count': dept_count or 0
        }
    
    def _get_approval_stats(self, start_time: datetime, end_time: datetime) -> Dict:
        """获取审批统计数据"""
        with get_db_session() as session:
            # 申请总数
            total = session.query(func.count(Approval.id)).filter(
Approval.apply_time >= start_time,
                Approval.apply_time <= end_time
            ).scalar()
            
            # 通过数
            passed = session.query(func.count(Approval.id)).filter(
                Approval.apply_time >= start_time,
                Approval.apply_time <= end_time,
                Approval.status == 2
            ).scalar()
            
            # 拒绝数
            rejected = session.query(func.count(Approval.id)).filter(
                Approval.apply_time >= start_time,
                Approval.apply_time <= end_time,
                Approval.status == 3
            ).scalar()
            
            # 待审批数
            pending = session.query(func.count(Approval.id)).filter(
                Approval.apply_time >= start_time,
                Approval.apply_time <= end_time,
                Approval.status == 1
            ).scalar()
            
            # 平均处理时长
            avg_duration = session.query(func.avg(Approval.total_duration)).filter(
                Approval.apply_time >= start_time,
                Approval.apply_time <= end_time,
                Approval.total_duration.isnot(None)
            ).scalar()
            
            # 审批类型分布
            type_stats = session.query(
                Approval.template_name,
                func.count(Approval.id).label('count')
            ).filter(
                Approval.apply_time >= start_time,
                Approval.apply_time <= end_time
            ).group_by(Approval.template_name).all()
        
        return {
            'total': total or 0,
            'passed': passed or 0,
            'rejected': rejected or 0,
            'pending': pending or 0,
            'pass_rate': round((passed or 0) / max(total or 1, 1) * 100, 2),
            'avg_duration': int(avg_duration or 0),
            'type_distribution': [
                {'name': s[0] or '未知', 'count': s[1]}
                for s in type_stats
            ]
        }
    
    def _get_calendar_stats(self, start_time: datetime, end_time: datetime) -> Dict:
        """获取日程统计数据"""
        with get_db_session() as session:
            from sqlalchemy import text
            
            # 日程总数
            total = session.query(func.count(CalendarEvent.id)).filter(
                CalendarEvent.start_time >= start_time,
                CalendarEvent.start_time <= end_time
            ).scalar()
            
            # 会议数
            meetings = session.query(func.count(CalendarEvent.id)).filter(
                CalendarEvent.start_time >= start_time,
                CalendarEvent.start_time <= end_time,
                CalendarEvent.event_type == 'meeting'
            ).scalar()
            
            # 总时长
            total_duration = session.query(
                func.sum(
                    func.timestampdiff(
                        text('MINUTE'),
                        CalendarEvent.start_time,
                        CalendarEvent.end_time
                    )
                )
            ).filter(
                CalendarEvent.start_time >= start_time,
                CalendarEvent.start_time <= end_time
            ).scalar()
        
        return {
            'total': total or 0,
            'meetings': meetings or 0,
            'total_duration': int(total_duration or 0),
            'avg_duration': int((total_duration or 0) / max(total or 1, 1))
        }
    
    def _send_report_notification(self, report: Dict):
        """发送报告通知"""
        try:
            # 格式化Markdown消息
            content = self._format_report_markdown(report)
            
            # 通过Webhook发送
            self.notifier.send_webhook_text(content)
            
            logger.info("报告通知已发送")
            
        except Exception as e:
            logger.error(f"报告通知发送失败: {str(e)}")
    
    def _format_report_markdown(self, report: Dict) -> str:
        """格式化报告为Markdown"""
        lines = [
            f"### {report['title']}",
            "",
            "---",
            ""
        ]
        
        # 通讯录统计
        contacts = report.get('contacts', {})
        lines.extend([
            "#### 通讯录统计",
            f"- 新增成员: {contacts.get('new_contacts', 0)} 人",
            f"- 离职成员: {contacts.get('new_leaves', 0)} 人",
            f"- 在职总数: {contacts.get('active_contacts', 0)} 人",
            f"- 部门数量: {contacts.get('department_count', 0)} 个",
            ""
        ])
        
        # 审批统计
        approvals = report.get('approvals', {})
        lines.extend([
            "#### 审批统计",
            f"- 申请总数: {approvals.get('total', 0)}",
            f"- 已通过: {approvals.get('passed', 0)}",
            f"- 已拒绝: {approvals.get('rejected', 0)}",
            f"- 待审批: {approvals.get('pending', 0)}",
            f"- 通过率: {approvals.get('pass_rate', 0)}%",
            f"- 平均处理时长: {approvals.get('avg_duration', 0)} 分钟",
            ""
        ])
        
        # 日程统计
        calendars = report.get('calendars', {})
        lines.extend([
            "#### 日程统计",
            f"- 日程总数: {calendars.get('total', 0)}",
            f"- 会议数: {calendars.get('meetings', 0)}",
            f"- 总时长: {calendars.get('total_duration', 0)} 分钟",
            ""
        ])
        
        lines.append(f"> 生成时间: {report.get('generated_at', '')}")
        
        return '\n'.join(lines)


# 创建全局报告生成器实例
report_generator = ReportGenerator()
