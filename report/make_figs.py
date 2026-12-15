"""Report figures (run from TimeVaryingLoudness_compare/):

    python report/make_figs.py

fig_model_vs_subjective.png  model single value vs subjective BT strength
fig_loudness_time.png        N(t) / ST(t) of an impulsive and a steady stimulus

Inputs: shared/analysis/{bt_scale,model_single_values}.csv,
        iso532_1/work/stim_<name>/Loudness.csv (written by run_stimuli_532_1.py),
        shared/analysis/stim_<name>_532_3.mat  (written by run_stimuli_532_3.m)
"""
from __future__ import annotations

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ANA = ROOT / "shared" / "analysis"
FIGS = Path(__file__).resolve().parent / "figs"
FIGS.mkdir(exist_ok=True)

STIM = ["TS14_propeller", "TS16_hairdryer", "TS19_doorcreak",
        "TS20_coins", "TS21_jackhammer", "TS23_typewriter"]
LABEL = {s: s.split("_", 1)[1].replace("_", " ") for s in STIM}
SERIES = {"ISO532-1": "N5", "ISO532-3": "LTmax"}
# hand-tuned label placement (dx, dy in points, ha) to keep the middle cluster legible
OFFSET = {
    "TS14_propeller": (9, 0, "left"),
    "TS19_doorcreak": (-9, 6, "right"),
    "TS16_hairdryer": (10, 2, "left"),
    "TS20_coins": (-2, 10, "center"),
    "TS21_jackhammer": (-10, 8, "right"),
    "TS23_typewriter": (10, -7, "left"),
}


def load_csv(path: Path, key: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return {r[key]: r for r in csv.DictReader(f)}


def fig_model_vs_subjective() -> None:
    bt = {r["stimulus"]: float(r["strength"])
          for r in csv.DictReader(open(ANA / "bt_scale.csv", encoding="utf-8"))}
    vals = {}
    for r in csv.DictReader(open(ANA / "model_single_values.csv", encoding="utf-8")):
        vals.setdefault((r["model"], r["metric"]), {})[r["stimulus"]] = float(r["value"])

    agree = {}
    for r in csv.DictReader(open(ANA / "pairwise_agreement.csv", encoding="utf-8")):
        agree[(r["model"], r["metric"])] = r

    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.2), sharey=True)
    for ax, (model, metric) in zip(axes, SERIES.items()):
        v = vals[(model, metric)]
        x = np.array([v[s] for s in STIM])
        y = np.array([bt[s] for s in STIM])
        ax.scatter(x, y, s=46, c="#2b6cb0", zorder=3)
        for s, xi, yi in zip(STIM, x, y):
            dx, dy, ha = OFFSET[s]
            ax.annotate(LABEL[s], (xi, yi), textcoords="offset points",
                        xytext=(dx, dy), ha=ha, fontsize=8.5)
        a = agree[(model, metric)]
        ax.set_title(f"{model} — {metric}\n"
                     f"ρ = {float(a['spearman']):.2f} (p = {float(a['spearman_p']):.2f}), "
                     f"pairwise {a['agreement']}/{a['total']}", fontsize=9.5)
        ax.set_xlabel(f"{model} single value (sone)")
        ax.margins(x=0.30, y=0.12)
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("subjective BT strength")
    fig.suptitle("Model single values vs subjective loudness scale", fontsize=11)
    fig.tight_layout()
    fig.savefig(FIGS / "fig_model_vs_subjective.png", dpi=160)
    plt.close(fig)


def parse_532_1(name: str) -> tuple[np.ndarray, np.ndarray]:
    p = ROOT / "iso532_1" / "work" / f"stim_{name}" / "Loudness.csv"
    t, n = [], []
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if s and s[0].isdigit() and ";" in s:
            a, b = s.split(";")[:2]
            t.append(float(a)); n.append(float(b))
    return np.asarray(t), np.asarray(n)


def fig_loudness_time() -> None:
    import scipy.io as sio

    names = ["TS21_jackhammer", "TS16_hairdryer"]
    titles = ["periodic impacts (equal RMS, high crest factor)",
              "steady broadband (equal RMS, low crest factor)"]
    fig, axes = plt.subplots(2, 1, figsize=(8.6, 5.8), sharex=True)
    handles = None
    for ax, name, title in zip(axes, names, titles):
        t1, n1 = parse_532_1(name)
        d = sio.loadmat(ANA / f"stim_{name}_532_3.mat")
        st = np.asarray(d["ST"]).ravel()
        t3 = np.arange(len(st)) / 1000.0

        h1, = ax.plot(t1, n1, lw=1.0, color="#2b6cb0", label="ISO 532-1  N(t)")
        h3, = ax.plot(t3, st, lw=1.0, color="#c05621", alpha=0.85,
                      label="ISO 532-3  ST(t)")
        handles = [h1, h3]
        n5 = np.percentile(n1[t1 >= 0.1], 95)
        ax.axhline(n5, ls="--", lw=1.0, color="#2b6cb0", alpha=0.7)
        ax.axhline(st.max(), ls=":", lw=1.1, color="#c05621", alpha=0.8)
        ax.annotate(f"N5 = {n5:.2f}", (0.14, n5), color="#2b6cb0", fontsize=8,
                    va="bottom")
        ax.annotate(f"STmax = {st.max():.1f}", (0.14, st.max()), color="#c05621",
                    fontsize=8, va="bottom")
        ax.set_ylabel("loudness (sone)")
        ax.set_title(f"{LABEL[name]} — {title}", fontsize=9.5, loc="left")
        ax.margins(y=0.12)
        ax.grid(alpha=0.3)
    fig.legend(handles, [h.get_label() for h in handles], loc="upper right",
               bbox_to_anchor=(0.995, 0.995), ncol=2, fontsize=8.5, frameon=False)
    axes[-1].set_xlabel("time (s)")
    axes[-1].set_xlim(0, 2.0)
    fig.tight_layout()
    fig.savefig(FIGS / "fig_loudness_time.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    fig_model_vs_subjective()
    fig_loudness_time()
    print("written:", *(p.name for p in sorted(FIGS.glob("*.png"))))
