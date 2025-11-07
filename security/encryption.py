"""
Encryption module for securing stored data.
Uses AES-256-GCM with unique nonces and PBKDF2 key derivation.
"""

import os
import base64
from typing import Optional, Tuple
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


class EncryptionManager:
    """Manages encryption and decryption of sensitive data."""
    
    def __init__(self, passphrase: Optional[str] = None, salt: Optional[bytes] = None):
        """
        Initialize encryption manager.
        
        Args:
            passphrase: User-supplied passphrase for key derivation
            salt: Salt for key derivation (generated if not provided)
        """
        self.passphrase = passphrase
        self.salt = salt or os.urandom(16)
        self._key: Optional[bytes] = None
        
        if passphrase:
            self._derive_key(passphrase)
    
    def _derive_key(self, passphrase: str) -> None:
        """
        Derive encryption key from passphrase using PBKDF2.
        
        Args:
            passphrase: User passphrase
        """
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,  # 256 bits for AES-256
            salt=self.salt,
            iterations=100000,  # OWASP recommended minimum
        )
        self._key = kdf.derive(passphrase.encode('utf-8'))
    
    def set_passphrase(self, passphrase: str) -> None:
        """
        Set or update the encryption passphrase.
        
        Args:
            passphrase: New passphrase
        """
        self.passphrase = passphrase
        self._derive_key(passphrase)
    
    def encrypt(self, plaintext: str) -> Tuple[bytes, bytes]:
        """
        Encrypt plaintext data.
        
        Args:
            plaintext: String data to encrypt
            
        Returns:
            Tuple of (ciphertext, nonce) - both must be stored
            
        Raises:
            ValueError: If encryption key is not set
        """
        if not self._key:
            raise ValueError("Encryption key not set. Call set_passphrase() first.")
        
        # Generate unique nonce for this encryption (96 bits recommended for GCM)
        nonce = os.urandom(12)
        
        # Create AESGCM cipher
        aesgcm = AESGCM(self._key)
        
        # Encrypt the data
        ciphertext = aesgcm.encrypt(
            nonce,
            plaintext.encode('utf-8'),
            None  # No associated data
        )
        
        return ciphertext, nonce
    
    def decrypt(self, ciphertext: bytes, nonce: bytes) -> str:
        """
        Decrypt ciphertext data.
        
        Args:
            ciphertext: Encrypted data
            nonce: Nonce used during encryption
            
        Returns:
            Decrypted plaintext string
            
        Raises:
            ValueError: If encryption key is not set or decryption fails
        """
        if not self._key:
            raise ValueError("Encryption key not set. Call set_passphrase() first.")
        
        # Create AESGCM cipher
        aesgcm = AESGCM(self._key)
        
        try:
            # Decrypt the data
            plaintext = aesgcm.decrypt(nonce, ciphertext, None)
            return plaintext.decode('utf-8')
        except Exception as e:
            raise ValueError(f"Decryption failed: {str(e)}")
    
    def get_salt_b64(self) -> str:
        """
        Get base64-encoded salt for storage.
        
        Returns:
            Base64-encoded salt
        """
        return base64.b64encode(self.salt).decode('ascii')
    
    @staticmethod
    def from_salt_b64(salt_b64: str, passphrase: str) -> 'EncryptionManager':
        """
        Create EncryptionManager from stored salt.
        
        Args:
            salt_b64: Base64-encoded salt
            passphrase: User passphrase
            
        Returns:
            Configured EncryptionManager instance
        """
        salt = base64.b64decode(salt_b64.encode('ascii'))
        return EncryptionManager(passphrase=passphrase, salt=salt)
    
    def encrypt_to_b64(self, plaintext: str) -> str:
        """
        Encrypt and encode as base64 for easy storage.
        
        Args:
            plaintext: String to encrypt
            
        Returns:
            Base64-encoded string in format: nonce:ciphertext
        """
        ciphertext, nonce = self.encrypt(plaintext)
        nonce_b64 = base64.b64encode(nonce).decode('ascii')
        ciphertext_b64 = base64.b64encode(ciphertext).decode('ascii')
        return f"{nonce_b64}:{ciphertext_b64}"
    
    def decrypt_from_b64(self, encrypted_b64: str) -> str:
        """
        Decrypt from base64-encoded format.
        
        Args:
            encrypted_b64: Base64-encoded string in format: nonce:ciphertext
            
        Returns:
            Decrypted plaintext
        """
        nonce_b64, ciphertext_b64 = encrypted_b64.split(':', 1)
        nonce = base64.b64decode(nonce_b64.encode('ascii'))
        ciphertext = base64.b64decode(ciphertext_b64.encode('ascii'))
        return self.decrypt(ciphertext, nonce)
    
    def is_configured(self) -> bool:
        """
        Check if encryption is properly configured.
        
        Returns:
            True if key is derived and ready
        """
        return self._key is not None
    
    def clear(self) -> None:
        """Clear encryption key from memory."""
        if self._key:
            # Overwrite key in memory before deleting
            self._key = b'\x00' * len(self._key)
            self._key = None
        self.passphrase = None
