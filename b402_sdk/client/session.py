"""Client session management."""

import time
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum

from ..core.types import Chunk, PaymentState


class SessionStatus(Enum):
    """Session status."""
    ACTIVE = "active"
    COMPLETED = "completed"
    ABORTED = "aborted"
    TIMEOUT = "timeout"


@dataclass
class ClientSession:
    """Client session for tracking purchase progress."""
    
    session_id: str
    url: str
    payment: float
    total_chunks: int
    status: SessionStatus = SessionStatus.ACTIVE
    chunks_received: int = 0
    chunks_data: List[bytes] = field(default_factory=list)
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def progress(self) -> float:
        """Progress as percentage."""
        if self.total_chunks == 0:
            return 0.0
        return self.chunks_received / self.total_chunks * 100
    
    @property
    def elapsed(self) -> float:
        """Elapsed time in seconds."""
        if self.end_time:
            return self.end_time - self.start_time
        return time.time() - self.start_time
    
    @property
    def is_complete(self) -> bool:
        """Check if session is complete."""
        return self.status in (
            SessionStatus.COMPLETED,
            SessionStatus.ABORTED,
            SessionStatus.TIMEOUT,
        )
    
    def add_chunk(self, chunk: Chunk) -> None:
        """Add a received chunk.
        
        Args:
            chunk: Received chunk
        """
        self.chunks_data.append(chunk.data)
        self.chunks_received = chunk.index + 1
        
        if chunk.is_last:
            self.complete()
    
    def complete(self) -> None:
        """Mark session as completed."""
        self.status = SessionStatus.COMPLETED
        self.end_time = time.time()
    
    def abort(self, reason: str = "client_abort") -> None:
        """Mark session as aborted.
        
        Args:
            reason: Reason for abort
        """
        self.status = SessionStatus.ABORTED
        self.end_time = time.time()
        self.metadata["abort_reason"] = reason
    
    def timeout(self) -> None:
        """Mark session as timed out."""
        self.status = SessionStatus.TIMEOUT
        self.end_time = time.time()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "session_id": self.session_id,
            "url": self.url,
            "payment": self.payment,
            "total_chunks": self.total_chunks,
            "status": self.status.value,
            "chunks_received": self.chunks_received,
            "progress": self.progress,
            "elapsed": self.elapsed,
            "is_complete": self.is_complete,
            "metadata": self.metadata,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ClientSession":
        """Create from dictionary.
        
        Args:
            data: Dictionary with session data
            
        Returns:
            ClientSession instance
        """
        return cls(
            session_id=data["session_id"],
            url=data["url"],
            payment=data["payment"],
            total_chunks=data["total_chunks"],
            status=SessionStatus(data["status"]),
            chunks_received=data.get("chunks_received", 0),
            start_time=data.get("start_time", time.time()),
            end_time=data.get("end_time"),
            metadata=data.get("metadata", {}),
        )
