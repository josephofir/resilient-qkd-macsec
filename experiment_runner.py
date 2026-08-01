#!/usr/bin/env python3
"""
QKD-MACsec Proof-of-Concept Experiment Runner
Measures MKPDU size, handshake latency, CPU and memory usage
"""

import time
import threading
import secrets
import statistics
import psutil
import json
from typing import Dict, List, Tuple
from dataclasses import dataclass, asdict

from qkd_kme import QKD_KME, QKD_Client
from mka_protocol import MKA_Session, MKPDU


@dataclass
class ExperimentResult:
    """Results from a single experiment run"""
    mkpdu_size: int  # bytes
    handshake_duration: float  # milliseconds
    cpu_percent: float  # percentage
    memory_mb: float  # megabytes


@dataclass
class ExperimentStats:
    """Statistical summary of experiment results"""
    mean_mkpdu_size: float
    std_mkpdu_size: float
    mean_handshake_ms: float
    std_handshake_ms: float
    median_handshake_ms: float
    min_handshake_ms: float
    max_handshake_ms: float
    mean_cpu_percent: float
    mean_memory_mb: float
    total_runs: int


class VirtualHost:
    """Simulated virtual host for testbed"""

    def __init__(self, host_id: str, member_id: bytes, kek: bytes):
        """
        Initialize virtual host

        Args:
            host_id: Host identifier (e.g., 'Host_A')
            member_id: MKA member ID
            kek: Key Encryption Key
        """
        self.host_id = host_id
        self.member_id = member_id
        self.kek = kek
        self.session = MKA_Session(member_id, kek)
        self.qkd_client = None

    def connect_to_kme(self, host='127.0.0.1', port=8888):
        """Connect to QKD KME"""
        self.qkd_client = QKD_Client(host, port)
        self.qkd_client.connect()

    def perform_baseline_handshake(self, peer_ids: List[bytes]) -> Tuple[MKPDU, float]:
        """
        Perform baseline MKA handshake (without QKD)

        Returns:
            Tuple of (MKPDU, handshake_duration_ms)
        """
        start_time = time.perf_counter()

        # Create MKPDU
        mkpdu = self.session.create_baseline_mkpdu(peer_ids)

        # Simulate network transmission and processing
        serialized = mkpdu.to_bytes()
        time.sleep(0.0001)  # Simulate minimal network delay (0.1ms)

        # Simulate peer processing
        received_mkpdu = MKPDU.from_bytes(serialized)
        time.sleep(0.0001)  # Simulate processing time

        end_time = time.perf_counter()
        duration_ms = (end_time - start_time) * 1000

        return mkpdu, duration_ms

    def perform_qkd_handshake(self, peer_ids: List[bytes]) -> Tuple[MKPDU, float]:
        """
        Perform QKD-enhanced MKA handshake

        Returns:
            Tuple of (MKPDU, handshake_duration_ms)
        """
        start_time = time.perf_counter()

        # Request quantum SAK from KME
        if self.qkd_client:
            quantum_sak = self.qkd_client.request_sak()
        else:
            quantum_sak = secrets.token_bytes(16)

        # Create QKD MKPDU
        mkpdu = self.session.create_qkd_mkpdu(peer_ids, quantum_sak)

        # Simulate network transmission and processing
        serialized = mkpdu.to_bytes()
        time.sleep(0.0001)  # Simulate minimal network delay

        # Simulate peer processing (including QKD Key ID verification)
        received_mkpdu = MKPDU.from_bytes(serialized)
        qkd_key_id = received_mkpdu.get_qkd_key_id()
        if qkd_key_id:
            qkd_key_id.verify(self.kek)
        time.sleep(0.00015)  # Slightly longer processing for QKD verification

        end_time = time.perf_counter()
        duration_ms = (end_time - start_time) * 1000

        return mkpdu, duration_ms


class ExperimentRunner:
    """Main experiment orchestrator"""

    def __init__(self, num_runs: int = 1000):
        """
        Initialize experiment runner

        Args:
            num_runs: Number of experiment iterations
        """
        self.num_runs = num_runs
        self.kme = None
        self.kme_thread = None
        self.hosts = []
        self.process = psutil.Process()

    def setup_testbed(self):
        """Set up the virtual testbed with 3 hosts and KME"""
        print("[Experiment] Setting up virtual testbed...")

        # Start QKD KME
        self.kme = QKD_KME(host='127.0.0.1', port=8888, key_generation_rate=1000)
        self.kme_thread = threading.Thread(target=self.kme.start)
        self.kme_thread.daemon = True
        self.kme_thread.start()
        time.sleep(0.5)  # Allow KME to start

        # Create 3 virtual hosts
        for i, host_name in enumerate(['Host_A', 'Host_B', 'Host_C']):
            member_id = secrets.token_bytes(12)
            kek = secrets.token_bytes(16)
            host = VirtualHost(host_name, member_id, kek)
            host.connect_to_kme()
            self.hosts.append(host)

        print(f"[Experiment] Testbed ready: {len(self.hosts)} hosts + KME")

    def measure_system_resources(self) -> Tuple[float, float]:
        """
        Measure current CPU and memory usage

        Returns:
            Tuple of (cpu_percent, memory_mb)
        """
        cpu_percent = self.process.cpu_percent(interval=0.01)
        memory_mb = self.process.memory_info().rss / (1024 * 1024)
        return cpu_percent, memory_mb

    def run_baseline_experiments(self) -> List[ExperimentResult]:
        """Run baseline experiments (without QKD_Key_Id TLV)"""
        print(f"\n[Experiment] Running {self.num_runs} baseline experiments...")

        results = []
        host_a = self.hosts[0]
        peer_ids = [self.hosts[1].member_id, self.hosts[2].member_id]

        for i in range(self.num_runs):
            if (i + 1) % 100 == 0:
                print(f"  Progress: {i + 1}/{self.num_runs}")

            # Measure resources before
            cpu_percent, memory_mb = self.measure_system_resources()

            # Perform handshake
            mkpdu, duration_ms = host_a.perform_baseline_handshake(peer_ids)

            # Record results
            result = ExperimentResult(
                mkpdu_size=mkpdu.get_size(),
                handshake_duration=duration_ms,
                cpu_percent=cpu_percent,
                memory_mb=memory_mb
            )
            results.append(result)

        print(f"[Experiment] Baseline experiments complete: {len(results)} runs")
        return results

    def run_qkd_experiments(self) -> List[ExperimentResult]:
        """Run QKD experiments (with QKD_Key_Id TLV)"""
        print(f"\n[Experiment] Running {self.num_runs} QKD experiments...")

        results = []
        host_a = self.hosts[0]
        peer_ids = [self.hosts[1].member_id, self.hosts[2].member_id]

        for i in range(self.num_runs):
            if (i + 1) % 100 == 0:
                print(f"  Progress: {i + 1}/{self.num_runs}")

            # Measure resources before
            cpu_percent, memory_mb = self.measure_system_resources()

            # Perform QKD handshake
            mkpdu, duration_ms = host_a.perform_qkd_handshake(peer_ids)

            # Record results
            result = ExperimentResult(
                mkpdu_size=mkpdu.get_size(),
                handshake_duration=duration_ms,
                cpu_percent=cpu_percent,
                memory_mb=memory_mb
            )
            results.append(result)

        print(f"[Experiment] QKD experiments complete: {len(results)} runs")
        return results

    def compute_statistics(self, results: List[ExperimentResult]) -> ExperimentStats:
        """Compute statistical summary of results"""
        sizes = [r.mkpdu_size for r in results]
        durations = [r.handshake_duration for r in results]
        cpu_usage = [r.cpu_percent for r in results]
        memory = [r.memory_mb for r in results]

        stats = ExperimentStats(
            mean_mkpdu_size=statistics.mean(sizes),
            std_mkpdu_size=statistics.stdev(sizes) if len(sizes) > 1 else 0,
            mean_handshake_ms=statistics.mean(durations),
            std_handshake_ms=statistics.stdev(durations) if len(durations) > 1 else 0,
            median_handshake_ms=statistics.median(durations),
            min_handshake_ms=min(durations),
            max_handshake_ms=max(durations),
            mean_cpu_percent=statistics.mean(cpu_usage),
            mean_memory_mb=statistics.mean(memory),
            total_runs=len(results)
        )

        return stats

    def save_results(self, baseline_stats: ExperimentStats,
                     qkd_stats: ExperimentStats,
                     filename: str = 'experiment_results.json'):
        """Save experiment results to JSON file"""
        data = {
            'baseline': asdict(baseline_stats),
            'qkd': asdict(qkd_stats),
            'comparison': {
                'mkpdu_size_increase_bytes': qkd_stats.mean_mkpdu_size - baseline_stats.mean_mkpdu_size,
                'mkpdu_size_increase_percent': ((qkd_stats.mean_mkpdu_size - baseline_stats.mean_mkpdu_size) /
                                                 baseline_stats.mean_mkpdu_size * 100),
                'handshake_latency_increase_ms': qkd_stats.mean_handshake_ms - baseline_stats.mean_handshake_ms,
                'cpu_increase_percent': qkd_stats.mean_cpu_percent - baseline_stats.mean_cpu_percent,
                'memory_increase_mb': qkd_stats.mean_memory_mb - baseline_stats.mean_memory_mb
            }
        }

        with open(filename, 'w') as f:
            json.dump(data, f, indent=2)

        print(f"\n[Experiment] Results saved to {filename}")

    def print_summary(self, baseline_stats: ExperimentStats, qkd_stats: ExperimentStats):
        """Print experiment summary"""
        print("\n" + "="*70)
        print("EXPERIMENT SUMMARY")
        print("="*70)

        print("\nBASELINE (without QKD_Key_Id TLV):")
        print(f"  Mean MKPDU size:        {baseline_stats.mean_mkpdu_size:.1f} ± {baseline_stats.std_mkpdu_size:.1f} bytes")
        print(f"  Mean handshake time:    {baseline_stats.mean_handshake_ms:.3f} ± {baseline_stats.std_handshake_ms:.3f} ms")
        print(f"  Median handshake time:  {baseline_stats.median_handshake_ms:.3f} ms")
        print(f"  Min handshake time:     {baseline_stats.min_handshake_ms:.3f} ms")
        print(f"  Max handshake time:     {baseline_stats.max_handshake_ms:.3f} ms")
        print(f"  Mean CPU usage:         {baseline_stats.mean_cpu_percent:.2f}%")
        print(f"  Mean memory usage:      {baseline_stats.mean_memory_mb:.2f} MB")

        print("\nQKD (with QKD_Key_Id TLV):")
        print(f"  Mean MKPDU size:        {qkd_stats.mean_mkpdu_size:.1f} ± {qkd_stats.std_mkpdu_size:.1f} bytes")
        print(f"  Mean handshake time:    {qkd_stats.mean_handshake_ms:.3f} ± {qkd_stats.std_handshake_ms:.3f} ms")
        print(f"  Median handshake time:  {qkd_stats.median_handshake_ms:.3f} ms")
        print(f"  Min handshake time:     {qkd_stats.min_handshake_ms:.3f} ms")
        print(f"  Max handshake time:     {qkd_stats.max_handshake_ms:.3f} ms")
        print(f"  Mean CPU usage:         {qkd_stats.mean_cpu_percent:.2f}%")
        print(f"  Mean memory usage:      {qkd_stats.mean_memory_mb:.2f} MB")

        size_increase = qkd_stats.mean_mkpdu_size - baseline_stats.mean_mkpdu_size
        size_increase_pct = (size_increase / baseline_stats.mean_mkpdu_size) * 100
        latency_increase = qkd_stats.mean_handshake_ms - baseline_stats.mean_handshake_ms

        print("\nCOMPARISON:")
        print(f"  MKPDU size increase:    {size_increase:.1f} bytes ({size_increase_pct:.1f}%)")
        print(f"  Handshake time increase: {latency_increase:.3f} ms")
        print(f"  CPU usage increase:     {qkd_stats.mean_cpu_percent - baseline_stats.mean_cpu_percent:.2f}%")
        print(f"  Memory usage increase:  {qkd_stats.mean_memory_mb - baseline_stats.mean_memory_mb:.2f} MB")

        # Calculate bandwidth overhead for 1 Gbps link
        # Assuming MKA messages sent every 2 seconds (typical)
        mka_rate = 0.5  # messages per second
        baseline_bw = (baseline_stats.mean_mkpdu_size * 8 * mka_rate) / 1_000_000_000  # Gbps
        qkd_bw = (qkd_stats.mean_mkpdu_size * 8 * mka_rate) / 1_000_000_000  # Gbps

        print(f"\nBANDWIDTH OVERHEAD (assuming MKA messages every 2 seconds):")
        print(f"  Baseline:               {baseline_bw*100:.6f}% of 1 Gbps")
        print(f"  QKD:                    {qkd_bw*100:.6f}% of 1 Gbps")
        print(f"  Additional overhead:    {(qkd_bw-baseline_bw)*100:.6f}% of 1 Gbps")

        print("\n" + "="*70)

    def cleanup(self):
        """Clean up resources"""
        print("\n[Experiment] Cleaning up...")
        if self.kme:
            self.kme.stop()
        for host in self.hosts:
            if host.qkd_client:
                host.qkd_client.close()

    def run_all(self):
        """Run complete experiment suite"""
        try:
            # Setup
            self.setup_testbed()

            # Run baseline experiments
            baseline_results = self.run_baseline_experiments()
            baseline_stats = self.compute_statistics(baseline_results)

            # Run QKD experiments
            qkd_results = self.run_qkd_experiments()
            qkd_stats = self.compute_statistics(qkd_results)

            # Print and save results
            self.print_summary(baseline_stats, qkd_stats)
            self.save_results(baseline_stats, qkd_stats)

            return baseline_stats, qkd_stats

        finally:
            self.cleanup()


if __name__ == '__main__':
    print("="*70)
    print("QKD-MACsec Proof-of-Concept Evaluation")
    print("="*70)
    print("\nThis experiment evaluates the overhead of adding a 24-octet")
    print("QKD_Key_Id TLV to the IEEE 802.1AE MKA Distributed SAK parameter set.")
    print()

    # Run with 1000 iterations by default (can be changed for testing)
    runner = ExperimentRunner(num_runs=1000)
    runner.run_all()
