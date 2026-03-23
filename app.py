"""
企业微信代开发应用 - 主程序入口
"""
import os
import sys
import argparse
import logging
from datetime import datetime
from flask import Flask, jsonify, render_template, redirect, session, make_response
from flask_cors import CORS

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.config import config
from utils.logger import setup_logger
from models.database import db_config
from scheduler.tasks import task_scheduler

# 设置Flask密钥用于session
SECRET_KEY = config.get('app.secret_key', 'wecom-agent-secret-key-2024')

# 设置日志
logger = setup_logger(
    name='wecom_agent',
    log_file=config.get('logging.file', 'logs/wecom_agent.log'),
    level=getattr(logging, config.get('logging.level', 'INFO'))
)


import os

def create_app():
    """创建Flask应用"""
    app = Flask(__name__, static_folder='static', static_url_path='/static')
    
    # 配置
    app.config['SECRET_KEY'] = SECRET_KEY
    app.config['SESSION_TYPE'] = 'filesystem'
    app.config['PERMANENT_SESSION_LIFETIME'] = 86400 * 7  # 7天
    
    # 启用CORS
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    
    # 登录页面
    @app.route('/login')
    def login_page():
        """登录页面"""
        # 如果已登录，直接跳转
        if session.get('user'):
            return redirect('/success')
        return render_template('login.html')
    
    # 登录成功页面
    @app.route('/success')
    def success_page():
        """登录成功页面"""
        user = session.get('user')
        if not user:
            return redirect('/login')
        return render_template('success.html', 
                               user=user, 
                               login_time=session.get('login_time', datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    
    # 主页
    @app.route('/')
    def index():
        """主页"""
        user = session.get('user')
        if not user:
            return redirect('/login')
        return f'''
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>企业微信应用</title>
            <style>
                body {{ 
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    min-height: 100vh;
                    margin: 0;
                    display: flex;
                    flex-direction: column;
                    align-items: center;
                    justify-content: center;
                    color: white;
                }}
                .container {{ text-align: center; padding: 40px; }}
                h1 {{ font-size: 36px; margin-bottom: 20px; }}
                .welcome {{ font-size: 20px; margin-bottom: 30px; opacity: 0.9; }}
                .user-card {{
                    background: rgba(255,255,255,0.15);
                    backdrop-filter: blur(10px);
                    border-radius: 20px;
                    padding: 30px 50px;
                    margin-bottom: 30px;
                    display: inline-block;
                }}
                .user-name {{ font-size: 28px; font-weight: 600; margin-bottom: 10px; }}
                .user-info {{ font-size: 14px; opacity: 0.8; }}
                .links {{ display: flex; gap: 20px; justify-content: center; flex-wrap: wrap; }}
                .link {{
                    padding: 12px 30px;
                    background: rgba(255,255,255,0.2);
                    border-radius: 50px;
                    color: white;
                    text-decoration: none;
                    transition: all 0.3s;
                }}
                .link:hover {{ background: rgba(255,255,255,0.3); transform: translateY(-2px); }}
                .logout {{ margin-top: 40px; color: rgba(255,255,255,0.6); text-decoration: none; }}
                .logout:hover {{ color: white; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>欢迎使用企业微信应用</h1>
                <p class="welcome">您已成功登录</p>
                <div class="user-card">
                    <div class="user-name">{user.get('name', '未知用户')}</div>
                    <div class="user-info">用户ID: {user.get('userid', 'N/A')} | 职位: {user.get('position', 'N/A')}</div>
                </div>
                <div class="links">
                    <a href="/api/status" class="link">API状态</a>
                    <a href="/login" class="link">重新登录</a>
                </div>
                <div style="margin-top: 40px;">
                    <a href="/api/login/logout" class="logout">退出登录</a>
                </div>
            </div>
        </body>
        </html>
        '''
    
    # 注册蓝图
    from api.contacts import contacts_bp
    from api.approvals import approvals_bp
    from api.calendars import calendars_bp
    from api.webhook import webhook_bp
    from api.login import login_bp
    
    app.register_blueprint(contacts_bp)
    app.register_blueprint(approvals_bp)
    app.register_blueprint(calendars_bp)
    app.register_blueprint(webhook_bp)
    app.register_blueprint(login_bp)
    
    # 企业微信域名验证文件
    @app.route('/WW_verify_yurKaZFN34Ceasfu.txt')
    def wecom_verification():
        """企业微信域名验证文件"""
        response = make_response('yurKaZFN34Ceasfu')
        response.headers['Content-Type'] = 'text/plain'
        return response
    
    # 企业微信域名验证文件 - 备用路由
    @app.route('/WW_verify_<content>.txt')
    def wecom_verification_backup(content):
        """企业微信域名验证文件"""
        response = make_response(content)
        response.headers['Content-Type'] = 'text/plain'
        return response
    
    # 企业微信管理端回调路由（根路径）
    @app.route('/we_com_mgm_callback')
    def we_com_mgm_callback():
        """
        企业微信回调接口（支持消息回调验证和扫码登录回调）
        """
        from flask import request, redirect
        import hashlib
        import base64
        import struct
        from Crypto.Cipher import AES
        from api.login import add_callback_log
        
        msg_signature = request.args.get('msg_signature', '')
        timestamp = request.args.get('timestamp', '')
        nonce = request.args.get('nonce', '')
        echostr = request.args.get('echostr', '')
        code = request.args.get('code', '')
        state = request.args.get('state', '')
        
        # 情况1：消息回调验证（GET请求带echostr）
        if echostr and msg_signature:
            add_callback_log(f"收到消息回调验证请求", 'info')
            add_callback_log(f"参数: msg_signature={msg_signature[:20]}..., timestamp={timestamp}, nonce={nonce}", 'info')
            logger.info(f"收到消息回调验证请求: msg_signature={msg_signature}, timestamp={timestamp}, nonce={nonce}")
            
            token = config.get('wecom.token')
            encoding_aes_key = config.get('wecom.encoding_aes_key')
            
            # 验证签名
            def verify_signature(token, timestamp, nonce, encrypt_str):
                sort_list = sorted([token, timestamp, nonce, encrypt_str])
                sha1 = hashlib.sha1(''.join(sort_list).encode()).hexdigest()
                return sha1
            
            # 解密echostr
            def decrypt_echostr(encrypt_str, encoding_aes_key):
                try:
                    AES_KEY = base64.b64decode(encoding_aes_key + '=')
                    encrypted_data = base64.b64decode(encrypt_str)
                    
                    # AES-CBC解密
                    iv = AES_KEY[:16]
                    cipher = AES.new(AES_KEY, AES.MODE_CBC, iv)
                    decrypted = cipher.decrypt(encrypted_data)
                    
                    # 去除PKCS7填充
                    pad_len = decrypted[-1]
                    if pad_len > 16:
                        return None
                    decrypted = decrypted[:-pad_len]
                    
                    # 解析内容: random(16) + msg_len(4) + msg + corpid
                    msg_len = struct.unpack('>I', decrypted[16:20])[0]
                    msg = decrypted[20:20+msg_len]
                    return msg.decode('utf-8')
                except Exception as e:
                    logger.error(f"解密失败: {str(e)}")
                    add_callback_log(f"解密失败: {str(e)}", 'error')
                    return None
            
            # 生成签名并验证
            decrypted_str = decrypt_echostr(echostr, encoding_aes_key)
            if not decrypted_str:
                add_callback_log("解密失败，返回错误", 'error')
                return "解密失败", 400
            
            expected_sig = verify_signature(token, timestamp, nonce, decrypted_str)
            if expected_sig != msg_signature:
                logger.error(f"签名验证失败: expected={expected_sig}, got={msg_signature}")
                add_callback_log(f"签名验证失败", 'error')
                return "签名验证失败", 400
            
            add_callback_log("消息回调验证成功！", 'success')
            logger.info("消息回调验证成功")
            return decrypted_str
        
        # 情况2：扫码登录回调（带code）
        if code:
            add_callback_log(f"收到扫码登录回调: code={code[:20]}...", 'info')
            logger.info(f"收到扫码登录回调: code={code}, state={state}")
            
            from api.login import get_user_info_by_code
            
            user_info = get_user_info_by_code(code)
            
            if user_info:
                session['user'] = user_info
                session['login_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                session.permanent = True
                
                add_callback_log(f"用户登录成功: {user_info.get('name')}", 'success')
                logger.info(f"用户登录成功: {user_info.get('name')} ({user_info.get('userid')})")
                return redirect('/success')
            else:
                add_callback_log("获取用户信息失败", 'error')
                return "获取用户信息失败", 400
        
        # 情况3：其他请求
        add_callback_log(f"收到未知请求: {str(request.args)[:100]}", 'warning')
        logger.warning(f"收到未知回调请求: {request.args}")
        return "OK"
    
    # 健康检查接口
    @app.route('/health', methods=['GET'])
    def health_check():
        return jsonify({
            'status': 'healthy',
            'service': 'wecom-agent',
            'version': config.get('app.version', '1.0.0')
        })
    
    # API状态接口
    @app.route('/api/status', methods=['GET'])
    def api_status():
        jobs = task_scheduler.get_jobs()
        return jsonify({
            'code': 0,
            'message': 'success',
            'data': {
                'app': {
                    'name': config.get('app.name'),
                    'version': config.get('app.version'),
                    'debug': config.get('app.debug')
                },
                'scheduler': {
                    'running': task_scheduler._scheduler.running,
                    'jobs': jobs
                },
                'database': {
                    'connected': _check_database_connection()
                }
            }
        })
    
    # 手动触发任务接口
    @app.route('/api/tasks/<job_id>/run', methods=['POST'])
    def run_task(job_id):
        try:
            task_scheduler.run_job(job_id)
            return jsonify({
                'code': 0,
                'message': f'任务 {job_id} 已执行'
            })
        except Exception as e:
            return jsonify({
                'code': 1,
                'message': f'执行失败: {str(e)}'
            }), 500
    
    # 报告生成接口
    @app.route('/api/reports/daily', methods=['POST'])
    def generate_daily_report():
        try:
            from notifications.report_generator import report_generator
            report = report_generator.generate_daily_report()
            return jsonify({
                'code': 0,
                'message': '日报生成成功',
                'data': report
            })
        except Exception as e:
            logger.error(f"日报生成失败: {str(e)}")
            return jsonify({
                'code': 1,
                'message': f'生成失败: {str(e)}'
            }), 500
    
    @app.route('/api/reports/weekly', methods=['POST'])
    def generate_weekly_report():
        try:
            from notifications.report_generator import report_generator
            report = report_generator.generate_weekly_report()
            return jsonify({
                'code': 0,
                'message': '周报生成成功',
                'data': report
            })
        except Exception as e:
            logger.error(f"周报生成失败: {str(e)}")
            return jsonify({
                'code': 1,
                'message': f'生成失败: {str(e)}'
            }), 500
    
    @app.route('/api/reports/monthly', methods=['POST'])
    def generate_monthly_report():
        try:
            from notifications.report_generator import report_generator
            report = report_generator.generate_monthly_report()
            return jsonify({
                'code': 0,
                'message': '月报生成成功',
                'data': report
            })
        except Exception as e:
            logger.error(f"月报生成失败: {str(e)}")
            return jsonify({
                'code': 1,
                'message': f'生成失败: {str(e)}'
            }), 500
    
    # 通知测试接口
    @app.route('/api/notify/test', methods=['POST'])
    def test_notification():
        try:
            from notifications.notifier import notification_service
            message = "这是一条测试消息 - 企业微信代开发应用"
            result = notification_service.send_webhook_text(message)
            return jsonify({
                'code': 0,
                'message': '通知发送结果',
                'data': result
            })
        except Exception as e:
            logger.error(f"通知测试失败: {str(e)}")
            return jsonify({
                'code': 1,
                'message': f'发送失败: {str(e)}'
            }), 500
    
    return app


def _check_database_connection() -> bool:
    """检查数据库连接"""
    try:
        from sqlalchemy import text
        with db_config.get_session() as session:
            session.execute(text('SELECT 1'))
        return True
    except Exception as e:
        logger.error(f"数据库连接检查失败: {str(e)}")
        return False


def init_database():
    """初始化数据库"""
    try:
        logger.info("正在初始化数据库...")
        db_config.create_all()
        logger.info("数据库初始化完成")
    except Exception as e:
        logger.error(f"数据库初始化失败: {str(e)}")
        raise


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='企业微信代开发应用')
    parser.add_argument('--init-db', action='store_true', help='初始化数据库')
    parser.add_argument('--host', type=str, default=None, help='监听地址')
    parser.add_argument('--port', type=int, default=None, help='监听端口')
    parser.add_argument('--debug', action='store_true', help='调试模式')
    
    args = parser.parse_args()
    
    # 初始化数据库
    if args.init_db:
        init_database()
        return
    
    # 检查数据库连接（可选）
    db_connected = _check_database_connection()
    if not db_connected:
        logger.warning("数据库连接失败，部分功能可能不可用，但登录功能可正常使用")
        # return  # 注释掉，不阻止启动
    
    # 启动定时任务调度器
    task_scheduler.start()
    logger.info("定时任务调度器已启动")
    
    # 创建并运行Flask应用
    app = create_app()
    
    host = args.host or config.get('app.host', '0.0.0.0')
    port = args.port or config.get('app.port', 443)
    debug = args.debug or config.get('app.debug', False)
    use_ssl = config.get('app.ssl', True)
    
    # SSL证书配置
    ssl_context = None
    if use_ssl:
        cert_path = os.path.join(os.path.dirname(__file__), 'ssl', 'cert.pem')
        key_path = os.path.join(os.path.dirname(__file__), 'ssl', 'key.pem')
        if os.path.exists(cert_path) and os.path.exists(key_path):
            ssl_context = (cert_path, key_path)
            logger.info(f"HTTPS已启用，使用SSL证书")
    
    import threading
    
    def run_https():
        """运行HTTPS服务"""
        logger.info(f"HTTPS服务启动: https://{host}:{port}")
        app.run(host=host, port=port, debug=False, ssl_context=ssl_context, threaded=True)
    
    def run_http():
        """运行HTTP服务（用于企业微信验证）"""
        logger.info(f"HTTP服务启动: http://{host}:80")
        # 创建简单的HTTP服务器
        from werkzeug.serving import run_simple
        run_simple(host, 80, app, threaded=True, use_reloader=False)
    
    protocol = "https" if ssl_context else "http"
    logger.info(f"服务启动: {protocol}://{host}:{port}")
    
    try:
        if ssl_context:
            # 同时启动HTTP和HTTPS
            http_thread = threading.Thread(target=run_http, daemon=True)
            http_thread.start()
            logger.info("HTTP服务已在端口80启动（用于企业微信域名验证）")
            run_https()
        else:
            app.run(host=host, port=port, debug=debug)
    except KeyboardInterrupt:
        logger.info("收到停止信号")
    finally:
        task_scheduler.stop()
        logger.info("服务已停止")


if __name__ == '__main__':
    main()
