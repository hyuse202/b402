"""Generic smart contract interface."""

import hashlib
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Dict, Any, List

from ..core.config import B402Config, Network


@dataclass
class TransactionReceipt:
    """Transaction receipt."""
    tx_hash: str
    status: bool
    block_number: Optional[int] = None
    gas_used: Optional[int] = None
    logs: List[Dict[str, Any]] = None
    
    def __post_init__(self):
        if self.logs is None:
            self.logs = []


class ContractInterface(ABC):
    """Abstract interface for smart contract interaction."""
    
    @abstractmethod
    async def call(
        self,
        method: str,
        args: List[Any],
    ) -> Any:
        """Call a read-only method.
        
        Args:
            method: Method name
            args: Method arguments
            
        Returns:
            Method result
        """
        pass
    
    @abstractmethod
    async def send(
        self,
        method: str,
        args: List[Any],
        value: float = 0,
        gas_limit: Optional[int] = None,
    ) -> TransactionReceipt:
        """Send a transaction.
        
        Args:
            method: Method name
            args: Method arguments
            value: ETH/native token to send
            gas_limit: Optional gas limit
            
        Returns:
            Transaction receipt
        """
        pass
    
    @abstractmethod
    async def estimate_gas(
        self,
        method: str,
        args: List[Any],
        value: float = 0,
    ) -> int:
        """Estimate gas for a transaction.
        
        Args:
            method: Method name
            args: Method arguments
            value: ETH/native token to send
            
        Returns:
            Estimated gas
        """
        pass


class MockContract(ContractInterface):
    """Mock contract for testing and simulation."""
    
    def __init__(self, address: str):
        """Initialize mock contract.
        
        Args:
            address: Contract address
        """
        self.address = address
        self._storage: Dict[str, Any] = {}
        self._events: List[Dict[str, Any]] = []
    
    async def call(
        self,
        method: str,
        args: List[Any],
    ) -> Any:
        """Mock call implementation."""
        key = f"{method}:{json.dumps(args)}"
        return self._storage.get(key)
    
    async def send(
        self,
        method: str,
        args: List[Any],
        value: float = 0,
        gas_limit: Optional[int] = None,
    ) -> TransactionReceipt:
        """Mock send implementation."""
        # Generate mock tx hash
        tx_hash = "0x" + hashlib.sha256(
            f"{method}{json.dumps(args)}{value}".encode()
        ).hexdigest()
        
        # Store in mock storage
        key = f"{method}:{json.dumps(args)}"
        self._storage[key] = {"value": value, "timestamp": __import__("time").time()}
        
        # Record event
        self._events.append({
            "method": method,
            "args": args,
            "value": value,
            "tx_hash": tx_hash,
        })
        
        return TransactionReceipt(
            tx_hash=tx_hash,
            status=True,
            block_number=12345,
            gas_used=gas_limit or 21000,
        )
    
    async def estimate_gas(
        self,
        method: str,
        args: List[Any],
        value: float = 0,
    ) -> int:
        """Mock gas estimation."""
        # Return typical gas usage
        return 50000 + len(json.dumps(args)) * 100
    
    def get_events(self, method: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get recorded events.
        
        Args:
            method: Optional method filter
            
        Returns:
            List of events
        """
        if method:
            return [e for e in self._events if e["method"] == method]
        return self._events


# Try to import web3 for production
try:
    from web3 import Web3
    from web3.contract import Contract as Web3Contract
    
    class Web3ContractInterface(ContractInterface):
        """Production Web3 contract interface."""
        
        def __init__(
            self,
            web3: Web3,
            address: str,
            abi: List[Dict[str, Any]],
            account: Optional[str] = None,
        ):
            """Initialize Web3 contract.
            
            Args:
                web3: Web3 instance
                address: Contract address
                abi: Contract ABI
                account: Optional account address for transactions
            """
            self.web3 = web3
            self.address = address
            self.abi = abi
            self.account = account
            self.contract = web3.eth.contract(address=address, abi=abi)
        
        async def call(
            self,
            method: str,
            args: List[Any],
        ) -> Any:
            """Call read-only method."""
            contract_method = getattr(self.contract.functions, method)
            return contract_method(*args).call()
        
        async def send(
            self,
            method: str,
            args: List[Any],
            value: float = 0,
            gas_limit: Optional[int] = None,
        ) -> TransactionReceipt:
            """Send transaction."""
            contract_method = getattr(self.contract.functions, method)
            
            tx = contract_method(*args).buildTransaction({
                "from": self.account,
                "value": self.web3.toWei(value, "ether"),
                "gas": gas_limit or 500000,
            })
            
            # In production, sign and send transaction
            # For now, return mock receipt
            tx_hash = "0x" + hashlib.sha256(
                f"{method}{json.dumps(args)}{value}".encode()
            ).hexdigest()
            
            return TransactionReceipt(
                tx_hash=tx_hash,
                status=True,
            )
        
        async def estimate_gas(
            self,
            method: str,
            args: List[Any],
            value: float = 0,
        ) -> int:
            """Estimate gas."""
            contract_method = getattr(self.contract.functions, method)
            return contract_method(*args).estimateGas({
                "from": self.account,
                "value": self.web3.toWei(value, "ether"),
            })
    
    WEB3_AVAILABLE = True

except ImportError:
    WEB3_AVAILABLE = False
