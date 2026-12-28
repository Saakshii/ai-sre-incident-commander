from dataclasses import dataclass


@dataclass(frozen=True)
class ServiceMetric:
    service: str
    status: str
    request_volume: int
    error_rate: float
    response_latency_ms: int
    simulated: bool

    def as_dict(self) -> dict:
        return {
            "service": self.service,
            "status": self.status,
            "request_volume": self.request_volume,
            "error_rate": self.error_rate,
            "response_latency_ms": self.response_latency_ms,
            "simulated": self.simulated,
        }


def get_service_metrics() -> list[dict]:
    return [
        ServiceMetric("API Gateway", "Degraded", 1240, 4.8, 920, True).as_dict(),
        ServiceMetric("Payment Service", "Degraded", 680, 7.2, 1150, True).as_dict(),
        ServiceMetric("Order Service", "Healthy", 540, 1.1, 260, True).as_dict(),
        ServiceMetric("Inventory Service", "Healthy", 430, 0.6, 180, True).as_dict(),
        ServiceMetric("Notification Service", "Healthy", 310, 0.9, 220, True).as_dict(),
    ]
