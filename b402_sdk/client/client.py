"""b402 Client SDK for AI agents.

This module provides a high-level client SDK for AI agents
to make atomic payments using the b402 protocol.

Usage:
    from b402_sdk import B402Client, B402Config
    
    client = B402Client(B402Config.for_testnet())
    
    # Simple purchase
    result = await client.purchase(
        url="https://api.example.com/data",
        payment=10.0,
    )
    
    # With chunk callback
    async def on_chunk(chunk):
        print(f"Received chunk {chunk.index}/{chunk.total}")
    
    result = await client.purchase(
        url="https://api.example.com/data",
        payment=10.0,
        on_chunk=on_chunk,
    )
"""

import asyncio
import hashlib
import json
import time
from dataclasses import dataclass, field
from typing import Optional, Callable, Any, Dict, List
from enum import Enum

from ..core.config import B402Config
from ..core.protocol import B402Protocol
from ..core.types import (
    ProtocolMode,
    TransactionResult,
    Chunk,
    ChunkResult,
)
from ..crypto.adaptor import AdaptorSigner, AdaptorKeyPair


class PurchaseStatus(Enum):
    """Status of a purchase."""
    INITIALIZING = "initializing"
    DEPOSITING_ESCROW = "depositing_escrow"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"


@dataclass
class PurchaseOptions:
    """Options for a purchase."""
    url: str
    payment: float
    chunk_count: Optional[int] = None
    mode: ProtocolMode = ProtocolMode.SEQUENTIAL
    timeout: Optional[float] = None
    headers: Dict[str, str] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


class B402Client:
    """High-level b402 client for AI agents.
    
    Provides a simple interface for making atomic payments
    with automatic escrow management and progressive delivery.
    
    Attributes:
        config: Protocol configuration
        protocol: Core protocol implementation
        signer: Adaptor signature signer
    """
    
    def __init__(
        self,
        config: B402Config,
        private_key: Optional[bytes] = None,
    ):
        """Initialize client.
        
        Args:
            config: B402Config instance
            private_key: Optional private key. Generated if not provided.
        """
        self.config = config
        self.protocol = B402Protocol(config)
        
        # Initialize signer
        if private_key:
            key_pair = AdaptorKeyPair(
                private_key=private_key,
                public_key=hashlib.sha256(private_key).digest(),
            )
            self.signer = AdaptorSigner(key_pair)
        else:
            self.signer = AdaptorSigner()
        
        self._sessions: Dict[str, "ClientSession"] = {}
    
    async def purchase(
        self,
        url: str,
        payment: float,
        chunk_count: Optional[int] = None,
        mode: ProtocolMode = ProtocolMode.SEQUENTIAL,
        timeout: Optional[float] = None,
        headers: Optional[Dict[str, str]] = None,
        on_chunk: Optional[Callable[[Chunk], None]] = None,
        on_progress: Optional[Callable[[float], None]] = None,
    ) -> TransactionResult:
        """Make an atomic purchase from an API.
        
        Args:
            url: API endpoint URL
            payment: Payment amount in native token
            chunk_count: Number of chunks (default from config)
            mode: Protocol mode
            timeout: Override timeout
            headers: Additional HTTP headers
            on_chunk: Callback for each received chunk
            on_progress: Callback for progress updates (0-100)
            
        Returns:
            TransactionResult with final outcome
        """
        options = PurchaseOptions(
            url=url,
            payment=payment,
            chunk_count=chunk_count,
            mode=mode,
            timeout=timeout,
            headers=headers or {},
        )
        
        return await self._execute_purchase(options, on_chunk, on_progress)
    
    async def _execute_purchase(
        self,
        options: PurchaseOptions,
        on_chunk: Optional[Callable[[Chunk], None]],
        on_progress: Optional[Callable[[float], None]],
    ) -> TransactionResult:
        """Execute the purchase workflow.
        
        Args:
            options: Purchase options
            on_chunk: Chunk callback
            on_progress: Progress callback
            
        Returns:
            TransactionResult
        """
        start_time = time.time()
        timeout = options.timeout or self.config.timeout_seconds
        chunk_count = options.chunk_count or self.config.default_chunk_count
        
        try:
            # Phase 1: Initialize session
            state = self.protocol.initialize_session(
                total_payment=options.payment,
                chunk_count=chunk_count,
                mode=options.mode,
            )
            
            if on_progress:
                on_progress(0.0)
            
            # Phase 2: Deposit escrow
            escrow, tx_hash = self.protocol.deposit_escrow(options.payment)
            
            if on_progress:
                on_progress(10.0)
            
            # Phase 3: Progressive delivery
            chunks_received: List[Chunk] = []
            
            for i in range(chunk_count):
                # Check timeout
                elapsed = time.time() - start_time
                if elapsed > timeout:
                    return self.protocol.get_timeout_result()
                
                # Get pre-signature for this chunk
                pre_sig = self.protocol.get_pre_signature(i)
                
                # Simulate API call (in production, actual HTTP request)
                chunk_data = await self._request_chunk(
                    url=options.url,
                    chunk_index=i,
                    pre_signature=pre_sig,
                    headers=options.headers,
                )
                
                # Verify chunk
                if chunk_data is None:
                    # Server failed to deliver
                    return self.protocol.abort("server_failure")
                
                # Create chunk object
                chunk = Chunk(
                    index=i,
                    total=chunk_count,
                    data=chunk_data,
                )
                
                # Notify callback
                if on_chunk:
                    on_chunk(chunk)
                
                chunks_received.append(chunk)
                
                # Reveal secret to server (simulated)
                secret = self.protocol.reveal_secret(i)
                
                # Complete chunk
                self.protocol.complete_chunk(
                    chunk_index=i,
                    chunk_data=chunk_data,
                    server_signature=hashlib.sha256(chunk_data + secret).hexdigest(),
                )
                
                # Update progress
                if on_progress:
                    progress = 10.0 + (i + 1) / chunk_count * 90.0
                    on_progress(progress)
                
                # Simulate network latency
                await asyncio.sleep(self.config.network_latency_seconds)
            
            # Phase 4: Complete
            result = self.protocol.complete()
            result.tx_hashes.append(escrow.tx_hash)
            
            return result
            
        except asyncio.TimeoutError:
            return self.protocol.get_timeout_result()
        except Exception as e:
            return self.protocol.abort(str(e))
    
    async def _request_chunk(
        self,
        url: str,
        chunk_index: int,
        pre_signature: Any,
        headers: Dict[str, str],
    ) -> Optional[bytes]:
        """Request a chunk from the server.
        
        In production, this makes an actual HTTP request.
        For simulation, returns mock data.
        
        Args:
            url: API endpoint
            chunk_index: Chunk index to request
            pre_signature: Pre-signature for this chunk
            headers: HTTP headers
            
        Returns:
            Chunk data or None on failure
        """
        # Simulate network delay
        await asyncio.sleep(self.config.network_latency_seconds)
        
        # Mock response - in production, actual HTTP request
        # Simulate 5% failure rate
        import random
        if random.random() < 0.05:
            return None
        
        # Return mock data
        return f"chunk_{chunk_index}_data_from_{url}".encode()
    
    def get_session(self, session_id: str) -> Optional["ClientSession"]:
        """Get an active session by ID.
        
        Args:
            session_id: Session identifier
            
        Returns:
            ClientSession or None
        """
        return self._sessions.get(session_id)
    
    def list_active_sessions(self) -> List[str]:
        """List all active session IDs.
        
        Returns:
            List of session IDs
        """
        return list(self._sessions.keys())
    
    # ==================== Utility methods ====================
    
    def estimate_cost(
        self,
        payment: float,
        chunk_count: Optional[int] = None,
    ) -> Dict[str, float]:
        """Estimate total cost of a transaction.
        
        Args:
            payment: Payment amount
            chunk_count: Number of chunks
            
        Returns:
            Dict with cost breakdown
        """
        chunk_count = chunk_count or self.config.default_chunk_count
        escrow = payment * self.config.escrow_multiplier
        
        return {
            "payment": payment,
            "escrow_required": escrow,
            "payment_per_chunk": payment / chunk_count,
            "estimated_latency": chunk_count * self.config.estimated_chunk_time,
        }
    
    def estimate_refund_on_abort(
        self,
        payment: float,
        chunk_count: int,
        abort_after_chunk: int,
    ) -> Dict[str, float]:
        """Estimate refund if transaction aborts.
        
        Args:
            payment: Total payment
            chunk_count: Total chunks
            abort_after_chunk: Chunk index where abort occurs
            
        Returns:
            Dict with refund info
        """
        p = payment / chunk_count
        
        # Client paid escrow = 2p
        # Client paid for chunks 0..abort_after_chunk-1 = abort_after_chunk * p
        # Client owes for chunk abort_after_chunk = p (if delivered)
        
        # Server keeps: delivered_chunks * p + escrow_claim (2p)
        # Client refund: escrow - escrow_claim = 2p - 2p = 0
        # But client already paid progressive payments
        
        delivered = abort_after_chunk  # Chunks 0 to abort_after_chunk-1
        server_payment = delivered * p + 2 * p
        client_spent = delivered * p
        
        return {
            "server_receives": server_payment,
            "client_spent": client_spent,
            "escrow_refund": 0,  # All escrow goes to server
            "fairness_gap": server_payment - (delivered * p),
        }


@dataclass
class ClientSession:
    """Active client session."""
    session_id: str
    url: str
    payment: float
    status: PurchaseStatus
    chunks_received: int = 0
    total_chunks: int = 0
    start_time: float = field(default_factory=time.time)
    
    @property
    def progress(self) -> float:
        if self.total_chunks == 0:
            return 0.0
        return self.chunks_received / self.total_chunks * 100
    
    @property
    def elapsed(self) -> float:
        return time.time() - self.start_time
