"""
b402 SDK Examples - Server Usage

This example demonstrates how to use the b402 server SDK
to accept atomic payments as an API provider.
"""

import asyncio
from b402_sdk import B402Server, B402Config
from b402_sdk.server import EndpointConfig


async def basic_server():
    """Basic server setup example."""
    print("=== Basic Server Example ===\n")
    
    # Create server with testnet config
    config = B402Config.for_testnet()
    server = B402Server(config)
    
    # Register endpoint using decorator
    @server.endpoint("/data", price=10.0, chunks=10)
    async def handle_data(request_data, chunk_index):
        """Handle data request."""
        # Simulate processing
        await asyncio.sleep(0.1)
        
        # Return chunk data
        return {
            "chunk": chunk_index,
            "data": f"processed_data_{chunk_index}",
        }
    
    print(f"Registered endpoint: /data")
    print(f"Price: 10.0 tokens")
    print(f"Chunks: 10")
    
    # Get statistics
    stats = server.get_statistics()
    print(f"\nServer Statistics:")
    print(f"  Endpoints: {stats['endpoints_registered']}")


async def manual_registration():
    """Manual endpoint registration."""
    print("\n=== Manual Registration ===\n")
    
    config = B402Config.for_testnet()
    server = B402Server(config)
    
    # Define handler
    async def stream_handler(request_data, chunk_index):
        return {"stream": f"chunk_{chunk_index}"}
    
    # Create endpoint config
    endpoint_config = EndpointConfig(
        path="/stream",
        price=50.0,
        chunk_count=20,
        timeout=60.0,
    )
    
    # Register manually
    server.register_endpoint(endpoint_config, stream_handler)
    
    print(f"Registered: {endpoint_config.path}")
    print(f"Price per chunk: {endpoint_config.price_per_chunk}")


async def process_payment_request():
    """Process a payment request."""
    print("\n=== Process Payment Request ===\n")
    
    config = B402Config.for_testnet()
    server = B402Server(config)
    
    # Register endpoint
    @server.endpoint("/api", price=20.0, chunks=10)
    async def api_handler(request_data, chunk_index):
        return {"result": f"data_{chunk_index}"}
    
    # Simulate processing a chunk request
    result = await server.process_request(
        path="/api",
        pre_signature=b"mock_pre_sig",
        chunk_index=0,
        request_data=b"request_data",
    )
    
    print(f"Success: {result.success}")
    print(f"Chunk Index: {result.chunk_index}")
    print(f"Payment Received: {result.payment_received}")
    
    if result.error:
        print(f"Error: {result.error}")


async def server_statistics():
    """Display server statistics."""
    print("\n=== Server Statistics ===\n")
    
    config = B402Config.for_testnet()
    server = B402Server(config)
    
    # Register multiple endpoints
    @server.endpoint("/api1", price=10.0)
    async def api1(request, chunk):
        return {"data": "api1"}
    
    @server.endpoint("/api2", price=20.0, chunks=20)
    async def api2(request, chunk):
        return {"data": "api2"}
    
    @server.endpoint("/api3", price=50.0, chunks=50)
    async def api3(request, chunk):
        return {"data": "api3"}
    
    # Get statistics
    stats = server.get_statistics()
    
    print(f"Total Endpoints: {stats['endpoints_registered']}")
    print(f"Total Sessions: {stats['total_sessions']}")
    print(f"Total Payments: {stats['total_payments_received']}")
    
    print("\nRegistered Endpoints:")
    for path in server.endpoints:
        ep = server.endpoints[path]
        print(f"  {path}: {ep.price} tokens, {ep.chunk_count} chunks")


async def pricing_models():
    """Different pricing models."""
    print("\n=== Pricing Models ===\n")
    
    from b402_sdk.server.endpoint import PricingModel
    
    config = B402Config.for_testnet()
    server = B402Server(config)
    
    # Fixed price model
    fixed_config = EndpointConfig(
        path="/fixed",
        price=10.0,
        pricing_model=PricingModel.FIXED,
    )
    
    # Per-chunk pricing
    per_chunk_config = EndpointConfig(
        path="/per_chunk",
        price=1.0,  # 1 token per chunk
        chunk_count=10,
        pricing_model=PricingModel.PER_CHUNK,
    )
    
    server.register_endpoint(fixed_config, lambda r, c: {"data": "fixed"})
    server.register_endpoint(per_chunk_config, lambda r, c: {"data": "chunk"})
    
    print("Fixed Pricing:")
    print(f"  Total: {fixed_config.price} tokens")
    print(f"  Per Chunk: {fixed_config.price_per_chunk} tokens")
    
    print("\nPer-Chunk Pricing:")
    print(f"  Per Chunk: {per_chunk_config.price} tokens")
    print(f"  Total (10 chunks): {per_chunk_config.price * per_chunk_config.chunk_count} tokens")


async def main():
    """Run all examples."""
    await basic_server()
    await manual_registration()
    await process_payment_request()
    await server_statistics()
    await pricing_models()


if __name__ == "__main__":
    asyncio.run(main())
