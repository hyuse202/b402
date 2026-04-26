"""
b402 SDK Command Line Interface
"""

import argparse
import asyncio
import json
import sys
from typing import Optional

from .core import B402Config
from .core.types import ProtocolMode
from .utils.helpers import (
    estimate_gas,
    format_payment,
    compute_chunk_count,
    calculate_capital_efficiency,
)


def cmd_estimate(args):
    """Estimate transaction costs."""
    print("=== b402 Transaction Estimator ===\n")
    
    chunk_count = args.chunks or compute_chunk_count(
        total_payment=args.payment,
        latency_target=args.latency,
        fairness_target=0.1,
    )
    
    # Gas estimation
    gas = estimate_gas(chunk_count, args.network)
    
    print(f"Payment: {format_payment(args.payment, args.token)}")
    print(f"Chunks: {chunk_count}")
    print(f"Escrow Required: {format_payment(args.payment * 2, args.token)}")
    
    print(f"\nGas Estimation ({args.network.title()}):")
    print(f"  Success Case: {gas['success_case_gas']:,} gas")
    print(f"  Abort Case: {gas['abort_case_gas']:,} gas")
    print(f"  Average: {gas['average_gas']:,} gas")
    
    print(f"\nCost Estimation (gas price: {gas['gas_price_gwei']} gwei):")
    print(f"  Success Case: {gas['success_cost_eth']:.6f} ETH")
    print(f"  Abort Case: {gas['abort_cost_eth']:.6f} ETH")
    
    # Capital efficiency
    cap = calculate_capital_efficiency(2.0, chunk_count, 0.94)
    
    print(f"\nCapital Efficiency:")
    print(f"  Sequential Lockup: {cap['sequential_lockup']:.2f}x")
    print(f"  Atomic Lockup: {cap['atomic_lockup']:.2f}x")
    print(f"  Effective Lockup: {cap['effective_lockup']:.2f}x")


def cmd_config(args):
    """Generate configuration file."""
    config_data = {
        "network": args.network,
        "rpc_url": args.rpc_url or f"https://rpc.{args.network}.org",
        "vault_address": args.vault_address,
        "escrow_multiplier": args.multiplier,
        "default_chunk_count": args.chunks,
        "network_latency_ms": args.network_latency,
        "blockchain_latency_ms": args.blockchain_latency,
        "timeout_seconds": args.timeout,
    }
    
    if args.output:
        with open(args.output, "w") as f:
            json.dump(config_data, f, indent=2)
        print(f"Configuration saved to {args.output}")
    else:
        print(json.dumps(config_data, indent=2))


def cmd_chunks(args):
    """Compute optimal chunk count."""
    n = compute_chunk_count(
        total_payment=args.payment,
        latency_target=args.latency,
        fairness_target=args.fairness,
    )
    
    print(f"Optimal Chunk Count: {n}")
    print(f"  Payment: {args.payment}")
    print(f"  Latency Target: {args.latency}s")
    print(f"  Fairness Target: {args.fairness * 100}%")
    
    # Show trade-off
    print(f"\nTrade-off Analysis:")
    print(f"  Overcompensation: {100/n:.1f}%")
    print(f"  Estimated Latency: {n * 0.5:.1f}s")


async def purchase_async(args):
    """Async purchase implementation."""
    from . import B402Client
    
    config = B402Config.for_testnet()
    if args.rpc_url:
        config.rpc_url = args.rpc_url
    
    client = B402Client(config)
    
    print(f"Purchasing from {args.url}...")
    print(f"Payment: {args.payment} tokens")
    
    result = await client.purchase(
        url=args.url,
        payment=args.payment,
        chunk_count=args.chunks,
        timeout=args.timeout,
    )
    
    print(f"\nResult:")
    print(f"  Success: {result.success}")
    print(f"  Chunks: {result.chunks_delivered}/{result.total_chunks}")
    print(f"  Latency: {result.latency_seconds:.2f}s")
    
    if not result.success:
        print(f"  Abort Reason: {result.abort_reason}")
        print(f"  Server Overcompensation: {result.server_overcompensation}")


def cmd_purchase(args):
    """Execute a purchase."""
    asyncio.run(purchase_async(args))


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="b402",
        description="b402 SDK - Trust-Minimized Atomic Payment CLI",
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Estimate command
    est_parser = subparsers.add_parser("estimate", help="Estimate transaction costs")
    est_parser.add_argument("--payment", "-p", type=float, required=True, help="Payment amount")
    est_parser.add_argument("--chunks", "-n", type=int, help="Number of chunks")
    est_parser.add_argument("--latency", "-l", type=float, default=5.0, help="Target latency (seconds)")
    est_parser.add_argument("--network", choices=["ethereum", "polygon", "arbitrum"], default="ethereum")
    est_parser.add_argument("--token", default="ETH", help="Token symbol")
    est_parser.set_defaults(func=cmd_estimate)
    
    # Config command
    cfg_parser = subparsers.add_parser("config", help="Generate configuration")
    cfg_parser.add_argument("--network", default="sepolia")
    cfg_parser.add_argument("--rpc-url", help="RPC endpoint URL")
    cfg_parser.add_argument("--vault-address", help="Vault contract address")
    cfg_parser.add_argument("--multiplier", type=float, default=2.0)
    cfg_parser.add_argument("--chunks", type=int, default=10)
    cfg_parser.add_argument("--network-latency", type=int, default=100)
    cfg_parser.add_argument("--blockchain-latency", type=int, default=200)
    cfg_parser.add_argument("--timeout", type=float, default=30.0)
    cfg_parser.add_argument("--output", "-o", help="Output file path")
    cfg_parser.set_defaults(func=cmd_config)
    
    # Chunks command
    chunk_parser = subparsers.add_parser("chunks", help="Compute optimal chunk count")
    chunk_parser.add_argument("--payment", "-p", type=float, required=True)
    chunk_parser.add_argument("--latency", "-l", type=float, default=5.0)
    chunk_parser.add_argument("--fairness", "-f", type=float, default=0.1)
    chunk_parser.set_defaults(func=cmd_chunks)
    
    # Purchase command
    buy_parser = subparsers.add_parser("purchase", help="Execute a purchase")
    buy_parser.add_argument("--url", "-u", required=True, help="API endpoint URL")
    buy_parser.add_argument("--payment", "-p", type=float, required=True)
    buy_parser.add_argument("--chunks", "-n", type=int, default=10)
    buy_parser.add_argument("--timeout", "-t", type=float, default=30.0)
    buy_parser.add_argument("--rpc-url", help="Blockchain RPC URL")
    buy_parser.set_defaults(func=cmd_purchase)
    
    args = parser.parse_args()
    
    if args.command is None:
        parser.print_help()
        sys.exit(1)
    
    args.func(args)


if __name__ == "__main__":
    main()
