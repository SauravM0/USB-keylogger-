"""
Unit tests for security module (consent and encryption).
"""

import pytest
import os
import tempfile
import shutil
from pathlib import Path
from security import ConsentManager, EncryptionManager


class TestConsentManager:
    """Tests for ConsentManager."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for tests."""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    def test_no_consent_initially(self, temp_dir):
        """Test that no consent exists initially."""
        manager = ConsentManager(temp_dir)
        assert not manager.has_consent()
    
    def test_grant_consent(self, temp_dir):
        """Test granting consent."""
        manager = ConsentManager(temp_dir)
        manager.grant_consent(user_name="TestUser")
        assert manager.has_consent()
        
        # Verify consent info
        info = manager.get_consent_info()
        assert info is not None
        assert info['consent_given'] is True
        assert info['user'] == 'TestUser'
    
    def test_revoke_consent(self, temp_dir):
        """Test revoking consent."""
        manager = ConsentManager(temp_dir)
        manager.grant_consent()
        assert manager.has_consent()
        
        manager.revoke_consent()
        assert not manager.has_consent()
    
    def test_config_save_load(self, temp_dir):
        """Test configuration save and load."""
        manager = ConsentManager(temp_dir)
        
        config = {
            'clipboard_capture': True,
            'retention_days': 30,
            'encryption_enabled': True
        }
        
        manager.save_config(config)
        loaded_config = manager.load_config()
        
        assert loaded_config['clipboard_capture'] is True
        assert loaded_config['retention_days'] == 30
        assert loaded_config['encryption_enabled'] is True
    
    def test_consent_persistence(self, temp_dir):
        """Test that consent persists across manager instances."""
        manager1 = ConsentManager(temp_dir)
        manager1.grant_consent(user_name="TestUser")
        
        manager2 = ConsentManager(temp_dir)
        assert manager2.has_consent()
        
        info = manager2.get_consent_info()
        assert info['user'] == 'TestUser'


class TestEncryptionManager:
    """Tests for EncryptionManager."""
    
    def test_key_derivation(self):
        """Test that passphrase derives a key."""
        manager = EncryptionManager(passphrase="test_password")
        assert manager.is_configured()
    
    def test_encrypt_decrypt(self):
        """Test basic encryption and decryption."""
        manager = EncryptionManager(passphrase="test_password")
        
        plaintext = "Hello, World!"
        ciphertext, nonce = manager.encrypt(plaintext)
        
        # Ciphertext should be different from plaintext
        assert ciphertext != plaintext.encode('utf-8')
        
        # Decrypt should recover plaintext
        decrypted = manager.decrypt(ciphertext, nonce)
        assert decrypted == plaintext
    
    def test_unique_nonces(self):
        """Test that each encryption uses a unique nonce."""
        manager = EncryptionManager(passphrase="test_password")
        
        plaintext = "Test message"
        ciphertext1, nonce1 = manager.encrypt(plaintext)
        ciphertext2, nonce2 = manager.encrypt(plaintext)
        
        # Nonces should be different
        assert nonce1 != nonce2
        # Ciphertexts should be different (due to different nonces)
        assert ciphertext1 != ciphertext2
    
    def test_encrypt_to_b64(self):
        """Test base64 encoding/decoding."""
        manager = EncryptionManager(passphrase="test_password")
        
        plaintext = "Test message for base64"
        encrypted_b64 = manager.encrypt_to_b64(plaintext)
        
        # Should contain colon separator
        assert ':' in encrypted_b64
        
        # Decrypt should recover plaintext
        decrypted = manager.decrypt_from_b64(encrypted_b64)
        assert decrypted == plaintext
    
    def test_wrong_passphrase_fails(self):
        """Test that wrong passphrase fails decryption."""
        manager1 = EncryptionManager(passphrase="correct_password")
        plaintext = "Secret message"
        ciphertext, nonce = manager1.encrypt(plaintext)
        
        manager2 = EncryptionManager(passphrase="wrong_password", salt=manager1.salt)
        
        with pytest.raises(ValueError):
            manager2.decrypt(ciphertext, nonce)
    
    def test_salt_persistence(self):
        """Test that salt can be saved and restored."""
        manager1 = EncryptionManager(passphrase="test_password")
        plaintext = "Test message"
        ciphertext, nonce = manager1.encrypt(plaintext)
        
        # Get salt as base64
        salt_b64 = manager1.get_salt_b64()
        
        # Create new manager with same salt and passphrase
        manager2 = EncryptionManager.from_salt_b64(salt_b64, "test_password")
        
        # Should be able to decrypt
        decrypted = manager2.decrypt(ciphertext, nonce)
        assert decrypted == plaintext
    
    def test_clear_key(self):
        """Test that clear() removes key from memory."""
        manager = EncryptionManager(passphrase="test_password")
        assert manager.is_configured()
        
        manager.clear()
        assert not manager.is_configured()
        
        # Should not be able to encrypt after clear
        with pytest.raises(ValueError):
            manager.encrypt("test")
    
    def test_set_passphrase(self):
        """Test setting passphrase after initialization."""
        manager = EncryptionManager()
        assert not manager.is_configured()
        
        manager.set_passphrase("new_password")
        assert manager.is_configured()
        
        # Should be able to encrypt
        plaintext = "Test"
        ciphertext, nonce = manager.encrypt(plaintext)
        decrypted = manager.decrypt(ciphertext, nonce)
        assert decrypted == plaintext


def test_consent_text_present():
    """Test that consent text is non-empty."""
    text = ConsentManager.get_consent_text()
    assert len(text) > 100
    assert "CONSENT" in text or "consent" in text.lower()
    assert "KEYSTROKE" in text or "keystroke" in text.lower()


def test_study_info_present():
    """Test that study info is non-empty."""
    text = ConsentManager.get_study_info()
    assert len(text) > 100
    assert "STUDY" in text or "study" in text.lower()
    assert "privacy" in text.lower() or "PRIVACY" in text


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
