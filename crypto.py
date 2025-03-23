from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
import os
import base64

def generate_key_pair():
    """
    Generate an RSA key pair for asymmetric encryption.
    Returns (private_key_pem, public_key_pem) as strings.
    """
    # Generate private key
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
        backend=default_backend()
    )
    
    # Extract public key
    public_key = private_key.public_key()
    
    # Serialize private key to PEM format
    private_key_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    ).decode('utf-8')
    
    # Serialize public key to PEM format
    public_key_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode('utf-8')
    
    return private_key_pem, public_key_pem

def encrypt_with_public_key(data, public_key_pem):
    """
    Encrypt data using the recipient's public key.
    """
    # Load the public key
    public_key = serialization.load_pem_public_key(
        public_key_pem.encode(),
        backend=default_backend()
    )
    
    # Encrypt the data
    ciphertext = public_key.encrypt(
        data,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )
    
    return ciphertext

def decrypt_with_private_key(ciphertext, private_key_pem):
    """
    Decrypt data using the user's private key.
    """
    # Load the private key
    private_key = serialization.load_pem_private_key(
        private_key_pem.encode(),
        password=None,
        backend=default_backend()
    )
    
    # Decrypt the data
    plaintext = private_key.decrypt(
        ciphertext,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )
    
    return plaintext

def derive_key(password, salt=None):
    """
    Derive a 32-byte (256-bit) key from a password using PBKDF2.
    Returns (key, salt) where salt is either the provided salt or a new random salt.
    """
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    
    # Generate salt if not provided
    if salt is None:
        salt = os.urandom(16)
    
    # Use PBKDF2 to derive a key
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,  # 32 bytes = 256 bits
        salt=salt,
        iterations=100000,  # Recommended number of iterations
        backend=default_backend()
    )
    
    # Derive a 32-byte key
    key = kdf.derive(password)
    
    return key, salt

def encrypt_file(file_data, password):
    """
    Encrypt a file using AES-256 with a key derived from the password.
    Returns the encrypted data with salt prepended for later decryption.
    """
    # Derive key from password
    key, salt = derive_key(password)
    
    # Generate random IV (Initialization Vector)
    iv = os.urandom(16)
    
    # Create AES cipher
    cipher = Cipher(
        algorithms.AES(key),
        modes.CBC(iv),
        backend=default_backend()
    )
    encryptor = cipher.encryptor()
    
    # Pad the data to be a multiple of block size (16 bytes for AES)
    block_size = 16
    padded_data = file_data + (block_size - len(file_data) % block_size) * bytes([block_size - len(file_data) % block_size])
    
    # Encrypt the data
    encrypted_data = encryptor.update(padded_data) + encryptor.finalize()
    
    # Prepend salt and IV to the encrypted data
    return salt + iv + encrypted_data

def decrypt_file(encrypted_data, password_or_key):
    """
    Decrypt a file using AES-256.
    If a password (bytes) is provided, it uses salt (first 16 bytes) to derive the key.
    If a key (bytes) is provided directly, it uses it as is.
    Returns the decrypted data.
    """
    # If password is provided, derive key using salt from encrypted data
    if len(password_or_key) != 32:  # Not a 32-byte key
        # First 16 bytes are salt, next 16 bytes are IV
        salt = encrypted_data[:16]
        iv = encrypted_data[16:32]
        actual_encrypted_data = encrypted_data[32:]
        # Derive key from password and salt
        key, _ = derive_key(password_or_key, salt)
    else:
        # Using a direct key, first 16 bytes are IV
        iv = encrypted_data[:16]
        actual_encrypted_data = encrypted_data[16:]
        key = password_or_key
    
    # Create AES cipher
    cipher = Cipher(
        algorithms.AES(key),
        modes.CBC(iv),
        backend=default_backend()
    )
    decryptor = cipher.decryptor()
    
    # Decrypt the data
    padded_data = decryptor.update(actual_encrypted_data) + decryptor.finalize()
    
    # Remove padding
    padding_length = padded_data[-1]
    data = padded_data[:-padding_length]
    
    return data
