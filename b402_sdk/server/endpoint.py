"""Server endpoint configuration and management."""

from dataclasses import dataclass, field
from typing import Callable, Any, Dict, Optional
from enum import Enum


class PricingModel(Enum):
    """Pricing model for endpoints."""
    FIXED = "fixed"  # Fixed price per request
    PER_CHUNK = "per_chunk"  # Price per chunk
    DYNAMIC = "dynamic"  # Dynamic pricing via handler


@dataclass
class EndpointConfig:
    """Configuration for a payment endpoint."""
    
    path: str
    price: float
    chunk_count: int = 10
    pricing_model: PricingModel = PricingModel.FIXED
    timeout: float = 30.0
    max_concurrent: int = 100
    requires_auth: bool = False
    rate_limit: Optional[int] = None  # Requests per minute
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """Validate configuration."""
        if self.price < 0:
            raise ValueError("Price must be non-negative")
        
        if self.chunk_count < 1:
            raise ValueError("Chunk count must be >= 1")
        
        if self.timeout < 1:
            raise ValueError("Timeout must be >= 1 second")
    
    @property
    def price_per_chunk(self) -> float:
        """Price per chunk."""
        if self.pricing_model == PricingModel.PER_CHUNK:
            return self.price
        return self.price / self.chunk_count
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "path": self.path,
            "price": self.price,
            "chunk_count": self.chunk_count,
            "pricing_model": self.pricing_model.value,
            "timeout": self.timeout,
            "max_concurrent": self.max_concurrent,
            "requires_auth": self.requires_auth,
            "rate_limit": self.rate_limit,
            "metadata": self.metadata,
        }


@dataclass
class Endpoint:
    """Payment endpoint with handler."""
    
    config: EndpointConfig
    handler: Callable
    request_count: int = 0
    total_revenue: float = 0.0
    error_count: int = 0
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate."""
        if self.request_count == 0:
            return 1.0
        return 1.0 - (self.error_count / self.request_count)
    
    @property
    def average_revenue(self) -> float:
        """Calculate average revenue per request."""
        if self.request_count == 0:
            return 0.0
        return self.total_revenue / self.request_count
    
    def record_request(self, success: bool, revenue: float = 0.0) -> None:
        """Record a request.
        
        Args:
            success: Whether request succeeded
            revenue: Revenue from request
        """
        self.request_count += 1
        self.total_revenue += revenue
        
        if not success:
            self.error_count += 1
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            **self.config.to_dict(),
            "request_count": self.request_count,
            "total_revenue": self.total_revenue,
            "error_count": self.error_count,
            "success_rate": self.success_rate,
            "average_revenue": self.average_revenue,
        }


@dataclass
class EndpointRegistry:
    """Registry for managing multiple endpoints."""
    
    endpoints: Dict[str, Endpoint] = field(default_factory=dict)
    
    def register(self, config: EndpointConfig, handler: Callable) -> Endpoint:
        """Register a new endpoint.
        
        Args:
            config: Endpoint configuration
            handler: Handler function
            
        Returns:
            Registered Endpoint
        """
        endpoint = Endpoint(config=config, handler=handler)
        self.endpoints[config.path] = endpoint
        return endpoint
    
    def unregister(self, path: str) -> Optional[Endpoint]:
        """Unregister an endpoint.
        
        Args:
            path: Endpoint path
            
        Returns:
            Removed Endpoint or None
        """
        return self.endpoints.pop(path, None)
    
    def get(self, path: str) -> Optional[Endpoint]:
        """Get an endpoint by path.
        
        Args:
            path: Endpoint path
            
        Returns:
            Endpoint or None
        """
        return self.endpoints.get(path)
    
    def list_all(self) -> list:
        """List all endpoints.
        
        Returns:
            List of Endpoints
        """
        return list(self.endpoints.values())
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get aggregate statistics.
        
        Returns:
            Dict with statistics
        """
        total_requests = sum(e.request_count for e in self.endpoints.values())
        total_revenue = sum(e.total_revenue for e in self.endpoints.values())
        total_errors = sum(e.error_count for e in self.endpoints.values())
        
        return {
            "total_endpoints": len(self.endpoints),
            "total_requests": total_requests,
            "total_revenue": total_revenue,
            "total_errors": total_errors,
            "overall_success_rate": 1.0 - (total_errors / total_requests) if total_requests > 0 else 1.0,
            "endpoints": {path: ep.to_dict() for path, ep in self.endpoints.items()},
        }
