# STPO v2: generalised throughput theory checks

Run `python verify.py` from any directory (Python 3, standard library only).
The script regenerates `archived_bounds.csv` and `summary.json` deterministically using seed 20261125.

- `archive_inputs/`: anonymous fixed-batch inputs and primary-optimal values copied from `anneal_frontier/scenario_results.csv` (six initial-state scenarios at buffer 0) and `anneal_final_validation/benchmark_summary.csv` (six M5 heterogeneous workload cases). The archived values are comparison targets, not newly solved optima. All heterogeneous benchmark inputs use all-H initial states.
- `verify.py`: independent exhaustive dispatch recursion, including all earliest-availability ties, for small instances; no analytic bounds are used to prune the exact recursion. Canonicalisation removes identical states and identical batches. Also constructs and validates complete schedules under the sufficient conditions of the generalised closed-form theorem.
- `archived_bounds.csv`: both wafer bounds use the same generalised batch count limit B. `old` uses the maximum batch quantity and total WIP cap; `tight` sums the B largest quantities. `K_c`, `K_h` are the lower bounds on initially opposite-state machines that must switch early, regardless of whether that transition causes loss of a daily cycle. The capacity loss counts only transitions longer than residual time.
- `summary.json`: actual checks from the run. 10,000 new randomly generated constructive cases, 1,936 original-grid constructive cases, 300 independent exact small closed-form comparisons, 1,500 additional random mixed/heterogeneous bound checks. These are computational checks, not industrial observations and not a substitute for mathematical proofs. Counts of test categories may overlap.

The generalised closed-form theorem assumes all machines start H, q=floor(T/p)>=2, residual r=T-qp, c=dc+dh<=p, dc<=D_L<(q-1)p, a=1+floor((D_L-dc)/p), n_L<=Ma, n_H>=Mq, equal batch weights, and D_H >= ((n_H+n_L)p+ceil(n_L/a)c)/M+dh. It concerns the primary throughput objective only. The deadline condition is sufficient, not necessary. All jobs are ready initially and must eventually be processed without intentional idle while undispatched batches remain.

No v1 manuscript files are changed. The archive contains no original lot identifiers.
