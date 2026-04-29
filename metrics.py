from dataclasses import dataclass, field

from messages import DeliveryResult


@dataclass
class Metrics:
    results: list[DeliveryResult] = field(default_factory=list)
    throughput_by_second: dict[int, int] = field(default_factory=dict)

    def add_results(self, results: list[DeliveryResult]) -> None:
        self.results.extend(results)
        for result in results:
            if result.delivered and result.arrival_time is not None:
                second = int(result.arrival_time)
                self.throughput_by_second[second] = self.throughput_by_second.get(second, 0) + result.message.size_bytes

    def summary(self, simulation_time: float | None = None) -> dict[str, float]:
        total = len(self.results)
        delivered = [result for result in self.results if result.delivered]
        failed = total - len(delivered)
        critical = [result for result in self.results if result.message.is_critical]
        critical_on_time = [
            result for result in critical
            if result.delivered and not result.missed_deadline
        ]
        deadline_misses = [result for result in delivered if result.missed_deadline]
        delays = [result.delay_ms for result in delivered if result.delay_ms is not None]
        total_bytes = sum(result.message.size_bytes for result in delivered)
        if simulation_time and simulation_time > 0:
            throughput_kbps = (total_bytes * 8) / simulation_time / 1000
        else:
            throughput_kbps = (total_bytes * 8) / 1000

        return {
            "messages": total,
            "delivered": len(delivered),
            "lost": failed,
            "avg_delay_ms": round(sum(delays) / len(delays), 3) if delays else 0.0,
            "packet_loss_rate": round(failed / total, 4) if total else 0.0,
            "delivery_success_rate": round(len(delivered) / total, 4) if total else 0.0,
            "deadline_miss_rate": round(len(deadline_misses) / len(delivered), 4) if delivered else 0.0,
            "throughput_kbps": round(throughput_kbps, 3),
            "critical_messages": len(critical),
            "critical_on_time": len(critical_on_time),
            "safety_score": round(len(critical_on_time) / len(critical), 4) if critical else 1.0,
        }

    def rows(self) -> list[dict]:
        rows = []
        for result in self.results:
            rows.append(
                {
                    "message_id": result.message.message_id,
                    "type": result.message.message_type,
                    "source": result.message.source,
                    "destination": result.message.destination,
                    "transport_mode": result.message.transport_mode,
                    "priority": result.message.priority,
                    "deadline_ms": result.message.deadline_ms,
                    "delivered": result.delivered,
                    "delay_ms": "" if result.delay_ms is None else round(result.delay_ms, 3),
                    "missed_deadline": result.missed_deadline,
                    "dropped_reason": result.dropped_reason or "",
                    "path": "->".join(result.path),
                    "retries": result.message.retries,
                }
            )
        return rows
