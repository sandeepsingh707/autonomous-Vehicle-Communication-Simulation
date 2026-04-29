import math

import networkx as nx


class NetworkLayer:
    def __init__(self, communication_range: float):
        self.communication_range = communication_range
        self.graph = nx.Graph()

    def update_graph(self, nodes) -> nx.Graph:
        self.graph.clear()
        for node in nodes:
            self.graph.add_node(node.node_id, node_type=node.node_type, pos=(node.x, node.y))

        for left_index, left in enumerate(nodes):
            for right in nodes[left_index + 1:]:
                distance = math.dist((left.x, left.y), (right.x, right.y))
                if distance <= self.communication_range:
                    delay_hint = 1 + distance / 100
                    self.graph.add_edge(
                        left.node_id,
                        right.node_id,
                        distance=distance,
                        delay_hint=delay_hint,
                    )
        return self.graph

    def route(self, source: str, destination: str, priority: int, mode: str) -> list[str] | None:
        if source not in self.graph or destination not in self.graph:
            return None
        try:
            if mode == "delay_aware" and priority >= 3:
                return nx.shortest_path(self.graph, source, destination, weight="delay_hint")
            return nx.shortest_path(self.graph, source, destination)
        except nx.NetworkXNoPath:
            return None

    def path_distance(self, path: list[str]) -> float:
        distance = 0.0
        for source, target in zip(path, path[1:]):
            distance += self.graph[source][target]["distance"]
        return distance
