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

def encrypt_file(file_data, key):
    """
    Encrypt a file using AES-256 with the given key.
    Returns the encrypted data.
    """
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
    
    # Prepend IV to the encrypted data
    return iv + encrypted_data

def decrypt_file(encrypted_data, key):
    """
    Decrypt a file using AES-256 with the given key.
    Returns the decrypted data.
    """
    # Extract IV from the beginning of the encrypted data
    iv = encrypted_data[:16]
    actual_encrypted_data = encrypted_data[16:]
    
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
