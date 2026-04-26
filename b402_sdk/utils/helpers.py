"""Helper utilities for b402 SDK."""

import re
from typing import Optional


def estimate_gas(
    chunk_count: int,
    network_name: str = "ethereum",
) -> dict:
    """Estimate gas costs for a transaction.
    
    Args:
        chunk_count: Number of chunks
        network_name: Blockchain network name
        
    Returns:
        Dict with gas estimates
    """
    # Base costs
    escrow_deposit_gas = 50000
    escrow_refund_gas = 40000
    payment_gas = 30000
    claim_gas = 45000
    
    total_payment_gas = payment_gas * chunk_count
    
    # Success case
    success_gas = escrow_deposit_gas + total_payment_gas + escrow_refund_gas
    
    # Abort case
    abort_gas = escrow_deposit_gas + payment_gas + claim_gas
    
    # Average case (50% abort after half)
    avg_gas = (success_gas + abort_gas) / 2
    
    # Gas prices (gwei) - approximate
    gas_prices = {
        "ethereum": 30,
        "polygon": 30,
        "arbitrum": 0.5,
        "localhost": 1,
    }
    
    gas_price = gas_prices.get(network_name, 30)
    
    return {
        "success_case_gas": success_gas,
        "abort_case_gas": abort_gas,
        "average_gas": avg_gas,
        "gas_price_gwei": gas_price,
        "success_cost_eth": success_gas * gas_price / 1e9,
        "abort_cost_eth": abort_gas * gas_price / 1e9,
    }


def format_payment(
    amount: float,
    token: str = "ETH",
    decimals: int = 6,
) -> str:
    """Format payment amount for display.
    
    Args:
        amount: Payment amount
        token: Token symbol
        decimals: Decimal places
        
    Returns:
        Formatted string
    """
    return f"{amount:.{decimals}f} {token}"


def parse_payment(formatted: str) -> tuple:
    """Parse payment string.
    
    Args:
        formatted: Formatted payment string (e.g., "1.5 ETH")
        
    Returns:
        Tuple of (amount, token)
    """
    match = re.match(r"([\d.]+)\s*(\w+)", formatted.strip())
    if not match:
        raise ValueError(f"Invalid payment format: {formatted}")
    
    amount = float(match.group(1))
    token = match.group(2)
    
    return amount, token


def compute_chunk_count(
    total_payment: float,
    latency_target: float = 5.0,
    fairness_target: float = 0.1,
    latency_per_chunk: float = 0.5,
) -> int:
    """Compute optimal chunk count based on trade-offs.
    
    Args:
        total_payment: Total payment amount
        latency_target: Target latency in seconds
        fairness_target: Target overcompensation ratio (0.1 = 10%)
        latency_per_chunk: Latency per chunk in seconds
        
    Returns:
        Optimal chunk count
    """
    # Latency constraint: n <= latency_target / latency_per_chunk
    max_by_latency = int(latency_target / latency_per_chunk)
    
    # Fairness constraint: 1/n <= fairness_target
    # n >= 1 / fairness_target
    min_by_fairness = int(1 / fairness_target)
    
    # Find balance
    optimal = max(min_by_fairness, min(max_by_latency, 20))
    
    # Adjust by payment size
    if total_payment < 10:
        optimal = min(optimal, 5)
    elif total_payment > 100:
        optimal = min(optimal + 5, 50)
    
    return optimal


def validate_address(address: str) -> bool:
    """Validate Ethereum-style address.
    
    Args:
        address: Address string
        
    Returns:
        True if valid
    """
    if not address.startswith("0x"):
        return False
    
    if len(address) != 42:
        return False
    
    try:
        int(address, 16)
        return True
    except ValueError:
        return False


def compute_timeout(
    chunk_count: int,
    network_latency: float = 0.1,
    blockchain_latency: float = 0.2,
    safety_margin: float = 2.0,
) -> float:
    """Compute recommended timeout based on parameters.
    
    Args:
        chunk_count: Number of chunks
        network_latency: Network latency per request (seconds)
        blockchain_latency: Blockchain confirmation time (seconds)
        safety_margin: Safety multiplier
        
    Returns:
        Recommended timeout in seconds
    """
    # Time per chunk: request + response + blockchain
    time_per_chunk = 2 * network_latency + blockchain_latency
    
    # Total time
    total_time = chunk_count * time_per_chunk
    
    # Add safety margin
    return total_time * safety_margin


def calculate_capital_efficiency(
    escrow_multiplier: float,
    chunk_count: int,
    success_probability: float = 0.95,
) -> dict:
    """Calculate capital efficiency metrics.
    
    Args:
        escrow_multiplier: Escrow multiplier
        chunk_count: Number of chunks
        success_probability: Probability of successful completion
        
    Returns:
        Dict with capital efficiency metrics
    """
    # Sequential mode: average lockup
    avg_chunks_before_abort = chunk_count * (1 - success_probability) / 2
    sequential_lockup = escrow_multiplier / chunk_count * (1 + avg_chunks_before_abort)
    
    # Atomic mode: full lockup
    atomic_lockup = escrow_multiplier
    
    # Effective lockup considering success rate
    effective_lockup = (
        success_probability * sequential_lockup +
        (1 - success_probability) * atomic_lockup
    )
    
    return {
        "sequential_lockup": sequential_lockup,
        "atomic_lockup": atomic_lockup,
        "effective_lockup": effective_lockup,
        "success_probability": success_probability,
    }
