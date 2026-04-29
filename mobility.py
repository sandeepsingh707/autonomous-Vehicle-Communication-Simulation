import random

from nodes import Node


def create_nodes(vehicle_count: int, rsu_count: int, area_size: float) -> tuple[list[Node], list[Node]]:
    vehicles = []
    for index in range(vehicle_count):
        vehicles.append(
            Node(
                node_id=f"veh_{index}",
                node_type="vehicle",
                x=random.uniform(0, area_size),
                y=random.uniform(0, area_size),
                speed_x=random.uniform(-8, 8),
                speed_y=random.uniform(-8, 8),
            )
        )

    rsus = []
    if rsu_count == 1:
        points = [(area_size / 2, area_size / 2)]
    else:
        points = [
            (area_size * (i + 1) / (rsu_count + 1), area_size / 2)
            for i in range(rsu_count)
        ]

    for index, (x, y) in enumerate(points):
        rsus.append(Node(node_id=f"rsu_{index}", node_type="rsu", x=x, y=y))

    return vehicles, rsus


def move_vehicles(vehicles: list[Node], area_size: float, time_step: float) -> None:
    for vehicle in vehicles:
        vehicle.x += vehicle.speed_x * time_step
        vehicle.y += vehicle.speed_y * time_step

        if vehicle.x < 0 or vehicle.x > area_size:
            vehicle.speed_x *= -1
            vehicle.x = min(max(vehicle.x, 0), area_size)

        if vehicle.y < 0 or vehicle.y > area_size:
            vehicle.speed_y *= -1
            vehicle.y = min(max(vehicle.y, 0), area_size)
