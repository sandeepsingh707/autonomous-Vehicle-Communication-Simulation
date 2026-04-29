from pathlib import Path

import matplotlib.pyplot as plt
import networkx as nx


def plot_network(graph, path: list[str], output_path: Path) -> None:
    positions = nx.get_node_attributes(graph, "pos")
    node_colors = [
        "#2f80ed" if graph.nodes[node].get("node_type") == "vehicle" else "#27ae60"
        for node in graph.nodes
    ]
    edge_colors = []
    path_edges = set(zip(path, path[1:])) | set(zip(path[1:], path))
    for edge in graph.edges:
        edge_colors.append("#e74c3c" if edge in path_edges else "#b0b0b0")

    plt.figure(figsize=(8, 6))
    nx.draw_networkx_nodes(graph, positions, node_size=80, node_color=node_colors)
    nx.draw_networkx_edges(graph, positions, edge_color=edge_colors, width=1.8)
    nx.draw_networkx_labels(graph, positions, font_size=7)
    plt.title("Network graph with selected path")
    plt.axis("off")
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()


def plot_throughput(throughput_by_second: dict[int, int], output_path: Path) -> None:
    seconds = sorted(throughput_by_second)
    kbps = [(throughput_by_second[second] * 8) / 1000 for second in seconds]
    plt.figure(figsize=(8, 4))
    plt.plot(seconds, kbps, marker="o", linewidth=1.5)
    plt.xlabel("Time (s)")
    plt.ylabel("Throughput (kb/s)")
    plt.title("Throughput over time")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()


def plot_experiment_comparison(rows: list[dict], output_dir: Path) -> None:
    by_vehicle_count = {}
    by_noise = {}
    for row in rows:
        by_vehicle_count.setdefault(int(row["vehicle_count"]), []).append(float(row["avg_delay_ms"]))
        by_noise.setdefault(float(row["noise_level"]), []).append(float(row["packet_loss_rate"]))

    if by_vehicle_count:
        x_values = sorted(by_vehicle_count)
        y_values = [sum(by_vehicle_count[x]) / len(by_vehicle_count[x]) for x in x_values]
        plt.figure(figsize=(8, 4))
        plt.plot(x_values, y_values, marker="o")
        plt.xlabel("Number of vehicles")
        plt.ylabel("Average delay (ms)")
        plt.title("Delay vs vehicle density")
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig(output_dir / "delay_vs_vehicles.png")
        plt.close()

    if by_noise:
        x_values = sorted(by_noise)
        y_values = [sum(by_noise[x]) / len(by_noise[x]) for x in x_values]
        plt.figure(figsize=(8, 4))
        plt.plot(x_values, y_values, marker="o", color="#c0392b")
        plt.xlabel("Noise level")
        plt.ylabel("Packet loss rate")
        plt.title("Packet loss vs noise")
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig(output_dir / "loss_vs_noise.png")
        plt.close()
