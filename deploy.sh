#!/bin/bash
# 企业微信回调服务部署脚本
# 适用于 Ubuntu/Debian 云服务器

# ============================================
# 请在 124.71.115.83 服务器上执行此脚本
# ============================================

set -e

echo "=========================================="
echo "企业微信回调服务部署脚本"
echo "=========================================="

# 配置变量
APP_DIR="/opt/wecom-callback"
SERVICE_NAME="wecom-callback"
DOMAIN="langyuekeji.com"
EMAIL="admin@langyuekeji.com"  # 修改为您的邮箱

# 1. 安装依赖
echo "[1/6] 安装系统依赖..."
apt update && apt upgrade -y
apt install -y python3 python3-pip python3-venv nginx certbot python3-certbot-nginx

# 2. 创建应用目录
echo "[2/6] 创建应用目录..."
mkdir -p $APP_DIR
cd $APP_DIR

# 3. 创建 Python 虚拟环境
echo "[3/6] 创建虚拟环境..."
python3 -m venv venv
source venv/bin/activate

# 4. 安装 Python 依赖
echo "[4/6] 安装 Python 依赖..."
pip install --upgrade pip
pip install flask flask-cors pyyaml cryptography requests

# 5. 创建应用文件
echo "[5/6] 创建应用文件..."

# 创建回调服务
cat > $APP_DIR/callback_server.py << 'EOF'
"""
企业微信回调验证服务器
"""
from flask import Flask, request, jsonify
import logging
import yaml
import os

app = Flask(__name__)

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 加载配置
def load_config():
    config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
    with open(config_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)

config = load_config()

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'service': 'wecom-callback-server',
        'version': '1.0.0'
    })

@app.route('/we_com_mgm_callback', methods=['GET'])
def verify_url():
    """验证URL有效性"""
    try:
        from utils.security import create_crypto
        
        msg_signature = request.args.get('msg_signature')
        timestamp = request.args.get('timestamp')
        nonce = request.args.get('nonce')
        echostr = request.args.get('echostr')
        
        logger.info(f"收到URL验证请求: msg_signature={msg_signature}")
        
        crypto = create_crypto(
            config.get('wecom', {}).get('token', ''),
            config.get('wecom', {}).get('encoding_aes_key', ''),
            config.get('wecom', {}).get('corp_id', '')
        )
        
        echostr_decrypted = crypto.verify_url(msg_signature, timestamp, nonce, echostr)
        logger.info("URL验证成功!")
        return echostr_decrypted
        
    except Exception as e:
        logger.error(f"URL验证失败: {str(e)}")
        return jsonify({'error': str(e)}), 400

@app.route('/we_com_mgm_callback', methods=['POST'])
def handle_message():
    """处理企业微信推送的消息"""
    try:
        from xml.etree import ElementTree
        from utils.security import create_crypto
        
        msg_signature = request.args.get('msg_signature')
        timestamp = request.args.get('timestamp')
        nonce = request.args.get('nonce')
        
        logger.info(f"收到POST请求")
        
        xml_data = request.data
        
        crypto = create_crypto(
            config.get('wecom', {}).get('token', ''),
            config.get('wecom', {}).get('encoding_aes_key', ''),
            config.get('wecom', {}).get('corp_id', '')
        )
        
        root = ElementTree.fromstring(xml_data)
        encrypt_node = root.find('Encrypt')
        
        if encrypt_node is not None:
            encrypt = encrypt_node.text
            decrypted_xml = crypto.decrypt(encrypt)
            logger.info(f"解密后内容: {decrypted_xml[:200]}")
        
        return 'success'
        
    except Exception as e:
        logger.error(f"消息处理失败: {str(e)}")
        return 'success'

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=False)
EOF

# 创建加密工具模块
mkdir -p $APP_DIR/utils
cat > $APP_DIR/utils/__init__.py << 'EOF'
EOF

cat > $APP_DIR/utils/security.py << 'EOF'
"""企业微信消息加密解密模块"""
import base64
import random
import string
import hashlib
import time
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend

class WeChatCrypto:
    def __init__(self, token, encoding_aes_key, corp_id):
        self.token = token
        self.encoding_aes_key = encoding_aes_key + '='
        self.corp_id = corp_id
        self.aes_key = base64.b64decode(self.encoding_aes_key)
        self.block_size = 32
    
    def _generate_nonce(self, length=16):
        return ''.join(random.choice(string.ascii_letters + string.digits) for _ in range(length))
    
    def _calc_signature(self, token, timestamp, nonce, encrypt):
        sort_list = sorted([token, timestamp, nonce, encrypt])
        return hashlib.sha1(''.join(sort_list).encode('utf-8')).hexdigest()
    
    def _pkcs7_encode(self, text):
        padding_length = self.block_size - (len(text.encode('utf-8')) % self.block_size)
        return (text + chr(padding_length) * padding_length).encode('utf-8')
    
    def _pkcs7_decode(self, decrypted):
        padding_length = decrypted[-1]
        return decrypted[:-padding_length].decode('utf-8')
    
    def decrypt(self, encrypt):
        encrypted_bytes = base64.b64decode(encrypt)
        cipher = Cipher(algorithms.AES(self.aes_key), modes.CBC(self.aes_key[:16]), backend=default_backend())
        decryptor = cipher.decryptor()
        decrypted = decryptor.update(encrypted_bytes) + decryptor.finalize()
        text = self._pkcs7_decode(decrypted)
        content_len = int(text[16:20])
        returntext[20:20+content_len]
    
    def verify_url(self, msg_signature, timestamp, nonce, echostr):
        signature = self._calc_signature(self.token, timestamp, nonce, echostr)
        if signature != msg_signature:
            raise ValueError('Invalid signature')
        return self.decrypt(echostr)

def create_crypto(token, encoding_aes_key, corp_id):
    return WeChatCrypto(token, encoding_aes_key, corp_id)
EOF

# 创建配置文件
cat > $APP_DIR/config.yaml << 'EOF'
wecom:
  corp_id: "ww93e412c7fcdc6166"
  agent_id: "1000060"
  secret: "d880c43ad39186ec9720d149332d89a3f2bfc511"
  token: "w9aDxDQq3CRfcDCUpW2Yh3WyXY8X"
  encoding_aes_key: "2lg4jsSSwQ4i6S4tj6vxqLhpVeuhv7QD14u7lPNjFMH"
  callback_url: "https://langyuekeji.com/we_com_mgm_callback"
EOF

# 6. 配置 Nginx 反向代理和 SSL
echo "[6/6] 配置 Nginx 和 SSL..."

# 创建 Nginx 配置
cat > /etc/nginx/sites-available/wecom-callback << 'EOF'
server {
    listen 80;
    server_name langyuekeji.com;
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
EOF

# 启用站点
ln -sf /etc/nginx/sites-available/wecom-callback /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default

# 测试 Nginx 配置
nginx -t

# 重载 Nginx
systemctl reload nginx

# 获取 SSL 证书
echo "正在获取 SSL 证书..."
certbot --nginx -d langyuekeji.com --non-interactive --agree-tos -m $EMAIL

# 创建 systemd 服务
cat > /etc/systemd/system/$SERVICE_NAME.service << 'EOF'
[Unit]
Description=WeCom Callback Server
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/wecom-callback
ExecStart=/opt/wecom-callback/venv/bin/python /opt/wecom-callback/callback_server.py
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# 重新加载 systemd 并启动服务
systemctl daemon-reload
systemctl enable $SERVICE_NAME
systemctl restart $SERVICE_NAME

echo "=========================================="
echo "部署完成！"
echo "=========================================="
echo "服务状态: $(systemctl status $SERVICE_NAME --no-pager)"
echo "访问地址: https://langyuekeji.com/we_com_mgm_callback"
echo "=========================================="
