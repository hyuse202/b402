"""b402Vault smart contract interface.

This module provides the interface to the b402Vault smart contract
that manages escrow deposits and payment settlement.
"""

import hashlib
import json
import time
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from enum import Enum

from ..core.config import B402Config, Network


class DepositStatus(Enum):
    """Status of an escrow deposit."""
    PENDING = "pending"
    ACTIVE = "active"
    COMPLETED = "completed"
    CLAIMED = "claimed"
    REFUNDED = "refunded"


@dataclass
class Deposit:
    """Escrow deposit record."""
    deposit_id: str
    client_address: str
    server_address: Optional[str]
    amount: float
    total_payment: float
    chunk_count: int
    multiplier: float
    status: DepositStatus = DepositStatus.PENDING
    created_at: float = field(default_factory=time.time)
    completed_at: Optional[float] = None
    tx_hash: Optional[str] = None
    
    @property
    def payment_per_chunk(self) -> float:
        return self.total_payment / self.chunk_count
    
    @property
    def escrow_claim_amount(self) -> float:
        """Amount server can claim on abort."""
        return 2 * self.payment_per_chunk


class B402Vault:
    """Interface to b402Vault smart contract.
    
    Manages escrow deposits and payment settlement on-chain.
    
    Attributes:
        config: Protocol configuration
        address: Contract address
    """
    
    def __init__(self, config: B402Config):
        """Initialize vault interface.
        
        Args:
            config: B402Config with contract address
        """
        self.config = config
        self.address = config.vault_address
        self._deposits: Dict[str, Deposit] = {}
        self._payments: List[Dict[str, Any]] = []
    
    async def deposit(
        self,
        client_address: str,
        amount: float,
        total_payment: float,
        chunk_count: int,
        multiplier: float = 2.0,
    ) -> tuple:
        """Deposit escrow to vault.
        
        Args:
            client_address: Client's wallet address
            amount: Escrow amount to deposit
            total_payment: Total payment for transaction
            chunk_count: Number of chunks
            multiplier: Escrow multiplier
            
        Returns:
            Tuple of (deposit_id, tx_hash)
        """
        # Generate deposit ID
        deposit_id = hashlib.sha256(
            f"{client_address}{amount}{time.time()}".encode()
        ).hexdigest()[:16]
        
        # Simulate blockchain transaction
        tx_hash = "0x" + hashlib.sha256(
            f"deposit_{deposit_id}_{time.time()}".encode()
        ).hexdigest()
        
        # Create deposit record
        deposit = Deposit(
            deposit_id=deposit_id,
            client_address=client_address,
            server_address=None,
            amount=amount,
            total_payment=total_payment,
            chunk_count=chunk_count,
            multiplier=multiplier,
            status=DepositStatus.ACTIVE,
            tx_hash=tx_hash,
        )
        
        self._deposits[deposit_id] = deposit
        
        return deposit_id, tx_hash
    
    async def settle_payment(
        self,
        deposit_id: str,
        server_address: str,
        chunk_index: int,
        signature: str,
    ) -> str:
        """Settle a chunk payment.
        
        Args:
            deposit_id: Deposit identifier
            server_address: Server's wallet address
            chunk_index: Chunk index being paid
            signature: Adapted signature
            
        Returns:
            Transaction hash
        """
        deposit = self._deposits.get(deposit_id)
        if not deposit:
            raise ValueError(f"Deposit not found: {deposit_id}")
        
        if deposit.status != DepositStatus.ACTIVE:
            raise ValueError(f"Deposit not active: {deposit.status}")
        
        # Calculate payment amount
        payment_amount = deposit.payment_per_chunk
        
        # Record payment
        tx_hash = "0x" + hashlib.sha256(
            f"payment_{deposit_id}_{chunk_index}_{time.time()}".encode()
        ).hexdigest()
        
        self._payments.append({
            "deposit_id": deposit_id,
            "server_address": server_address,
            "chunk_index": chunk_index,
            "amount": payment_amount,
            "signature": signature,
            "tx_hash": tx_hash,
            "timestamp": time.time(),
        })
        
        return tx_hash
    
    async def claim_escrow(
        self,
        deposit_id: str,
        server_address: str,
        chunks_delivered: int,
    ) -> tuple:
        """Claim escrow after client abort.
        
        Args:
            deposit_id: Deposit identifier
            server_address: Server's wallet address
            chunks_delivered: Number of chunks delivered
            
        Returns:
            Tuple of (claimed_amount, tx_hash)
        """
        deposit = self._deposits.get(deposit_id)
        if not deposit:
            raise ValueError(f"Deposit not found: {deposit_id}")
        
        if deposit.status != DepositStatus.ACTIVE:
            raise ValueError(f"Deposit not active: {deposit.status}")
        
        # Calculate claim amount: 2 * payment_per_chunk
        claim_amount = deposit.escrow_claim_amount
        
        # Update deposit status
        deposit.status = DepositStatus.CLAIMED
        deposit.completed_at = time.time()
        
        # Generate tx hash
        tx_hash = "0x" + hashlib.sha256(
            f"claim_{deposit_id}_{time.time()}".encode()
        ).hexdigest()
        
        return claim_amount, tx_hash
    
    async def refund_escrow(
        self,
        deposit_id: str,
    ) -> tuple:
        """Refund escrow to client.
        
        Called when server fails to deliver.
        
        Args:
            deposit_id: Deposit identifier
            
        Returns:
            Tuple of (refund_amount, tx_hash)
        """
        deposit = self._deposits.get(deposit_id)
        if not deposit:
            raise ValueError(f"Deposit not found: {deposit_id}")
        
        if deposit.status != DepositStatus.ACTIVE:
            raise ValueError(f"Deposit not active: {deposit.status}")
        
        # Calculate refund: full escrow minus any payments made
        payments_made = sum(
            p["amount"] for p in self._payments
            if p["deposit_id"] == deposit_id
        )
        refund_amount = deposit.amount - payments_made
        
        # Update deposit status
        deposit.status = DepositStatus.REFUNDED
        deposit.completed_at = time.time()
        
        # Generate tx hash
        tx_hash = "0x" + hashlib.sha256(
            f"refund_{deposit_id}_{time.time()}".encode()
        ).hexdigest()
        
        return refund_amount, tx_hash
    
    async def complete_deposit(
        self,
        deposit_id: str,
    ) -> str:
        """Mark deposit as completed.
        
        Called when all chunks are successfully delivered.
        
        Args:
            deposit_id: Deposit identifier
            
        Returns:
            Transaction hash
        """
        deposit = self._deposits.get(deposit_id)
        if not deposit:
            raise ValueError(f"Deposit not found: {deposit_id}")
        
        # Update status
        deposit.status = DepositStatus.COMPLETED
        deposit.completed_at = time.time()
        
        # Generate tx hash
        tx_hash = "0x" + hashlib.sha256(
            f"complete_{deposit_id}_{time.time()}".encode()
        ).hexdigest()
        
        return tx_hash
    
    def get_deposit(self, deposit_id: str) -> Optional[Deposit]:
        """Get deposit by ID.
        
        Args:
            deposit_id: Deposit identifier
            
        Returns:
            Deposit or None
        """
        return self._deposits.get(deposit_id)
    
    def get_payments(self, deposit_id: str) -> List[Dict[str, Any]]:
        """Get all payments for a deposit.
        
        Args:
            deposit_id: Deposit identifier
            
        Returns:
            List of payment records
        """
        return [
            p for p in self._payments
            if p["deposit_id"] == deposit_id
        ]
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get vault statistics.
        
        Returns:
            Dict with statistics
        """
        total_deposited = sum(d.amount for d in self._deposits.values())
        total_payments = sum(p["amount"] for p in self._payments)
        
        return {
            "total_deposits": len(self._deposits),
            "total_deposited": total_deposited,
            "total_payments": len(self._payments),
            "total_payment_volume": total_payments,
            "active_deposits": sum(
                1 for d in self._deposits.values()
                if d.status == DepositStatus.ACTIVE
            ),
            "completed_deposits": sum(
                1 for d in self._deposits.values()
                if d.status == DepositStatus.COMPLETED
            ),
        }
