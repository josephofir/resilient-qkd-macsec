#!/usr/bin/env python3
"""
Generate figures for QKD-MACsec evaluation paper
- Figure 1: Lab topology diagram
- Figure 2: Results comparison charts
"""

import json
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np


def generate_topology_diagram(output_file='figure1_topology.png'):
    """
    Generate Figure 1: Lab Environment Topology
    Shows 3 hosts connected via OpenFlow switch and QKD KME
    """
    fig, ax = plt.subplots(1, 1, figsize=(12, 8))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.axis('off')

    # Colors
    host_color = '#E3F2FD'
    switch_color = '#FFF9C4'
    kme_color = '#F3E5F5'
    edge_color = '#424242'

    # Draw QKD KME at top
    kme_box = FancyBboxPatch((3.5, 8), 3, 1.2, boxstyle="round,pad=0.1",
                              edgecolor=edge_color, facecolor=kme_color, linewidth=2)
    ax.add_patch(kme_box)
    ax.text(5, 8.6, 'QKD Key Management\nEntity (KME)', ha='center', va='center',
            fontsize=11, fontweight='bold')

    # Draw OpenFlow Switch in center
    switch_box = FancyBboxPatch((3.5, 4.5), 3, 1.2, boxstyle="round,pad=0.1",
                                edgecolor=edge_color, facecolor=switch_color, linewidth=2)
    ax.add_patch(switch_box)
    ax.text(5, 5.1, 'OpenFlow Switch', ha='center', va='center',
            fontsize=11, fontweight='bold')

    # Draw three hosts at bottom
    host_positions = [(0.5, 1), (4, 1), (7.5, 1)]
    host_names = ['Host A', 'Host B', 'Host C']

    for (x, y), name in zip(host_positions, host_names):
        host_box = FancyBboxPatch((x, y), 2, 1.2, boxstyle="round,pad=0.1",
                                  edgecolor=edge_color, facecolor=host_color, linewidth=2)
        ax.add_patch(host_box)
        ax.text(x + 1, y + 0.6, name, ha='center', va='center',
                fontsize=11, fontweight='bold')

    # Draw connections from hosts to switch
    for (x, y) in host_positions:
        arrow = FancyArrowPatch((x + 1, y + 1.2), (5, 4.5),
                                arrowstyle='-', color=edge_color, linewidth=2,
                                linestyle='-', mutation_scale=20)
        ax.add_patch(arrow)

    # Draw connections from KME to all hosts (quantum channels)
    for (x, y), name in zip(host_positions, host_names):
        arrow = FancyArrowPatch((5, 8), (x + 1, y + 1.2),
                                arrowstyle='<->', color='#9C27B0', linewidth=1.5,
                                linestyle='--', mutation_scale=15)
        ax.add_patch(arrow)

    # Add legend
    classical_line = mpatches.Patch(color=edge_color, label='Classical Ethernet Link')
    quantum_line = mpatches.Patch(color='#9C27B0', label='Quantum Channel (to KME)')
    ax.legend(handles=[classical_line, quantum_line], loc='upper right', fontsize=10)

    # Add title
    ax.text(5, 9.5, 'Software-Defined Testbed for QKD-MACsec Evaluation',
            ha='center', va='center', fontsize=14, fontweight='bold')

    # Add annotations
    ax.text(5, 3.8, 'MKA Protocol\nExchange', ha='center', va='top',
            fontsize=9, style='italic', color='#666666')

    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"[Figure] Generated topology diagram: {output_file}")
    plt.close()


def generate_results_charts(results_file='experiment_results.json',
                             output_file='figure2_results.png'):
    """
    Generate Figure 2: Results Comparison
    Shows MKPDU size, handshake latency, and resource usage comparisons
    """
    # Load results
    with open(results_file, 'r') as f:
        data = json.load(f)

    baseline = data['baseline']
    qkd = data['qkd']
    comparison = data['comparison']

    # Create figure with 2x2 subplots
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(14, 10))

    # Color scheme
    baseline_color = '#42A5F5'
    qkd_color = '#AB47BC'

    # ===== Plot 1: MKPDU Size Comparison =====
    categories = ['Baseline', 'QKD']
    sizes = [baseline['mean_mkpdu_size'], qkd['mean_mkpdu_size']]
    errors = [baseline['std_mkpdu_size'], qkd['std_mkpdu_size']]

    bars1 = ax1.bar(categories, sizes, yerr=errors, color=[baseline_color, qkd_color],
                     alpha=0.8, capsize=5, edgecolor='black', linewidth=1.5)
    ax1.set_ylabel('MKPDU Size (bytes)', fontsize=11, fontweight='bold')
    ax1.set_title('(a) MKPDU Message Size', fontsize=12, fontweight='bold')
    ax1.grid(axis='y', alpha=0.3, linestyle='--')

    # Add value labels on bars
    for bar, size, err in zip(bars1, sizes, errors):
        height = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2., height + err + 2,
                f'{size:.1f}', ha='center', va='bottom', fontsize=10, fontweight='bold')

    # Add increase percentage
    increase_pct = comparison['mkpdu_size_increase_percent']
    ax1.text(0.5, max(sizes) * 0.5, f'+{increase_pct:.1f}%',
             ha='center', va='center', fontsize=14, fontweight='bold',
             bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))

    # ===== Plot 2: Handshake Latency Comparison =====
    latencies = [baseline['mean_handshake_ms'], qkd['mean_handshake_ms']]
    lat_errors = [baseline['std_handshake_ms'], qkd['std_handshake_ms']]

    bars2 = ax2.bar(categories, latencies, yerr=lat_errors,
                     color=[baseline_color, qkd_color],
                     alpha=0.8, capsize=5, edgecolor='black', linewidth=1.5)
    ax2.set_ylabel('Handshake Time (ms)', fontsize=11, fontweight='bold')
    ax2.set_title('(b) MKA Handshake Completion Time', fontsize=12, fontweight='bold')
    ax2.grid(axis='y', alpha=0.3, linestyle='--')

    # Add value labels
    for bar, lat, err in zip(bars2, latencies, lat_errors):
        height = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width()/2., height + err + 0.01,
                f'{lat:.3f}', ha='center', va='bottom', fontsize=10, fontweight='bold')

    # Add latency increase
    lat_increase = comparison['handshake_latency_increase_ms']
    ax2.text(0.5, max(latencies) * 0.5, f'+{lat_increase:.3f} ms',
             ha='center', va='center', fontsize=12, fontweight='bold',
             bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.8))

    # ===== Plot 3: CPU Usage =====
    cpu_usage = [baseline['mean_cpu_percent'], qkd['mean_cpu_percent']]
    bars3 = ax3.bar(categories, cpu_usage, color=[baseline_color, qkd_color],
                     alpha=0.8, edgecolor='black', linewidth=1.5)
    ax3.set_ylabel('CPU Usage (%)', fontsize=11, fontweight='bold')
    ax3.set_title('(c) CPU Usage', fontsize=12, fontweight='bold')
    ax3.grid(axis='y', alpha=0.3, linestyle='--')

    # Add value labels
    for bar, cpu in zip(bars3, cpu_usage):
        height = bar.get_height()
        ax3.text(bar.get_x() + bar.get_width()/2., height + 0.1,
                f'{cpu:.2f}%', ha='center', va='bottom', fontsize=10, fontweight='bold')

    # ===== Plot 4: Memory Usage =====
    memory_usage = [baseline['mean_memory_mb'], qkd['mean_memory_mb']]
    bars4 = ax4.bar(categories, memory_usage, color=[baseline_color, qkd_color],
                     alpha=0.8, edgecolor='black', linewidth=1.5)
    ax4.set_ylabel('Memory Usage (MB)', fontsize=11, fontweight='bold')
    ax4.set_title('(d) Memory Footprint', fontsize=12, fontweight='bold')
    ax4.grid(axis='y', alpha=0.3, linestyle='--')

    # Add value labels
    for bar, mem in zip(bars4, memory_usage):
        height = bar.get_height()
        ax4.text(bar.get_x() + bar.get_width()/2., height + 0.5,
                f'{mem:.1f}', ha='center', va='bottom', fontsize=10, fontweight='bold')

    # Overall title
    fig.suptitle('QKD-MACsec Performance Comparison\n(1000 Runs Per Configuration)',
                 fontsize=14, fontweight='bold', y=0.98)

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"[Figure] Generated results charts: {output_file}")
    plt.close()


def generate_detailed_latency_distribution(results_file='experiment_results.json',
                                            output_file='figure3_latency_dist.png'):
    """
    Generate supplementary figure showing latency distribution
    (Optional - for additional analysis)
    """
    with open(results_file, 'r') as f:
        data = json.load(f)

    baseline = data['baseline']
    qkd = data['qkd']

    fig, ax = plt.subplots(1, 1, figsize=(10, 6))

    # Create comparison table
    metrics = ['Mean (ms)', 'Median (ms)', 'Min (ms)', 'Max (ms)', 'Std Dev (ms)']
    baseline_vals = [
        baseline['mean_handshake_ms'],
        baseline['median_handshake_ms'],
        baseline['min_handshake_ms'],
        baseline['max_handshake_ms'],
        baseline['std_handshake_ms']
    ]
    qkd_vals = [
        qkd['mean_handshake_ms'],
        qkd['median_handshake_ms'],
        qkd['min_handshake_ms'],
        qkd['max_handshake_ms'],
        qkd['std_handshake_ms']
    ]

    # Create table
    table_data = []
    for metric, base, qkd_val in zip(metrics, baseline_vals, qkd_vals):
        table_data.append([metric, f'{base:.4f}', f'{qkd_val:.4f}', f'{qkd_val - base:+.4f}'])

    table = ax.table(cellText=table_data,
                     colLabels=['Metric', 'Baseline', 'QKD', 'Difference'],
                     cellLoc='center',
                     loc='center',
                     colWidths=[0.3, 0.2, 0.2, 0.2])

    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1, 2)

    # Style header
    for i in range(4):
        table[(0, i)].set_facecolor('#42A5F5')
        table[(0, i)].set_text_props(weight='bold', color='white')

    ax.axis('off')
    ax.set_title('Handshake Latency Statistics\n(Based on 1000 Runs)',
                 fontsize=14, fontweight='bold', pad=20)

    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"[Figure] Generated latency distribution table: {output_file}")
    plt.close()


if __name__ == '__main__':
    print("="*70)
    print("Generating Figures for QKD-MACsec Evaluation")
    print("="*70)

    # Generate Figure 1: Topology
    print("\n[1/3] Generating topology diagram...")
    generate_topology_diagram()

    # Generate Figure 2: Results (requires experiment results)
    print("[2/3] Generating results charts...")
    try:
        generate_results_charts()
        print("[3/3] Generating supplementary latency table...")
        generate_detailed_latency_distribution()
    except FileNotFoundError:
        print("  Warning: experiment_results.json not found.")
        print("  Run experiment_runner.py first to generate results.")

    print("\n[Done] All figures generated successfully!")
