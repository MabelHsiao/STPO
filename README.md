# STPO | Throughput-first semiconductor annealing furnace scheduling

Research reproduction package for **Throughput-first Scheduling of Semiconductor Annealing Furnaces under Queue-time Constraints and Time-of-use Electricity Pricing: A Structure-exploiting Exact Approach**.

Hsiu-Hui Hsiao, Ren-Yin Ke and Kung-Jeng Wang · Department of Industrial Management, National Taiwan University of Science and Technology, Taiwan.

> **Release candidate — not yet a public archival release.** Source: v9.10 author-review repository archive; documentation aligned with manuscript v9.12. Before publication, the authors must approve data disclosure and licensing. No DOI or publication status is asserted. See [release checklist](docs/release-checklist.md).

## Overview

Annealing furnaces process fixed batches of wafers under recipe-specific queue-time deadlines and asymmetric thermal transitions. The framework optimises daily wafer throughput first, then modelled electricity expenditure for the entire workload using time-of-use (TOU) prices. It does not trade a lower electricity bill for reduced maximum throughput. The model uses fixed batch inputs (including a reconstructed industrial case), not a raw MES export or a joint upstream batching optimiser.

The Q-time clock starts at photolithography Track-out and ends at Anneal Track-in **after** the required thermal transition. All initial work in process must be processed; only wafers completing within 1,440 minutes count toward daily throughput. A work-conserving policy precludes deliberate idle time while undispatched batches remain. The exact formulation separates thermal service decisions from batch identity, projects deadline-compatible assignments into cumulative constraints, and reconstructs an integral optimal schedule by matching eligible batches to service slots. M6 retains grouped assignment variables; M7 uses the projected formulation.

### Architecture and execution flow

```mermaid
flowchart TD
    A[Fixed-batch inputs / synthetic generators] --> B[Family, deadline and wafer counts]
    Y[YAML experiment configuration] --> L[Python experiment launcher]
    B --> L
    L --> M[Archived M6 or M7 formulation]
    M --> H[HiGHS / CBC MILP solver]
    H --> W[Stage 1: maximise daily wafer throughput]
    W --> C[Stage 2: minimise full-workload TOU cost at fixed throughput]
    C --> R[Integral schedule reconstruction]
    R --> V[Independent feasibility and objective verification]
    V --> O[Schedules, stage status and computational records]
    F[Frozen historical schedules and records] --> V
    F --> D[I7 C++ decoder replay]
```

```text
STPO/
├── README.md                 # This guide
├── requirements.txt          # Exact Python dependency pins
├── .python-version           # Python 3.13.5
├── configs/                  # Executable YAML presets and frozen protocol
├── scripts/run.py            # Config-driven isolated experiment runner
├── data/                     # Reconstructed I1 inputs, EDD and STPO schedules
├── decoder_replay/           # Original C++ heuristic decoder replay for I7
├── modules/                  # 16 preserved research modules; source and results
├── docs/                     # Experiment index, schemas, manifest and release checklist
├── tests/                    # Wrapper and provenance tests
└── .github/workflows/        # Automated verification and smoke test
```

## Installation

Reference environment: Linux x86_64, Python 3.13.5 and a GNU C++17 compiler (`g++`). CBC 2.10.11 is accessed via CasADi's packaged shared library; SciPy 1.17.0 provides its bundled HiGHS. The exact embedded HiGHS build version was not recorded in the core archive. No standalone commercial solver or GPU is required for the core runs. Other platforms may require changes to native solver library loading; Linux is the recommended environment.

```bash
# After downloading or cloning the repository:
cd STPO
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
g++ --version
```

On Ubuntu, install `g++` using `sudo apt-get install g++` if needed. On Windows, use WSL2 for the documented Linux workflow. See [environment details](docs/environment.md) for the dependency roles and distinction between original and newly pinned versions.

## Quick start

From the repository root:

```bash
# Independently verify archived schedules without re-optimising
python scripts/run.py --config configs/verify.yaml

# Solve a small industrial reconstruction with M7 and HiGHS
python scripts/run.py --config configs/i1.yaml

# Replay I7 through the unchanged historical C++ decoder (not a new optimiser run)
python scripts/run.py --config configs/replay.yaml
```

Expected checks from the release-candidate packaging run:

| Check | Expected result |
| --- | --- |
| Archived schedule verification | 123 schedules independently verified |
| I1 M7/HiGHS | 2,400 daily wafers; NTD 6,663.206833 full-workload cost |
| I1 M7/HiGHS stage status | Both stages reported optimal; archived integer objective agrees |
| I7 decoder replay | 12,450 daily wafers; NTD 36,786.140208; identical family Track-in multisets |

The I7 replay tests representability of an archived optimum by the existing decoder, not independent discovery of that optimum by NSGA-II. These checks do not constitute a complete rerun of all published experiments.

## Configuration

All new launcher settings are expressed as YAML. The launcher validates the configuration, writes a copy to the run directory and runs the original source in an isolated working copy. Existing `runs/` children are never overwritten. Use a new `output_dir` for each execution. Paths are relative to the repository root; outputs must remain below `runs/`.

Example (`configs/i1.yaml`):

```yaml
action: solve
cases: [I1]
models: [M7]
solvers: [highs]
limit_seconds: 20
presolve: true
ablation: false
output_dir: runs/i1
```

| Key | Meaning |
| --- | --- |
| `action` | `solve`, `verify` (saved schedules), or `replay` (I7 decoder) |
| `cases` | Input stems present in core `inputs/`; I1–I7 or synthetic names |
| `models` | M6 assignment-based, M7 cumulative deadline projection |
| `solvers` | `highs` or `cbc`; each combination of case/model/solver is executed |
| `limit_seconds` | Per optimisation stage, not total wall time (0–86400, exclusive of zero) |
| `presolve` | Boolean enabling the solver's presolve |
| `ablation` | Boolean requesting archived envelope endpoints in addition to TOU optimisation |
| `output_dir` | Unique child directory under `runs/` |

For `verify` and `replay`, specify only `action` and `output_dir`. Do not include the solve-only keys. For a core cross-solver run:

```bash
python scripts/run.py --config configs/core.yaml
# Targeted HiGHS I3 recovery with presolve disabled:
python scripts/run.py --config configs/i3_recovery.yaml
```

The historical core driver records an I3 HiGHS presolve anomaly; the separate recovery preset allows transparent rechecking. A zero process exit code is not an optimality certificate. Inspect `stages.csv` for each solver status, incumbent, bound, presolve setting and certification flag. Some historical runs reached limits or returned inconsistent statuses; those records are retained.

### Frozen experimental protocol

[`configs/archived_protocol.yaml`](configs/archived_protocol.yaml) documents the original 338-minute processing duration, 103/40-minute cooling/heating times, high-temperature initial states, 1,440-minute cutoff, activity powers, TOU tariff and solver settings. **This is descriptive, not an override file.** The preserved archival implementations embed these constants; editing this YAML alone does not alter the original optimisation model. The launcher controls run selection and solver settings, not physical assumptions. To perform new thermal or tariff experiments, implement a consistent model and independent verifier change in a separate branch, rather than silently modifying the published protocol. Historical modules retain their original entry points and embedded parameters to preserve provenance.

## Data and outputs

| File | Description |
| --- | --- |
| `data/I1_solver_input.txt` | Frozen input of five furnaces and 28 fixed batches |
| `data/I1_fixed_batches_Table_S3.csv` | 28 batch rows, 4,062 wafers, including reconstructed FOUP packing witnesses |
| `data/edd_schedule.csv` | Reconstructed earliest-due-date dispatching schedule |
| `data/stpo_schedule.csv` | Reconstructed STPO schedule |
| `data/unit_metrics.csv` | Archived full-workload and 24-hour-window energy/cost metrics |
| `modules/.../inputs/` | Frozen benchmark and generated synthetic cases |
| `runs/<name>/workspace/results.csv` | Newly generated objective values and model statistics |
| `runs/<name>/workspace/stages.csv` | Per-stage solver status and numerical bounds |
| `runs/<name>/workspace/schedules/` | Reconstructed schedules |
| `runs/<name>/workspace/independent_audit.csv` | Verification results (verify preset) |

See [data dictionary](docs/data-dictionary.md) for the input and output formats. All monetary amounts are NTD. The modelled activity power parameters are engineering assumptions; electricity costs are model-based, not directly measured utility bills. The reconstructed industrial comparison is not a controlled factory deployment. Original industrial data are not included because of commercial confidentiality.

## Reproducing the research

The archival modules contain the original source, frozen inputs, generated schedules and computational records. Consult the [experiment index](docs/experiments.md) to locate specific studies and generator scripts. The primary M6/M7 code is at [`modules/IJPR_v8_M7_TOU_Validation/v8_study/`](modules/IJPR_v8_M7_TOU_Validation/v8_study/). Original module-level READMEs are retained for historical details; they may contain obsolete draft terminology or instructions requiring private files. Use a disposable copy when running any legacy append-mode scripts. Do not modify frozen inputs/results in place. Full results reproduction, including all historical variants, has not been completed in the packaging run.

### Main industrial comparison (I1)

| Method | Daily wafers | Full-workload electricity cost (NTD) |
| --- | ---: | ---: |
| Reconstructed EDD | 2,212 | 7,116.39 |
| STPO | 2,400 | 6,663.21 |

The corresponding improvements are 8.50% in daily throughput and 6.37% in modelled full-workload electricity cost. These measures have different denominators: throughput is restricted to 24 hours, while cost covers all 4,062 wafers. Avoid interpreting cost reduction as an equal percentage reduction in energy consumption.

## Integrity and verification

```bash
python -m unittest discover -s tests -v
python scripts/check_manifest.py
```

The [source manifest](docs/source_manifest.csv) records archive name, member path, file size and SHA-256 for preserved module members. [Withheld files](docs/withheld_files.csv) records excluded raw logs, a historical binary and scripts with private source dependencies. The package does not include raw factory spreadsheets or manuscript-source files. Screening is preliminary and does not establish legal permission to publish. CI is configured to run the manifest, tests, schedule verification, I1 smoke test and decoder replay; CI has not run on GitHub yet.

## Citation and licensing

Please cite the manuscript using the title and author list above. A provisional machine-readable citation is provided in `CITATION.cff`. Update the citation with the accepted publication details and archival DOI when available. No open-source or data licence has been assigned without author approval; this release candidate does not grant redistribution rights. Once approvals are obtained, add the appropriate code and data licences and publish a versioned archive (e.g. Zenodo) linked to a tagged GitHub release.

## Reporting issues

For a reproducibility report, include the repository version or commit, operating system, Python and solver versions, configuration YAML, solver stages and minimal non-confidential input. Do not attach identifiable factory data or proprietary raw logs.
