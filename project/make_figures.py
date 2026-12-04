"""Make the report figures and table from ``results/continuous.json``.

    python -m project.make_figures

Writes report/figures/poa.pdf and report/generated/*.tex (numbers used in the text).
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy.stats import spearmanr, wilcoxon  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "project/results/continuous.json"
FIGURES = ROOT / "report/figures"
GENERATED = ROOT / "report/generated"

MATCHED, MISMATCH = "#257de0", "#f47230"  # validated categorical slots 1-2
INK, INK_2, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
    "mathtext.fontset": "stix", "font.size": 8.5, "axes.labelsize": 8.5,
    "axes.edgecolor": INK_2, "axes.labelcolor": INK, "xtick.color": INK_2,
    "ytick.color": INK_2, "axes.linewidth": 0.6, "xtick.major.width": 0.6,
    "ytick.major.width": 0.6, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.5, "legend.frameon": False,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
})


def load():
    runs = json.loads(RESULTS.read_text())["runs"]
    family = sorted((float(k.split("=")[1]), v) for k, v in runs.items() if k.startswith("family/"))
    rand = [v for k, v in sorted(runs.items()) if k.startswith("random/")]
    conv = {float(k.split("=")[1]): v for k, v in runs.items() if k.startswith("convergence/")}
    return family, rand, conv


def series(records, case, key):
    if key == "empirical":
        return np.array([r[case]["empirical"]["ratio"] for r in records])
    return np.array([r[case][key] for r in records])


def figure(family, rand):
    s = np.array([x for x, _ in family])
    recs = [r for _, r in family]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.6, 2.45), gridspec_kw={"wspace": 0.32})

    for case, color, name, z, lw, ms in (("block", MISMATCH, "mismatch", 2, 1.8, 4.4),
                                         ("quadratic", MATCHED, "matched", 3, 1.0, 2.6)):
        ax1.plot(s, series(recs, case, "bound"), "--", color=color, lw=1.1, alpha=0.9, zorder=z)
        ax1.plot(s, series(recs, case, "empirical"), "-o", color=color, lw=lw, ms=ms,
                 mec="white", mew=0.5, label=f"{name}", zorder=z)
    ax1.set_xlabel(r"cost asymmetry $s$")
    ax1.set_ylabel("PoA  (cost / optimal cost)")
    ax1.set_xlim(-0.03, 0.93)
    ax1.set_ylim(1, None)
    handles = [plt.Line2D([], [], color=MATCHED, lw=1.4, marker="o", ms=3.6, mec="white"),
               plt.Line2D([], [], color=MISMATCH, lw=1.4, marker="o", ms=3.6, mec="white"),
               plt.Line2D([], [], color=INK_2, lw=1.4),
               plt.Line2D([], [], color=INK_2, lw=1.1, ls="--")]
    ax1.legend(handles, ["matched (quadratic cost)", "mismatch (block cost)",
                         "empirical worst CCE", "upper bound (Alg. 1)"],
               loc="upper left", fontsize=7.2, handlelength=2.2, labelspacing=0.3)
    ax1.set_title("(a) Cost family $a(s)=0.04\\,(1-s,\\,1,\\,1+s)$", fontsize=8.5, loc="left", color=INK)

    # (b) Mechanism: log PoA change = log equilibrium-cost change - log optimum change.
    def changes(recs_):
        d_opt = 100 * np.log([r["block"]["c_star_eur"] / r["quadratic"]["c_star_eur"] for r in recs_])
        d_poa = 100 * np.log(series(recs_, "block", "empirical") / series(recs_, "quadratic", "empirical"))
        return d_opt, d_poa
    xo_r, yp_r = changes(rand)
    xo_f, yp_f = changes(recs)
    eq_all = np.concatenate([xo_r + yp_r, xo_f + yp_f])  # = log equilibrium-cost change
    xs = np.linspace(0, max(xo_r.max(), xo_f.max()) * 1.05, 2)
    ax2.fill_between(xs, eq_all.min() - xs, eq_all.max() - xs, color=GRID, lw=0, zorder=0)
    ax2.axhline(0, color=INK_2, lw=0.6, zorder=1)
    ax2.scatter(xo_r, yp_r, s=15, color=INK, edgecolor="white", linewidth=0.5, zorder=3,
                label=f"random markets ({len(rand)})")
    ax2.scatter(xo_f, yp_f, s=17, facecolor="white", edgecolor=INK, linewidth=0.9, zorder=3,
                label=r"family $a(s)$")
    ax2.text(xs[-1] * 0.97, 3.6, "grey band: equilibrium cost rises\n%.1f to %.1f%% (all 40 markets)"
             % (eq_all.min(), eq_all.max()), ha="right", va="top", fontsize=6.8, color=INK_2)
    ax2.set_xlabel(r"increase of the optimum $c^\ast$ under mismatch (%)")
    ax2.set_ylabel("change of PoA under mismatch (%)")
    ax2.set_xlim(0, xs[-1])
    ax2.legend(loc="lower left", fontsize=7.2, handletextpad=0.3, borderaxespad=0.2)
    ax2.set_title("(b) The optimum sets the sign", fontsize=8.5, loc="left", color=INK)

    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES / "poa.pdf")
    fig.savefig(FIGURES / "poa.png", dpi=200)
    plt.close(fig)


def sci(x):
    mantissa, exponent = f"{x:.1e}".split("e")
    return f"{mantissa}\\times10^{{{int(exponent)}}}"


def signed(x, digits=1):
    return f"{x:+.{digits}f}".replace("-", "$-$")


def numbers(family, rand, conv):
    """Write LaTeX macros and the family table so the text never retypes results."""
    GENERATED.mkdir(parents=True, exist_ok=True)
    eq, eb = series(rand, "quadratic", "empirical"), series(rand, "block", "empirical")
    bq, bb = series(rand, "quadratic", "bound"), series(rand, "block", "bound")
    d = eb - eq
    test = wilcoxon(eb, eq)
    honest = series(rand, "block", "honest_ratio")
    lines = {
        "NRandom": len(rand),
        "RandLower": int((d < 0).sum()),
        "RandHigher": int((d > 0).sum()),
        "RandMedianRel": f"{100 * np.median(np.log(eb / eq)):+.1f}",
        "MaxAbsRel": f"{100 * max(np.abs(np.log(eb / eq)).max(), np.abs(np.log(series([r for _, r in family], 'block', 'empirical') / series([r for _, r in family], 'quadratic', 'empirical'))).max()):.1f}",
        "EqCostMin": f"{100 * min(np.log(r['block']['empirical']['expected_cost_eur'] / r['quadratic']['empirical']['expected_cost_eur']) for r in rand + [x for _, x in family]):.1f}",
        "EqCostMax": f"{100 * max(np.log(r['block']['empirical']['expected_cost_eur'] / r['quadratic']['empirical']['expected_cost_eur']) for r in rand + [x for _, x in family]):.1f}",
        "OptMin": f"{100 * min(np.log(r['block']['c_star_eur'] / r['quadratic']['c_star_eur']) for r in rand + [x for _, x in family]):.1f}",
        "OptMax": f"{100 * max(np.log(r['block']['c_star_eur'] / r['quadratic']['c_star_eur']) for r in rand + [x for _, x in family]):.1f}",
        "SpearmanOpt": f"{spearmanr([r['block']['c_star_eur'] / r['quadratic']['c_star_eur'] for r in rand], d).statistic:.2f}",
        "NBoundValid": sum(int(r[c]['bound'] >= r[c]['empirical']['ratio']) for r in rand + [x for _, x in family] for c in ('quadratic', 'block')),
        "NBoundTotal": 2 * (len(rand) + len(family)),
        "RandMedianDiff": f"{np.median(d):+.3f}",
        "RandMinDiff": f"{d.min():+.3f}",
        "RandMaxDiff": f"{d.max():+.3f}",
        "RandWilcoxonP": f"{test.pvalue:.2f}" if test.pvalue >= 1e-3 else r"<10^{-3}",
        "RandBoundLower": int((bb < bq).sum()),
        "RandTightQ": f"{np.median(bq / eq):.2f}",
        "RandTightB": f"{np.median(bb / eb):.2f}",
        "RandHonestMedian": f"{100 * (np.median(honest) - 1):.1f}",
        "RandHonestMax": f"{100 * (honest.max() - 1):.1f}",
        "MaxGap": sci(max(r[c]['empirical']['max_deviation_gain_eur'] / r[c]['c_star_eur'] for r in rand + [x for _, x in family] for c in ('quadratic', 'block'))),
    }
    for s, r in conv.items():
        fam = dict(family)[s]
        for case, tag in (("quadratic", "Q"), ("block", "B")):
            tag_s = "Half" if s == 0.5 else "NineTenths"
            lines[f"Conv{tag}{tag_s}"] = (f"{fam[case]['empirical']['ratio']:.3f}"
                                          f"\\to{r[case]['empirical']['ratio']:.3f}")
    macros = "\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in lines.items())
    (GENERATED / "numbers.tex").write_text(macros + "\n")

    rows = []
    for s, r in family:
        if round(s * 10) not in (0, 3, 5, 7, 9):  # five rows keep the table short
            continue
        q, b = r["quadratic"], r["block"]
        cq, cb = q["empirical"]["expected_cost_eur"], b["empirical"]["expected_cost_eur"]
        rows.append(
            f"{s:.1f} & {b['honest_ratio']:.3f} & {q['empirical']['ratio']:.3f} & "
            f"{b['empirical']['ratio']:.3f} & "
            f"{signed(100 * np.log(b['empirical']['ratio'] / q['empirical']['ratio']))} & "
            f"{signed(100 * np.log(cb / cq))} & "
            f"{signed(100 * np.log(b['c_star_eur'] / q['c_star_eur']))} & "
            f"{q['bound']:.3f} & {b['bound']:.3f} \\\\")
    (GENERATED / "family_table.tex").write_text("\n".join(rows) + "\n")


def main():
    family, rand, conv = load()
    figure(family, rand)
    numbers(family, rand, conv)
    print("wrote", FIGURES / "poa.pdf", "and", GENERATED)


if __name__ == "__main__":
    main()
