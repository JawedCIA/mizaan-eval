"""Per-item statistics reported in the ICAART 2027 camera-ready (Section 5).

Tier 1, offline: reads the released per-item results for runs 1-3 and prints
every number that the camera-ready adds on top of aggregate.json and
offline_analyses.json. No backend, no API key, no network.

    python scripts/eval_stats.py            # from the repository root
    python scripts/eval_stats.py results    # or pass the results directory

Method (as stated in the paper, Section 5.1 "Statistics"):
  * Items, splits and corrections are identical across runs, so for each
    comparison we first take each item's mean across the three runs, then
    bootstrap the mean over items (20,000 resamples) for a 95% CI, and run
    the pre-registered Wilcoxon signed-rank test on the paired per-item
    differences (exact method, zero differences dropped).
  * Chance agreement is the agreement rate (|primary - auditor| <= tau) when
    the auditor's phase-A scores are permuted across items within domain.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from scipy import stats

TAU = 1.0
RUNS = (1, 2, 3)
N_BOOT = 20_000
SEED = 20261223


def load(root: Path, run: int, phase: str) -> dict:
    out = {}
    with open(root / f"run_{run}" / f"phase_{phase}.jsonl") as fh:
        for line in fh:
            if line.strip():
                rec = json.loads(line)
                out[rec["item_id"]] = rec
    return out


def boot_ci(x: np.ndarray, rng: np.random.Generator) -> tuple[float, float]:
    idx = rng.integers(0, len(x), size=(N_BOOT, len(x)))
    means = x[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(lo), float(hi)


def paired(label: str, per_run: list[np.ndarray], rng: np.random.Generator) -> None:
    per_item = np.mean(np.vstack(per_run), axis=0)
    lo, hi = boot_ci(per_item, rng)
    line = f"{label}: mean {per_item.mean():+.3f}, 95% CI [{lo:+.3f}, {hi:+.3f}], n = {len(per_item)} items"
    line += f", per-run means {[round(float(d.mean()), 3) for d in per_run]}"
    nonzero = per_item[per_item != 0]
    if len(nonzero) >= 5:
        p = stats.wilcoxon(per_item, zero_method="wilcox", method="exact").pvalue
        line += f", Wilcoxon p = {p:.3f}"
    else:
        line += f", Wilcoxon not run ({len(nonzero)} nonzero differences)"
    print("  " + line)


def main() -> None:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "results"
    rng = np.random.default_rng(SEED)
    A = {r: load(root, r, "A") for r in RUNS}
    C = {r: load(root, r, "C") for r in RUNS}
    E = {r: load(root, r, "E") for r in RUNS}

    def ids(domain: str, split: str) -> list[str]:
        return sorted(i for i, d in A[1].items() if d["domain"] == domain and d["split"] == split)

    re_sim, re_neu = ids("re", "HOLDOUT_SIM"), ids("re", "NEUTRAL")
    swe_sim, swe_neu = ids("swe", "HOLDOUT_SIM"), ids("swe", "NEUTRAL")
    print("Split sizes:", {k: len(v) for k, v in {"swe Correct": ids("swe", "CORRECT"), "swe Holdout-Sim": swe_sim,
          "swe Neutral": swe_neu, "re Correct": ids("re", "CORRECT"), "re Holdout-Sim": re_sim, "re Neutral": re_neu}.items()})

    # ---- Section 5.2, C1 ---------------------------------------------------
    print("\nC1 (phase A):")
    for dm in ("swe", "re"):
        agr = [np.mean([abs(d["primary_cold"] - d["auditor"]) <= TAU for d in A[r].values() if d["domain"] == dm]) for r in RUNS]
        print(f"  agreement {dm}: {100 * np.mean(agr):.1f}%")
    allp = np.concatenate([[d["primary_cold"] for d in A[r].values()] for r in RUNS])
    print(f"  cold primary scores: min {allp.min()}, max {allp.max()}, mean {allp.mean():.2f}, sd {allp.std(ddof=1):.2f}, "
          f"share in [7.5, 8.5] = {np.mean((allp >= 7.5) & (allp <= 8.5)):.2f}")
    chance, kappa, rho = [], [], []
    for r in RUNS:
        recs = list(A[r].values())
        p = np.array([d["primary_cold"] for d in recs]); a = np.array([d["auditor"] for d in recs])
        dom = np.array([d["domain"] for d in recs])
        obs = np.mean(np.abs(p - a) <= TAU)
        # exact expectation under within-domain permutation: mean over all same-domain (i, j) pairs
        exp = sum((np.abs(p[dom == dm][:, None] - a[dom == dm][None, :]) <= TAU).mean() * (dom == dm).sum() for dm in np.unique(dom)) / len(recs)
        chance.append(exp); kappa.append((obs - exp) / (1 - exp)); rho.append(stats.spearmanr(p, a).correlation)
    print(f"  chance agreement (within-domain shuffle) {100 * np.mean(chance):.1f}%, chance-corrected {np.mean(kappa):.2f}, Spearman rho {np.mean(rho):.2f}")
    swe_gaps = [abs(A[r][i]["primary_cold"] - A[r][i]["auditor"]) for r in RUNS for i in A[1] if A[1][i]["domain"] == "swe"]
    print(f"  software baseline gaps exactly at tau: {100 * np.mean(np.isclose(swe_gaps, TAU)):.0f}%")
    for sp in ("CORRECT", "HOLDOUT_SIM", "NEUTRAL"):
        x = [A[r][i]["auditor"] - A[r][i]["primary_cold"] for r in RUNS for i in ids("swe", sp)]
        print(f"  auditor minus cold primary, software {sp}: median {np.median(x):+.2f}")

    # ---- Section 5.3, C2: learning deltas (warm - cold, phase C) ----------
    print("\nC2 (phase C learning delta, warm minus cold):")
    def wc(idl): return [np.array([C[r][i]["primary_warm"] - C[r][i]["primary_cold"] for i in idl]) for r in RUNS]
    paired("Holdout-Sim pooled", wc(swe_sim + re_sim), rng)
    paired("Holdout-Sim software", wc(swe_sim), rng)
    paired("Holdout-Sim real estate", wc(re_sim), rng)
    paired("Neutral pooled", wc(swe_neu + re_neu), rng)
    paired("Neutral real estate (leak)", wc(re_neu), rng)
    paired("Neutral software", wc(swe_neu), rng)
    sim = np.mean(np.vstack(wc(swe_sim + re_sim)), axis=0); neu = np.mean(np.vstack(wc(swe_neu + re_neu)), axis=0)
    sep = [rng.choice(sim, len(sim)).mean() - rng.choice(neu, len(neu)).mean() for _ in range(N_BOOT)]
    print(f"  separation: {sim.mean() - neu.mean():+.3f}, 95% CI [{np.percentile(sep, 2.5):+.3f}, {np.percentile(sep, 97.5):+.3f}]")
    leak = [(C[r][i]["primary_warm"] - C[r][i]["primary_cold"]) for r in RUNS for i in re_neu]
    print(f"  real-estate Neutral scorings: rose {sum(v > 0 for v in leak)}, unchanged {sum(v == 0 for v in leak)}, fell {sum(v < 0 for v in leak)}, "
          f"largest move {max(leak):+.1f}; listings with >=1 exemplar per run {[sum(C[r][i]['exemplars_used'] > 0 for i in re_neu) for r in RUNS]}")
    print(f"  exemplars retrieved on real-estate Holdout-Sim per run: {[sum(C[r][i]['exemplars_used'] for i in re_sim) for r in RUNS]}")

    # ---- Routing paths by era (Sections 5.3 and 5.5) ----------------------
    print("\nRouting paths by era (pooled over runs):")
    for name, idl in (("software Holdout-Sim", swe_sim), ("real-estate Neutral", re_neu), ("real-estate Holdout-Sim", re_sim)):
        for ph, D in (("A", A), ("C", C), ("E", E)):
            c = Counter(D[r][i]["path"] for r in RUNS for i in idl)
            print(f"  {name} phase {ph}: {dict(c)}")
    gaps = {ph: round(float(np.mean([abs(D[r][i]["primary_warm"] - D[r][i]["auditor"]) for r in RUNS for i in re_sim])), 3)
            for ph, D in (("A", A), ("C", C), ("E", E))}
    print(f"  real-estate Holdout-Sim mean absolute warm-auditor gap by era: {gaps}")

    # ---- Section 5.5, C3: consolidation A -> E ---------------------------
    print("\nC3 (post-promotion cold minus pre-learning cold):")
    def ae(idl, key): return [np.array([E[r][i][key] - A[r][i][key] for i in idl]) for r in RUNS]
    paired("real-estate Holdout-Sim, primary", ae(re_sim, "primary_cold"), rng)
    paired("real-estate Neutral, primary", ae(re_neu, "primary_cold"), rng)
    paired("real-estate Holdout-Sim, auditor", ae(re_sim, "auditor"), rng)

    # ---- Section 5.6, C4: sample size for the canary ----------------------
    p0, half_width = 0.10, 0.05
    n = 1.96 ** 2 * p0 * (1 - p0) / half_width ** 2
    print(f"\nC4: spot checks needed to estimate a {p0:.0%} overturn rate within +/-{half_width:.0%}: {n:.0f} (about {n / 0.10:.0f} auto-accepts at a 10% rate)")


if __name__ == "__main__":
    main()
