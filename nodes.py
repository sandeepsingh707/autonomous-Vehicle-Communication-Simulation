from dataclasses import dataclass


@dataclass
class Node:
    node_id: str
    node_type: str
    x: float
    y: float
    speed_x: float = 0.0
    speed_y: float = 0.0
