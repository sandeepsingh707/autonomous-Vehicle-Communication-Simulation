import math
import random

import numpy as np


class Channel:
    def __init__(
        self,
        noise_level: float,
        bandwidth_mbps: float,
        base_processing_delay_ms: float,
    ):
        self.noise_level = noise_level
        self.bandwidth_mbps = bandwidth_mbps
        self.base_processing_delay_ms = base_processing_delay_ms

    def link_delay_ms(self, distance: float, size_bytes: int) -> float:
        transmission_ms = (size_bytes * 8) / (self.bandwidth_mbps * 1_000_000) * 1000
        propagation_ms = distance / 200_000_000 * 1000
        jitter_ms = max(0.0, np.random.normal(1.5, 0.7))
        return transmission_ms + propagation_ms + self.base_processing_delay_ms + jitter_ms

    def packet_failed(self, hops: int, priority: int) -> tuple[bool, str | None]:
        priority_boost = 0.75 if priority == 3 else 1.0
        hop_risk = 1 - math.pow(max(0.0, 1 - self.noise_level * priority_boost), hops)
        if random.random() < hop_risk:
            reason = "corrupted" if random.random() < 0.7 else "dropped"
            return True, reason
        return False, None
