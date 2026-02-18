from cryptography.fernet import Fernet
import os
import base64
import hashlib

# Generate encryption key from environment or create one
def get_encryption_key():
    key = os.environ.get('ENCRYPTION_KEY')
    if not key:
        # Create a key from a secret
        secret = os.environ.get('SECRET_KEY', 'default-secret-key-change-this')
        key = base64.urlsafe_b64encode(hashlib.sha256(secret.encode()).digest())
        return key
    return key.encode()

fernet = Fernet(get_encryption_key())

def encrypt_data(data: str) -> str:
    """Encrypt sensitive data"""
    return fernet.encrypt(data.encode()).decode()

def decrypt_data(encrypted_data: str) -> str:
    """Decrypt sensitive data"""
    return fernet.decrypt(encrypted_data.encode()).decode()
