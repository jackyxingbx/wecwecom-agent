"""
企业微信回调处理API
"""
from flask import Blueprint, request, jsonify
from utils.logger import get_logger
from utils.config import config
from utils.security import create_crypto
from services.wecom_client import wecom_client

logger = get_logger('webhook_api')

webhook_bp = Blueprint('webhook', __name__, url_prefix='/api/webhook')


@webhook_bp.route('/callback', methods=['GET'])
def verify_url():
    """
    验证URL有效性（企业微信回调验证）
    GET /api/webhook/callback?msg_signature=xxx&timestamp=xxx&nonce=xxx&echostr=xxx
    """
    try:
        msg_signature = request.args.get('msg_signature')
        timestamp = request.args.get('timestamp')
        nonce = request.args.get('nonce')
        echostr = request.args.get('echostr')
        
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
        
        return echostr_decrypted
        
    except Exception as e:
        logger.error(f"URL验证失败: {str(e)}")
        return jsonify({'error': str(e)}), 400


@webhook_bp.route('/callback', methods=['POST'])
def handle_message():
    """
    处理企业微信推送的消息和事件
    POST /api/webhook/callback
    """
    try:
        # 获取参数
        msg_signature = request.args.get('msg_signature')
        timestamp = request.args.get('timestamp')
        nonce = request.args.get('nonce')
        
        # 获取POST数据
        xml_data = request.data
        
        # 创建加密工具
        crypto = create_crypto(
            config.get('wecom.token'),
            config.get('wecom.encoding_aes_key'),
            config.get('wecom.corp_id')
        )
        
        # 解密消息
        from xml.etree import ElementTree
        root = ElementTree.fromstring(xml_data)
        
        # 根据不同的加密类型处理
        encrypt_node = root.find('Encrypt')
        if encrypt_node is not None:
            encrypt = encrypt_node.text
            decrypted_xml = crypto.decrypt(encrypt)
            
            # 重新解析解密后的XML
            root = ElementTree.fromstring(decrypted_xml)
        
        # 获取消息类型
        msg_type = root.find('MsgType').text
        event = root.find('Event').text if root.find('Event') is not None else None
        
        logger.info(f"收到消息: msg_type={msg_type}, event={event}")
        
        # 处理不同类型的消息
        result = None
        
        if msg_type == 'event':
            result = handle_event(root, event)
        elif msg_type == 'text':
            result = handle_text_message(root)
        elif msg_type == 'image':
            result = handle_image_message(root)
        elif msg_type == 'voice':
            result = handle_voice_message(root)
        
        # 返回成功
        if result:
            return jsonify(result)
        return 'success'
        
    except Exception as e:
        logger.error(f"消息处理失败: {str(e)}")
        return jsonify({'error': str(e)}), 500


def handle_event(root, event):
    """处理事件推送"""
    event_type = root.find('Event').text
    
    handlers = {
        'change_contact': handle_contact_change,
        'change_externalcontact': handle_externalcontact_change,
        'approval_flow': handle_approval_event,
        'calendar_event': handle_calendar_event,
        'subscribe': handle_subscribe,
        'unsubscribe': handle_unsubscribe
    }
    
    handler = handlers.get(event_type)
    if handler:
        return handler(root)
    
    return None


def handle_contact_change(root):
    """处理通讯录变更事件"""
    change_type = root.find('ChangeType').text
    logger.info(f"通讯录变更: {change_type}")
    
    # 根据变更类型触发不同的处理逻辑
    # 创建成员、更新成员、删除成员等
    return {'code': 0, 'message': 'handled'}


def handle_externalcontact_change(root):
    """处理外部联系人变更事件"""
    change_type = root.find('ChangeType').text
    logger.info(f"外部联系人变更: {change_type}")
    return {'code': 0, 'message': 'handled'}


def handle_approval_event(root):
    """处理审批事件"""
    logger.info("收到审批事件")
    # 这里可以添加审批回调处理逻辑
    return {'code': 0, 'message': 'handled'}


def handle_calendar_event(root):
    """处理日历事件"""
    logger.info("收到日历事件")
    return {'code': 0, 'message': 'handled'}


def handle_subscribe(root):
    """处理用户订阅事件"""
    fromUser = root.find('FromUserName').text
    logger.info(f"用户订阅: {fromUser}")
    return {'code': 0, 'message': 'handled'}


def handle_unsubscribe(root):
    """处理用户取消订阅事件"""
    fromUser = root.find('FromUserName').text
    logger.info(f"用户取消订阅: {fromUser}")
    return {'code': 0, 'message': 'handled'}


def handle_text_message(root):
    """处理文本消息"""
    fromUser = root.find('FromUserName').text
    content = root.find('Content').text
    logger.info(f"收到文本消息 from {fromUser}: {content}")
    return {'code': 0, 'message': 'handled'}


def handle_image_message(root):
    """处理图片消息"""
    fromUser = root.find('FromUserName').text
    picUrl = root.find('PicUrl').text
    mediaId = root.find('MediaId').text
    logger.info(f"收到图片消息 from {fromUser}")
    return {'code': 0, 'message': 'handled'}


def handle_voice_message(root):
    """处理语音消息"""
    fromUser = root.find('FromUserName').text
    mediaId = root.find('MediaId').text
    logger.info(f"收到语音消息 from {fromUser}")
    return {'code': 0, 'message': 'handled'}
