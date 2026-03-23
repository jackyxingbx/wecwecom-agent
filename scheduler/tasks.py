"""
定时任务调度器
"""
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime, timedelta

from services.contact_sync import contact_sync_service
from services.approval_sync import approval_sync_service
from services.calendar_sync import calendar_sync_service
from notifications.report_generator import ReportGenerator
from utils.config import config

logger = logging.getLogger(__name__)


class TaskScheduler:
    """定时任务调度器"""
    
    _instance = None
    _scheduler = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._scheduler is None:
            self._scheduler = BackgroundScheduler(timezone='Asia/Shanghai')
            self._setup_jobs()
    
    def _setup_jobs(self):
        """设置定时任务"""
        sync_config = config.sync
        
        # 通讯录同步任务
        contact_interval = sync_config.get('contact_sync_interval', 60)
        self._scheduler.add_job(
            func=self._sync_contacts,
            trigger=IntervalTrigger(minutes=contact_interval),
            id='sync_contacts',
            name='通讯录同步',
            replace_existing=True
        )
        
        # 审批同步任务
        approval_interval = sync_config.get('approval_sync_interval', 30)
        self._scheduler.add_job(
            func=self._sync_approvals,
            trigger=IntervalTrigger(minutes=approval_interval),
            id='sync_approvals',
            name='审批同步',
            replace_existing=True
        )
        
        # 日程同步任务
        calendar_interval = sync_config.get('calendar_sync_interval', 15)
        self._scheduler.add_job(
            func=self._sync_calendars,
            trigger=IntervalTrigger(minutes=calendar_interval),
            id='sync_calendars',
            name='日程同步',
            replace_existing=True
        )
        
        # 每日统计报告生成任务
        self._scheduler.add_job(
            func=self._generate_daily_report,
            trigger=CronTrigger(hour=9, minute=0),
            id='daily_report',
            name='每日统计报告',
            replace_existing=True
        )
        
        # 每周统计报告生成任务
        self._scheduler.add_job(
            func=self._generate_weekly_report,
            trigger=CronTrigger(day_of_week='mon', hour=9, minute=30),
            id='weekly_report',
            name='每周统计报告',
            replace_existing=True
        )
        
        # 月度统计报告生成任务
        self._scheduler.add_job(
            func=self._generate_monthly_report,
            trigger=CronTrigger(day=1, hour=10, minute=0),
            id='monthly_report',
            name='月度统计报告',
            replace_existing=True
        )
        
        logger.info("定时任务配置完成")
    
    def _sync_contacts(self):
        """通讯录同步任务"""
        try:
            logger.info("开始执行通讯录同步任务...")
            result = contact_sync_service.sync_all()
            if result.get('success'):
                logger.info(f"通讯录同步成功: {result.get('stats')}")
            else:
                logger.error(f"通讯录同步失败: {result.get('error')}")
        except Exception as e:
            logger.error(f"通讯录同步任务异常: {str(e)}")
    
    def _sync_approvals(self):
        """审批同步任务"""
        try:
            logger.info("开始执行审批同步任务...")
            result = approval_sync_service.sync_approvals(days=7)
            if result.get('success'):
                logger.info(f"审批同步成功: {result.get('stats')}")
            else:
                logger.error(f"审批同步失败: {result.get('error')}")
        except Exception as e:
            logger.error(f"审批同步任务异常: {str(e)}")
    
    def _sync_calendars(self):
        """日程同步任务"""
        try:
            logger.info("开始执行日程同步任务...")
            result = calendar_sync_service.sync_all(days=7)
            if result.get('success'):
                logger.info(f"日程同步成功: {result.get('stats')}")
            else:
                logger.error(f"日程同步失败: {result.get('error')}")
        except Exception as e:
            logger.error(f"日程同步任务异常: {str(e)}")
    
    def _generate_daily_report(self):
        """生成日报"""
        try:
            logger.info("开始生成日报...")
            report_gen = ReportGenerator()
            report_gen.generate_daily_report()
            logger.info("日报生成完成")
        except Exception as e:
            logger.error(f"日报生成失败: {str(e)}")
    
    def _generate_weekly_report(self):
        """生成周报"""
        try:
            logger.info("开始生成周报...")
            report_gen = ReportGenerator()
            report_gen.generate_weekly_report()
            logger.info("周报生成完成")
        except Exception as e:
            logger.error(f"周报生成失败: {str(e)}")
    
    def _generate_monthly_report(self):
        """生成月报"""
        try:
            logger.info("开始生成月报...")
            report_gen = ReportGenerator()
            report_gen.generate_monthly_report()
            logger.info("月报生成完成")
        except Exception as e:
            logger.error(f"月报生成失败: {str(e)}")
    
    def start(self):
        """启动调度器"""
        if not self._scheduler.running:
            self._scheduler.start()
            logger.info("定时任务调度器已启动")
    
    def stop(self):
        """停止调度器"""
        if self._scheduler.running:
            self._scheduler.shutdown()
            logger.info("定时任务调度器已停止")
    
    def pause(self, job_id: str):
        """暂停任务"""
        self._scheduler.pause_job(job_id)
        logger.info(f"任务 {job_id} 已暂停")
    
    def resume(self, job_id: str):
        """恢复任务"""
        self._scheduler.resume_job(job_id)
        logger.info(f"任务 {job_id} 已恢复")
    
    def run_job(self, job_id: str):
        """手动执行任务"""
        job = self._scheduler.get_job(job_id)
        if job:
            job.func()
            logger.info(f"任务 {job_id} 已手动执行")
        else:
            logger.warning(f"任务 {job_id} 不存在")
    
    def get_jobs(self):
        """获取所有任务"""
        jobs = self._scheduler.get_jobs()
        return [{
            'id': job.id,
            'name': job.name,
            'next_run': job.next_run_time.isoformat() if job.next_run_time else None,
            'trigger': str(job.trigger)
        } for job in jobs]


# 全局调度器实例
task_scheduler = TaskScheduler()
