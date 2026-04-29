import argparse
import csv
import json
import random
from copy import deepcopy
from pathlib import Path

import numpy as np

from application import ApplicationLayer
from channel import Channel
from metrics import Metrics
from mobility import create_nodes, move_vehicles
from network import NetworkLayer
from transport import TransportLayer
from visualization import plot_experiment_comparison, plot_network, plot_throughput


def load_config(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def run_simulation(config: dict, run_name: str = "single") -> tuple[dict, Metrics, list[dict], object, list[str]]:
    random.seed(config["random_seed"])
    np.random.seed(config["random_seed"])

    results_dir = Path(config["results_dir"])
    results_dir.mkdir(parents=True, exist_ok=True)

    vehicles, rsus = create_nodes(
        config["vehicle_count"],
        config["rsu_count"],
        config["area_size"],
    )
    all_nodes = vehicles + rsus

    network = NetworkLayer(config["communication_range"])
    channel = Channel(
        config["noise_level"],
        config["bandwidth_mbps"],
        config["base_processing_delay_ms"],
    )
    event_log = []
    app = ApplicationLayer(config["message_rates"], config["transport_mode"])
    transport = TransportLayer(
        channel,
        network,
        config["routing_mode"],
        config["retransmission_timeout_ms"],
        config["max_retries"],
        event_log,
    )
    metrics = Metrics()
    selected_path = []

    steps = int(config["simulation_time"] / config["time_step"])
    for step in range(steps):
        current_time = step * config["time_step"]
        move_vehicles(vehicles, config["area_size"], config["time_step"])
        graph = network.update_graph(all_nodes)

        messages = app.generate_messages(vehicles, graph, current_time)
        transport.enqueue(messages)
        results = transport.process_queue(current_time)
        metrics.add_results(results)

        for result in results:
            if result.path and result.message.is_critical:
                selected_path = result.path
                break

    summary = metrics.summary(config["simulation_time"])
    summary.update(
        {
            "run_name": run_name,
            "vehicle_count": config["vehicle_count"],
            "noise_level": config["noise_level"],
            "transport_mode": config["transport_mode"],
            "routing_mode": config["routing_mode"],
        }
    )

    return summary, metrics, event_log, network.graph.copy(), selected_path


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def run_single(config: dict) -> None:
    summary, metrics, event_log, graph, selected_path = run_simulation(config)
    results_dir = Path(config["results_dir"])

    write_csv(results_dir / "message_results.csv", metrics.rows())
    write_csv(results_dir / "summary.csv", [summary])
    if config.get("log_events", True):
        write_csv(results_dir / "events.csv", event_log)

    plot_throughput(metrics.throughput_by_second, results_dir / "throughput_over_time.png")
    plot_network(graph, selected_path, results_dir / "network_graph.png")

    print("Simulation complete")
    for key, value in summary.items():
        print(f"{key}: {value}")


def experiment_configs(base_config: dict) -> list[tuple[str, dict]]:
    vehicle_counts = [10, 25, 45]
    noise_levels = [0.02, 0.08, 0.18]
    transport_modes = ["fast", "reliable"]
    routing_modes = ["shortest", "delay_aware"]

    configs = []
    for vehicles in vehicle_counts:
        for noise in noise_levels:
            for transport in transport_modes:
                for routing in routing_modes:
                    config = deepcopy(base_config)
                    config["vehicle_count"] = vehicles
                    config["noise_level"] = noise
                    config["transport_mode"] = transport
                    config["routing_mode"] = routing
                    name = f"v{vehicles}_n{noise}_{transport}_{routing}"
                    configs.append((name, config))
    return configs


def run_experiments(config: dict) -> None:
    results_dir = Path(config["results_dir"])
    rows = []
    for index, (name, scenario) in enumerate(experiment_configs(config), start=1):
        scenario["random_seed"] = config["random_seed"] + index
        summary, _, _, _, _ = run_simulation(scenario, name)
        rows.append(summary)
        print(f"Finished {name}")

    write_csv(results_dir / "experiment_summary.csv", rows)
    plot_experiment_comparison(rows, results_dir)
    print(f"Saved experiment results to {results_dir}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Autonomous vehicle communication simulation")
    parser.add_argument("--config", default="config.json", help="Path to JSON config")
    parser.add_argument("--experiments", action="store_true", help="Run a small scenario grid")
    parser.add_argument("--vehicles", type=int, help="Override vehicle count")
    parser.add_argument("--noise", type=float, help="Override channel noise level")
    parser.add_argument("--transport", choices=["fast", "reliable"], help="Override transport mode")
    parser.add_argument("--routing", choices=["shortest", "delay_aware"], help="Override routing mode")
    return parser.parse_args()


def apply_overrides(config: dict, args: argparse.Namespace) -> dict:
    if args.vehicles is not None:
        config["vehicle_count"] = args.vehicles
    if args.noise is not None:
        config["noise_level"] = args.noise
    if args.transport is not None:
        config["transport_mode"] = args.transport
    if args.routing is not None:
        config["routing_mode"] = args.routing
    return config


def main() -> None:
    args = parse_args()
    config = apply_overrides(load_config(args.config), args)

    if args.experiments:
        run_experiments(config)
    else:
        run_single(config)


if __name__ == "__main__":
    main()
