"""
Unit tests for b402 SDK Crypto Module
"""

import pytest
from b402_sdk.crypto import AdaptorSigner, AdaptorKeyPair


class TestAdaptorKeyPair:
    """Tests for AdaptorKeyPair."""
    
    def test_generate(self):
        """Test key pair generation."""
        key_pair = AdaptorKeyPair.generate()
        
        assert key_pair.private_key is not None
        assert key_pair.public_key is not None
        assert len(key_pair.private_key) == 32
    
    def test_unique_keys(self):
        """Test that generated keys are unique."""
        kp1 = AdaptorKeyPair.generate()
        kp2 = AdaptorKeyPair.generate()
        
        assert kp1.private_key != kp2.private_key
        assert kp1.public_key != kp2.public_key


class TestAdaptorSigner:
    """Tests for AdaptorSigner."""
    
    @pytest.fixture
    def signer(self):
        """Create signer instance."""
        return AdaptorSigner()
    
    def test_signer_initialization(self, signer):
        """Test signer initialization."""
        assert signer.key_pair is not None
        assert signer.private_key is not None
        assert signer.public_key is not None
    
    def test_generate_secret(self, signer):
        """Test secret generation."""
        t, T = signer.generate_secret()
        
        assert len(t) == 32
        assert len(T) == 32
    
    def test_unique_secrets(self, signer):
        """Test that secrets are unique."""
        t1, T1 = signer.generate_secret()
        t2, T2 = signer.generate_secret()
        
        assert t1 != t2
        assert T1 != T2
    
    def test_pre_sign(self, signer):
        """Test pre-signature creation."""
        message = b"test_message"
        t, T = signer.generate_secret()
        
        pre_sig = signer.pre_sign(message, T)
        
        assert pre_sig is not None
        assert len(pre_sig) == 32
    
    def test_adapt(self, signer):
        """Test signature adaptation."""
        message = b"test_message"
        t, T = signer.generate_secret()
        
        pre_sig = signer.pre_sign(message, T)
        signature = signer.adapt(pre_sig, t)
        
        assert signature is not None
        assert len(signature) == 32
        assert signature != pre_sig
    
    def test_pre_verify(self, signer):
        """Test pre-signature verification."""
        message = b"test_message"
        t, T = signer.generate_secret()
        
        pre_sig = signer.pre_sign(message, T)
        
        is_valid = signer.pre_verify(
            pre_sig,
            signer.public_key,
            message,
            T,
        )
        
        assert is_valid
    
    def test_sign(self, signer):
        """Test regular signing."""
        message = b"test_message"
        
        signature = signer.sign(message)
        
        assert signature is not None
    
    def test_extract_after_adapt(self, signer):
        """Test secret extraction after adaptation."""
        message = b"test_message"
        t, T = signer.generate_secret()
        
        pre_sig = signer.pre_sign(message, T)
        signature = signer.adapt(pre_sig, t)
        
        # Extract should return the secret
        extracted = signer.extract(pre_sig, signature)
        
        assert extracted == t


class TestAdaptorSignerWithKey:
    """Tests for AdaptorSigner with custom key."""
    
    def test_custom_key(self):
        """Test signer with custom key."""
        key_pair = AdaptorKeyPair.generate()
        signer = AdaptorSigner(key_pair)
        
        assert signer.private_key == key_pair.private_key
        assert signer.public_key == key_pair.public_key
    
    def test_same_key_same_signature(self):
        """Test that same key produces same signatures."""
        key_pair = AdaptorKeyPair.generate()
        signer1 = AdaptorSigner(key_pair)
        signer2 = AdaptorSigner(key_pair)
        
        message = b"test"
        sig1 = signer1.sign(message)
        sig2 = signer2.sign(message)
        
        assert sig1 == sig2


class TestExtractionVerification:
    """Tests for extraction verification."""
    
    def test_verify_extraction(self):
        """Test extraction verification."""
        from b402_sdk.crypto.adaptor import (
            compute_statement,
            verify_extraction,
        )
        
        # Generate secret and statement
        signer = AdaptorSigner()
        t, T = signer.generate_secret()
        
        # Create and adapt signature
        message = b"test_message"
        pre_sig = signer.pre_sign(message, T)
        signature = signer.adapt(pre_sig, t)
        
        # Verify extraction
        is_valid = verify_extraction(pre_sig, signature, t, T)
        
        assert is_valid
    
    def test_invalid_extraction(self):
        """Test invalid extraction verification."""
        from b402_sdk.crypto.adaptor import verify_extraction
        
        signer = AdaptorSigner()
        t1, T1 = signer.generate_secret()
        t2, T2 = signer.generate_secret()
        
        message = b"test"
        pre_sig = signer.pre_sign(message, T1)
        signature = signer.adapt(pre_sig, t1)
        
        # Wrong secret
        is_valid = verify_extraction(pre_sig, signature, t2, T2)
        
        assert not is_valid


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
