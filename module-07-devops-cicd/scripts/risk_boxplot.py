#!/usr/bin/env python3
"""Generate pre/post-remediation risk score boxplots with outlier annotations.

Usage:
    python scripts/risk_boxplot.py

Output:
    docs/devops-notes/risk-boxplot.png
"""

from __future__ import annotations

import os
import sys

# --- Risk data -----------------------------------------------------------

FINDINGS: dict[str, float] = {
    "A07": 816_900,
    "A10": 549_000,
    "A09": 466_800,
    "A01": 320_250,
    "A02": 222_000,
    "A04": 137_250,
    "A05": 126_000,
    "A08": 54_900,
    "A03-1": 36_600,
    "A06": 22_200,
    "A03-2": 5_250,
}

REMEDIATED = {"A07", "A10", "A09", "A01", "A02", "A03-2"}
RESIDUAL_FACTOR = 0.05  # 5% residual risk after remediation


def _post_scores() -> dict[str, float]:
    return {
        k: v * RESIDUAL_FACTOR if k in REMEDIATED else v
        for k, v in FINDINGS.items()
    }


def _quartiles(values: list[float]) -> tuple[float, float, float, float, float]:
    """Return (Q1, median, Q3, lower_fence, upper_fence)."""
    s = sorted(values)
    n = len(s)
    q1 = s[n // 4]
    median = s[n // 2]
    q3 = s[3 * n // 4]
    iqr = q3 - q1
    return q1, median, q3, q1 - 1.5 * iqr, q3 + 1.5 * iqr


def _find_outliers(
    data: dict[str, float], lower: float, upper: float
) -> dict[str, float]:
    return {k: v for k, v in data.items() if v < lower or v > upper}


# --- Text summary (always generated) ------------------------------------

def text_summary() -> str:
    pre = FINDINGS
    post = _post_scores()
    pre_vals = sorted(pre.values())
    post_vals = sorted(post.values())

    q1, med, q3, lo, hi = _quartiles(pre_vals)
    pre_outliers = _find_outliers(pre, lo, hi)

    pq1, pmed, pq3, plo, phi = _quartiles(post_vals)
    post_outliers = _find_outliers(post, plo, phi)

    lines = [
        "## Boxplot Summary (text)",
        "",
        "### Pre-Remediation Risk Scores",
        f"- Min: ${min(pre_vals):,.0f}",
        f"- Q1:  ${q1:,.0f}",
        f"- Median: ${med:,.0f}",
        f"- Q3:  ${q3:,.0f}",
        f"- Max: ${max(pre_vals):,.0f}",
        f"- IQR: ${q3 - q1:,.0f}",
        f"- Lower fence: ${max(0, lo):,.0f}",
        f"- Upper fence: ${hi:,.0f}",
    ]
    if pre_outliers:
        lines.append(f"- **Outliers**: {', '.join(f'{k} (${v:,.0f})' for k, v in pre_outliers.items())}")
    else:
        lines.append("- **Outliers**: None detected beyond 1.5x IQR fences")

    lines += [
        "",
        "### Post-Remediation Risk Scores",
        f"- Min: ${min(post_vals):,.0f}",
        f"- Q1:  ${pq1:,.0f}",
        f"- Median: ${pmed:,.0f}",
        f"- Q3:  ${pq3:,.0f}",
        f"- Max: ${max(post_vals):,.0f}",
        f"- IQR: ${pq3 - pq1:,.0f}",
        f"- Lower fence: ${max(0, plo):,.0f}",
        f"- Upper fence: ${phi:,.0f}",
    ]
    if post_outliers:
        lines.append(f"- **Outliers**: {', '.join(f'{k} (${v:,.0f})' for k, v in post_outliers.items())}")
    else:
        lines.append("- **Outliers**: None detected beyond 1.5x IQR fences")

    return "\n".join(lines)


# --- Matplotlib boxplot (optional) ---------------------------------------

def generate_plot(output_path: str) -> None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed — skipping PNG generation.", file=sys.stderr)
        print("Install with: pip install matplotlib", file=sys.stderr)
        return

    pre_vals = sorted(FINDINGS.values())
    post = _post_scores()
    post_vals = sorted(post.values())

    fig, axes = plt.subplots(1, 2, figsize=(14, 6))

    # Pre-remediation
    bp1 = axes[0].boxplot(
        pre_vals, vert=True, patch_artist=True,
        boxprops=dict(facecolor="#ff6b6b", alpha=0.7),
        medianprops=dict(color="black", linewidth=2),
    )
    axes[0].set_title("Pre-Remediation Risk Scores", fontsize=13, fontweight="bold")
    axes[0].set_ylabel("Risk Score ($)", fontsize=11)
    axes[0].set_xticklabels(["All Findings"])
    axes[0].yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"${x:,.0f}"))

    q1, _, q3, lo, hi = _quartiles(pre_vals)
    for label, score in FINDINGS.items():
        if score > hi or score < lo:
            axes[0].annotate(
                f"{label}: ${score:,.0f}",
                xy=(1, score), xytext=(1.2, score),
                fontsize=9, color="red", fontweight="bold",
                arrowprops=dict(arrowstyle="->", color="red"),
            )

    # Post-remediation
    bp2 = axes[1].boxplot(
        post_vals, vert=True, patch_artist=True,
        boxprops=dict(facecolor="#51cf66", alpha=0.7),
        medianprops=dict(color="black", linewidth=2),
    )
    axes[1].set_title("Post-Remediation Risk Scores", fontsize=13, fontweight="bold")
    axes[1].set_ylabel("Risk Score ($)", fontsize=11)
    axes[1].set_xticklabels(["All Findings"])
    axes[1].yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"${x:,.0f}"))

    pq1, _, pq3, plo, phi = _quartiles(post_vals)
    for label, score in post.items():
        if score > phi or score < plo:
            axes[1].annotate(
                f"{label}: ${score:,.0f}",
                xy=(1, score), xytext=(1.2, score),
                fontsize=9, color="darkorange", fontweight="bold",
                arrowprops=dict(arrowstyle="->", color="darkorange"),
            )

    plt.tight_layout()
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Boxplot saved to {output_path}")


# --- Main ----------------------------------------------------------------

if __name__ == "__main__":
    print(text_summary())
    print()
    generate_plot("docs/devops-notes/risk-boxplot.png")
