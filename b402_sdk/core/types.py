"""Type definitions for b402 protocol."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Any
import time


class PaymentState(Enum):
    """Payment state machine."""
    INITIALIZED = "initialized"
    ESCROW_DEPOSITED = "escrow_deposited"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ABORTED = "aborted"
    TIMEOUT = "timeout"


class ProtocolMode(Enum):
    """Protocol operation modes."""
    SEQUENTIAL = "sequential"  # Chunkable results
    ATOMIC = "atomic"  # Non-chunkable results


@dataclass
class Chunk:
    """Represents a data chunk in progressive delivery."""
    index: int
    total: int
    data: bytes
    signature: Optional[str] = None
    
    @property
    def is_last(self) -> bool:
        return self.index == self.total - 1


@dataclass
class ChunkResult:
    """Result of processing a chunk."""
    success: bool
    chunk_index: int
    payment_received: float
    server_signature: Optional[str] = None
    error: Optional[str] = None


@dataclass
class EscrowDeposit:
    """Escrow deposit information."""
    deposit_id: str
    amount: float
    multiplier: float
    total_payment: float
    chunk_count: int
    tx_hash: str
    created_at: float = field(default_factory=time.time)
    
    @property
    def payment_per_chunk(self) -> float:
        return self.total_payment / self.chunk_count


@dataclass
class TransactionResult:
    """Final transaction result."""
    success: bool
    total_payment: float
    chunks_delivered: int
    total_chunks: int
    latency_seconds: float
    server_overcompensation: float = 0.0
    abort_reason: Optional[str] = None
    tx_hashes: list = field(default_factory=list)


@dataclass
class ProtocolState:
    """Current state of protocol execution."""
    session_id: str
    mode: ProtocolMode
    state: PaymentState
    current_chunk: int = 0
    total_chunks: int = 10
    escrow: Optional[EscrowDeposit] = None
    chunks_received: list = field(default_factory=list)
    secrets_revealed: list = field(default_factory=list)
    start_time: float = field(default_factory=time.time)
    
    @property
    def progress(self) -> float:
        """Return progress as percentage."""
        if self.total_chunks == 0:
            return 0.0
        return (self.current_chunk / self.total_chunks) * 100
    
    @property
    def elapsed_time(self) -> float:
        """Return elapsed time in seconds."""
        return time.time() - self.start_time


@dataclass
class PreSignature:
    """Pre-signature for adaptor signature scheme."""
    chunk_index: int
    pre_sig: str  # Hex-encoded pre-signature
    statement: str  # Hex-encoded statement T = t*G
    message_hash: str  # Hash of the message being signed


@dataclass
class ServerConfig:
    """Server configuration for b402."""
    api_endpoint: str
    price_per_request: float
    chunk_count: int = 10
    supports_progressive: bool = True
    timeout_seconds: float = 30.0
    private_key: Optional[str] = None
    
    def to_dict(self) -> dict:
        return {
            "api_endpoint": self.api_endpoint,
            "price_per_request": self.price_per_request,
            "chunk_count": self.chunk_count,
            "supports_progressive": self.supports_progressive,
            "timeout_seconds": self.timeout_seconds,
        }


@dataclass
class ClientConfig:
    """Client configuration for b402."""
    max_payment: float
    max_latency_seconds: float = 30.0
    escrow_multiplier: float = 2.0
    preferred_chunk_count: int = 10
    private_key: Optional[str] = None
    
    def to_dict(self) -> dict:
        return {
            "max_payment": self.max_payment,
            "max_latency_seconds": self.max_latency_seconds,
            "escrow_multiplier": self.escrow_multiplier,
            "preferred_chunk_count": self.preferred_chunk_count,
        }
