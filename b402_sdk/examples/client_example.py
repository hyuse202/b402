"""
b402 SDK Examples - Client Usage

This example demonstrates how to use the b402 client SDK
to make atomic payments as an AI agent.
"""

import asyncio
from b402_sdk import B402Client, B402Config
from b402_sdk.core.types import Chunk


async def basic_purchase():
    """Basic purchase example."""
    print("=== Basic Purchase Example ===\n")
    
    # Create client with testnet config
    config = B402Config.for_testnet()
    client = B402Client(config)
    
    # Make a purchase
    result = await client.purchase(
        url="https://api.example.com/data",
        payment=10.0,  # 10 tokens
    )
    
    print(f"Success: {result.success}")
    print(f"Total Payment: {result.total_payment}")
    print(f"Chunks Delivered: {result.chunks_delivered}/{result.total_chunks}")
    print(f"Latency: {result.latency_seconds:.2f}s")
    
    if not result.success:
        print(f"Abort Reason: {result.abort_reason}")
        print(f"Server Overcompensation: {result.server_overcompensation}")


async def purchase_with_callbacks():
    """Purchase with chunk and progress callbacks."""
    print("\n=== Purchase with Callbacks ===\n")
    
    config = B402Config.for_testnet()
    client = B402Client(config)
    
    # Define callbacks
    def on_chunk(chunk: Chunk):
        print(f"📦 Received chunk {chunk.index + 1}/{chunk.total}")
    
    def on_progress(progress: float):
        print(f"⏳ Progress: {progress:.1f}%")
    
    # Make purchase with callbacks
    result = await client.purchase(
        url="https://api.example.com/stream",
        payment=50.0,
        chunk_count=20,
        on_chunk=on_chunk,
        on_progress=on_progress,
    )
    
    print(f"\n✅ Completed: {result.success}")


async def estimate_costs():
    """Estimate transaction costs."""
    print("\n=== Cost Estimation ===\n")
    
    config = B402Config.for_testnet()
    client = B402Client(config)
    
    # Estimate cost for a transaction
    cost = client.estimate_cost(
        payment=100.0,
        chunk_count=10,
    )
    
    print(f"Payment: {cost['payment']} tokens")
    print(f"Escrow Required: {cost['escrow_required']} tokens")
    print(f"Payment per Chunk: {cost['payment_per_chunk']} tokens")
    print(f"Estimated Latency: {cost['estimated_latency']:.2f}s")
    
    # Estimate refund on abort
    refund = client.estimate_refund_on_abort(
        payment=100.0,
        chunk_count=10,
        abort_after_chunk=3,
    )
    
    print(f"\nIf abort after chunk 3:")
    print(f"  Server Receives: {refund['server_receives']} tokens")
    print(f"  Client Spent: {refund['client_spent']} tokens")
    print(f"  Fairness Gap: {refund['fairness_gap']} tokens")


async def concurrent_purchases():
    """Make multiple purchases concurrently."""
    print("\n=== Concurrent Purchases ===\n")
    
    config = B402Config.for_testnet()
    client = B402Client(config)
    
    # Create multiple purchase tasks
    tasks = [
        client.purchase(
            url=f"https://api{i}.example.com/data",
            payment=10.0,
        )
        for i in range(3)
    ]
    
    # Execute concurrently
    results = await asyncio.gather(*tasks)
    
    for i, result in enumerate(results):
        status = "✅" if result.success else "❌"
        print(f"API {i}: {status} Latency: {result.latency_seconds:.2f}s")


async def main():
    """Run all examples."""
    await basic_purchase()
    await purchase_with_callbacks()
    await estimate_costs()
    await concurrent_purchases()


if __name__ == "__main__":
    asyncio.run(main())
