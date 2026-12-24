# Mizaan — Evaluation Artifacts

[![Paper](https://img.shields.io/badge/ICAART_2027-accepted_short_paper-2b6cb0)](#citation)
[![Preprint](https://img.shields.io/badge/Zenodo-10.5281%2Fzenodo.21025602-1682d4)](https://doi.org/10.5281/zenodo.21025602)
[![Code licence](https://img.shields.io/badge/code-Apache--2.0-green)](LICENSE)
[![Data licence](https://img.shields.io/badge/data-CC--BY--4.0-green)](DATA_LICENSE)

Evaluation code, data manifests, per-item results and analysis scripts for:

> **When the Judge Learns and the Auditor Must Not: Human-Governed Consolidation
> in Multi-Agent LLM Evaluation.** Mohammed Jawed (Independent Researcher, Vienna).
> Accepted as a short paper at the 19th International Conference on Agents and
> Artificial Intelligence (ICAART 2027), 23–26 February 2027. Proceedings by SCITEPRESS.
>
> Extended version: *When Disagreement Means Learning (or Bias): Human-Governed Memory
> Consolidation and Counterfactual Diagnosis in Multi-Agent LLM Scoring*, preprint,
> Zenodo, <https://doi.org/10.5281/zenodo.21025602>.

**What the paper shows, in one paragraph.** Two independently prompted LLM agents
score the same item and disagreement routes it to a human. Let the primary agent
learn from human corrections through retrieved exemplars while the auditor stays
cold, and every lesson comes back as a disagreement. Mizaan resolves this with two
learning channels: a fast instance channel (exemplars, primary only) and a slow
policy channel, in which clustered corrections become a human-approved rubric
amendment that both agents inherit while the source exemplars are retired. On
108 items in two domains over three pre-registered runs, instance learning
transferred (+0.20 over controls) but leaked onto unrelated items in one domain
(+0.35, escalations 2 → 17 of 60); promotion removed the leak and the escalations
and retained a small part of the lift (+0.09, 95% CI 0.02 to 0.17). Inter-agent
agreement was 88.3 ± 0.5% (55% by chance) and held on two further base models.

<p align="center">
  <img src="figures/fig1_architecture.png" alt="Mizaan architecture: retrieval, cold and warm primary scoring, independent auditor, counterfactual router, instance and policy learning channels" width="820">
</p>
<p align="center"><em>Figure 1 of the paper. A work item is matched against stored corrections; the primary scores it cold, then warm with retrieved exemplars; the auditor scores from the item and rubric only; the router compares warm and cold gaps against the auditor. Clustered corrections become a human-approved rubric amendment inherited by both agents, and their exemplars are retired.</em></p>

> **Numbering.** The scripts, `REPRODUCIBILITY.md` and the comments below use the
> preprint's numbering (Section 6, Figures 5–6). In the ICAART camera-ready the
> same material is Section 5, Tables 1–3 and Figure 3. `scripts/eval_stats.py`
> prints the per-item statistics added for the camera-ready.

This is a **research artifact**, released so the paper's results are
inspectable and reproducible. It is **not a maintained product** (see
[Maintenance](#maintenance)).

---

## What you can reproduce, and how much it costs

The artifact is deliberately **two-tier**.

### Tier 1 — Reproduce every paper number and data figure (offline, minutes)

All headline numbers in Section 6 and Figures 5–6 derive from the stored
per-item results in `results/`, which contain **only item ids, scores, and
telemetry — no raw item text**. The four analysis scripts are pure
Python (stdlib + `numpy`/`scipy`/`matplotlib`); they need **no backend, no API key,
no network**:

```bash
pip install -r requirements.txt
python scripts/eval_aggregate.py     # -> results/aggregate.json  (pooled n=3)
python scripts/eval_offline.py       # -> results/offline_analyses.json
python scripts/eval_figures.py       # -> figures/fig5_consolidation.pdf, fig6_tauc_sweep.pdf
python scripts/eval_stats.py         # -> per-item bootstrap CIs, Wilcoxon tests, chance baseline, routing counts (camera-ready)
```

This tier is the integrity anchor: the paper's claims trace to these files
regardless of any data-redistribution constraint below.

### Tier 2 — Full re-run from scratch (needs the Mizaan backend + an LLM key)

`scripts/eval_runner.py` replays the pre-registered protocol
(`EVAL_PROTOCOL.md`) against a **running Mizaan API**, which is a separate
system (Postgres + pgvector, the FastAPI service, an LLM provider). This tier
regenerates the `results/` tree. It requires:

- The Mizaan backend (not publicly released; Tier-2 is reproducible by the
  author or on request). The exact scoring, auditor, and amendment prompts are
  included in `prompts/`, so the scoring behaviour is fully specified here even
  without the backend.
- An LLM API key for the target model (see [Models](#models-and-dependencies))
- Reconstructed datasets (see [Data](#data-and-licensing)) — the SWE NEUTRAL
  split is re-fetchable from public GitHub; the RE NEUTRAL split is **not
  redistributable** (commercial source).

Approximate cost/time per full run (108 items × phases A–F, `gpt-4o-mini`,
`EVAL_WORKERS=5`): **~25 min and a few US$ in API usage**; the paper pools
three runs.

---

## Repository layout

```
.
├── README.md                  # this file
├── REPRODUCIBILITY.md         # every figure/number -> exact script + input + output
├── EVAL_PROTOCOL.md           # the pre-registered evaluation design (frozen)
├── LICENSE                    # Apache-2.0 (code)
├── DATA_LICENSE               # CC-BY-4.0 (author-created data)
├── requirements.txt
├── scripts/                   # eval harness + analysis + single-case demos
├── prompts/                   # exact scoring/auditor prompts (frozen, paper-v1)
├── data/                      # authored datasets (with text) + stripped manifests
├── results/                   # per-run JSONL + pooled/offline/generalization JSON
├── figures/                   # TikZ sources (fig 1–4), rendered data figs (5–6), fig1_architecture.png for this README
```

See `data/README.md` for the dataset details and `REPRODUCIBILITY.md` for the
full provenance map.

---

## Provenance

The released results were generated by a frozen code state, tagged `paper-v1`
in this repository and in the (private) Mizaan backend repository. `prompts/` contains the exact scoring,
auditor, and amendment prompt templates from that state, so the scoring
behaviour is fully specified here even without the full backend. Product work
that post-dates the paper (for example, auditor calibration) lives on commits
*after* `paper-v1` and does not affect these results — reproduce the paper from
`paper-v1` and the files in this repository.

## Data and licensing

Code is **Apache-2.0** (`LICENSE`). Author-created data is **CC-BY-4.0**
(`DATA_LICENSE`). The two non-author data splits are handled to respect their
sources:

| Split | Origin | What ships here |
|---|---|---|
| Authored CORRECT / HOLDOUT_SIM / synthetic NEUTRAL | written by the author | full text (`data/synthetic_*.jsonl`), CC-BY-4.0 |
| SWE NEUTRAL (38) | public GitHub issues | **references + SHA-256 hashes only** (`data/swe_neutral_manifest.jsonl`); re-fetch with `scripts/eval_prepare_datasets.py` |
| RE NEUTRAL (10) | a **commercial** listings export | **metadata only** (`data/re_commercial_manifest.jsonl`); the source text is **not redistributed** |

`github_raw.json` and the commercial spreadsheet are intentionally **not**
included. Re-fetched GitHub text may drift from the originals (issues can be
edited or deleted); the per-item `text_sha256` lets you detect any drift.

---

## Models and dependencies

- **Main result:** `gpt-4o-mini` (chat) + `text-embedding-3-small` (1536-dim).
- **Robustness runs:** `gpt-4.1` and `claude-sonnet-4-6` (phases A–C only).
- Retrieval / cluster similarity thresholds: `0.55` (see `EVAL_PROTOCOL.md`).
- Python ≥ 3.10. Tier-1 deps: `numpy`, `matplotlib`. Tier-2 client deps:
  `httpx`, `openpyxl`. Pinned in `requirements.txt`.

Model behaviour changes over time; exact byte-level reproduction of Tier 2 is
not guaranteed across model snapshots. Tier 1 is fully deterministic.

---

## Citation

Please cite the ICAART paper; the preprint is the extended version.

```bibtex
@inproceedings{jawed2027judge,
  title     = {When the Judge Learns and the Auditor Must Not: Human-Governed
               Consolidation in Multi-Agent {LLM} Evaluation},
  author    = {Jawed, Mohammed},
  booktitle = {Proceedings of the 19th International Conference on Agents and
               Artificial Intelligence (ICAART 2027)},
  publisher = {SCITEPRESS},
  year      = {2027},
  note      = {Short paper. Pages and DOI to be added when the proceedings appear.}
}

@misc{jawed2026disagreement,
  title  = {When Disagreement Means Learning (or Bias): Human-Governed Memory
            Consolidation and Counterfactual Diagnosis in Multi-Agent {LLM} Scoring},
  author = {Jawed, Mohammed},
  year   = {2026},
  doi    = {10.5281/zenodo.21025602},
  note   = {Preprint, extended version of the ICAART 2027 paper}
}
```

## Status and roadmap

This repository is the frozen evaluation artifact for the paper. Two follow-up
studies are planned and will be released separately when done: a comparison
against single-judge, symmetric-learning and fine-tuned alternatives on the same
items, and an adversarial test of the human gate and the spot-check canary
against corrections designed to poison promotion.

## Maintenance

This repository is a frozen research artifact accompanying the paper. It is
provided as-is, **without ongoing maintenance, support, or guarantee of
compatibility** with future model or dependency versions. Issues and pull
requests may not be addressed.
