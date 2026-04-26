# b402 SDK

Trust-Minimized Atomic Payment SDK for Autonomous HTTP Commerce

## 📖 Overview

b402 SDK provides a complete implementation of the b402 HYBRID protocol for atomic payments in Agentic Commerce. It combines adaptor signatures with escrow mechanism and progressive delivery to achieve economically enforced atomicity without Trusted Execution Environments (TEE).

### Key Features

- 🔐 **Adaptor Signatures** - Cryptographic atomic signature-secret exchange
- 💰 **Escrow Mechanism** - Server compensation on client abort
- 📦 **Progressive Delivery** - Chunk-based payment for streaming APIs
- ⛓️ **Blockchain Integration** - Smart contract for escrow management
- 🤖 **AI Agent Ready** - Designed for autonomous M2M commerce

## 🚀 Installation

```bash
# From source
cd b402_sdk
pip install -e .

# With all dependencies
pip install -e ".[all]"
```

## 📚 Quick Start

### Client SDK (AI Agent)

```python
from b402_sdk import B402Client, B402Config

# Create client
config = B402Config.for_testnet()
client = B402Client(config)

# Make atomic purchase
result = await client.purchase(
    url="https://api.example.com/data",
    payment=10.0,  # 10 tokens
)

print(f"Success: {result.success}")
print(f"Latency: {result.latency_seconds:.2f}s")
```

### Server SDK (API Provider)

```python
from b402_sdk import B402Server, B402Config

# Create server
config = B402Config.for_testnet()
server = B402Server(config)

# Register paid endpoint
@server.endpoint("/data", price=10.0, chunks=10)
async def handle_data(request_data, chunk_index):
    return {"data": f"chunk_{chunk_index}"}

# Get statistics
stats = server.get_statistics()
```

## 🏗️ Architecture

```
b402_sdk/
├── core/               # Core protocol implementation
│   ├── protocol.py     # Main protocol logic
│   ├── config.py       # Configuration
│   └── types.py        # Type definitions
├── client/             # Client SDK
│   ├── client.py       # High-level client API
│   └── session.py      # Session management
├── server/             # Server SDK
│   ├── server.py       # High-level server API
│   └── endpoint.py     # Endpoint configuration
├── crypto/             # Cryptographic primitives
│   └── adaptor.py      # Adaptor signatures
├── blockchain/         # Blockchain integration
│   ├── vault.py        # Vault contract interface
│   └── contract.py     # Generic contract interface
├── utils/              # Utilities
│   └── helpers.py      # Helper functions
├── contracts/          # Solidity contracts
│   └── B402Vault.sol   # Escrow vault contract
├── examples/           # Usage examples
│   ├── client_example.py
│   └── server_example.py
└── tests/              # Unit tests
    ├── test_protocol.py
    └── test_crypto.py
```

## 📋 API Reference

### B402Client

```python
class B402Client:
    def __init__(self, config: B402Config, private_key: bytes = None)
    
    async def purchase(
        url: str,
        payment: float,
        chunk_count: int = None,
        mode: ProtocolMode = ProtocolMode.SEQUENTIAL,
        timeout: float = None,
        headers: dict = None,
        on_chunk: Callable[[Chunk], None] = None,
        on_progress: Callable[[float], None] = None,
    ) -> TransactionResult
    
    def estimate_cost(payment: float, chunk_count: int = None) -> dict
    def estimate_refund_on_abort(payment: float, chunk_count: int, abort_after_chunk: int) -> dict
```

### B402Server

```python
class B402Server:
    def __init__(self, config: B402Config, private_key: bytes = None)
    
    def endpoint(path: str, price: float, chunks: int = 10, timeout: float = 30.0) -> Callable
    
    def register_endpoint(config: EndpointConfig, handler: Callable) -> None
    
    async def process_request(
        path: str,
        pre_signature: bytes,
        chunk_index: int,
        request_data: bytes = None,
    ) -> ChunkResult
    
    def get_statistics() -> dict
```

### B402Config

```python
class B402Config:
    # Network configuration
    network: Network
    rpc_url: str
    vault_address: str
    
    # Protocol parameters
    escrow_multiplier: float = 2.0
    default_chunk_count: int = 10
    
    # Timing
    network_latency_ms: int = 100
    blockchain_latency_ms: int = 200
    timeout_seconds: float = 30.0
    
    # Factory methods
    @classmethod
    def for_mainnet(cls, rpc_url: str, vault_address: str) -> B402Config
    
    @classmethod
    def for_testnet(cls, rpc_url: str = "https://rpc.sepolia.org") -> B402Config
    
    @classmethod
    def for_localhost(cls, rpc_url: str = "http://localhost:8545") -> B402Config
```

## 🔧 Configuration

### Environment Variables

```bash
# Blockchain RPC
B402_RPC_URL=https://rpc.sepolia.org

# Vault contract address
B402_VAULT_ADDRESS=0x...

# Private key (optional)
B402_PRIVATE_KEY=0x...
```

### Configuration File

```yaml
# b402_config.yaml
network: ethereum_sepolia
rpc_url: https://rpc.sepolia.org
vault_address: "0x..."

escrow_multiplier: 2.0
default_chunk_count: 10

network_latency_ms: 100
blockchain_latency_ms: 200
timeout_seconds: 30.0
```

## 🧪 Testing

```bash
# Run all tests
pytest b402_sdk/tests/ -v

# Run with coverage
pytest b402_sdk/tests/ --cov=b402_sdk

# Run specific test file
pytest b402_sdk/tests/test_protocol.py -v
```

## 📊 Protocol Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `escrow_multiplier` | 2.0 | Escrow amount = multiplier × payment_per_chunk |
| `chunk_count` | 10 | Number of chunks for progressive delivery |
| `timeout_seconds` | 30.0 | Maximum transaction duration |
| `network_latency_ms` | 100 | Expected network latency |
| `blockchain_latency_ms` | 200 | Expected blockchain confirmation time |

## 🔒 Security

### Security Properties

1. **Atomicity** - No party can obtain benefits without fulfilling obligations
2. **Fairness** - Server receives ≥ work_delivered + 1/n
3. **Bounded Termination** - Protocol terminates within timeout

### Threat Model

- **Malicious Client**: Can abort, withhold secrets, replay signatures
- **Malicious Server**: Can deliver invalid results, withhold signatures
- **Network Adversary**: Can delay messages up to Δ, reorder within Δ

### Mitigations

| Attack | Mitigation |
|--------|------------|
| Replay | Unique depositId + chunkIndex |
| MITM | TLS 1.3 encryption |
| DoS | Escrow deposit required |
| Griefing | Escrow claim compensates server |

## 📜 Smart Contract

### Deploy B402Vault

```bash
# Using Hardhat
cd contracts
npx hardhat compile
npx hardhat deploy --network sepolia

# Or using Foundry
forge create B402Vault.sol:B402Vault --rpc-url $RPC_URL --private-key $PRIVATE_KEY
```

### Contract ABI

See `contracts/B402Vault.json` for the full ABI.

## 📖 Examples

### Progressive Delivery

```python
async def on_chunk(chunk: Chunk):
    print(f"Received {chunk.index + 1}/{chunk.total}")
    # Process chunk incrementally

result = await client.purchase(
    url="https://api.example.com/stream",
    payment=100.0,
    chunk_count=20,
    on_chunk=on_chunk,
)
```

### Concurrent Purchases

```python
tasks = [
    client.purchase(f"https://api{i}.example.com/data", payment=10.0)
    for i in range(5)
]

results = await asyncio.gather(*tasks)
```

### Dynamic Pricing

```python
from b402_sdk.server import PricingModel

config = EndpointConfig(
    path="/dynamic",
    price=1.0,  # 1 token per chunk
    chunk_count=10,
    pricing_model=PricingModel.PER_CHUNK,
)
```

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing`)
5. Open Pull Request

## 📄 License

MIT License - see [LICENSE](LICENSE)

## 📚 References

- [b402 HYBRID Paper](https://arxiv.org) - Full protocol specification
- [Adaptor Signatures](https://github.com/apoelstra/scriptless-scripts) - Original concept
- [HTTP 402](https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/402) - Payment Required

## 🆘 Support

- 📧 Email: huybui.31241025366@st.ueh.edu.vn
- 💬 Discord: b402 Protocol
- 📖 Documentation: https://b402.hyuse.me/docs
