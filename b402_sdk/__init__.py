"""
b402 HYBRID SDK - Trust-Minimized Atomic Payment for Autonomous HTTP Commerce

A complete SDK for implementing b402 protocol in Agentic Commerce applications.

Features:
- Adaptor signature generation and verification
- Progressive delivery with chunk-based payments
- Escrow management via smart contracts
- Client and Server SDKs

Usage:
    from b402_sdk import B402Client, B402Server, B402Config
    
    # Client side
    client = B402Client(config)
    result = await client.purchase("https://api.example.com/data", payment=10.0)
    
    # Server side
    server = B402Server(config)
    await server.register_endpoint("/data", handler)
"""

__version__ = "1.0.0"
__author__ = "Tan Huy"
__license__ = "MIT"

from .core.protocol import B402Protocol
from .core.config import B402Config
from .client.client import B402Client
from .server.server import B402Server
from .crypto.adaptor import AdaptorSigner
from .blockchain.vault import B402Vault

__all__ = [
    "B402Protocol",
    "B402Config",
    "B402Client",
    "B402Server",
    "AdaptorSigner",
    "B402Vault",
]
