"""
生成自签名SSL证书用于本地HTTPS测试
"""
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
import datetime

# 生成私钥
key = rsa.generate_private_key(
    public_exponent=65537,
    key_size=2048,
    backend=default_backend()
)

# 生成证书
subject = issuer = x509.Name([
    x509.NameAttribute(NameOID.COUNTRY_NAME, u"CN"),
    x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, u"Beijing"),
    x509.NameAttribute(NameOID.LOCALITY_NAME, u"Beijing"),
    x509.NameAttribute(NameOID.ORGANIZATION_NAME, u"Langyue Tech"),
    x509.NameAttribute(NameOID.COMMON_NAME, u"langyuekeji.com"),
])

cert = x509.CertificateBuilder().subject_name(
    subject
).issuer_name(
    issuer
).public_key(
    key.public_key()
).serial_number(
    x509.random_serial_number()
).not_valid_before(
    datetime.datetime.utcnow()
).not_valid_after(
    datetime.datetime.utcnow() + datetime.timedelta(days=365)
).add_extension(
    x509.SubjectAlternativeName([
        x509.DNSName(u"langyuekeji.com"),
        x509.DNSName(u"*.langyuekeji.com"),
        x509.DNSName(u"localhost"),
    ]),
    critical=False,
).sign(key, hashes.SHA256(), default_backend())

# 保存证书和私钥
cert_path = "ssl/cert.pem"
key_path = "ssl/key.pem"

import os
os.makedirs("ssl", exist_ok=True)

with open(cert_path, "wb") as f:
    f.write(cert.public_bytes(serialization.Encoding.PEM))

with open(key_path, "wb") as f:
    f.write(key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.TraditionalOpenSSL,
        encryption_algorithm=serialization.NoEncryption()
    ))

print(f"证书已生成:")
print(f"  证书: {cert_path}")
print(f"  私钥: {key_path}")
print(f"\n注意: 自签名证书需要浏览器信任后才能使用")
print(f"生产环境请使用 Let's Encrypt 或其他CA签发的证书")
