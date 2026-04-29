import random

from messages import MESSAGE_TYPES, Message


class ApplicationLayer:
    def __init__(self, message_rates: dict[str, float], transport_mode: str):
        self.message_rates = message_rates
        self.transport_mode = transport_mode
        self.next_message_id = 1

    def generate_messages(self, vehicles, graph, current_time: float) -> list[Message]:
        messages = []
        for vehicle in vehicles:
            for message_type, rate in self.message_rates.items():
                if random.random() <= rate:
                    destination = self._choose_destination(vehicle.node_id, message_type, graph)
                    if destination is None:
                        continue
                    spec = MESSAGE_TYPES[message_type]
                    messages.append(
                        Message(
                            message_id=self.next_message_id,
                            message_type=message_type,
                            source=vehicle.node_id,
                            destination=destination,
                            created_at=current_time,
                            priority=spec["priority"],
                            deadline_ms=spec["deadline_ms"],
                            size_bytes=spec["size_bytes"],
                            transport_mode=self.transport_mode,
                        )
                    )
                    self.next_message_id += 1
        return messages

    def _choose_destination(self, source_id: str, message_type: str, graph):
        candidates = [node for node in graph.nodes if node != source_id]
        if not candidates:
            return None

        rsus = [node for node, data in graph.nodes(data=True) if data.get("node_type") == "rsu"]
        vehicles = [node for node, data in graph.nodes(data=True) if data.get("node_type") == "vehicle" and node != source_id]

        if message_type == "collision_warning" and vehicles:
            nearby = [
                node for node in vehicles
                if graph.has_edge(source_id, node)
            ]
            return random.choice(nearby or vehicles)

        if message_type == "position_update" and rsus:
            return random.choice(rsus)

        return random.choice(candidates)
