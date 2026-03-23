"""
企业微信消息加密解密模块
"""
import base64
import random
import string
import hashlib
import time
from typing import Tuple
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend


class WeChatCrypto:
    """企业微信消息加密解密类"""
    
    def __init__(self, token: str, encoding_aes_key: str, corp_id: str):
        """
        初始化加密解密工具
        
        Args:
            token: 企业微信后台配置的Token
            encoding_aes_key: 企业微信后台配置的EncodingAESKey
            corp_id: 企业ID
        """
        self.token = token
        self.encoding_aes_key = encoding_aes_key + '='
        self.corp_id = corp_id
        
        # AES key
        self.aes_key = base64.b64decode(self.encoding_aes_key)
        
        # 设置加密模式为CBC
        self.block_size = 32  # AES-256
    
    def _generate_nonce(self, length: int = 16) -> str:
        """生成随机字符串"""
        return ''.join(random.choice(string.ascii_letters + string.digits) 
                      for _ in range(length))
    
    def _calc_signature(self, token: str, timestamp: str, nonce: str, 
                       encrypt: str) -> str:
        """计算消息签名"""
        sort_list = sorted([token, timestamp, nonce, encrypt])
        sha1 = hashlib.sha1(''.join(sort_list).encode('utf-8')).hexdigest()
        return sha1
    
    def _pkcs7_encode(self, text: str) -> bytes:
        """PKCS7填充"""
        padding_length = self.block_size - (len(text.encode('utf-8')) % self.block_size)
        padding = chr(padding_length) * padding_length
        return (text + padding).encode('utf-8')
    
    def _pkcs7_decode(self, decrypted: bytes) -> str:
        """PKCS7解填充"""
        padding_length = decrypted[-1]
        if padding_length > self.block_size:
            raise ValueError('Invalid padding')
        return decrypted[:-padding_length].decode('utf-8')
    
    def encrypt(self, text: str) -> Tuple[str, str, str, str]:
        """
        加密消息
        
        Args:
            text: 要加密的文本
        
        Returns:
            (encrypt, nonce, timestamp, msg_signature)
        """
        # 生成随机字符串
        nonce = self._generate_nonce()
        timestamp = str(int(time.time()))
        
        # 构造加密内容
        content = nonce + str(len(text)).rjust(4, '0') + text + self.corp_id
        
        # PKCS7填充
        encrypted = self._pkcs7_encode(content)
        
        # AES加密
        cipher = Cipher(
            algorithms.AES(self.aes_key),
            modes.CBC(self.aes_key[:16]),
            backend=default_backend()
        )
        encryptor = cipher.encryptor()
        encrypted_bytes = encryptor.update(encrypted) + encryptor.finalize()
        
        # Base64编码
        encrypt = base64.b64encode(encrypted_bytes).decode('utf-8')
        
        # 计算签名
        msg_signature = self._calc_signature(
            self.token, timestamp, nonce, encrypt
        )
        
        return encrypt, nonce, timestamp, msg_signature
    
    def decrypt(self, encrypt: str) -> str:
        """
        解密消息
        
        Args:
            encrypt: 加密的文本
        
        Returns:
            解密后的文本
        """
        # Base64解码
        encrypted_bytes = base64.b64decode(encrypt)
        
        # AES解密
        cipher = Cipher(
            algorithms.AES(self.aes_key),
            modes.CBC(self.aes_key[:16]),
            backend=default_backend()
        )
        decryptor = cipher.decryptor()
        decrypted = decryptor.update(encrypted_bytes) + decryptor.finalize()
        
        # PKCS7解填充
        text = self._pkcs7_decode(decrypted)
        
        # 解析内容
        content_len = int(text[16:20])
        from_index = 20
        to_index = from_index + content_len
        message = text[from_index:to_index]
        from_corp_id = text[to_index:]
        
        # 验证corp_id
        if from_corp_id != self.corp_id:
            raise ValueError('Invalid CorpId')
        
        return message
    
    def verify_url(self, msg_signature: str, timestamp: str, 
                   nonce: str, echostr: str) -> str:
        """
        验证URL
        
        Args:
            msg_signature: 签名
            timestamp: 时间戳
            nonce: 随机字符串
            echostr: 加密的随机字符串
        
        Returns:
            解密后的echostr
        """
        # 计算签名
        signature = self._calc_signature(
            self.token, timestamp, nonce, echostr
        )
        
        if signature != msg_signature:
            raise ValueError('Invalid signature')
        
        # 解密
        return self.decrypt(echostr)


def create_crypto(token: str, encoding_aes_key: str, 
                  corp_id: str) -> WeChatCrypto:
    """创建加密工具实例"""
    return WeChatCrypto(token, encoding_aes_key, corp_id)
