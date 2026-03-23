"""
企业微信扫码登录API
"""
from flask import Blueprint, request, jsonify, redirect, session, make_response
from datetime import datetime
import logging
import requests
import urllib.parse
import threading
import time

from utils.config import config
from utils.logger import get_logger

logger = get_logger('login_api')

login_bp = Blueprint('login', __name__, url_prefix='/api/login')

# 设置蓝图级别的secret_key
login_bp.secret_key = config.get('app.secret_key', 'wecom-agent-secret-key-2024')

# 回调日志存储
_callback_logs = []
_callback_logs_lock = threading.Lock()
_log_id_counter = 0

def add_callback_log(message, log_type='info'):
    """添加回调日志"""
    global _log_id_counter
    with _callback_logs_lock:
        _callback_logs.append({
            'id': _log_id_counter,
            'time': datetime.now().strftime('%H:%M:%S'),
            'message': message,
            'type': log_type,
            'timestamp': time.time()
        })
        _log_id_counter += 1
        # 只保留最近100条
        if len(_callback_logs) > 100:
            _callback_logs = _callback_logs[-100:]


# 回调日志查询API
@login_bp.route('/callback_logs', methods=['GET'])
def get_callback_logs():
    """获取回调日志"""
    with _callback_logs_lock:
        logs = list(reversed(_callback_logs))[-20:]  # 返回最新的20条，倒序
    return jsonify({
        'code': 0,
        'message': 'success',
        'data': logs
    })


# 企业微信管理端回调路由（根路径）
@login_bp.route('/we_com_mgm_callback', methods=['GET'], endpoint='we_com_mgm_callback')
def we_com_mgm_callback():
    """
    企业微信管理端扫码登录回调（根路径版本）
    """
    try:
        code = request.args.get('code')
        state = request.args.get('state')
        
        logger.info(f"收到管理端扫码登录回调: code={code}, state={state}")
        
        if not code:
            return jsonify({
                'code': 1,
                'message': '缺少授权码'
            }), 400
        
        # 使用授权码获取用户访问权限
        user_info = get_user_info_by_code(code)
        
        if user_info:
            # 保存用户信息到session
            session['user'] = user_info
            session['login_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            session.permanent = True
            
            logger.info(f"用户登录成功: {user_info.get('name')} ({user_info.get('userid')})")
            
            # 重定向到成功页面
            return redirect('/success')
        else:
            return jsonify({
                'code': 1,
                'message': '获取用户信息失败'
            }), 400
            
    except Exception as e:
        logger.error(f"管理端扫码登录回调处理失败: {str(e)}")
        return jsonify({
            'code': 1,
            'message': f'处理失败: {str(e)}'
        }), 500


@login_bp.route('/wxqrcode', methods=['GET'])
def get_qrcode_url():
    """
    获取企业微信扫码登录二维码URL
    """
    try:
        corp_id = config.get('wecom.corp_id')
        redirect_uri = config.get('wecom.oauth_callback_url', 'https://langyuekeji.com/api/login/wxcallback')
        
        # URL编码回调地址
        encoded_redirect_uri = urllib.parse.quote(redirect_uri, safe='')
        
        # 企业微信OAuth2授权链接
        qrcode_url = (
            f"https://open.work.weixin.qq.com/wwopen/sso/qrConnect?"
            f"appid={corp_id}"
            f"&agentid={config.get('wecom.agent_id')}"
            f"&redirect_uri={encoded_redirect_uri}"
            f"&state=wecom_login"
        )
        
        logger.info(f"生成扫码登录二维码URL: {qrcode_url}")
        
        return jsonify({
            'code': 0,
            'message': 'success',
            'data': {
                'qrcode_url': qrcode_url,
                'corp_id': corp_id,
                'redirect_uri': redirect_uri
            }
        })
        
    except Exception as e:
        logger.error(f"获取二维码URL失败: {str(e)}")
        return jsonify({
            'code': 1,
            'message': f'获取失败: {str(e)}'
        }), 500


@login_bp.route('/wxcallback', methods=['GET'])
def wx_callback():
    """
    企业微信扫码登录回调
    获取授权码后换取用户信息
    """
    try:
        code = request.args.get('code')
        state = request.args.get('state')
        
        logger.info(f"收到扫码登录回调: code={code}, state={state}")
        
        if not code:
            return jsonify({
                'code': 1,
                'message': '缺少授权码'
            }), 400
        
        # 使用授权码获取用户访问权限
        user_info = get_user_info_by_code(code)
        
        if user_info:
            # 保存用户信息到session
            session['user'] = user_info
            session['login_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            session.permanent = True
            
            logger.info(f"用户登录成功: {user_info.get('name')} ({user_info.get('userid')})")
            
            # 返回JSON格式（用于前端AJAX调用）
            return jsonify({
                'code': 0,
                'message': '登录成功',
                'data': user_info
            })
        else:
            return jsonify({
                'code': 1,
                'message': '获取用户信息失败'
            }), 400
            
    except Exception as e:
        logger.error(f"扫码登录回调处理失败: {str(e)}")
        return jsonify({
            'code': 1,
            'message': f'处理失败: {str(e)}'
        }), 500


@login_bp.route('/logout', methods=['GET', 'POST'])
def logout():
    """
    退出登录
    """
    user_name = session.get('user', {}).get('name', '未知用户')
    session.clear()
    logger.info(f"用户退出登录: {user_name}")
    return redirect('/login')


@login_bp.route('/check', methods=['GET'])
def check_login():
    """
    检查登录状态
    """
    user = session.get('user')
    if user:
        return jsonify({
            'code': 0,
            'message': '已登录',
            'data': {
                'logged_in': True,
                'user': user,
                'login_time': session.get('login_time')
            }
        })
    else:
        return jsonify({
            'code': 1,
            'message': '未登录',
            'data': {
                'logged_in': False
            }
        })


def get_user_info_by_code(code):
    """
    使用授权码获取用户信息
    """
    try:
        # 获取access_token
        access_token = get_access_token()
        if not access_token:
            return None
        
        # 调用企业微信API获取用户信息
        url = f"https://qyapi.weixin.qq.com/cgi-bin/user/getuserinfo"
        params = {
            'access_token': access_token,
            'code': code
        }
        
        response = requests.get(url, params=params, timeout=10)
        result = response.json()
        
        logger.info(f"获取用户信息结果: {result}")
        
        if result.get('errcode') == 0:
            user_id = result.get('UserId')
            
            if user_id:
                # 获取完整用户详情
                user_detail = get_user_detail(user_id, access_token)
                return user_detail
            else:
                # 可能是外部联系人
                return {
                    'userid': result.get('OpenId', ''),
                    'usertype': 'external',
                    'message': '外部联系人'
                }
        
        logger.error(f"获取用户信息失败: {result}")
        return None
        
    except Exception as e:
        logger.error(f"获取用户信息异常: {str(e)}")
        return None


def get_user_detail(user_id, access_token=None):
    """
    获取用户详情
    """
    try:
        if not access_token:
            access_token = get_access_token()
            if not access_token:
                return None
        
        url = f"https://qyapi.weixin.qq.com/cgi-bin/user/get"
        params = {
            'access_token': access_token,
            'userid': user_id
        }
        
        response = requests.get(url, params=params, timeout=10)
        result = response.json()
        
        if result.get('errcode') == 0:
            return {
                'userid': result.get('userid'),
                'name': result.get('name', ''),
                'department': result.get('department', []),
                'position': result.get('position', ''),
                'mobile': result.get('mobile', ''),
                'email': result.get('email', ''),
                'avatar': result.get('avatar', ''),
                'thumb_avatar': result.get('thumb_avatar', ''),
                'usertype': 'internal'
            }
        
        return {'userid': user_id, 'name': user_id}
        
    except Exception as e:
        logger.error(f"获取用户详情异常: {str(e)}")
        return {'userid': user_id}


def get_access_token():
    """
    获取应用访问令牌
    """
    try:
        corp_id = config.get('wecom.corp_id')
        secret = config.get('wecom.secret')
        
        url = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken"
        params = {
            'corpid': corp_id,
            'corpsecret': secret
        }
        
        response = requests.get(url, params=params, timeout=10)
        result = response.json()
        
        if result.get('errcode') == 0:
            return result.get('access_token')
        
        logger.error(f"获取access_token失败: {result}")
        return None
        
    except Exception as e:
        logger.error(f"获取access_token异常: {str(e)}")
        return None


@login_bp.route('/test', methods=['GET'])
def test_login():
    """
    测试登录页面（直接返回HTML）
    """
    html = """
    <!DOCTYPE html>
    <html lang="zh-CN">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>企业微信扫码登录</title>
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                display: flex;
                align-items: center;
                justify-content: center;
            }
            .login-container {
                background: white;
                border-radius: 20px;
                box-shadow: 0 20px 60px rgba(0,0,0,0.3);
                padding: 40px;
                text-align: center;
                max-width: 400px;
                width: 90%;
            }
            h1 {
                color: #333;
                margin-bottom: 10px;
                font-size: 24px;
            }
            .subtitle {
                color: #666;
                margin-bottom: 30px;
                font-size: 14px;
            }
            .qrcode-container {
                position: relative;
                width: 200px;
                height: 200px;
                margin: 0 auto 20px;
                border: 1px solid #eee;
                border-radius: 10px;
                overflow: hidden;
            }
            .qrcode-container iframe {
                width: 100%;
                height: 100%;
                border: none;
            }
            .qrcode-loading {
                position: absolute;
                top: 50%;
                left: 50%;
                transform: translate(-50%, -50%);
                color: #666;
            }
            .spinner {
                border: 3px solid #f3f3f3;
                border-top: 3px solid #07c160;
                border-radius: 50%;
                width: 30px;
                height: 30px;
                animation: spin 1s linear infinite;
                margin: 0 auto 10px;
            }
            @keyframes spin {
                0% { transform: rotate(0deg); }
                100% { transform: rotate(360deg); }
            }
            .tips {
                color: #999;
                font-size: 12px;
                line-height: 1.6;
            }
            .result {
                margin-top: 20px;
                padding: 20px;
                background: #f5f5f5;
                border-radius: 10px;
                display: none;
            }
            .result.show { display: block; }
            .result.success { background: #e8f5e9; }
            .result.error { background: #ffebee; }
            .user-info {
                text-align: left;
            }
            .user-info .avatar {
                width: 60px;
                height: 60px;
                border-radius: 50%;
                margin: 0 auto 15px;
                display: block;
            }
            .user-info .name {
                font-size: 18px;
                font-weight: bold;
                color: #333;
                margin-bottom: 10px;
            }
            .user-info .detail {
                font-size: 14px;
                color: #666;
                margin: 5px 0;
            }
            .refresh-btn {
                margin-top: 20px;
                padding: 10px 30px;
                background: #07c160;
                color: white;
                border: none;
                border-radius: 25px;
                cursor: pointer;
                font-size: 14px;
            }
            .refresh-btn:hover { background: #06ad56; }
        </style>
    </head>
    <body>
        <div class="login-container">
            <h1>企业微信扫码登录</h1>
            <p class="subtitle">使用企业微信扫码授权登录系统</p>
            
            <div class="qrcode-container" id="qrcodeContainer">
                <div class="qrcode-loading">
                    <div class="spinner"></div>
                    <span>加载中...</span>
                </div>
            </div>
            
            <p class="tips">
                请使用企业微信扫描上方二维码<br>
                完成授权后即可登录
            </p>
            
            <div class="result" id="result"></div>
            
            <button class="refresh-btn" onclick="location.reload()">刷新二维码</button>
        </div>
        
        <script>
            // 获取二维码URL
            fetch('/api/login/wxqrcode')
                .then(r => r.json())
                .then(data => {
                    if (data.code === 0) {
                        const container = document.getElementById('qrcodeContainer');
                        container.innerHTML = '<iframe src="' + data.data.qrcode_url + '" scrolling="no"></iframe>';
                    } else {
                        document.getElementById('qrcodeContainer').innerHTML = '<p style="padding:20px;color:red;">加载失败</p>';
                    }
                })
                .catch(e => {
                    document.getElementById('qrcodeContainer').innerHTML = '<p style="padding:20px;color:red;">网络错误</p>';
                });
        </script>
    </body>
    </html>
    """
    return html
