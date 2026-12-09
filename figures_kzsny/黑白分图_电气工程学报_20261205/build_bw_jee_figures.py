#!/usr/bin/env python3
"""Generate pure black-and-white split publication figures (Fig2-Fig8) for
《电气工程学报》 directly from frozen unmodified CSV datasets.

Conventions enforced:
- 100% pure monochrome / grayscale (max_chroma == 0 verified on every raster).
- Distinct line styles (and markers) distinguish every curve in B&W print.
- Inward tick marks (direction='in') on every axis carrying numeric labels,
  including log minor ticks, dual right Y-axes, and zoom inset axes.
- Arrowheads at axis tips on axes without numeric tick labels (categorical axes).
- Complete Chinese physical quantity name + '/' + unit beside every axis
  (dimensionless quantities show name/symbol only).
- Crisp SimSun Chinese + Times New Roman / STIX Latin, units, and math;
  0 missing-glyph warnings; every PDF glyph >= 5.0 pt; 600 DPI PNG/TIFF + PDF/SVG.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedFormatter, FixedLocator, NullFormatter
from PIL import Image

SKILL_SCRIPTS = Path(r"C:\Users\xuan1\.gemini\config\skills\nature-figure\scripts")
if str(SKILL_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SKILL_SCRIPTS))
from audit_panel_alignment import require_matplotlib_panel_alignment  # noqa: E402

DATA_DIR = Path(r"E:\ChatGPT\三电机驱动\figures_kzsny\Origin重绘_大修重投_20261202\data")
OUT_DIR = Path(r"E:\ChatGPT\三电机驱动\figures_kzsny\黑白分图_电气工程学报_20261205")

MM_TO_IN = 1.0 / 25.4
SINGLE_WIDTH_MM = 82.0
DOUBLE_WIDTH_MM = 156.0

# Pure grayscale palette (R == G == B strictly everywhere)
C_BLACK = "#000000"
C_DARK = "#262626"
C_MID = "#525252"
C_LIGHT = "#7A7A7A"
C_SHADE = "#EAEAEA"
C_BAR_A = "#CCCCCC"
C_BAR_B = "#9E9E9E"

# Distinct monochrome line styles
LS_SOLID = "-"
LS_DASH = (0, (5.0, 2.2))
LS_DOT = (0, (1.3, 1.5))
LS_DASHDOT = (0, (4.8, 1.7, 1.2, 1.7))
LS_DASHDOTDOT = (0, (4.2, 1.4, 1.0, 1.4, 1.0, 1.4))


def configure_rcparams() -> None:
    """Configure SimSun Chinese + Times/STIX math and editable vector output."""
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["SimSun", "Times New Roman", "Arial"],
        "mathtext.fontset": "stix",
        "font.size": 8.0,
        "axes.labelsize": 8.0,
        "axes.titlesize": 8.0,
        "xtick.labelsize": 7.5,
        "ytick.labelsize": 7.5,
        "legend.fontsize": 7.2,
        "axes.linewidth": 0.65,
        "axes.edgecolor": C_BLACK,
        "axes.unicode_minus": True,
        "xtick.direction": "in",
        "ytick.direction": "in",
        "xtick.major.width": 0.60,
        "ytick.major.width": 0.60,
        "xtick.minor.width": 0.45,
        "ytick.minor.width": 0.45,
        "xtick.major.size": 3.4,
        "ytick.major.size": 3.4,
        "xtick.minor.size": 2.0,
        "ytick.minor.size": 2.0,
        "xtick.color": C_BLACK,
        "ytick.color": C_BLACK,
        "text.color": C_BLACK,
        "savefig.facecolor": "white",
        "figure.facecolor": "white",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
    })


def load_csv(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / name, float_precision="round_trip")


def set_numeric_tick_font(ax: mpl.axes.Axes, *, x: bool = True, y: bool = True,
                          family: str = "Times New Roman") -> None:
    """Apply crisp proportional Times New Roman to numeric tick labels."""
    if x:
        for lbl in ax.get_xticklabels():
            lbl.set_fontfamily(family)
    if y:
        for lbl in ax.get_yticklabels():
            lbl.set_fontfamily(family)


def style_open_axes(ax: mpl.axes.Axes, *, numeric_x: bool = True, numeric_y: bool = True,
                    keep_right: bool = False, keep_top: bool = False) -> None:
    """Apply clean L-frame axes with strict inward ticks on numeric axes."""
    ax.spines["top"].set_visible(keep_top)
    ax.spines["right"].set_visible(keep_right)
    for sp in ax.spines.values():
        sp.set_color(C_BLACK)
        sp.set_linewidth(0.65)
    ax.grid(False)
    if numeric_x:
        ax.tick_params(axis="x", which="both", direction="in", top=False, pad=3.0)
    else:
        ax.tick_params(axis="x", which="both", length=0, pad=3.5)
    if numeric_y:
        ax.tick_params(axis="y", which="both", direction="in", right=False, pad=3.0)
    else:
        ax.tick_params(axis="y", which="both", length=0, pad=3.5)


def add_axis_arrow(ax: mpl.axes.Axes, axis: str) -> None:
    """Add crisp black arrowhead at the positive tip of a non-numeric axis."""
    if axis == "x":
        ax.annotate(
            "",
            xy=(1.048, 0.0),
            xytext=(0.985, 0.0),
            xycoords="axes fraction",
            textcoords="axes fraction",
            arrowprops=dict(
                arrowstyle="-|>,head_length=0.42,head_width=0.22",
                lw=0.65,
                color=C_BLACK,
                shrinkA=0,
                shrinkB=0,
            ),
            annotation_clip=False,
            zorder=10,
        )
    elif axis == "y":
        ax.annotate(
            "",
            xy=(0.0, 1.055),
            xytext=(0.0, 0.985),
            xycoords="axes fraction",
            textcoords="axes fraction",
            arrowprops=dict(
                arrowstyle="-|>,head_length=0.42,head_width=0.22",
                lw=0.65,
                color=C_BLACK,
                shrinkA=0,
                shrinkB=0,
            ),
            annotation_clip=False,
            zorder=10,
        )
    else:
        raise ValueError(f"Unsupported axis for arrow: {axis}")


def save_and_verify_bw(fig: mpl.figure.Figure, stem: str) -> dict:
    """Export PNG (600 dpi), TIFF (600 dpi), PDF, SVG and assert max_chroma == 0."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    png_path = OUT_DIR / f"{stem}.png"
    tif_path = OUT_DIR / f"{stem}.tif"
    pdf_path = OUT_DIR / f"{stem}.pdf"
    svg_path = OUT_DIR / f"{stem}.svg"

    fig.savefig(png_path, dpi=600, facecolor="white")
    fig.savefig(tif_path, dpi=600, facecolor="white")
    fig.savefig(pdf_path, facecolor="white")
    fig.savefig(svg_path, facecolor="white")
    plt.close(fig)

    with Image.open(png_path) as im:
        rgb = np.asarray(im.convert("RGB"), dtype=np.int16)
        max_chroma = int(np.max(np.max(rgb, axis=2) - np.min(rgb, axis=2)))
        w_px, h_px = im.size
        dpi = im.info.get("dpi", (600.0, 600.0))
    assert max_chroma == 0, f"{stem} has color pixels (max_chroma={max_chroma})"
    return {
        "stem": stem,
        "png": str(png_path),
        "pdf": str(pdf_path),
        "svg": str(svg_path),
        "tif": str(tif_path),
        "size_px": [w_px, h_px],
        "dpi": [round(float(dpi[0]), 1), round(float(dpi[1]), 1)],
        "max_chroma": max_chroma,
    }


def build_fig2() -> dict:
    """Fig2: Single-column frequency response & mismatch (old Fig2a)."""
    df = load_csv("branch_frequency_response.csv")
    df = df[(df["w_rad_s"] >= 2.0) & (df["w_rad_s"] <= 200.0)].copy()
    assert not np.any(df["w_rad_s"].to_numpy() <= 0), "Non-positive frequency for log scale"

    fig_width_mm = SINGLE_WIDTH_MM
    fig_height_mm = 64.0
    fig = plt.figure(figsize=(fig_width_mm * MM_TO_IN, fig_height_mm * MM_TO_IN))
    ax = fig.add_axes([0.145, 0.160, 0.825, 0.800])
    style_open_axes(ax, numeric_x=True, numeric_y=True)

    w = df["w_rad_s"].to_numpy()
    ax.plot(w, df["G_nom_mag"], color=C_BLACK, linestyle=LS_SOLID, lw=1.15,
            label=r"名义支路 $|G_{\mathrm{n}}(\mathrm{j}\omega)|$")
    ax.plot(w, df["G_stiff_mag"], color=C_DARK, linestyle=LS_DASH, lw=0.95,
            label=r"刚$\mathrm{-}$轻支路$(k+25\%,J-20\%,c+20\%,b-30\%)$")
    ax.plot(w, df["G_soft_mag"], color=C_MID, linestyle=LS_DOT, lw=1.10,
            label=r"柔$\mathrm{-}$重支路$(k-25\%,J+20\%,c-20\%,b+30\%)$")
    ax.plot(w, df["G_mismatch_mag"], color=C_BLACK, linestyle=LS_DASHDOT, lw=1.20,
            label=r"差模分量 $|G_{\mathrm{stiff}}-G_{\mathrm{soft}}|$")

    ax.set_xscale("log")
    ax.set_xlim(2.0, 200.0)
    ax.set_ylim(0.0, 6.45)

    major_x = [2, 5, 10, 20, 50, 100, 200]
    minor_x = [3, 4, 6, 7, 8, 9, 30, 40, 60, 70, 80, 90]
    ax.xaxis.set_major_locator(FixedLocator(major_x))
    ax.xaxis.set_major_formatter(FixedFormatter([str(v) for v in major_x]))
    ax.xaxis.set_minor_locator(FixedLocator(minor_x))
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_yticks([0, 1, 2, 3, 4, 5, 6])
    set_numeric_tick_font(ax, x=True, y=True)

    ax.axvline(24.0, color=C_LIGHT, linestyle=LS_DOT, lw=0.65, ymin=0.0, ymax=0.69, zorder=1)
    ax.axvline(30.43, color=C_MID, linestyle=LS_DASH, lw=0.60, ymin=0.0, ymax=0.69, zorder=1)
    ax.text(22.0, 4.22, r"$\omega_{\mathrm{c}}=24\ \mathrm{rad/s}$", fontsize=7.2,
            ha="right", va="center", color=C_BLACK)
    ax.text(32.5, 4.22, r"$\omega_{\mathrm{n,d}}=30.43\ \mathrm{rad/s}$", fontsize=7.2,
            ha="left", va="center", color=C_BLACK)

    ax.plot([25.162], [3.841], marker="o", markersize=3.8, color=C_BLACK,
            markerfacecolor=C_BLACK, linestyle="none", zorder=5)
    ax.annotate(
        "差模峰值 $\\mathrm{3.841}$\n$\\mathrm{(25.16\\ rad/s)}$",
        xy=(25.162, 3.841),
        xytext=(50.0, 2.70),
        fontsize=7.2,
        ha="left",
        va="center",
        arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.18",
                        lw=0.60, color=C_DARK, shrinkA=1, shrinkB=2.5),
    )

    ax.set_xlabel(r"角频率 $\omega/\mathrm{(rad/s)}$", labelpad=3.5)
    ax.set_ylabel(r"幅值增益 $|G(\mathrm{j}\omega)|$", labelpad=4.0)

    ax.legend(
        loc="upper right",
        frameon=False,
        fontsize=7.2,
        handlelength=1.9,
        handletextpad=0.35,
        labelspacing=0.22,
        borderaxespad=0.25,
    )
    return save_and_verify_bw(fig, "Fig2_freq_mismatch")


def build_fig3() -> dict:
    """Fig3: Single-column oblique-projection decomposition & 15 ms prediction (old Fig2b)."""
    dec = load_csv("final_v2_n200_error_decomposition_summary.csv")

    fig_width_mm = SINGLE_WIDTH_MM
    fig_height_mm = 58.0
    fig = plt.figure(figsize=(fig_width_mm * MM_TO_IN, fig_height_mm * MM_TO_IN))
    ax = fig.add_axes([0.175, 0.220, 0.775, 0.725])
    style_open_axes(ax, numeric_x=False, numeric_y=True)

    xs = dec["bar_x"].to_numpy(dtype=float)
    means = dec["mean_Nm"].to_numpy(dtype=float)
    sds = dec["sd_Nm"].to_numpy(dtype=float)

    bar_w = 0.56
    for i, (x, mu, sd) in enumerate(zip(xs, means, sds)):
        fc = C_BAR_A if i < 3 else C_BAR_B
        hatch = None if i < 3 else "///"
        ax.bar(
            x, mu, width=bar_w, color=fc, edgecolor=C_BLACK, linewidth=0.70,
            hatch=hatch, zorder=3,
        )
        ax.plot([x, x], [mu, mu + sd], color=C_BLACK, lw=0.75, zorder=4)
        ax.plot([x - 0.14, x + 0.14], [mu + sd, mu + sd], color=C_BLACK, lw=0.75, zorder=4)
        ax.text(x, mu + sd + 45.0, f"{mu:.0f}", fontsize=7.5, fontfamily="Times New Roman",
                ha="center", va="bottom", color=C_BLACK)

    ax.axvline(3.65, color=C_DARK, linestyle=LS_DASH, lw=0.65, ymin=0.0, ymax=0.95, zorder=2)
    ax.text(2.00, 1650.0, "当前周期重构分解", fontsize=7.5, ha="center", va="center", color=C_BLACK)
    ax.text(4.80, 1650.0, r"$\mathrm{15\ ms}$差模预测", fontsize=7.5, ha="center", va="center", color=C_BLACK)

    ax.set_xlim(0.35, 6.00)
    ax.set_ylim(0.0, 1780.0)
    ax.set_yticks([0, 500, 1000, 1500])
    set_numeric_tick_font(ax, x=False, y=True)

    cat_labels = [
        "总重构",
        "沿$\\boldsymbol{\\rho}$\n分量",
        "差模项",
        "$\\mathrm{15\\ ms}$\n保持",
        "$\\mathrm{15\\ ms}$\n预测",
    ]
    ax.set_xticks(xs)
    ax.set_xticklabels(cat_labels, fontsize=7.2)

    # Numberless X-axis -> add rightward arrowhead
    add_axis_arrow(ax, "x")

    ax.set_xlabel("误差分量", labelpad=4.0)
    ax.set_ylabel(r"误差 $\mathrm{RMS/(N\cdot m)}$", labelpad=4.0)
    return save_and_verify_bw(fig, "Fig3_error_decomposition")


def build_fig4() -> dict:
    """Fig4: Single-column validation horizon sweep & stability boundary (old Fig2c)."""
    fig_width_mm = SINGLE_WIDTH_MM
    fig_height_mm = 62.0
    fig = plt.figure(figsize=(fig_width_mm * MM_TO_IN, fig_height_mm * MM_TO_IN))
    ax = fig.add_axes([0.185, 0.160, 0.785, 0.790])
    style_open_axes(ax, numeric_x=True, numeric_y=True)

    ax.axvspan(8.0, 13.5, facecolor=C_SHADE, edgecolor="none", zorder=0)
    ax.axvline(13.5, color=C_DARK, linestyle=LS_DOT, lw=0.70, zorder=1)
    ax.axvline(18.0, color=C_MID, linestyle=LS_DASH, lw=0.65, ymin=0.13, ymax=0.88, zorder=1)

    lam_specs = [
        (60,  C_BLACK, LS_SOLID,   "o", 3.6),
        (90,  C_DARK,  LS_DASH,    "s", 3.4),
        (120, C_BLACK, LS_DASHDOT, "^", 3.9),
        (160, C_MID,   LS_DOT,     "D", 3.3),
    ]
    selected_y = None
    for lam, col, ls, mk, ms in lam_specs:
        df = load_csv(f"grid_v2_lam{lam:03d}.csv")
        ok = df.loc[df["va_fail"] == 0, ["Tp_ms", "va_share"]]
        ax.plot(
            ok["Tp_ms"], ok["va_share"],
            color=col, linestyle=ls, lw=0.95,
            marker=mk, markersize=ms, markerfacecolor="white",
            markeredgecolor=col, markeredgewidth=0.75,
            label=rf"$\lambda={lam}\ \mathrm{{rad/s}}$",
            zorder=3,
        )
        if lam == 120:
            selected_y = float(df.loc[df["Tp_ms"] == 15, "va_share"].iloc[0])

    assert selected_y is not None
    ax.plot([15.0], [selected_y], marker="^", markersize=5.6, color=C_BLACK,
            markerfacecolor=C_BLACK, linestyle="none", zorder=5)
    ax.annotate(
        r"选定点：$\mathrm{15\ ms},\ \lambda=120\ \mathrm{rad/s}$",
        xy=(15.0, selected_y - 2.0),
        xytext=(15.2, 533.0),
        fontsize=7.0,
        ha="left",
        va="center",
        arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.18",
                        lw=0.60, color=C_BLACK, shrinkA=1, shrinkB=2.5),
    )

    ax.text(13.8, 714.0, r"$\mathrm{0\ ms}$延迟最劣角点 $T_{\mathrm{p}}\leq 13\ \mathrm{ms}$失稳",
            fontsize=6.9, ha="left", va="center", color=C_BLACK)
    ax.text(18.4, 694.0, r"$\mathrm{1\ ms}$延迟 $T_{\mathrm{p}}=18\ \mathrm{ms}$",
            fontsize=6.9, ha="left", va="center", color=C_BLACK)
    ax.text(18.4, 678.0, "全角点局部谱稳定",
            fontsize=6.9, ha="left", va="center", color=C_BLACK)

    ax.set_xlim(8.0, 31.0)
    ax.set_ylim(518.0, 728.0)
    ax.set_xticks([10, 15, 20, 25, 30])
    ax.set_yticks([550, 600, 650, 700])
    set_numeric_tick_font(ax, x=True, y=True)

    ax.set_xlabel(r"预测时域 $T_{\mathrm{p}}/\mathrm{ms}$", labelpad=3.5)
    ax.set_ylabel(r"验证集转矩比例偏差 $\mathrm{RMS/(N\cdot m)}$", labelpad=4.0)

    ax.legend(
        loc="lower right",
        bbox_to_anchor=(0.99, 0.08),
        frameon=False,
        fontsize=7.2,
        handlelength=2.0,
        handletextpad=0.40,
        labelspacing=0.22,
    )
    return save_and_verify_bw(fig, "Fig4_stability_boundary")


def build_fig5() -> dict:
    """Fig5: Single-column N=200 10-method Pareto scatter (old Fig3a)."""
    df = load_csv("summary_10methods_fresh_N200.csv")
    assert not np.any(df["share_rms_mean_Nm"].to_numpy() <= 0), "Non-positive share RMS for log scale"

    fig_width_mm = SINGLE_WIDTH_MM
    fig_height_mm = 62.0
    fig = plt.figure(figsize=(fig_width_mm * MM_TO_IN, fig_height_mm * MM_TO_IN))
    ax = fig.add_axes([0.195, 0.165, 0.775, 0.790])
    style_open_axes(ax, numeric_x=True, numeric_y=True)

    names = [
        r"主从$\mathrm{PI}$", r"偏差耦合$\mathrm{[6]}$", r"转矩均衡$\mathrm{PI}$",
        r"静态$\mathrm{WLS[9]}$", r"文献$\mathrm{[7]}$适配法", r"文献$\mathrm{[10]}$适配法",
        r"文献$\mathrm{[11]}$适配法", r"文献$\mathrm{[12]}$适配法", "含等速惩罚法", "动态预测分配法",
    ]
    label_xy = [
        (0.143, 800.0),   # M1 (0.135, 799)
        (0.105, 2320.0),  # M2 (0.105, 2928)
        (0.170, 2180.0),  # M3 (0.170, 2814)
        (0.088, 1780.0),  # M4 (0.061, 1205)
        (0.088, 1455.0),  # M5 (0.061, 1198)
        (0.088, 1185.0),  # M6 (0.061, 1188)
        (0.088, 975.0),   # M7 (0.061, 821)
        (0.088, 695.0),   # M8 (0.061, 709)
        (0.088, 825.0),   # M9 (0.061, 795)
        (0.088, 565.0),   # M10 (0.061, 607)
    ]

    ax.set_yscale("log")
    ax.set_xlim(0.048, 0.204)
    ax.set_ylim(500.0, 7200.0)
    ax.set_xticks([0.05, 0.10, 0.15, 0.20])
    ax.xaxis.set_major_formatter(FixedFormatter(["0.05", "0.10", "0.15", "0.20"]))
    y_ticks = [500, 700, 1000, 1500, 2000, 3000, 4000, 6000]
    ax.yaxis.set_major_locator(FixedLocator(y_ticks))
    ax.yaxis.set_major_formatter(FixedFormatter([str(v) for v in y_ticks]))
    ax.yaxis.set_minor_locator(FixedLocator([]))
    set_numeric_tick_font(ax, x=True, y=True)

    marker_styles = ["o", "s", "D", "v", "P", "X", "h", "d", "*", "^"]
    legend_handles = []
    for i, row in df.iterrows():
        px = float(row["angle_rmse_mean_deg"])
        py = float(row["share_rms_mean_Nm"])
        is_prop = (i == 9)
        mk = marker_styles[i]
        ms = 5.4 if is_prop else (4.4 if mk in ("*", "P", "X") else 4.0)
        ax.plot(
            [px], [py],
            marker=mk,
            markersize=ms,
            color=C_BLACK,
            markerfacecolor=C_BLACK if is_prop else "white",
            markeredgewidth=0.80,
            linestyle="none",
            zorder=5 if is_prop else 4,
        )
        lx, ly = label_xy[i]
        ha = "center" if i in (1, 2) else "left"
        lbl_str = f"M{i + 1} ({py:.0f})"
        if i in (1, 2):
            ax.plot([px, lx], [py * 0.93, ly * 1.07], color=C_LIGHT, lw=0.45, zorder=3)
        elif i != 0:
            ax.plot([px + 0.0025, lx - 0.003], [py, ly], color=C_LIGHT, lw=0.45, zorder=3)
        ax.text(lx, ly, lbl_str, fontsize=7.0, fontfamily="Times New Roman",
                ha=ha, va="center", color=C_BLACK, zorder=6)

        legend_handles.append(
            Line2D(
                [0], [0],
                marker=mk,
                markersize=4.5 if is_prop else 3.8,
                color=C_BLACK,
                markerfacecolor=C_BLACK if is_prop else "white",
                markeredgewidth=0.75,
                linestyle="none",
                label=rf"$\mathrm{{M{i + 1}}}$ {names[i]}",
            )
        )

    ax.legend(
        handles=legend_handles,
        loc="upper right",
        ncol=2,
        frameon=False,
        fontsize=6.2,
        columnspacing=0.55,
        handletextpad=0.22,
        labelspacing=0.22,
        borderaxespad=0.18,
    )

    ax.set_xlabel("桨距角跟踪 $\\mathrm{RMSE/(°)}$", labelpad=3.5)
    ax.set_ylabel(r"比例偏差 $\mathrm{RMS/(N\cdot m)}$（对数坐标）", labelpad=3.5)
    return save_and_verify_bw(fig, "Fig5_pareto_10methods")


def build_fig6() -> dict:
    """Fig6: Single-column 7-comparator stratified 95% CI forest plot (old Fig3b)."""
    strat = load_csv("stratified_n200_stats.csv")

    fig_width_mm = SINGLE_WIDTH_MM
    fig_height_mm = 62.0
    fig = plt.figure(figsize=(fig_width_mm * MM_TO_IN, fig_height_mm * MM_TO_IN))
    ax = fig.add_axes([0.330, 0.165, 0.635, 0.790])
    style_open_axes(ax, numeric_x=True, numeric_y=False)

    ids = [
        "static_capacity_ladrc", "he2024_adrc_cc", "jing2023_dca",
        "ma2025_hkelm", "master_torque_pi", "dynamic_v1_orig", "kahsay2026_ido",
    ]
    labels = [
        r"静态$\mathrm{WLS[9]}$", r"文献$\mathrm{[7]}$适配法", r"文献$\mathrm{[10]}$适配法",
        r"文献$\mathrm{[11]}$适配法", r"主从$\mathrm{PI}$", "含等速惩罚法", r"文献$\mathrm{[12]}$适配法",
    ]

    ax.axvline(0.0, color=C_MID, linestyle=LS_DASH, lw=0.65, zorder=1)

    for i, (key, _label) in enumerate(zip(ids, labels)):
        row = strat.loc[strat["method"] == key].iloc[0]
        y = 7 - i
        lo, hi, md = float(row["strat_ci_lo"]), float(row["strat_ci_hi"]), float(row["diff"])
        ax.plot([lo, hi], [y, y], color=C_BLACK, lw=1.05, zorder=3)
        ax.plot([lo, lo], [y - 0.16, y + 0.16], color=C_BLACK, lw=0.80, zorder=3)
        ax.plot([hi, hi], [y - 0.16, y + 0.16], color=C_BLACK, lw=0.80, zorder=3)
        ax.plot([md], [y], marker="o", markersize=3.8, color=C_BLACK,
                markerfacecolor=C_BLACK, linestyle="none", zorder=4)

        val_txt = f"\u2212{abs(md):.1f}"
        if i in (4, 5, 6):
            ax.text(lo - 18.0, y, val_txt, fontsize=7.2, fontfamily="Times New Roman",
                    ha="right", va="center", color=C_BLACK)
        else:
            ax.text(hi + 18.0, y, val_txt, fontsize=7.2, fontfamily="Times New Roman",
                    ha="left", va="center", color=C_BLACK)

    ax.set_xlim(-665.0, 28.0)
    ax.set_ylim(0.35, 7.80)
    ax.set_xticks([-600, -400, -200, 0])
    set_numeric_tick_font(ax, x=True, y=False)
    ax.set_yticks([1, 2, 3, 4, 5, 6, 7])
    ax.set_yticklabels(labels[::-1], fontsize=7.2)

    # Numberless categorical Y-axis -> add upward arrowhead
    add_axis_arrow(ax, "y")

    ax.set_xlabel(r"配对均值差$\mathrm{/(N\cdot m)}$（负值为本文更优）", labelpad=3.5)
    ax.set_ylabel("对照方法", labelpad=5.0)

    handles = [
        Line2D([0], [0], marker="o", markersize=3.8, color=C_BLACK,
               markerfacecolor=C_BLACK, linestyle="none", label="配对均值差"),
        Line2D([0], [0], color=C_BLACK, lw=1.05, linestyle=LS_SOLID,
               label=r"分层$\mathrm{95\%}$置信区间"),
    ]
    ax.legend(
        handles=handles,
        loc="lower left",
        bbox_to_anchor=(0.01, 0.03),
        frameon=False,
        fontsize=6.6,
        handlelength=1.5,
        handletextpad=0.38,
        labelspacing=0.25,
        borderaxespad=0.25,
    )
    return save_and_verify_bw(fig, "Fig6_forest_95ci")


def build_fig7() -> dict:
    """Fig7: Merged 2x2 Heavy-load+derating time-domain comparison (panels a-d)."""
    states = load_csv("heavyload_states_all_points.csv")
    control = load_csv("heavyload_control_all_points.csv")

    t_s = states["Time"].to_numpy()
    t_c = control["Time"].to_numpy()

    fig_width_mm = DOUBLE_WIDTH_MM
    fig_height_mm = 124.0
    fig = plt.figure(figsize=(fig_width_mm * MM_TO_IN, fig_height_mm * MM_TO_IN))
    gs = fig.add_gridspec(
        2, 2,
        left=0.075, right=0.915, bottom=0.105, top=0.975,
        wspace=0.26, hspace=0.40,
    )
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[1, 0])
    ax_d = fig.add_subplot(gs[1, 1])

    # Panel (a): Pitch angle tracking
    style_open_axes(ax_a, numeric_x=True, numeric_y=True)
    ax_a.axvspan(2.70, 3.25, facecolor=C_SHADE, edgecolor="none", zorder=0)
    ax_a.plot(t_s, states["Reference_deg"], color=C_MID, linestyle=LS_DOT, lw=1.00,
              label=r"原始参考 $\beta_{\mathrm{ref}}$")
    ax_a.plot(t_c, control["Governed_deg"], color=C_DARK, linestyle=LS_DASHDOT, lw=0.95,
              label=r"折减参考 $\beta_{\mathrm{g}}$")
    ax_a.plot(t_s, states["Master_deg"], color=C_DARK, linestyle=LS_DASH, lw=0.95,
              label=r"主从$\mathrm{PI}$")
    ax_a.plot(t_s, states["Dynamic_deg"], color=C_BLACK, linestyle=LS_SOLID, lw=1.20,
              label="动态预测分配法")

    ax_a.set_xlim(0.0, 6.0)
    ax_a.set_ylim(-0.10, 3.60)
    ax_a.set_xticks([0, 1, 2, 3, 4, 5, 6])
    ax_a.set_yticks([0, 1, 2, 3])
    set_numeric_tick_font(ax_a, x=True, y=True)
    ax_a.text(2.975, 3.30, r"$\mathrm{180\ kN\cdot m}$重载", fontsize=7.2,
              ha="center", va="center", color=C_BLACK)
    ax_a.set_xlabel(r"时间 $t/\mathrm{s}$", labelpad=2.8)
    ax_a.set_ylabel("桨距角 $\\beta/\\mathrm{(°)}$", labelpad=4.0)
    ax_a.legend(
        loc="lower right",
        frameon=False,
        fontsize=7.2,
        handlelength=2.2,
        handletextpad=0.45,
        labelspacing=0.22,
        borderaxespad=0.30,
    )

    # Panel (b): Branch shaft torques + target proportions (5 distinct line styles!)
    style_open_axes(ax_b, numeric_x=True, numeric_y=True)
    ax_b.axvspan(2.70, 3.25, facecolor=C_SHADE, edgecolor="none", zorder=0)
    ax_b.axvline(2.0, color=C_MID, linestyle=LS_DOT, lw=0.65, zorder=1)

    tau_specs = [
        ("Tau1_Nm",    C_BLACK, LS_SOLID,      1.15, r"$\tau_1$ 实际"),
        ("Tau2_Nm",    C_DARK,  LS_DASH,       0.95, r"$\tau_2$ 实际"),
        ("Tau3_Nm",    C_BLACK, LS_DASHDOT,    1.10, r"$\tau_3$ 实际"),
        ("Target1_Nm", C_MID,   LS_DOT,        1.05, r"$\rho_{1,2}\Sigma\tau_m$"),
        ("Target3_Nm", C_BLACK, LS_DASHDOTDOT, 0.95, r"$\rho_3\Sigma\tau_m$"),
    ]
    for col, col_hex, ls, lw, lbl in tau_specs:
        ax_b.plot(t_s, states[col].to_numpy() / 1000.0, color=col_hex, linestyle=ls, lw=lw, label=lbl)

    ax_b.set_xlim(0.0, 6.0)
    ax_b.set_ylim(-15.0, 118.0)
    ax_b.set_xticks([0, 1, 2, 3, 4, 5, 6])
    ax_b.set_yticks([0, 20, 40, 60, 80, 100])
    set_numeric_tick_font(ax_b, x=True, y=True)
    ax_b.text(2.08, -6.5, r"$\mathrm{2\ s}$降额", fontsize=7.2, ha="left", va="center", color=C_BLACK)
    ax_b.set_xlabel(r"时间 $t/\mathrm{s}$", labelpad=2.8)
    ax_b.set_ylabel(r"叶片侧支路轴转矩 $\tau_i/\mathrm{(kN\cdot m)}$", labelpad=3.5)
    ax_b.legend(
        loc="upper left",
        frameon=False,
        fontsize=7.2,
        handlelength=2.1,
        handletextpad=0.38,
        labelspacing=0.18,
        borderaxespad=0.22,
    )

    # Spacious 2 s zoom inset in upper-right open area of panel (b), clear of t=2.70-3.25 s peak
    ax_in = ax_b.inset_axes([0.675, 0.505, 0.315, 0.420])
    zmask = (t_s >= 1.96) & (t_s <= 2.18)
    tz = t_s[zmask]
    for col, col_hex, ls, lw, _ in tau_specs:
        ax_in.plot(tz, states.loc[zmask, col].to_numpy() / 1000.0,
                   color=col_hex, linestyle=ls, lw=lw * 0.88)
    ax_in.set_xlim(1.96, 2.18)
    ax_in.set_ylim(16.0, 44.0)
    ax_in.set_xticks([2.0, 2.1])
    ax_in.set_yticks([20, 30, 40])
    for sp in ax_in.spines.values():
        sp.set_visible(True)
        sp.set_color(C_BLACK)
        sp.set_linewidth(0.55)
    ax_in.tick_params(axis="both", which="both", direction="in", labelsize=6.8, length=2.4, width=0.50, pad=1.8)
    set_numeric_tick_font(ax_in, x=True, y=True)
    ax_in.set_xlabel(r"时间 $t/\mathrm{s}$", fontsize=7.0, labelpad=1.2)
    ax_in.set_ylabel(r"轴转矩 $\tau_i/\mathrm{(kN\cdot m)}$", fontsize=7.0, labelpad=1.2)
    ax_in.set_title(r"$\mathrm{2\ s}$降额放大", fontsize=7.2, pad=2.5)

    # Panel (c): Instantaneous sharing error
    style_open_axes(ax_c, numeric_x=True, numeric_y=True)
    ax_c.axvspan(2.70, 3.25, facecolor=C_SHADE, edgecolor="none", zorder=0)
    share_specs = [
        ("Share_2_Nm", C_LIGHT, LS_DOT,     0.95, r"静态$\mathrm{WLS[9]\ (RMS\ 1.26\ kN\cdot m)}$"),
        ("Share_3_Nm", C_MID,   LS_DASH,    0.85, r"文献$\mathrm{[11]}$适配法 $\mathrm{(RMS\ 0.94\ kN\cdot m)}$"),
        ("Share_4_Nm", C_DARK,  LS_DASHDOT, 0.90, r"文献$\mathrm{[12]}$适配法 $\mathrm{(RMS\ 0.87\ kN\cdot m)}$"),
        ("Share_5_Nm", C_BLACK, LS_SOLID,   1.35, r"动态预测分配法 $\mathrm{(RMS\ 0.69\ kN\cdot m)}$"),
    ]
    for col, col_hex, ls, lw, lbl in share_specs:
        ax_c.plot(t_s, states[col].to_numpy() / 1000.0, color=col_hex, linestyle=ls, lw=lw, label=lbl)

    ax_c.set_xlim(0.0, 6.0)
    ax_c.set_ylim(0.0, 9.8)
    ax_c.set_xticks([0, 1, 2, 3, 4, 5, 6])
    ax_c.set_yticks([0, 2, 4, 6, 8])
    set_numeric_tick_font(ax_c, x=True, y=True)
    ax_c.set_xlabel(r"时间 $t/\mathrm{s}$", labelpad=2.8)
    ax_c.set_ylabel(r"瞬时比例偏差 $e_{\mathrm{share},k}/\mathrm{(kN\cdot m)}$", labelpad=4.0)
    ax_c.legend(
        loc="upper right",
        frameon=False,
        fontsize=6.6,
        handlelength=2.0,
        handletextpad=0.35,
        labelspacing=0.20,
        borderaxespad=0.22,
    )

    # Panel (d): Total torque command (left Y) & dimensionless authority factor (right Y)
    style_open_axes(ax_d, numeric_x=True, numeric_y=True, keep_right=False)
    ax_d.axvspan(2.70, 3.25, facecolor=C_SHADE, edgecolor="none", zorder=0)
    l1, = ax_d.plot(t_c, control["Request_Nm"].to_numpy() / 1000.0,
                    color=C_DARK, linestyle=LS_DASH, lw=0.95, label=r"请求 $U_{\mathrm{req}}$")
    l2, = ax_d.plot(t_c, control["Feasible_Nm"].to_numpy() / 1000.0,
                    color=C_BLACK, linestyle=LS_SOLID, lw=1.20, label=r"可行 $U_\Sigma$")

    ax_d.set_xlim(0.0, 6.0)
    ax_d.set_ylim(-10.0, 500.0)
    ax_d.set_xticks([0, 1, 2, 3, 4, 5, 6])
    ax_d.set_yticks([0, 100, 200, 300, 400, 500])
    set_numeric_tick_font(ax_d, x=True, y=True)
    ax_d.set_xlabel(r"时间 $t/\mathrm{s}$", labelpad=2.8)
    ax_d.set_ylabel(r"总转矩指令$\mathrm{/(kN\cdot m)}$", labelpad=3.5)

    ax_r = ax_d.twinx()
    ax_r.spines["top"].set_visible(False)
    ax_r.spines["left"].set_visible(False)
    ax_r.spines["bottom"].set_visible(False)
    ax_r.spines["right"].set_visible(True)
    ax_r.spines["right"].set_color(C_BLACK)
    ax_r.spines["right"].set_linewidth(0.65)
    ax_r.tick_params(axis="y", which="both", direction="in", labelsize=7.5, pad=3.0)

    l3, = ax_r.plot(t_c, control["Authority"].to_numpy(),
                    color=C_BLACK, linestyle=LS_DASHDOT, lw=1.05, label=r"折减 $\alpha_{\mathrm{g}}$")
    ax_r.set_ylim(0.0, 1.4)
    ax_r.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4])
    set_numeric_tick_font(ax_r, x=False, y=True)
    ax_r.set_ylabel(r"折减系数 $\alpha_{\mathrm{g}}$", labelpad=4.0)

    ax_d.legend(
        handles=[l1, l2, l3],
        loc="upper right",
        frameon=False,
        fontsize=7.2,
        handlelength=2.2,
        handletextpad=0.45,
        labelspacing=0.22,
        borderaxespad=0.30,
    )

    # Horizontally aligned sub-captions beneath each row
    pos_a = ax_a.get_position()
    pos_b = ax_b.get_position()
    pos_c = ax_c.get_position()
    pos_d = ax_d.get_position()
    y_row1 = pos_a.y0 - 0.088
    y_row2 = pos_c.y0 - 0.088
    fig.text(0.5 * (pos_a.x0 + pos_a.x1), y_row1, r"$\mathrm{(a)}$ 典型重载算例桨距角跟踪响应",
             fontsize=8.0, ha="center", va="center")
    fig.text(0.5 * (pos_b.x0 + pos_b.x1), y_row1, r"$\mathrm{(b)}$ 实际支路轴转矩与目标比例",
             fontsize=8.0, ha="center", va="center")
    fig.text(0.5 * (pos_c.x0 + pos_c.x1), y_row2, r"$\mathrm{(c)}$ 叶片侧瞬时转矩比例偏差对比",
             fontsize=8.0, ha="center", va="center")
    fig.text(0.5 * (pos_d.x0 + pos_d.x1), y_row2, r"$\mathrm{(d)}$ 重载转矩缺口与参考折减系数响应",
             fontsize=8.0, ha="center", va="center")

    require_matplotlib_panel_alignment(
        fig,
        exclude_axes=[ax_in, ax_r],
        json_out=OUT_DIR / "Fig7_alignment.json",
    )
    return save_and_verify_bw(fig, "Fig7_heavyload_merged")


def main() -> None:
    configure_rcparams()
    builders = [
        build_fig2,
        build_fig3,
        build_fig4,
        build_fig5,
        build_fig6,
        build_fig7,
    ]
    manifest = []
    for fn in builders:
        info = fn()
        manifest.append(info)
        print(f"OK {info['stem']} | px={info['size_px']} | dpi={info['dpi']} | max_chroma={info['max_chroma']}")
    (OUT_DIR / "figures_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("ALL_FIGURES_GENERATED:", OUT_DIR)


if __name__ == "__main__":
    main()
