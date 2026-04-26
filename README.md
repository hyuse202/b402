# b402 HYBRID

Trust-Minimized Atomic Payment Protocol for Autonomous HTTP Commerce

## Overview

b402 HYBRID is a novel protocol achieving economically enforced atomicity for Agentic Commerce without Trusted Execution Environments (TEE). It combines:

- **Adaptor Signatures** - Cryptographic atomic signature-secret exchange
- **Escrow Mechanism** - Server compensation on client abort
- **Progressive Delivery** - Chunk-based payment for streaming APIs

## Key Results

| Metric | Value |
|--------|-------|
| Success Rate | 94% (5% malicious clients) |
| E2E Latency | 3.8-6.8 seconds |
| Server Overcompensation | 10% (1/n) |
| Capital Efficiency | 1.2x (sequential), 3.0x (atomic) |

## Repository Structure

```
b402/
├── b402_sdk/           # Python SDK
│   ├── core/           # Core protocol
│   ├── client/         # Client SDK
│   ├── server/         # Server SDK
│   ├── crypto/         # Adaptor signatures
│   ├── blockchain/     # Smart contracts
│   └── tests/          # Unit tests
├── b402_paper_v2.tex   # Paper source
├── b402_simulator.py   # Simulation code
└── charts/             # Generated charts
```

## Quick Start

### Install SDK

```bash
cd b402_sdk
pip install -e .
```

### Client Usage

```python
from b402_sdk import B402Client, B402Config

client = B402Client(B402Config.for_testnet())
result = await client.purchase(
    url="https://api.example.com/data",
    payment=10.0,
)
```

### Server Usage

```python
from b402_sdk import B402Server, B402Config

server = B402Server(B402Config.for_testnet())

@server.endpoint("/data", price=10.0, chunk_count=10)
async def handle_data(request, chunk):
    return {"data": f"chunk_{chunk}"}
```

## Protocol Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| Escrow Multiplier | 2.0 | Escrow = 2 × payment_per_chunk |
| Chunk Count | 10 | Number of progressive chunks |
| Timeout | 30s | Maximum transaction duration |

## Security

- **Atomicity**: Under discrete logarithm assumption
- **Fairness**: Server receives ≥ work + 1/n
- **Bounded Termination**: O(n × (t_final + Δ))

## License

MIT License - See [LICENSE](LICENSE)

## Author

Tan Huy - University of Economics Ho Chi Minh City
