#!/usr/bin/env python3
"""
Generate charts for b402 HYBRID paper v2
Charts: Latency distribution, Success rate, Comparison with a402
"""

import matplotlib.pyplot as plt
import numpy as np
import json

# Set style for academic papers
plt.style.use('seaborn-v0_8-whitegrid')
plt.rcParams['font.family'] = 'serif'
plt.rcParams['font.size'] = 10
plt.rcParams['axes.labelsize'] = 11
plt.rcParams['axes.titlesize'] = 12
plt.rcParams['figure.dpi'] = 150

# Experimental data from paper
configs = ['C1', 'C2', 'C3', 'C4', 'C5']
network_latency = [50, 100, 200, 50, 50]  # ms
malicious_clients = [5, 5, 5, 10, 0]  # %
e2e_mean = [3813, 4829, 6835, 3751, 3987]  # ms
e2e_p95 = [5237, 6367, 8964, 5200, 5389]  # ms
success_rate = [94.0, 94.0, 94.0, 88.0, 100.0]  # %
throughput = [26.2, 20.7, 14.6, 26.7, 25.1]  # RPS
overcompensation = [10.0, 10.0, 10.0, 10.0, 0]  # %

# ============================================================
# Figure 3: Latency Distribution (Box plot style)
# ============================================================
fig, axes = plt.subplots(1, 2, figsize=(10, 4))

# Left: Mean and P95 latency
x = np.arange(len(configs))
width = 0.35

bars1 = axes[0].bar(x - width/2, [l/1000 for l in e2e_mean], width, label='Mean', color='#2E86AB', edgecolor='black')
bars2 = axes[0].bar(x + width/2, [l/1000 for l in e2e_p95], width, label='P95', color='#F18F01', edgecolor='black')

axes[0].set_xlabel('Configuration')
axes[0].set_ylabel('End-to-End Latency (seconds)')
axes[0].set_title('(a) E2E Latency by Configuration')
axes[0].set_xticks(x)
axes[0].set_xticklabels(configs)
axes[0].legend()
axes[0].set_ylim(0, 10)

# Add value labels on bars
for bar in bars1:
    height = bar.get_height()
    axes[0].annotate(f'{height:.1f}s',
                    xy=(bar.get_x() + bar.get_width() / 2, height),
                    xytext=(0, 3), textcoords="offset points",
                    ha='center', va='bottom', fontsize=8)

for bar in bars2:
    height = bar.get_height()
    axes[0].annotate(f'{height:.1f}s',
                    xy=(bar.get_x() + bar.get_width() / 2, height),
                    xytext=(0, 3), textcoords="offset points",
                    ha='center', va='bottom', fontsize=8)

# Right: Latency vs Network Latency
axes[1].plot(network_latency, [l/1000 for l in e2e_mean], 'o-', color='#2E86AB', linewidth=2, markersize=8, label='Mean Latency')
axes[1].plot(network_latency, [l/1000 for l in e2e_p95], 's--', color='#F18F01', linewidth=2, markersize=8, label='P95 Latency')
axes[1].set_xlabel('Network Latency (ms)')
axes[1].set_ylabel('End-to-End Latency (seconds)')
axes[1].set_title('(b) E2E Latency vs Network Latency')
axes[1].legend()
axes[1].grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('figure3_latency.png', dpi=150, bbox_inches='tight', facecolor='white')
plt.close()

print("Generated: figure3_latency.png")

# ============================================================
# Figure 4: Success Rate and Throughput
# ============================================================
fig, axes = plt.subplots(1, 2, figsize=(10, 4))

# Left: Success Rate
colors = ['#28A745' if s == 100 else '#F18F01' if s >= 90 else '#DC3545' for s in success_rate]
bars = axes[0].bar(configs, success_rate, color=colors, edgecolor='black')
axes[0].axhline(y=95, color='red', linestyle='--', linewidth=1.5, label='Target (95%)')
axes[0].set_xlabel('Configuration')
axes[0].set_ylabel('Success Rate (%)')
axes[0].set_title('(a) Transaction Success Rate')
axes[0].set_ylim(80, 105)
axes[0].legend()

for bar, rate in zip(bars, success_rate):
    axes[0].annotate(f'{rate:.0f}%',
                    xy=(bar.get_x() + bar.get_width() / 2, bar.get_height()),
                    xytext=(0, 3), textcoords="offset points",
                    ha='center', va='bottom', fontsize=9, fontweight='bold')

# Right: Throughput
bars = axes[1].bar(configs, throughput, color='#6C63FF', edgecolor='black')
axes[1].set_xlabel('Configuration')
axes[1].set_ylabel('Throughput (RPS)')
axes[1].set_title('(b) System Throughput')

for bar, t in zip(bars, throughput):
    axes[1].annotate(f'{t:.1f}',
                    xy=(bar.get_x() + bar.get_width() / 2, bar.get_height()),
                    xytext=(0, 3), textcoords="offset points",
                    ha='center', va='bottom', fontsize=9)

plt.tight_layout()
plt.savefig('figure4_success_throughput.png', dpi=150, bbox_inches='tight', facecolor='white')
plt.close()

print("Generated: figure4_success_throughput.png")

# ============================================================
# Figure 5: Comparison with a402
# ============================================================
fig, axes = plt.subplots(1, 2, figsize=(10, 4))

# Left: Radar/Spider chart alternative - Grouped bar
metrics = ['Capital\nEfficiency', 'Trust\nMinimization', 'Deployability', 'Auditability', 'Throughput']
a402_scores = [100, 60, 40, 40, 100]  # Normalized scores
b402_scores = [40, 100, 100, 100, 10]  # Normalized scores

x = np.arange(len(metrics))
width = 0.35

bars1 = axes[0].bar(x - width/2, a402_scores, width, label='a402 (TEE-based)', color='#E63946', edgecolor='black')
bars2 = axes[0].bar(x + width/2, b402_scores, width, label='b402 HYBRID', color='#2E86AB', edgecolor='black')

axes[0].set_ylabel('Score (normalized, higher = better)')
axes[0].set_title('(a) Protocol Comparison')
axes[0].set_xticks(x)
axes[0].set_xticklabels(metrics, fontsize=9)
axes[0].legend()
axes[0].set_ylim(0, 110)

# Right: Trade-off visualization
tradeoffs = ['Capital Lockup', 'Trust Assumptions', 'Hardware Req.', 'Complexity']
a402_values = [1.0, 0.4, 1.0, 0.6]  # Lower is better for most
b402_values = [1.2, 0.1, 0.0, 0.4]  # Lower is better

x = np.arange(len(tradeoffs))
bars1 = axes[1].bar(x - width/2, a402_values, width, label='a402 (TEE-based)', color='#E63946', edgecolor='black')
bars2 = axes[1].bar(x + width/2, b402_values, width, label='b402 HYBRID', color='#2E86AB', edgecolor='black')

axes[1].set_ylabel('Value (lower = better, except Capital)')
axes[1].set_title('(b) Trade-off Analysis')
axes[1].set_xticks(x)
axes[1].set_xticklabels(tradeoffs, fontsize=9)
axes[1].legend(loc='upper right')

plt.tight_layout()
plt.savefig('figure5_comparison.png', dpi=150, bbox_inches='tight', facecolor='white')
plt.close()

print("Generated: figure5_comparison.png")

# ============================================================
# Figure 6: Overcompensation Analysis (New)
# ============================================================
fig, ax = plt.subplots(figsize=(8, 4))

# Simulate overcompensation across different abort points
abort_chunks = list(range(0, 11))  # 0 to 10 chunks delivered before abort
work_delivered = [(k+1)/10 for k in abort_chunks]  # Fraction of work
payment_received = [(k/10 + 0.2) for k in abort_chunks]  # k payments + escrow
overpayment = [p - w for p, w in zip(payment_received, work_delivered)]

ax.bar(abort_chunks, [o * 100 for o in overpayment], color='#28A745', edgecolor='black', alpha=0.8)
ax.axhline(y=10, color='red', linestyle='--', linewidth=1.5, label='Theoretical Minimum (10%)')

ax.set_xlabel('Chunk Index at Abort (k)')
ax.set_ylabel('Server Overcompensation (%)')
ax.set_title('Fairness Guarantee: Server Overcompensation by Abort Point')
ax.legend()
ax.set_ylim(0, 25)

plt.tight_layout()
plt.savefig('figure6_fairness.png', dpi=150, bbox_inches='tight', facecolor='white')
plt.close()

print("Generated: figure6_fairness.png")

print("\n=== All charts generated successfully ===")
print("Files saved to: ~/documents/research/b402_charts/")
