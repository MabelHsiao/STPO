# IJPR v7 extended experiments — internal author review

Original v6 manuscript and supplement were not edited. Data are anonymous fixed-batch benchmark inputs. Industrial-derived information requires disclosure approval. All synthetic cases are computational scenarios, not additional industrial observations.

## Results and scope
- M1 original position_model.py is byte-identical to the source in Anneal_Five_Model_Ablation.zip. I1–I7 inputs were checked against both original archives and v6 numerical-audit inputs. With a 600 s/stage cap, I1–I6 reached the archived lexicographic objectives and matching primal/dual bounds. I7 separately reached its 60 s Stage 1 limit with no incumbent and no reported dual bound. The attempted 600 s I7 run was externally interrupted before the cap; **not a 600 s timeout or a completed test**. No inference of infeasibility. To finish, rerun I7 with 600 s, then 3600 s if needed. See `I7_600_interruption.txt`, `highs_60/`, `highs_600/`.
- Workload scalability: 448/896/1792 batches, 80/160/320 furnaces, 5 paired seeds per size, homogeneous and heterogeneous quantities. M2 and M6, 30 cases / 60 records, 60 s per stage, all matching certified objectives within numerical tolerance. Integer counts are pre-presolve. `scale_medians.csv` includes M6 total variables, not constant for heterogeneous workloads. Original generator reproduced for larger sizes; no physical parameter changes.
- Thermal-network pilot: 224 batches, one frozen heterogeneous input, common processing durations 338/300/260 min, 30 s per stage; 9 records (M2, M5, M6), all matching certified objectives within numerical tolerance. No change to transition durations, deadlines, powers, work-conserving policy, or daily cutoff. These are hypothetical duration scenarios only. The number of complete paths and reachable state nodes are different representation quantities.
- Equal-time pilot: I5–I7, 2 s nominal wall budget with 0.15 s reconstruction reserve, 5 NSGA-II seeds per case, one M2 and one M6 run. End-to-end times measured around process launch/verification or Python model construction/solve/reconstruction (excluding initial Python imports). NSGA-II code adds a wall-clock termination condition and seed selection; original fixed-generation code is retained. All 15 NSGA-II outputs independently checked by compare.verify. M2 I7 first run attained a Stage 1 solver optimum, Stage 2 unresolved; its original implementation did not export a verified incumbent for the timed-out second stage. Separate recovery rerun, which would export a Stage 2 incumbent if available, reached Stage 1 limit with no incumbent. Do not infer absence of feasible solutions or superiority in all timings. M6 returned certified objective pairs for all three. This is a pilot, not a 30-seed controlled timing comparison.
- `independent_audit.csv` verifies 86 saved exact-model schedules, including both M1 stages for I1–I6. Feasibility/reconstruction is distinct from optimality evidence. Solver statuses and bound comparisons are floating-point evidence, not exact-arithmetic certificates.

## Reproduce in a separate directory
Dependencies: Python 3, SciPy 1.17.0, NumPy, pandas, g++ (C++17). CBC backend optional, requires CasADi's CBC library; no CBC M1 runs are claimed in this package. Run sequentially on an otherwise idle machine for controlled timings. Output files may be overwritten. Retain the archived results before running.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python run_m1.py 600 highs I1 I2 I3 I4 I5 I6 I7
# If still unresolved:
python run_m1.py 3600 highs I7
python run_m1.py 60 highs I7
for s in 1 2 3 4 5; do python run_scale.py 60 "$s" 448 896 1792; done
python run_thermal.py 30 1 thermal/inputs/large_224_1_het.txt 338 300 260
g++ -O3 -std=c++17 heuristics_timed.cpp -o heuristics_timed
python run_equal_time.py 2 5 I5 I6 I7
python recover_equal_m2.py 2
python verify_extended.py
# For a larger follow-up, retain pilot outputs and run:
# python run_equal_time.py 2 30 I1 I2 I3 I4 I5 I6 I7
```

Timing caveat: experiments were executed as separate single-thread processes in a shared runtime, some concurrently. Do not treat timings as controlled independent speed tests. Separate repetitions on a dedicated machine should precede strong comparative runtime claims. Scope of C1 is M2/M6; M3/M5 large workload extension and multi-seed thermal-network study remain optional follow-up. Do not present a complete M1 cross-solver or 600/3600 s I7 experiment as finished.
