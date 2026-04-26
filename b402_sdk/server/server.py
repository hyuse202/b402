"""b402 Server SDK for API providers.

This module provides a high-level server SDK for API providers
to accept atomic payments using the b402 protocol.

Usage:
    from b402_sdk import B402Server, B402Config
    
    server = B402Server(B402Config.for_testnet())
    
    # Register endpoint
    @server.endpoint("/data", price=10.0, chunks=10)
    async def handle_data(request):
        # Process request
        return {"data": "result"}
    
    # Or manually
    result = await server.process_payment(
        pre_signature=pre_sig,
        chunk_index=0,
        data_handler=my_handler,
    )
"""

import asyncio
import hashlib
import json
import time
from dataclasses import dataclass, field
from typing import Optional, Callable, Any, Dict, List, Awaitable, Tuple
from enum import Enum

from ..core.config import B402Config
from ..core.protocol import B402Protocol
from ..core.types import (
    ProtocolMode,
    Chunk,
    ChunkResult,
    TransactionResult,
)
from ..crypto.adaptor import AdaptorSigner, AdaptorKeyPair


class PaymentStatus(Enum):
    """Payment processing status."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class EndpointConfig:
    """Configuration for a payment endpoint."""
    path: str
    price: float
    chunk_count: int = 10
    timeout: float = 30.0
    requires_auth: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def price_per_chunk(self) -> float:
        """Price per chunk."""
        return self.price / self.chunk_count


@dataclass
class PaymentSession:
    """Server-side payment session."""
    session_id: str
    endpoint: str
    price: float
    total_chunks: int
    chunks_delivered: int = 0
    payments_received: float = 0.0
    start_time: float = field(default_factory=time.time)
    status: PaymentStatus = PaymentStatus.PENDING
    client_public_key: Optional[bytes] = None
    
    @property
    def is_complete(self) -> bool:
        return self.chunks_delivered >= self.total_chunks
    
    @property
    def elapsed(self) -> float:
        return time.time() - self.start_time


class B402Server:
    """High-level b402 server for API providers.
    
    Provides a simple interface for accepting atomic payments
    with automatic escrow claims and progressive delivery.
    
    Attributes:
        config: Protocol configuration
        protocol: Core protocol implementation
        endpoints: Registered endpoints
    """
    
    def __init__(
        self,
        config: B402Config,
        private_key: Optional[bytes] = None,
    ):
        """Initialize server.
        
        Args:
            config: B402Config instance
            private_key: Optional private key for signing
        """
        self.config = config
        self.protocol = B402Protocol(config)
        
        # Initialize signer for server signatures
        if private_key:
            key_pair = AdaptorKeyPair(
                private_key=private_key,
                public_key=hashlib.sha256(private_key).digest(),
            )
            self.signer = AdaptorSigner(key_pair)
        else:
            self.signer = AdaptorSigner()
        
        self.endpoints: Dict[str, EndpointConfig] = {}
        self.sessions: Dict[str, PaymentSession] = {}
        self._handlers: Dict[str, Callable] = {}
    
    def endpoint(
        self,
        path: str,
        price: float,
        chunk_count: int = 10,
        timeout: float = 30.0,
    ) -> Callable:
        """Decorator to register a payment endpoint.
        
        Args:
            path: API endpoint path
            price: Price per request
            chunk_count: Number of chunks
            timeout: Request timeout
            
        Returns:
            Decorator function
        """
        def decorator(func: Callable) -> Callable:
            config = EndpointConfig(
                path=path,
                price=price,
                chunk_count=chunk_count,
                timeout=timeout,
            )
            self.register_endpoint(config, func)
            return func
        
        return decorator
    
    def register_endpoint(
        self,
        config: EndpointConfig,
        handler: Callable,
    ) -> None:
        """Register a payment endpoint.
        
        Args:
            config: Endpoint configuration
            handler: Async handler function
        """
        self.endpoints[config.path] = config
        self._handlers[config.path] = handler
    
    async def process_request(
        self,
        path: str,
        pre_signature: bytes,
        chunk_index: int,
        request_data: Optional[bytes] = None,
    ) -> ChunkResult:
        """Process a payment request.
        
        Args:
            path: Endpoint path
            pre_signature: Client's pre-signature
            chunk_index: Chunk index to deliver
            request_data: Optional request data
            
        Returns:
            ChunkResult with delivery info
        """
        # Get endpoint config
        if path not in self.endpoints:
            return ChunkResult(
                success=False,
                chunk_index=chunk_index,
                payment_received=0.0,
                error="endpoint_not_found",
            )
        
        endpoint = self.endpoints[path]
        
        # Verify pre-signature
        # (In production, verify against client's public key)
        
        # Get handler
        handler = self._handlers.get(path)
        if not handler:
            return ChunkResult(
                success=False,
                chunk_index=chunk_index,
                payment_received=0.0,
                error="no_handler",
            )
        
        try:
            # Execute handler to get chunk data
            if asyncio.iscoroutinefunction(handler):
                result = await handler(request_data, chunk_index)
            else:
                result = handler(request_data, chunk_index)
            
            # Convert to bytes
            if isinstance(result, dict):
                chunk_data = json.dumps(result).encode()
            elif isinstance(result, str):
                chunk_data = result.encode()
            else:
                chunk_data = result
            
            # Simulate receiving secret and adapting signature
            # (In production, client reveals secret, server adapts)
            payment_per_chunk = endpoint.price / endpoint.chunk_count
            
            # Simulate blockchain payment
            await asyncio.sleep(self.config.blockchain_latency_seconds)
            
            return ChunkResult(
                success=True,
                chunk_index=chunk_index,
                payment_received=payment_per_chunk,
                server_signature=hashlib.sha256(chunk_data).hexdigest(),
            )
            
        except Exception as e:
            return ChunkResult(
                success=False,
                chunk_index=chunk_index,
                payment_received=0.0,
                error=str(e),
            )
    
    async def claim_escrow(
        self,
        session_id: str,
        chunks_delivered: int,
    ) -> Tuple[float, str]:
        """Claim escrow after client abort.
        
        Args:
            session_id: Session identifier
            chunks_delivered: Number of chunks delivered
            
        Returns:
            Tuple of (claimed_amount, transaction_hash)
        """
        session = self.sessions.get(session_id)
        if not session:
            raise ValueError(f"Session not found: {session_id}")
        
        return self.protocol.claim_escrow(chunks_delivered)
    
    def get_session(self, session_id: str) -> Optional[PaymentSession]:
        """Get a payment session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            PaymentSession or None
        """
        return self.sessions.get(session_id)
    
    def list_sessions(
        self,
        status: Optional[PaymentStatus] = None,
    ) -> List[PaymentSession]:
        """List payment sessions.
        
        Args:
            status: Optional status filter
            
        Returns:
            List of sessions
        """
        sessions = list(self.sessions.values())
        
        if status:
            sessions = [s for s in sessions if s.status == status]
        
        return sessions
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get server statistics.
        
        Returns:
            Dict with statistics
        """
        sessions = list(self.sessions.values())
        
        total_payments = sum(s.payments_received for s in sessions)
        completed = [s for s in sessions if s.status == PaymentStatus.COMPLETED]
        
        return {
            "total_sessions": len(sessions),
            "completed_sessions": len(completed),
            "total_payments_received": total_payments,
            "endpoints_registered": len(self.endpoints),
            "average_latency": sum(s.elapsed for s in completed) / len(completed) if completed else 0,
        }

