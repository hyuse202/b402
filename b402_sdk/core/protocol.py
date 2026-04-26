"""Main b402 protocol implementation."""

import hashlib
import secrets
import time
import uuid
from typing import Optional, List, Tuple, Callable, Any
from dataclasses import dataclass

from .config import B402Config
from .types import (
    ProtocolState,
    ProtocolMode,
    PaymentState,
    Chunk,
    ChunkResult,
    EscrowDeposit,
    TransactionResult,
    PreSignature,
)


class B402Protocol:
    """Core b402 HYBRID protocol implementation.
    
    This class implements the trust-minimized atomic payment protocol
    combining adaptor signatures with escrow mechanism and progressive delivery.
    
    Attributes:
        config: Protocol configuration
        state: Current protocol state
    """
    
    def __init__(self, config: B402Config):
        """Initialize protocol with configuration.
        
        Args:
            config: B402Config instance with protocol parameters
        """
        self.config = config
        self.state: Optional[ProtocolState] = None
        self._secrets: List[bytes] = []
        self._pre_signatures: List[PreSignature] = []
        
    def initialize_session(
        self,
        total_payment: float,
        chunk_count: Optional[int] = None,
        mode: ProtocolMode = ProtocolMode.SEQUENTIAL,
    ) -> ProtocolState:
        """Initialize a new protocol session.
        
        Args:
            total_payment: Total payment amount in native token
            chunk_count: Number of chunks (default from config)
            mode: Protocol mode (sequential or atomic)
            
        Returns:
            Initial ProtocolState
        """
        session_id = str(uuid.uuid4())
        chunk_count = chunk_count or self.config.default_chunk_count
        
        # Generate secrets for each chunk
        self._secrets = [secrets.token_bytes(32) for _ in range(chunk_count)]
        
        # Generate pre-signatures
        self._pre_signatures = self._generate_pre_signatures()
        
        self.state = ProtocolState(
            session_id=session_id,
            mode=mode,
            state=PaymentState.INITIALIZED,
            total_chunks=chunk_count,
        )
        
        return self.state
    
    def _generate_pre_signatures(self) -> List[PreSignature]:
        """Generate pre-signatures for all chunks.
        
        In production, this uses actual adaptor signature scheme.
        For simulation, generates mock pre-signatures.
        """
        pre_sigs = []
        for i, secret in enumerate(self._secrets):
            # Generate statement T = t * G (mock)
            statement = self._compute_statement(secret)
            
            # Generate pre-signature (mock - in production uses actual adaptor sig)
            pre_sig = self._compute_pre_signature(secret, i)
            
            # Message hash for this chunk
            msg_hash = hashlib.sha256(f"chunk_{i}".encode()).hexdigest()
            
            pre_sigs.append(PreSignature(
                chunk_index=i,
                pre_sig=pre_sig,
                statement=statement,
                message_hash=msg_hash,
            ))
        
        return pre_sigs
    
    def _compute_statement(self, secret: bytes) -> str:
        """Compute statement T = t * G from secret.
        
        Mock implementation for simulation.
        """
        return hashlib.sha256(secret).hexdigest()
    
    def _compute_pre_signature(self, secret: bytes, index: int) -> str:
        """Compute pre-signature locked to secret.
        
        Mock implementation for simulation.
        """
        data = secret + index.to_bytes(4, 'big')
        return hashlib.sha256(data).hexdigest()
    
    def deposit_escrow(
        self,
        total_payment: float,
    ) -> Tuple[EscrowDeposit, str]:
        """Deposit escrow to blockchain.
        
        Args:
            total_payment: Total payment amount
            
        Returns:
            Tuple of (EscrowDeposit, transaction_hash)
        """
        if self.state is None:
            raise RuntimeError("Session not initialized")
        
        escrow_amount = total_payment * self.config.escrow_multiplier
        
        # Mock blockchain deposit (in production, calls smart contract)
        tx_hash = "0x" + hashlib.sha256(
            f"escrow_{self.state.session_id}_{time.time()}".encode()
        ).hexdigest()
        
        deposit = EscrowDeposit(
            deposit_id=str(uuid.uuid4()),
            amount=escrow_amount,
            multiplier=self.config.escrow_multiplier,
            total_payment=total_payment,
            chunk_count=self.state.total_chunks,
            tx_hash=tx_hash,
        )
        
        self.state.escrow = deposit
        self.state.state = PaymentState.ESCROW_DEPOSITED
        
        return deposit, tx_hash
    
    def get_pre_signature(self, chunk_index: int) -> PreSignature:
        """Get pre-signature for a specific chunk.
        
        Args:
            chunk_index: Index of the chunk (0-based)
            
        Returns:
            PreSignature for the chunk
        """
        if chunk_index >= len(self._pre_signatures):
            raise IndexError(f"Invalid chunk index: {chunk_index}")
        
        return self._pre_signatures[chunk_index]
    
    def reveal_secret(self, chunk_index: int) -> bytes:
        """Reveal secret for a chunk after receiving valid result.
        
        Args:
            chunk_index: Index of the chunk
            
        Returns:
            Secret bytes for the chunk
        """
        if chunk_index >= len(self._secrets):
            raise IndexError(f"Invalid chunk index: {chunk_index}")
        
        secret = self._secrets[chunk_index]
        self.state.secrets_revealed.append(chunk_index)
        
        return secret
    
    def verify_chunk(self, chunk: Chunk, signature: str) -> bool:
        """Verify a received chunk.
        
        Args:
            chunk: Received chunk
            signature: Server's signature on the chunk
            
        Returns:
            True if chunk is valid
        """
        # Mock verification (in production, verifies actual signature)
        expected_sig = hashlib.sha256(
            chunk.data + self._secrets[chunk.index]
        ).hexdigest()
        
        return signature == expected_sig
    
    def complete_chunk(
        self,
        chunk_index: int,
        chunk_data: bytes,
        server_signature: str,
    ) -> ChunkResult:
        """Complete a chunk iteration.
        
        Args:
            chunk_index: Index of completed chunk
            chunk_data: Received data
            server_signature: Server's signature
            
        Returns:
            ChunkResult with payment info
        """
        if self.state is None or self.state.escrow is None:
            raise RuntimeError("Escrow not deposited")
        
        chunk = Chunk(index=chunk_index, total=self.state.total_chunks, data=chunk_data)
        
        # Record received chunk
        self.state.chunks_received.append(chunk_index)
        self.state.current_chunk = chunk_index + 1
        
        if self.state.current_chunk >= self.state.total_chunks:
            self.state.state = PaymentState.COMPLETED
        
        return ChunkResult(
            success=True,
            chunk_index=chunk_index,
            payment_received=self.state.escrow.payment_per_chunk,
            server_signature=server_signature,
        )
    
    def abort(self, reason: str = "client_abort") -> TransactionResult:
        """Abort the transaction.
        
        Args:
            reason: Reason for abort
            
        Returns:
            TransactionResult with abort info
        """
        if self.state is None:
            raise RuntimeError("No active session")
        
        self.state.state = PaymentState.ABORTED
        
        # Calculate server compensation
        chunks_delivered = len(self.state.chunks_received)
        total_payment = self.state.escrow.total_payment if self.state.escrow else 0
        
        # Server gets: (chunks * payment_per_chunk) + escrow_claim
        # Escrow claim = 2 * payment_per_chunk
        payment_per_chunk = total_payment / self.state.total_chunks
        server_payment = chunks_delivered * payment_per_chunk + 2 * payment_per_chunk
        
        # Overcompensation
        work_value = chunks_delivered * payment_per_chunk
        overcompensation = server_payment - work_value
        
        return TransactionResult(
            success=False,
            total_payment=server_payment,
            chunks_delivered=chunks_delivered,
            total_chunks=self.state.total_chunks,
            latency_seconds=time.time() - self.state.start_time,
            server_overcompensation=overcompensation,
            abort_reason=reason,
        )
    
    def complete(self) -> TransactionResult:
        """Complete the transaction successfully.
        
        Returns:
            TransactionResult with completion info
        """
        if self.state is None:
            raise RuntimeError("No active session")
        
        self.state.state = PaymentState.COMPLETED
        
        return TransactionResult(
            success=True,
            total_payment=self.state.escrow.total_payment if self.state.escrow else 0,
            chunks_delivered=self.state.total_chunks,
            total_chunks=self.state.total_chunks,
            latency_seconds=time.time() - self.state.start_time,
        )
    
    def get_timeout_result(self) -> TransactionResult:
        """Get result for timeout scenario.
        
        Returns:
            TransactionResult with timeout info
        """
        if self.state is None:
            raise RuntimeError("No active session")
        
        self.state.state = PaymentState.TIMEOUT
        
        return TransactionResult(
            success=False,
            total_payment=0,
            chunks_delivered=len(self.state.chunks_received),
            total_chunks=self.state.total_chunks,
            latency_seconds=self.config.timeout_seconds,
            abort_reason="timeout",
        )
    
    # ==================== Server-side methods ====================
    
    def adapt_signature(
        self,
        pre_signature: PreSignature,
        secret: bytes,
    ) -> str:
        """Adapt pre-signature with revealed secret.
        
        Server uses this to claim payment.
        
        Args:
            pre_signature: Client's pre-signature
            secret: Revealed secret
            
        Returns:
            Adapted signature
        """
        # Mock adaptation (in production, uses actual adaptor signature adaptation)
        adapted = hashlib.sha256(
            bytes.fromhex(pre_signature.pre_sig) + secret
        ).hexdigest()
        
        return adapted
    
    def claim_escrow(self, chunks_delivered: int) -> Tuple[float, str]:
        """Claim escrow after client abort.
        
        Args:
            chunks_delivered: Number of chunks delivered before abort
            
        Returns:
            Tuple of (claimed_amount, transaction_hash)
        """
        if self.state is None or self.state.escrow is None:
            raise RuntimeError("No escrow to claim")
        
        # Server claims escrow = 2 * payment_per_chunk
        payment_per_chunk = self.state.escrow.total_payment / self.state.total_chunks
        claim_amount = 2 * payment_per_chunk
        
        tx_hash = "0x" + hashlib.sha256(
            f"claim_{self.state.session_id}_{time.time()}".encode()
        ).hexdigest()
        
        return claim_amount, tx_hash
    
    # ==================== Utility methods ====================
    
    def calculate_fairness(self, chunks_delivered: int) -> dict:
        """Calculate fairness metrics.
        
        Args:
            chunks_delivered: Number of chunks delivered
            
        Returns:
            Dict with fairness metrics
        """
        if self.state is None or self.state.escrow is None:
            return {}
        
        total_payment = self.state.escrow.total_payment
        n = self.state.total_chunks
        p = total_payment / n  # payment per chunk
        
        # Progressive payments
        progressive_payment = chunks_delivered * p
        
        # Escrow claim
        escrow_claim = 2 * p
        
        # Total server payment
        total_server_payment = progressive_payment + escrow_claim
        
        # Work delivered
        work_value = (chunks_delivered + 1) * p  # +1 because abort after receiving chunk
        
        # Overcompensation
        overcompensation = total_server_payment - work_value
        
        return {
            "progressive_payments": progressive_payment,
            "escrow_claim": escrow_claim,
            "total_server_payment": total_server_payment,
            "work_delivered_value": work_value,
            "overcompensation": overcompensation,
            "overcompensation_ratio": overcompensation / total_payment if total_payment > 0 else 0,
        }
    
    @staticmethod
    def compute_optimal_chunk_count(
        total_value: float,
        latency_weight: float = 0.1,
        fairness_weight: float = 0.9,
    ) -> int:
        """Compute optimal chunk count based on trade-offs.
        
        Higher n → lower overcompensation, higher latency
        Lower n → higher overcompensation, lower latency
        
        Args:
            total_value: Total transaction value
            latency_weight: Weight for latency optimization (0-1)
            fairness_weight: Weight for fairness optimization (0-1)
            
        Returns:
            Optimal chunk count
        """
        # Simplified optimization
        # Trade-off: latency ~ n, overcompensation ~ 1/n
        
        # For most cases, n=10 is a good balance
        # Adjust based on total value
        
        if total_value < 10:
            return 5
        elif total_value < 100:
            return 10
        elif total_value < 1000:
            return 20
        else:
            return 50
