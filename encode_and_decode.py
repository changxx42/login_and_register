from cryptography.fernet import Fernet
import base64
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

# 生成密钥（实际应用中应该从环境变量或配置文件中读取）
def generate_key_from_password(password: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
    return key

# 初始化加密器
def get_cipher():
    # 在实际应用中，这些应该从安全的地方获取
    password = "MySuperSecretPaswod2023!"  # 应该从环境变量读取
    salt = b'j54aC83vEjRWmJq83vASNA=='     # 应该固定且保密
    key = generate_key_from_password(password, salt)
    return Fernet(key)

# 加密密码
def encrypt_password(password: str) -> str:
    cipher = get_cipher()
    encrypted_password = cipher.encrypt(password.encode())
    return encrypted_password.decode()

# 解密密码
def decrypt_password(encrypted_password: str) -> str:
    cipher = get_cipher()
    decrypted_password = cipher.decrypt(encrypted_password.encode())
    return decrypted_password.decode()