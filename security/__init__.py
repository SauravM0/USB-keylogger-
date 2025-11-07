"""Security module for consent, encryption, and data protection."""

from .consent import ConsentManager
from .encryption import EncryptionManager

__all__ = ['ConsentManager', 'EncryptionManager']
