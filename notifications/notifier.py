"""
通知服务
"""
import logging
from typing import List, Dict, Optional
import yaml
import os

from services.wecom_client import wecom_client

logger = logging.getLogger(__name__)


class NotificationService:
    """通知服务"""
    
    def __init__(self):
        self.client = wecom_client
        self._load_config()
    
    def _load_config(self):
        """加载通知配置"""
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            'config',
            'config.yaml'
        )
        
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        notification_config = config.get('notification', {})
        self.webhook_url = notification_config.get('wecom_webhook', '')
        self.email_config = notification_config.get('email', {})
    
    def send_wecom_message(self, to_user: str, content: str) -> Dict:
        """
        通过企业微信应用发送消息
        
        Args:
            to_user: 接收人UserID，多个用|分隔
            content: 消息内容
        
        Returns:
            发送结果
        """
        try:
            result = self.client.send_text_message(to_user, content)
            if result.get('errcode') == 0:
                logger.info(f"企业微信消息发送成功: {to_user}")
                return {'success': True, 'message': '发送成功'}
            else:
                logger.error(f"企业微信消息发送失败: {result}")
                return {'success': False, 'error': result.get('errmsg')}
        except Exception as e:
            logger.error(f"企业微信消息发送异常: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def send_wecom_markdown(self, to_user: str, content: str) -> Dict:
        """
        发送Markdown格式消息
        
        Args:
            to_user: 接收人UserID
            content: Markdown内容
        
        Returns:
            发送结果
        """
        try:
            result = self.client.send_markdown_message(to_user, content)
            if result.get('errcode') == 0:
                logger.info(f"Markdown消息发送成功: {to_user}")
                return {'success': True, 'message': '发送成功'}
            else:
                logger.error(f"Markdown消息发送失败: {result}")
                return {'success': False, 'error': result.get('errmsg')}
        except Exception as e:
            logger.error(f"Markdown消息发送异常: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def send_webhook_text(self, content: str, mentioned_list: Optional[List] = None) -> Dict:
        """
        通过群机器人Webhook发送文本消息
        
        Args:
            content: 消息内容
            mentioned_list: 需要@的用户列表
        
        Returns:
            发送结果
        """
        if not self.webhook_url:
            logger.warning("未配置企业微信Webhook URL")
            return {'success': False, 'error': '未配置Webhook URL'}
        
        try:
            result = self.client.send_webhook_text(
                self.webhook_url, content, mentioned_list
            )
            if result.get('errcode') == 0:
                logger.info("Webhook文本消息发送成功")
                return {'success': True, 'message': '发送成功'}
            else:
                logger.error(f"Webhook消息发送失败: {result}")
                return {'success': False, 'error': result.get('errmsg')}
        except Exception as e:
            logger.error(f"Webhook消息发送异常: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def send_webhook_news(self, articles: List[Dict]) -> Dict:
        """
        通过群机器人发送图文消息
        
        Args:
            articles: 图文文章列表
        
        Returns:
            发送结果
        """
        if not self.webhook_url:
            logger.warning("未配置企业微信Webhook URL")
            return {'success': False, 'error': '未配置Webhook URL'}
        
        try:
            result = self.client.send_webhook_message(
                self.webhook_url, 'news', {'articles': articles}
            )
            if result.get('errcode') == 0:
                logger.info("Webhook图文消息发送成功")
                return {'success': True, 'message': '发送成功'}
            else:
                logger.error(f"Webhook消息发送失败: {result}")
                return {'success': False, 'error': result.get('errmsg')}
        except Exception as e:
            logger.error(f"Webhook消息发送异常: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def send_email(self, to_addr: str, subject: str, content: str,
                   html: bool = False) -> Dict:
        """
        发送邮件
        
        Args:
            to_addr: 收件人地址
            subject: 邮件主题
            content: 邮件内容
            html: 是否为HTML格式
        
        Returns:
            发送结果
        """
        if not self.email_config.get('enabled'):
            logger.warning("邮件通知未启用")
            return {'success': False, 'error': '邮件通知未启用'}
        
        try:
            import yagmail
            
            yag = yagmail.SMTP(
                self.email_config.get('username'),
                self.email_config.get('password'),
                self.email_config.get('smtp_host'),
                self.email_config.get('smtp_port')
            )
            
            if html:
                yag.send(to_addr, subject, content)
            else:
                yag.send(to_addr, subject, content)
            
            yag.close()
            
            logger.info(f"邮件发送成功: {to_addr}")
            return {'success': True,'message': '发送成功'}
            
        except Exception as e:
            logger.error(f"邮件发送异常: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def send_notification(self, message: str, notification_type: str = 'wecom',
                          to_user: Optional[str] = None,
                          mentioned_list: Optional[List] = None) -> Dict:
        """
        统一通知接口
        
        Args:
            message: 消息内容
            notification_type: 通知类型: wecom/webhook/email/all
            to_user: 企业微信UserID（用于应用消息）
            mentioned_list: @用户列表（用于Webhook）
        
        Returns:
            发送结果
        """
        results = {}
        
        if notification_type in ['wecom', 'all']:
            if to_user:
                results['wecom'] = self.send_wecom_message(to_user, message)
        
        if notification_type in ['webhook', 'all']:
            results['webhook'] = self.send_webhook_text(message, mentioned_list)
        
        if notification_type in ['email', 'all']:
            results['email'] = self.send_email(
                self.email_config.get('default_to', ''),
                '企业微信代开发应用通知',
                message
            )
        
        return results


# 创建全局通知服务实例
notification_service = NotificationService()
