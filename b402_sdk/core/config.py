"""Configuration for b402 protocol."""

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class Network(Enum):
    """Supported blockchain networks."""
    ETHEREUM_MAINNET = "ethereum_mainnet"
    ETHEREUM_SEPOLIA = "ethereum_sepolia"
    POLYGON = "polygon"
    ARBITRUM = "arbitrum"
    LOCALHOST = "localhost"


@dataclass
class B402Config:
    """Configuration for b402 protocol.
    
    Attributes:
        network: Blockchain network to use
        rpc_url: RPC endpoint URL
        vault_address: Address of deployed b402Vault contract
        escrow_multiplier: Multiplier for escrow (default 2.0)
        default_chunk_count: Default number of chunks for progressive delivery
        network_latency_ms: Expected network latency in milliseconds
        blockchain_latency_ms: Expected blockchain confirmation time
        timeout_seconds: Protocol timeout in seconds
        gas_limit: Maximum gas for transactions
        max_retries: Maximum retry attempts for failed transactions
    """
    
    # Network configuration
    network: Network = Network.ETHEREUM_SEPOLIA
    rpc_url: str = "https://rpc.sepolia.org"
    vault_address: Optional[str] = None
    
    # Protocol parameters
    escrow_multiplier: float = 2.0
    default_chunk_count: int = 10
    
    # Timing parameters
    network_latency_ms: int = 100  # 100ms default
    blockchain_latency_ms: int = 200  # 200ms for testnet
    timeout_seconds: float = 30.0
    
    # Transaction parameters
    gas_limit: int = 500000
    max_retries: int = 3
    
    # Debug options
    debug: bool = False
    log_level: str = "INFO"
    
    def __post_init__(self):
        """Validate configuration after initialization."""
        if self.escrow_multiplier < 1.0:
            raise ValueError("Escrow multiplier must be >= 1.0")
        
        if self.default_chunk_count < 1:
            raise ValueError("Chunk count must be >= 1")
        
        if self.timeout_seconds < 1.0:
            raise ValueError("Timeout must be >= 1 second")
    
    @property
    def network_latency_seconds(self) -> float:
        return self.network_latency_ms / 1000.0
    
    @property
    def blockchain_latency_seconds(self) -> float:
        return self.blockchain_latency_ms / 1000.0
    
    @property
    def estimated_chunk_time(self) -> float:
        """Estimated time per chunk including network + blockchain."""
        return 2 * self.network_latency_seconds + self.blockchain_latency_seconds
    
    @property
    def estimated_total_time(self) -> float:
        """Estimated total transaction time for all chunks."""
        return self.default_chunk_count * self.estimated_chunk_time
    
    def to_dict(self) -> dict:
        """Convert config to dictionary."""
        return {
            "network": self.network.value,
            "rpc_url": self.rpc_url,
            "vault_address": self.vault_address,
            "escrow_multiplier": self.escrow_multiplier,
            "default_chunk_count": self.default_chunk_count,
            "network_latency_ms": self.network_latency_ms,
            "blockchain_latency_ms": self.blockchain_latency_ms,
            "timeout_seconds": self.timeout_seconds,
            "gas_limit": self.gas_limit,
            "max_retries": self.max_retries,
            "debug": self.debug,
            "log_level": self.log_level,
        }
    
    @classmethod
    def for_mainnet(cls, rpc_url: str, vault_address: str) -> "B402Config":
        """Create config for Ethereum mainnet."""
        return cls(
            network=Network.ETHEREUM_MAINNET,
            rpc_url=rpc_url,
            vault_address=vault_address,
            network_latency_ms=100,
            blockchain_latency_ms=12000,  # ~12s block time
            timeout_seconds=300.0,  # 5 minutes
        )
    
    @classmethod
    def for_testnet(cls, rpc_url: str = "https://rpc.sepolia.org") -> "B402Config":
        """Create config for testnet (Sepolia)."""
        return cls(
            network=Network.ETHEREUM_SEPOLIA,
            rpc_url=rpc_url,
            network_latency_ms=100,
            blockchain_latency_ms=200,
            timeout_seconds=60.0,
        )
    
    @classmethod
    def for_localhost(cls, rpc_url: str = "http://localhost:8545") -> "B402Config":
        """Create config for local development."""
        return cls(
            network=Network.LOCALHOST,
            rpc_url=rpc_url,
            network_latency_ms=10,
            blockchain_latency_ms=50,
            timeout_seconds=30.0,
            debug=True,
        )
