"""
企业微信回调验证服务器 - 简化版（不依赖数据库）
仅用于测试回调URL验证
"""
from flask import Flask, request, jsonify
import logging
import os
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.security import create_crypto
from utils.config import config

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)


@app.route('/health', methods=['GET'])
def health_check():
    """健康检查"""
    return jsonify({
        'status': 'healthy',
        'service': 'wecom-callback-server',
        'version': '1.0.0'
    })


@app.route('/we_com_mgm_callback', methods=['GET'])
def verify_url():
    """
    验证URL有效性（企业微信回调验证）
    GET /we_com_mgm_callback?msg_signature=xxx&timestamp=xxx&nonce=xxx&echostr=xxx
    """
    try:
        msg_signature = request.args.get('msg_signature')
        timestamp = request.args.get('timestamp')
        nonce = request.args.get('nonce')
        echostr = request.args.get('echostr')
        
        logger.info(f"收到URL验证请求: msg_signature={msg_signature}, timestamp={timestamp}, nonce={nonce}")
        
        # 创建加密工具
        crypto = create_crypto(
            config.get('wecom.token'),
            config.get('wecom.encoding_aes_key'),
            config.get('wecom.corp_id')
        )
        
        # 验证并解密
        echostr_decrypted = crypto.verify_url(
            msg_signature, timestamp, nonce, echostr
        )
        
        logger.info("URL验证成功!")
        # 返回解密后的内容（作为明文响应）
        return echostr_decrypted
        
    except Exception as e:
        logger.error(f"URL验证失败: {str(e)}")
        return jsonify({'error': str(e)}), 400


@app.route('/we_com_mgm_callback', methods=['POST'])
def handle_message():
    """
    处理企业微信推送的消息和事件
    POST /we_com_mgm_callback
    """
    try:
        # 获取参数
        msg_signature = request.args.get('msg_signature')
        timestamp = request.args.get('timestamp')
        nonce = request.args.get('nonce')
        
        logger.info(f"收到POST请求: msg_signature={msg_signature}, timestamp={timestamp}, nonce={nonce}")
        logger.info(f"请求内容类型: {request.content_type}")
        
        # 获取POST数据
        xml_data = request.data
        logger.info(f"原始数据: {xml_data[:500] if xml_data else 'empty'}")
        
        # 创建加密工具
        crypto = create_crypto(
            config.get('wecom.token'),
            config.get('wecom.encoding_aes_key'),
            config.get('wecom.corp_id')
        )
        
        # 解析XML
        from xml.etree import ElementTree
        try:
            root = ElementTree.fromstring(xml_data)
        except Exception as e:
            logger.error(f"XML解析失败: {str(e)}")
            return 'success'
        
        # 获取Encrypt节点并解密
        encrypt_node = root.find('Encrypt')
        if encrypt_node is not None:
            encrypt = encrypt_node.text
            logger.info(f"加密内容长度: {len(encrypt)}")
            
            decrypted_xml = crypto.decrypt(encrypt)
            logger.info(f"解密后内容: {decrypted_xml[:500]}")
            
            # 重新解析解密后的XML
            root = ElementTree.fromstring(decrypted_xml)
        
        # 获取消息类型
        msg_type = root.find('MsgType')
        if msg_type is not None:
            msg_type = msg_type.text
        else:
            msg_type = 'unknown'
            
        event_node = root.find('Event')
        event = event_node.text if event_node is not None else None
        
        logger.info(f"收到消息: msg_type={msg_type}, event={event}")
        
        # 返回成功响应
        return 'success'
        
    except Exception as e:
        logger.error(f"消息处理失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return 'success'  # 微信要求返回success以确认收到


if __name__ == '__main__':
    print("=" * 50)
    print("企业微信回调验证服务器")
    print("=" * 50)
    print(f"Token: {config.get('wecom.token')}")
    print(f"EncodingAESKey: {config.get('wecom.encoding_aes_key')}")
    print(f"CorpID: {config.get('wecom.corp_id')}")
    print(f"Callback URL: https://langyuekeji.com/we_com_mgm_callback")
    print("=" * 50)
    print("监听地址: http://0.0.0.0:8080")
    print("回调URL: http://0.0.0.0:8080/we_com_mgm_callback")
    print("=" * 50)
    
    app.run(host='0.0.0.0', port=8080, debug=False)
