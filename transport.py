from collections import deque

from messages import DeliveryResult, Message


class TransportLayer:
    def __init__(self, channel, network, routing_mode: str, timeout_ms: float, max_retries: int, event_log: list[dict]):
        self.channel = channel
        self.network = network
        self.routing_mode = routing_mode
        self.timeout_ms = timeout_ms
        self.max_retries = max_retries
        self.event_log = event_log
        self.queue = deque()

    def enqueue(self, messages: list[Message]) -> None:
        for message in sorted(messages, key=lambda item: item.priority, reverse=True):
            self.queue.append(message)

    def process_queue(self, current_time: float) -> list[DeliveryResult]:
        results = []
        while self.queue:
            message = self.queue.popleft()
            results.append(self._send(message, current_time))
        return results

    def _send(self, message: Message, current_time: float) -> DeliveryResult:
        total_delay_ms = 0.0
        last_path = []

        attempts = self.max_retries + 1 if message.transport_mode == "reliable" else 1
        for attempt in range(attempts):
            path = self.network.route(
                message.source,
                message.destination,
                message.priority,
                self.routing_mode,
            )
            last_path = path or []

            if path is None:
                self._log(current_time, message, "dropped", "no_route", attempt)
                return self._failed(message, current_time, total_delay_ms, [], "no_route")

            attempt_delay = self._path_delay(path, message.size_bytes)
            failed, reason = self.channel.packet_failed(len(path) - 1, message.priority)
            total_delay_ms += attempt_delay

            if not failed:
                if message.transport_mode == "reliable":
                    total_delay_ms += self._ack_delay(path)
                arrival_time = current_time + total_delay_ms / 1000
                delay_ms = (arrival_time - message.created_at) * 1000
                missed = delay_ms > message.deadline_ms
                self._log(current_time, message, "delivered", None, attempt, path, delay_ms)
                return DeliveryResult(message, True, arrival_time, delay_ms, missed, path)

            self._log(current_time, message, reason or "dropped", reason, attempt, path)

            if message.transport_mode == "reliable" and attempt < attempts - 1:
                message.retries += 1
                total_delay_ms += self.timeout_ms
                self._log(current_time, message, "retransmitted", reason, attempt + 1, path)

        return self._failed(message, current_time, total_delay_ms, last_path, reason or "dropped")

    def _path_delay(self, path: list[str], size_bytes: int) -> float:
        delay = 0.0
        for source, target in zip(path, path[1:]):
            distance = self.network.graph[source][target]["distance"]
            delay += self.channel.link_delay_ms(distance, size_bytes)
        return delay

    def _ack_delay(self, path: list[str]) -> float:
        ack_size = 64
        reverse_path = list(reversed(path))
        return self._path_delay(reverse_path, ack_size)

    def _failed(
        self,
        message: Message,
        current_time: float,
        total_delay_ms: float,
        path: list[str],
        reason: str,
    ) -> DeliveryResult:
        delay_ms = (current_time - message.created_at) * 1000 + total_delay_ms
        missed = message.is_critical and delay_ms > message.deadline_ms
        return DeliveryResult(message, False, None, delay_ms, missed, path, reason)

    def _log(
        self,
        current_time: float,
        message: Message,
        event: str,
        reason: str | None,
        attempt: int,
        path: list[str] | None = None,
        delay_ms: float | None = None,
    ) -> None:
        self.event_log.append(
            {
                "time": current_time,
                "message_id": message.message_id,
                "type": message.message_type,
                "source": message.source,
                "destination": message.destination,
                "event": event,
                "reason": reason or "",
                "attempt": attempt,
                "priority": message.priority,
                "path": "->".join(path or []),
                "delay_ms": "" if delay_ms is None else round(delay_ms, 3),
            }
        )
