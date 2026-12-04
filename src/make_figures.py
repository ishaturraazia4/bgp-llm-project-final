from pathlib import Path

PAPER_DIR = Path(__file__).resolve().parent.parent / "paper"
PAPER_DIR.mkdir(parents=True, exist_ok=True)


def _esc(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def write_grouped_bar_pdf(
    out_path: Path,
    title: str,
    y_label: str,
    y_max: float,
    y_ticks: list[float],
    categories: list[str],
    series: list[tuple[str, tuple[float, float, float], list[float], list[str]]],
    width: int = 500,
    height: int = 240,
):
    ops = []
    left, right, bottom, top = 56, width - 16, 44, height - 42
    plot_w = right - left
    plot_h = top - bottom

    # Title
    ops.append(f"0 0 0 rg BT /F2 10 Tf {left} {height - 20} Td ({_esc(title)}) Tj ET")

    # Legend (top-right / below title)
    lx = left
    ly = height - 34
    for name, (r, g, b), _, _ in series:
        ops.append(f"{r:.3f} {g:.3f} {b:.3f} rg {lx} {ly - 1} 8 8 re f")
        ops.append(f"0 0 0 rg BT /F1 7.5 Tf {lx + 11} {ly} Td ({_esc(name)}) Tj ET")
        lx += 145

    # Y-axis label (rotated 90 deg)
    ops.append(f"0 0 0 rg BT /F1 8 Tf 0 1 -1 0 16 {bottom + plot_h * 0.25:.1f} Tm ({_esc(y_label)}) Tj ET")

    # Horizontal gridlines + Y ticks
    ops.append("0.5 w")
    for yt in y_ticks:
        y_pos = bottom + (yt / y_max) * plot_h
        ops.append(f"0.85 0.85 0.85 RG {left} {y_pos:.1f} m {right} {y_pos:.1f} l S")
        lbl = f"{int(yt)}"
        ops.append(f"0 0 0 rg BT /F1 7.5 Tf {left - 24} {y_pos - 2.5:.1f} Td ({lbl}) Tj ET")

    # Axes lines
    ops.append("0.2 0.2 0.2 RG 0.8 w")
    ops.append(f"{left} {bottom} m {left} {top} l S")
    ops.append(f"{left} {bottom} m {right} {bottom} l S")

    # Grouped bars
    n_cats = len(categories)
    n_ser = len(series)
    group_w = plot_w / n_cats
    bar_w = (group_w * 0.72) / n_ser
    group_pad = (group_w - bar_w * n_ser) / 2.0

    for c_idx, cat in enumerate(categories):
        gx = left + c_idx * group_w
        # Category label centered under group
        lines = cat.split("\n")
        for line_i, line in enumerate(lines):
            tx = gx + group_w * 0.18
            ty = bottom - 12 - (line_i * 9)
            ops.append(f"0 0 0 rg BT /F1 7.5 Tf {tx:.1f} {ty:.1f} Td ({_esc(line)}) Tj ET")

        for s_idx, (_, (r, g, b), vals, lbls) in enumerate(series):
            val = vals[c_idx]
            val_lbl = lbls[c_idx]
            bx = gx + group_pad + s_idx * bar_w
            bh = max(0.0, (val / y_max) * plot_h)
            if bh > 0:
                ops.append(f"{r:.3f} {g:.3f} {b:.3f} rg {bx:.1f} {bottom:.1f} {bar_w - 1.5:.1f} {bh:.1f} re f")
            # Value label above bar
            if val_lbl:
                color_cmd = "0.70 0.00 0.12 rg" if val == 0 and "N/A" in val_lbl else "0 0 0 rg"
                ops.append(
                    f"{color_cmd} BT /F1 6.5 Tf {bx:.1f} {bottom + bh + 3:.1f} Td ({_esc(val_lbl)}) Tj ET"
                )

    stream = "\n".join(ops).encode("latin-1")

    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        f"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 {width} {height}] "
        f"/Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >> endobj\n".encode("latin-1"),
        b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >> endobj\n",
        f"6 0 obj << /Length {len(stream)} >> stream\n".encode("latin-1") + stream + b"\nendstream endobj\n",
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    pdf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("latin-1"))

    pdf.extend(
        f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1")
    )
    out_path.write_bytes(pdf)


if __name__ == "__main__":
    cats = [
        "llama3.2\nF1",
        "llama3.2\nF2",
        "llama3.2\nF3",
        "qwen2.5\nF1",
        "qwen2.5\nF2",
        "qwen2.5\nF3",
    ]

    # Figure 1: Validity Gap
    write_grouped_bar_pdf(
        out_path=PAPER_DIR / "fig1_validity_gap.pdf",
        title="LLM-S Syntax Validity vs. Semantic Pass@1 and Pass@3",
        y_label="Percentage (%)",
        y_max=115.0,
        y_ticks=[0, 20, 40, 60, 80, 100],
        categories=cats,
        series=[
            (
                "Syntax OK (Att. 1)",
                (0.24, 0.48, 0.85),
                [100.0, 28.6, 40.0, 85.7, 0.0, 40.0],
                ["100%", "29%", "40%", "86%", "0%", "40%"],
            ),
            (
                "Semantic Pass@1",
                (0.20, 0.72, 0.52),
                [100.0, 28.6, 0.0, 85.7, 0.0, 20.0],
                ["100%", "29%", "0%", "86%", "0%", "20%"],
            ),
            (
                "Semantic Pass@3",
                (0.93, 0.68, 0.12),
                [100.0, 42.9, 0.0, 85.7, 0.0, 20.0],
                ["100%", "43%", "0%", "86%", "0%", "20%"],
            ),
        ],
    )

    # Figure 2: CPU Cost
    write_grouped_bar_pdf(
        out_path=PAPER_DIR / "fig2_cpu_cost.pdf",
        title="CPU-Only Inference Time per Run vs. per Valid Scenario",
        y_label="Wall Time (s)",
        y_max=820.0,
        y_ticks=[0, 200, 400, 600, 800],
        categories=cats,
        series=[
            (
                "Avg Time / Run (s)",
                (0.32, 0.65, 0.86),
                [47.0, 188.4, 188.9, 47.9, 230.4, 144.7],
                ["47s", "188s", "189s", "48s", "230s", "145s"],
            ),
            (
                "Effective Time / Valid (s)",
                (0.88, 0.36, 0.26),
                [47.0, 439.7, 0.0, 55.9, 0.0, 723.3],
                ["47s", "440s", "N/A", "56s", "N/A", "723s"],
            ),
        ],
    )

    print("Generated paper/fig1_validity_gap.pdf and paper/fig2_cpu_cost.pdf successfully.")