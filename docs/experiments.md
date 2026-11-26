# Experiment index

The sixteen historical modules retain source, input instances and numerical evidence. Names are archival identifiers, not current paper section numbers. Use the root YAML runner for the core M6/M7 experiments and independent verification. For legacy experiments, use a separate working copy, consult the module README, and avoid appending to archived CSVs. Some legacy initialisation or regeneration steps need external private data; use the included frozen inputs instead. All paths below are relative to `modules/`.

| Module | Purpose and entry points |
| --- | --- |
| `IJPR_v8_M7_TOU_Validation/v8_study` | Primary M6/M7 formulations (`study.py`, `arc.py`, `cbc_backend.py`); `study.py core`, `study.py scale`; `verify.py` (123 saved schedules); `heap_benchmark.py` |
| `IJPR_v8_M7_Proof_and_Fair_Benchmark/v8_followup` | Extended M1, equal-time comparison, thermal stress: `m1/run_fixed.py`, `equal/run_exact.py`, `equal/run.py`, `thermal/thermal_run.py`, `thermal/mixed.py`, `thermal/verify_thermal.py` |
| `IJPR_v7_Extended_Experiments/IJPR_v7_Extended_Experiments` | M1 time limits, scale, equal-time and thermal experiments (`run_m1.py`, `run_scale.py`, `run_equal_time.py`, `run_thermal.py`) |
| `IJPR_v7_Preliminary_Cross_Solver_Audit/new_audit` | CBC and HiGHS cross-checks (`run_cross.py`, `verify_saved.py`) |
| `IJPR_v7_Frontier_and_Thermal_Audit` | Deadline safety-margin frontier and thermal audit (`verify_frontier.py`, `run_cross.py`, `thermal_work/verify_thermal.py`) |
| `IJPR_Numerical_Audit_v6/certification` | Numerical solver audit (`certify.py`, `recheck.py`) |
| `Anneal_Fair_Method_Benchmark/anneal_fair_benchmark` | Heuristics and branch-and-bound (`heuristics.cpp`, `tecs_bnb.cpp`, `compare.py`, `summarize.py`) |
| `Anneal_Final_Validation/anneal_final_validation` | Generator `generator.py`, model benchmark and cooling sensitivity (`run_validation.py`, `verify_saved.py`) |
| `Anneal_Five_Model_Ablation/anneal_final_ablation` | M1–M5 comparison (`run.py`, `position_model.py`, `path_model.py`) |
| `Anneal_Pirun_DOE/anneal_doe` | Pi-run design of experiments (`doe.py`, `cross_test.py`) |
| `Anneal_Throughput_Loss_Structural_Analysis/anneal_throughput_loss` | Structural throughput loss (`run.py`, `validate.py`) |
| `Anneal_Mathematical_Audit` | Cooling and frontier verification (`check.py`, `check_frontier.py`) |
| `Anneal_PreFreeze_Audit/anneal_freeze_audit` | Power sensitivity (`energy.py`, `cooling_power_model.py`); private-source audit entry points withheld |
| `Anneal_Qtime_Flexibility_Frontier` | Safety margin experiments (`frontier.py`, `exact_buffer_frontier.py`) |
| `Anneal_v2_Competitive_Benchmark/anneal_v2_benchmark` | Competing formulations, dispatching and local search (`benchmark.py`, `local_search.py`) |
| `Anneal_v2_Generalised_Theory_Audit/anneal_v2_theory` | Generalised analytical bounds (`verify.py`) |

## Reproduction levels

1. **Evidence validation**: run `configs/verify.yaml`; validates saved M6/M7 schedules with an independent arithmetic checker.
2. **Small solve**: run `configs/i1.yaml`; compares output to the archived I1 numerical objective.
3. **Cross-solver solve**: run `configs/core.yaml`, then `configs/i3_recovery.yaml`. The core preset is a cross-product of models/solvers; it is not identical to the original driver selection. Review stage statuses and the targeted recovery output separately.
4. **Scaling**: run `configs/scale.yaml`; 30 frozen synthetic instances at sizes 448, 896 and 1,792, both models. The 15-second limit is per stage. Timing depends on hardware and solver build.
5. **TOU ablation**: run `configs/ablation.yaml`; the historical M7 CBC driver requests the maximum-cost throughput optimum and both cost endpoints on the energy-optimal face. These are diagnostic envelopes, not realised no-TOU policy savings.
6. **Decoder replay**: run `configs/replay.yaml`; checks I7 representability using the original C++ evaluation routine.

The other historical modules retain original embedded settings and CLI arguments rather than a new, unverified YAML translation. Their READMEs and saved numerical evidence are provided for traceability. No new full historical rerun is claimed.
