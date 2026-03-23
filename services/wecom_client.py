"""
企业微信API客户端服务
"""
import requests
import time
import yaml
import os
from typing import Dict, Any, Optional, List
from functools import wraps


class WeComClient:
    """企业微信API客户端"""
    
    # API基础URL
    BASE_URL = "https://qyapi.weixin.qq.com/cgi-bin"
    
    def __init__(self, config_path: Optional[str] = None):
        """初始化企业微信客户端"""
        if config_path is None:
            config_path = os.path.join(
                os.path.dirname(os.path.dirname(__file__)), 
                'config', 
                'config.yaml'
            )
        
        self._load_config(config_path)
        self._access_token = None
        self._token_expires_at = 0
    
    def _load_config(self, config_path: str):
        """加载配置"""
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        wecom_config = config.get('wecom', {})
        self.corp_id = wecom_config.get('corp_id', '')
        self.agent_id = wecom_config.get('agent_id', '')
        self.secret = wecom_config.get('secret', '')
        self.token = wecom_config.get('token', '')
        self.encoding_aes_key = wecom_config.get('encoding_aes_key', '')
    
    def _get_access_token(self) -> str:
        """获取Access Token"""
        # 检查缓存的token是否有效
        if self._access_token and time.time() < self._token_expires_at:
            return self._access_token
        
        url = f"{self.BASE_URL}/gettoken"
        params = {
            'corpid': self.corp_id,
            'corpsecret': self.secret
        }
        
        response = requests.get(url, params=params, timeout=30)
        result = response.json()
        
        if result.get('errcode', 0) == 0:
            self._access_token = result.get('access_token')
            # 设置过期时间，提前5分钟刷新
            expires_in = result.get('expires_in', 7200) - 300
            self._token_expires_at = time.time() + expires_in
            return self._access_token
        else:
            raise Exception(f"获取Access Token失败: {result}")
    
    def _request(self, method: str, path: str, data: Optional[Dict] = None, 
                 params: Optional[Dict] = None, retry: int = 3) -> Dict[str, Any]:
        """发送API请求"""
        url = f"{self.BASE_URL}{path}"
        
        for attempt in range(retry):
            try:
                # 确保有access_token
                access_token = self._get_access_token()
                
                if params is None:
                    params = {}
                params['access_token'] = access_token
                
                if method.upper() == 'GET':
                    response = requests.get(url, params=params, timeout=30)
                else:
                    response = requests.post(url, params=params, json=data, timeout=30)
                
                result = response.json()
                
                # 处理token过期的情况
                if result.get('errcode') == 40014:
                    # 清除缓存的token并重试
                    self._access_token = None
                    self._token_expires_at = 0
                    if attempt < retry - 1:
                        continue
                
                return result
                
            except requests.exceptions.RequestException as e:
                if attempt < retry - 1:
                    time.sleep(1 * (attempt + 1))
                    continue
                raise Exception(f"API请求失败: {str(e)}")
        
        return result if 'result' in locals() else {'errcode': -1, 'errmsg': '请求失败'}
    
    def get(self, path: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        """发送GET请求"""
        return self._request('GET', path, params=params)
    
    def post(self, path: str, data: Dict, params: Optional[Dict] = None) -> Dict[str, Any]:
        """发送POST请求"""
        return self._request('POST', path, data=data, params=params)
    
    # ==================== 通讯录相关API ====================
    
    def get_department_list(self, department_id: int = 1) -> List[Dict]:
        """获取部门列表"""
        result = self.get('/department/list', {'id': department_id})
        if result.get('errcode') == 0:
            return result.get('department', [])
        return []
    
    def get_department_users(self, department_id: int, fetch_child: bool = True) -> List[Dict]:
        """获取部门成员列表"""
        result = self.get('/user/simplelist', {
            'department_id': department_id,
            'fetch_child': 1 if fetch_child else 0
        })
        if result.get('errcode') == 0:
            return result.get('userlist', [])
        return []
    
    def get_user_detail(self, userid: str) -> Dict:
        """获取成员详细信息"""
        result = self.get('/user/get', {'userid': userid})
        if result.get('errcode') == 0:
            return result
        return {}
    
    def get_all_users(self) -> List[Dict]:
        """获取所有成员"""
        # 先获取所有部门
        departments = self.get_department_list()
        
        all_users = []
        for dept in departments:
            dept_id = dept.get('id')
            if dept_id:
                users = self.get_department_users(dept_id)
                all_users.extend(users)
        
        return all_users
    
    # ==================== 审批相关API ====================
    
    def get_approval_template_list(self) -> List[Dict]:
        """获取审批模板列表"""
        result = self.get('/approval/gettemplatelist')
        if result.get('errcode') == 0:
            return result.get('template_list', [])
        return []
    
    def get_approval_template(self, template_id: str) -> Dict:
        """获取审批模板详情"""
        result = self.post('/approval/gettemplate', {'template_id': template_id})
        if result.get('errcode') == 0:
            return result
        return {}
    
    def get_approval_list(self, start_time: int, end_time: int, 
                          cursor: int = 0, limit: int = 100) -> Dict:
        """获取审批申请列表"""
        result = self.post('/approval/list', {
            'starttime': start_time,
            'endtime': end_time,
            'cursor': cursor,
            'limit': limit
        })
        return result
    
    def get_approval_detail(self, approval_id: str) -> Dict:
        """获取审批详情"""
        result = self.post('/approval/getdetail', {'approval_id': approval_id})
        return result
    
    # ==================== 日程相关API ====================
    
    def get_calendar_list(self) -> List[Dict]:
        """获取日历列表"""
        result = self.post('/calendar/list', {'type': 'primary'})
        if result.get('errcode') == 0:
            return result.get('calendar_list', [])
        return []
    
    def get_calendar_event_list(self, calendar_id: str, 
                                 start_time: int, end_time: int) -> List[Dict]:
        """获取日历下的日程列表"""
        result = self.post('/calendar/list', {
            'calendar_id': calendar_id,
            'type': 'event',
            'start_time': start_time,
            'end_time': end_time
        })
        if result.get('errcode') == 0:
            return result.get('event_list', [])
        return []
    
    def add_calendar_event(self, calendar_id: str, event: Dict) -> Dict:
        """添加日程"""
        data = {
            'calendar_id': calendar_id,
            'event': event
        }
        return self.post('/calendar/add', data)
    
    # ==================== 消息推送API ====================
    
    def send_message(self, to_user: str, agent_id: Optional[str] = None,
                     msg_type: str = 'text', content: Any = None) -> Dict:
        """发送应用消息"""
        if agent_id is None:
            agent_id = self.agent_id
        
        data = {
            'touser': to_user,
            'msgtype': msg_type,
            'agentid': agent_id,
            msg_type: content
        }
        
        return self.post('/message/send', data)
    
    def send_text_message(self, to_user: str, content: str, 
                          agent_id: Optional[str] = None) -> Dict:
        """发送文本消息"""
        return self.send_message(to_user, agent_id, 'text', {'content': content})
    
    def send_markdown_message(self, to_user: str, content: str,
                              agent_id: Optional[str] = None) -> Dict:
        """发送Markdown消息"""
        return self.send_message(to_user, agent_id, 'markdown', {'content': content})
    
    def send_news_message(self, to_user: str, articles: List[Dict],
                           agent_id: Optional[str] = None) -> Dict:
        """发送图文消息"""
        return self.send_message(to_user, agent_id, 'news', {'articles': articles})
    
    # ==================== 群机器人Webhook ====================
    
    def send_webhook_message(self, webhook_url: str, msg_type: str = 'text',
                             content: Any = None, mentioned_list: Optional[List] = None) -> Dict:
        """发送群机器人消息"""
        data = {
            'msgtype': msg_type,
            msg_type: content
        }
        
        if mentioned_list:
            data['mentioned_list'] = mentioned_list
        
        try:
            response = requests.post(webhook_url, json=data, timeout=10)
            return response.json()
        except Exception as e:
            return {'errcode': -1, 'errmsg': str(e)}
    
    def send_webhook_text(self, webhook_url: str, content: str,
                          mentioned_list: Optional[List] = None) -> Dict:
        """发送群机器人文本消息"""
        return self.send_webhook_message(
            webhook_url, 'text', 
            {'content': content},
            mentioned_list
        )


# 创建全局客户端实例
wecom_client = WeComClient()
