"""Make the report figures, tables and numbers from ``results/continuous.json``.

    python -m project.make_figures

Writes report/figures/*.pdf and report/generated/*.tex. Every number quoted in
the report is a macro defined here, so the text never retypes a result.
All changes are plain percentage changes (ratio - 1), block relative to quadratic.
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy.stats import binomtest, spearmanr, wilcoxon  # noqa: E402

from project.continuous import Market  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "project/results/continuous.json"
PILOT_GRID = ROOT / "project/results/cce.json"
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


# ---------------------------------------------------------------------------
# Data access


def load():
    runs = json.loads(RESULTS.read_text())["runs"]
    family = sorted((float(k.split("=")[1]), v) for k, v in runs.items() if k.startswith("family/"))
    rand = [v for k, v in sorted(runs.items()) if k.startswith("random/")]
    conv = {k.split("/", 1)[1]: v for k, v in runs.items() if k.startswith("convergence/")}
    sens = {k.split("/", 1)[1]: v for k, v in runs.items() if k.startswith("sensitivity/")}
    base = {(k if k.startswith("random/") else k.split("/", 1)[1]): v
            for k, v in runs.items() if k[:6] in ("family", "random")}
    return family, rand, conv, sens, base


def poa(r, case):
    return r[case]["empirical"]["ratio"]


def eq_cost(r, case):
    return r[case]["empirical"]["expected_cost_eur"]


def change(r, f):
    """Percentage change from the quadratic to the block case of f(record, case)."""
    return 100 * (f(r, "block") / f(r, "quadratic") - 1)


def d_poa(r):
    return change(r, poa)


def d_eq(r):
    return change(r, eq_cost)


def d_opt(r):
    return change(r, lambda x, c: x[c]["c_star_eur"])


def repricing_share(r):
    """Split the equilibrium-cost rise into re-pricing and behaviour (both in % of the
    matched equilibrium cost): E_b[c~] - E_q[c] = (E_b[c~] - E_b[c]) + (E_b[c] - E_q[c])."""
    quad = Market(tuple(r["a"]), "quadratic", **r.get("market", {}))
    support = r["block"]["empirical"]["support"]
    bids = np.array([s["bids"] for s in support])
    weights = np.array([s["probability"] for s in support])
    smooth_cost_at_block_cce = float(quad.outcome(bids)[0] @ weights)
    base = eq_cost(r, "quadratic")
    return (100 * (eq_cost(r, "block") - smooth_cost_at_block_cce) / base,
            100 * (smooth_cost_at_block_cce - base) / base)


# ---------------------------------------------------------------------------
# Figures


def figure_costs():
    """The two cost shapes of one generator, and why no quadratic bid is truthful."""
    a, cap, blocks = 0.04, 700.0, 3
    x = np.linspace(0, cap, 400)
    knots = np.linspace(0, cap, blocks + 1)
    smooth = 0.5 * a * x**2
    stairs = np.interp(x, knots, 0.5 * a * knots**2)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.6, 2.0), gridspec_kw={"wspace": 0.3})

    ax1.fill_between(x, smooth, stairs, color=MISMATCH, alpha=0.18, lw=0)
    ax1.plot(x, stairs, color=MISMATCH, lw=1.6)
    ax1.plot(x, smooth, color=MATCHED, lw=1.6)
    ax1.plot(knots, 0.5 * a * knots**2, "o", color=INK, ms=3.2, mec="white", mew=0.6, zorder=4,
             clip_on=False)
    ax1.annotate("block cost $\\tilde C_i$", (575, np.interp(575, knots, 0.5 * a * knots**2)),
                 xytext=(455, 8300), fontsize=7.6, color=INK,
                 arrowprops=dict(arrowstyle="-", color=INK_2, lw=0.5))
    ax1.annotate("quadratic cost $C_i$", (560, 0.5 * a * 560**2), xytext=(540, 2500),
                 fontsize=7.6, color=INK, arrowprops=dict(arrowstyle="-", color=INK_2, lw=0.5))
    ax1.annotate("equal at the\nblock edges", (knots[1], 0.5 * a * knots[1] ** 2),
                 xytext=(40, 4300), fontsize=7.2, color=INK_2,
                 arrowprops=dict(arrowstyle="-", color=INK_2, lw=0.5))
    ax1.set_xlabel("output $x$ (MWh)")
    ax1.set_ylabel("cost (EUR)")
    ax1.set_xlim(0, cap)
    ax1.set_ylim(0, None)
    ax1.set_xticks(knots, [f"{k:.0f}" for k in knots])
    ax1.set_title("(a) True cost of one generator ($a_i=0.04$)", fontsize=8.5, loc="left", color=INK)

    marginal = 0.5 * a * (knots[:-1] + knots[1:])
    ax2.plot(x, a * x, color=MATCHED, lw=1.6)
    ax2.step(knots, np.r_[marginal, marginal[-1]], where="post", color=MISMATCH, lw=1.6)
    for h in (0.02, 0.07):
        ax2.plot(x, np.minimum(h * x, 40), color=INK_2, lw=0.8, ls=(0, (4, 2)))
    ax2.text(696, 7.4, "bid $h_i=0.02$", ha="right", fontsize=7.2, color=INK_2)
    ax2.text(300, 0.07 * 300 + 2.2, "bid $h_i=0.07$", ha="right", fontsize=7.2, color=INK_2)
    ax2.text(640, a * 640 + 4.3, "quadratic", ha="right", fontsize=7.6, color=INK)
    ax2.text(476, marginal[2] + 1.0, "block", ha="left", fontsize=7.6, color=INK)
    ax2.set_xlabel("output $x$ (MWh)")
    ax2.set_ylabel("marginal cost (EUR/MWh)")
    ax2.set_xlim(0, cap)
    ax2.set_ylim(0, 32)
    ax2.set_xticks(knots, [f"{k:.0f}" for k in knots])
    ax2.set_title("(b) Marginal cost, and two admissible bids", fontsize=8.5, loc="left", color=INK)
    fig.savefig(FIGURES / "costs.pdf")
    fig.savefig(FIGURES / "costs.png", dpi=200)
    plt.close(fig)


def figure_poa(family, rand):
    s = np.array([x for x, _ in family])
    recs = [r for _, r in family]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.6, 2.35), gridspec_kw={"wspace": 0.32})

    for case, color, z, lw, ms in (("block", MISMATCH, 2, 1.8, 4.4), ("quadratic", MATCHED, 3, 1.0, 2.6)):
        ax1.plot(s, [r[case]["bound"] for r in recs], "--", color=color, lw=1.1, alpha=0.9, zorder=z)
        ax1.plot(s, [poa(r, case) for r in recs], "-o", color=color, lw=lw, ms=ms,
                 mec="white", mew=0.5, zorder=z)
    ax1.set_xlabel(r"cost asymmetry $s$")
    ax1.set_ylabel("PoA  (cost / optimal cost)")
    ax1.set_xlim(-0.03, 0.93)
    ax1.set_ylim(1, None)
    handles = [plt.Line2D([], [], color=MATCHED, lw=1.4, marker="o", ms=3.6, mec="white"),
               plt.Line2D([], [], color=MISMATCH, lw=1.4, marker="o", ms=3.6, mec="white"),
               plt.Line2D([], [], color=INK_2, lw=1.4),
               plt.Line2D([], [], color=INK_2, lw=1.1, ls="--")]
    ax1.legend(handles, ["matched (quadratic cost)", "mismatch (block cost)",
                         "estimate (worst CCE found)", "upper bound (Alg. 1)"],
               loc="upper left", fontsize=7.2, handlelength=2.2, labelspacing=0.3)
    ax1.set_title("(a) Cost family $a(s)=0.04\\,(1-s,\\,1,\\,1+s)$", fontsize=8.5, loc="left", color=INK)

    everything = rand + recs
    eq_all = np.array([d_eq(r) for r in everything])
    xs = np.linspace(0, max(d_opt(r) for r in everything) * 1.06, 50)
    band = lambda e: 100 * ((1 + e / 100) / (1 + xs / 100) - 1)  # noqa: E731
    ax2.fill_between(xs, band(eq_all.min()), band(eq_all.max()), color=GRID, lw=0, zorder=0)
    ax2.axhline(0, color=INK_2, lw=0.6, zorder=1)
    ax2.scatter([d_opt(r) for r in rand], [d_poa(r) for r in rand], s=13, color=INK,
                edgecolor="white", linewidth=0.5, zorder=3, label=f"random markets ({len(rand)})")
    ax2.scatter([d_opt(r) for r in recs], [d_poa(r) for r in recs], s=17, facecolor="white",
                edgecolor=INK, linewidth=0.9, zorder=3, label=r"family $a(s)$")
    ax2.text(xs[-1] * 0.98, band(eq_all.max())[0] - 0.1,
             "grey band: equilibrium cost\nrises by %.1f to %.1f%%" % (eq_all.min(), eq_all.max()),
             ha="right", va="top", fontsize=6.8, color=INK_2)
    ax2.set_xlabel(r"rise of the optimal cost $c^\ast$ under mismatch (%)")
    ax2.set_ylabel("change of PoA under mismatch (%)")
    ax2.set_xlim(0, xs[-1])
    ax2.legend(loc="lower left", fontsize=7.2, handletextpad=0.3, borderaxespad=0.2)
    ax2.set_title("(b) Mismatch effect against the rise of the optimum", fontsize=8.5, loc="left", color=INK)
    fig.savefig(FIGURES / "poa.pdf")
    fig.savefig(FIGURES / "poa.png", dpi=200)
    plt.close(fig)


# ---------------------------------------------------------------------------
# Numbers and tables


def sci(x):
    mantissa, exponent = f"{x:.1e}".split("e")
    return f"{mantissa}\\times10^{{{int(exponent)}}}"


def signed(x, digits=1):
    text = f"{x:+.{digits}f}"
    if float(text) == 0:
        text = f"{0:.{digits}f}"
    return text.replace("-", "$-$")


def pm(x, digits=1):
    """Signed number for running text (math minus); a rounded zero carries no sign."""
    return signed(x, digits)


def numbers(family, rand, conv, sens, base):
    GENERATED.mkdir(parents=True, exist_ok=True)
    fam = [r for _, r in family]
    everything = rand + fam
    by_s = dict(family)
    pilot = by_s[0.5]
    cases = ("quadratic", "block")

    dr = np.array([d_poa(r) for r in rand])
    rng = np.random.default_rng(0)
    boot = np.median(rng.choice(dr, (20000, len(dr))), axis=1)
    all_poa = np.array([d_poa(r) for r in everything])
    all_eq = np.array([d_eq(r) for r in everything])
    all_opt = np.array([d_opt(r) for r in everything])
    split = np.array([repricing_share(r) for r in everything])
    tight = {c: np.array([r[c]["bound"] / poa(r, c) for r in rand]) for c in cases}
    bounds = [b for r in everything for c in cases for b in r[c]["bounds"].values()]
    honest = np.array([100 * (r["block"]["honest_ratio"] - 1) for r in rand])
    fam_d = np.array([d_poa(r) for r in fam])
    h_star_wins = [r["block"]["bounds"].get("omega_h_star", {"bound": np.inf})["bound"]
                   < r["block"]["bounds"]["omega_a"]["bound"] for r in everything]
    grid7 = json.loads(PILOT_GRID.read_text())["cases"]

    # Grid refinement: change of each estimate and of the paired effect from k=4 to k=5.
    level, effect = [], []
    for key, fine in conv.items():
        coarse = base[key]
        level += [100 * (poa(fine, c) / poa(coarse, c) - 1) for c in cases]
        effect.append(d_poa(fine) - d_poa(coarse))

    lines = {
        "NRandom": len(rand), "NFamily": len(fam), "NMarkets": len(everything),
        "PoAMin": f"{min(poa(r, c) for r in everything for c in cases):.2f}",
        "PoAMax": f"{max(poa(r, c) for r in everything for c in cases):.2f}",
        "MaxAbsChange": f"{np.abs(all_poa).max():.1f}",
        "MedianAbsChange": f"{np.median(np.abs(all_poa)):.1f}",
        "EqMin": f"{all_eq.min():.1f}", "EqMax": f"{all_eq.max():.1f}",
        "EqMedian": f"{np.median(all_eq):.1f}",
        "OptMin": f"{all_opt.min():.1f}", "OptMax": f"{all_opt.max():.1f}",
        "RepricingMin": f"{split[:, 0].min():.1f}", "RepricingMax": f"{split[:, 0].max():.1f}",
        "BehaviourMin": pm(split[:, 1].min()), "BehaviourMax": pm(split[:, 1].max()),
        "BehaviourMedian": pm(np.median(split[:, 1])),
        "RandHigher": int((dr > 0).sum()), "RandLower": int((dr < 0).sum()),
        "RandMedian": pm(np.median(dr), 2),
        "RandMedianLo": pm(np.percentile(boot, 2.5), 2), "RandMedianHi": pm(np.percentile(boot, 97.5), 2),
        "RandMin": pm(dr.min()), "RandMax": pm(dr.max()),
        "RandWilcoxonP": f"{wilcoxon(dr).pvalue:.2f}",
        "RandSignP": f"{binomtest(int((dr > 0).sum()), int((dr != 0).sum())).pvalue:.2f}",
        "RandSpearman": pm(spearmanr([d_opt(r) for r in rand], dr).statistic, 2),
        "RandEqOptSpearman": pm(spearmanr([d_opt(r) for r in rand], [d_eq(r) for r in rand]).statistic, 2),
        "FamLower": int((fam_d < 0).sum()),
        "FamMin": pm(fam_d.min()), "FamMax": pm(fam_d.max()),
        "HonestFamMax": f"{max(100 * (r['block']['honest_ratio'] - 1) for r in fam):.1f}",
        "HonestRandMedian": f"{np.median(honest):.1f}", "HonestRandMax": f"{honest.max():.1f}",
        "NBoundTotal": 2 * len(everything),
        "NBoundValid": sum(int(r[c]["bound"] >= poa(r, c)) for r in everything for c in cases),
        "NBoundRuns": len(bounds),
        "NBoundRepaired": sum(int(b["rounds"] > 1) for b in bounds),
        "NBoundConverged": sum(int(b["converged"]) for b in bounds),
        "RandBoundLower": sum(int(r["block"]["bound"] < r["quadratic"]["bound"]) for r in rand),
        "TightQ": f"{100 * (np.median(tight['quadratic']) - 1):.0f}",
        "TightB": f"{100 * (np.median(tight['block']) - 1):.0f}",
        "TightMax": f"{100 * (max(r[c]['bound'] / poa(r, c) for r in everything for c in cases) - 1):.0f}",
        "TightFamLow": f"{100 * (by_s[0.0]['quadratic']['bound'] / poa(by_s[0.0], 'quadratic') - 1):.0f}",
        "TightFamHigh": f"{100 * (by_s[0.9]['quadratic']['bound'] / poa(by_s[0.9], 'quadratic') - 1):.0f}",
        "HStarWins": int(sum(h_star_wins)),
        "MaxGap": sci(max(r[c]["empirical"]["max_deviation_gain_eur"] / r[c]["c_star_eur"]
                          for r in everything for c in cases)),
        "NConv": len(conv),
        "ConvLevelMax": f"{max(level):.1f}", "ConvLevelMin": f"{min(level):.1f}",
        "ConvEffectMax": f"{max(abs(x) for x in effect):.2f}",
        "PilotCStarQ": f"{pilot['quadratic']['c_star_eur']:.0f}",
        "PilotCStarB": f"{pilot['block']['c_star_eur']:.0f}",
        "PilotOpt": f"{d_opt(pilot):.1f}",
        "PilotHonest": f"{100 * (pilot['block']['honest_ratio'] - 1):.1f}",
        "PilotPoAQ": f"{poa(pilot, 'quadratic'):.3f}", "PilotPoAB": f"{poa(pilot, 'block'):.3f}",
        "PilotChange": pm(d_poa(pilot)),
        "PilotBoundQ": f"{pilot['quadratic']['bound']:.2f}", "PilotBoundB": f"{pilot['block']['bound']:.2f}",
        "SevenQ": f"{grid7['quadratic']['worst_cce_ratio']:.3f}",
        "SevenB": f"{grid7['block']['worst_cce_ratio']:.3f}",
        "SevenChange": pm(100 * (grid7['block']['worst_cce_ratio'] / grid7['quadratic']['worst_cce_ratio'] - 1)),
        "FixedCapLowQ": f"{poa(sens['fixedcap/s=0.0'], 'quadratic'):.2f}",
        "FixedCapHighQ": f"{poa(sens['fixedcap/s=0.9'], 'quadratic'):.2f}",
        "FixedCapLowChange": pm(d_poa(sens['fixedcap/s=0.0'])),
        "FixedCapHighChange": pm(d_poa(sens['fixedcap/s=0.9'])),
        "FamLowQ": f"{poa(by_s[0.0], 'quadratic'):.2f}", "FamHighQ": f"{poa(by_s[0.9], 'quadratic'):.2f}",
    }
    # The worst equilibria found: how large they are and whether they use the cap bid.
    supports = [r[c]["empirical"]["support"] for r in everything for c in cases]
    uses_cap = [any(max(s["bids"]) >= r[c]["bid_max"] * (1 - 1e-9) for s in r[c]["empirical"]["support"])
                for r in everything for c in cases]
    top = pilot["quadratic"]["empirical"]["support"][0]
    width = 700.0 / 3
    gap_bound = width**2 / 8 * sum(pilot["a"])
    names = {"blocks=2": "BlocksTwo", "blocks=5": "BlocksFive", "blocks=10": "BlocksTen",
             "blocks=30": "BlocksThirty", "demand=900": "DemandLow", "demand=1400": "DemandMid",
             "demand=1700": "DemandHigh", "cap=5x": "CapFive", "cap=20x": "CapTwenty"}
    for key, name in names.items():
        lines[f"Sens{name}Eq"] = pm(d_eq(sens[key]))
        lines[f"Sens{name}Opt"] = pm(d_opt(sens[key]))
        lines[f"Sens{name}Change"] = pm(d_poa(sens[key]))
        lines[f"Sens{name}Q"] = f"{poa(sens[key], 'quadratic'):.2f}"
    higher = [f"{s:.1f}" for s, r in family if d_poa(r) > 0]
    # Markets with an idle generator at the block optimum have no optimal reference h*.
    idle = [r for r in everything if "omega_h_star" not in r["block"]["bounds"]]
    busy = [r for r in everything if "omega_h_star" in r["block"]["bounds"]]
    excess = lambda r: max(r[c]["bound"] / poa(r, c) for c in cases) - 1  # noqa: E731
    lines.update({
        "NIdle": len(idle),
        "IdleChange": pm(min(d_poa(r) for r in idle)) if idle else "n/a",
        "IdleTight": f"{100 * max(excess(r) for r in idle):.0f}" if idle else "n/a",
        "MaxAbsChangeBusy": f"{max(abs(d_poa(r)) for r in busy):.1f}",
        "TightMaxBusy": f"{100 * max(excess(r) for r in busy):.0f}",
    })
    lines.update({
        "SupportMin": min(len(s) for s in supports), "SupportMax": max(len(s) for s in supports),
        "NCases": len(supports), "NUsesCap": int(sum(uses_cap)),
        "PilotTopProb": f"{100 * top['probability']:.0f}",
        "PilotTopBids": "(" + ",\\,".join(f"{b:.2f}" for b in top["bids"]) + ")",
        "PilotTopRatio": f"{top['ratio']:.2f}",
        "PilotGapBound": f"{gap_bound:.0f}",
        "PilotGapBoundPct": f"{100 * gap_bound / pilot['quadratic']['c_star_eur']:.0f}",
        "PilotEq": pm(d_eq(pilot)),
        "FamHigherList": " and ".join(higher) if len(higher) <= 2 else ", ".join(higher),
        "NFamHigher": len(higher),
        "PilotBaseEq": pm(d_eq(pilot)), "PilotBaseQ": f"{poa(pilot, 'quadratic'):.2f}",
    })
    macros = "\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in lines.items())
    (GENERATED / "numbers.tex").write_text(macros + "\n")

    rows = []
    for s, r in family:
        if round(s * 10) not in (0, 2, 4, 5, 7, 9):
            continue
        rows.append(
            f"{s:.1f} & {100 * (r['block']['honest_ratio'] - 1):.1f} & {poa(r, 'quadratic'):.3f} & "
            f"{poa(r, 'block'):.3f} & {signed(d_poa(r))} & {signed(d_eq(r))} & {signed(d_opt(r))} & "
            f"{r['quadratic']['bound']:.3f} & {r['block']['bound']:.3f} \\\\")
    (GENERATED / "family_table.tex").write_text("\n".join(rows) + "\n")

    def row(label, r):
        return (f"{label} & {poa(r, 'quadratic'):.3f} & {poa(r, 'block'):.3f} & "
                f"{signed(d_eq(r))} & {signed(d_opt(r))} & {signed(d_poa(r))} \\\\")
    table = [row("Baseline (3 blocks, $D=1148.4$, cap $10\\times$)", pilot), "\\addlinespace[2pt]"]
    table += [row(f"{n} blocks", sens[f"blocks={n}"]) for n in (2, 5, 10, 30)] + ["\\addlinespace[2pt]"]
    table += [row(f"Demand {d} MWh", sens[f"demand={d}"]) for d in (900, 1400, 1700)] + ["\\addlinespace[2pt]"]
    table += [row(f"Bid cap ${m}\\times\\max_j a_j$", sens[f"cap={m}x"]) for m in (5, 20)]
    (GENERATED / "sensitivity_table.tex").write_text("\n".join(table) + "\n")
    return lines


def main():
    FIGURES.mkdir(parents=True, exist_ok=True)
    family, rand, conv, sens, base = load()
    figure_costs()
    figure_poa(family, rand)
    lines = numbers(family, rand, conv, sens, base)
    print("wrote", FIGURES, "and", GENERATED)
    for k, v in lines.items():
        print(f"  {k:20s} {v}")


if __name__ == "__main__":
    main()
