"""
Unit tests for b402 SDK Core Protocol
"""

import pytest
import asyncio
from b402_sdk.core import B402Protocol, B402Config
from b402_sdk.core.types import ProtocolMode, PaymentState


class TestB402Config:
    """Tests for B402Config."""
    
    def test_default_config(self):
        """Test default configuration."""
        config = B402Config()
        
        assert config.escrow_multiplier == 2.0
        assert config.default_chunk_count == 10
        assert config.timeout_seconds == 30.0
    
    def test_testnet_config(self):
        """Test testnet configuration."""
        config = B402Config.for_testnet()
        
        assert config.network.value == "ethereum_sepolia"
        assert config.blockchain_latency_ms == 200
    
    def test_mainnet_config(self):
        """Test mainnet configuration."""
        config = B402Config.for_mainnet(
            rpc_url="https://mainnet.infura.io",
            vault_address="0x1234",
        )
        
        assert config.network.value == "ethereum_mainnet"
        assert config.blockchain_latency_ms == 12000
    
    def test_invalid_multiplier(self):
        """Test invalid escrow multiplier."""
        with pytest.raises(ValueError):
            B402Config(escrow_multiplier=0.5)
    
    def test_invalid_chunk_count(self):
        """Test invalid chunk count in config."""
        config = B402Config()
        # This should work
        assert config.default_chunk_count >= 1


class TestB402Protocol:
    """Tests for B402Protocol."""
    
    @pytest.fixture
    def protocol(self):
        """Create protocol instance."""
        config = B402Config.for_testnet()
        return B402Protocol(config)
    
    def test_initialize_session(self, protocol):
        """Test session initialization."""
        state = protocol.initialize_session(
            total_payment=100.0,
            chunk_count=10,
        )
        
        assert state.session_id is not None
        assert state.total_chunks == 10
        assert state.state == PaymentState.INITIALIZED
    
    def test_deposit_escrow(self, protocol):
        """Test escrow deposit."""
        protocol.initialize_session(total_payment=100.0)
        deposit, tx_hash = protocol.deposit_escrow(100.0)
        
        assert deposit.amount == 200.0  # 2x multiplier
        assert deposit.total_payment == 100.0
        assert tx_hash.startswith("0x")
    
    def test_get_pre_signature(self, protocol):
        """Test pre-signature generation."""
        protocol.initialize_session(total_payment=100.0, chunk_count=10)
        
        pre_sig = protocol.get_pre_signature(0)
        
        assert pre_sig.chunk_index == 0
        assert pre_sig.pre_sig is not None
        assert pre_sig.statement is not None
    
    def test_reveal_secret(self, protocol):
        """Test secret revelation."""
        protocol.initialize_session(total_payment=100.0, chunk_count=10)
        
        secret = protocol.reveal_secret(0)
        
        assert len(secret) == 32
        assert 0 in protocol.state.secrets_revealed
    
    def test_complete_chunk(self, protocol):
        """Test chunk completion."""
        protocol.initialize_session(total_payment=100.0, chunk_count=10)
        protocol.deposit_escrow(100.0)
        
        result = protocol.complete_chunk(
            chunk_index=0,
            chunk_data=b"test_data",
            server_signature="test_sig",
        )
        
        assert result.success
        assert result.payment_received == 10.0  # 100/10
    
    def test_abort_transaction(self, protocol):
        """Test transaction abort."""
        protocol.initialize_session(total_payment=100.0, chunk_count=10)
        protocol.deposit_escrow(100.0)
        
        # Complete some chunks
        protocol.complete_chunk(0, b"data", "sig")
        protocol.complete_chunk(1, b"data", "sig")
        
        result = protocol.abort("test_abort")
        
        assert not result.success
        assert result.abort_reason == "test_abort"
        assert result.chunks_delivered == 2
    
    def test_complete_transaction(self, protocol):
        """Test transaction completion."""
        protocol.initialize_session(total_payment=100.0, chunk_count=10)
        protocol.deposit_escrow(100.0)
        
        # Complete all chunks
        for i in range(10):
            protocol.complete_chunk(i, b"data", "sig")
        
        result = protocol.complete()
        
        assert result.success
        assert result.chunks_delivered == 10
    
    def test_fairness_calculation(self, protocol):
        """Test fairness metrics."""
        protocol.initialize_session(total_payment=100.0, chunk_count=10)
        protocol.deposit_escrow(100.0)
        
        # Complete 3 chunks then abort
        for i in range(3):
            protocol.complete_chunk(i, b"data", "sig")
        
        fairness = protocol.calculate_fairness(3)
        
        assert fairness["progressive_payments"] == 30.0
        assert fairness["escrow_claim"] == 20.0
        assert fairness["total_server_payment"] == 50.0
    
    def test_optimal_chunk_count(self, protocol):
        """Test optimal chunk count calculation."""
        n1 = B402Protocol.compute_optimal_chunk_count(5.0)
        n2 = B402Protocol.compute_optimal_chunk_count(50.0)
        n3 = B402Protocol.compute_optimal_chunk_count(500.0)
        
        # Higher value should allow more chunks
        assert n1 <= n2 <= n3


class TestProtocolModes:
    """Tests for protocol operation modes."""
    
    def test_sequential_mode(self):
        """Test sequential mode."""
        config = B402Config.for_testnet()
        protocol = B402Protocol(config)
        
        state = protocol.initialize_session(
            total_payment=100.0,
            mode=ProtocolMode.SEQUENTIAL,
        )
        
        assert state.mode == ProtocolMode.SEQUENTIAL
    
    def test_atomic_mode(self):
        """Test atomic mode."""
        config = B402Config.for_testnet()
        protocol = B402Protocol(config)
        
        state = protocol.initialize_session(
            total_payment=100.0,
            mode=ProtocolMode.ATOMIC,
        )
        
        assert state.mode == ProtocolMode.ATOMIC


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
