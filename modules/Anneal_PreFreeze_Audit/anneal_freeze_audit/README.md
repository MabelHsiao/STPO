# Anneal final pre-freeze audit

## Scope and provenance
- Fixed batches, static WIP, 950/750°C, 338-minute processing, 40-minute heating, 103-minute cooling, 1440-minute reporting cutoff. The case powers 27/2/9.75 kW are engineering estimates, not measurements.
- User confirmed the Q-time clock starts at Photo track-out and ends at Anneal track-in after thermal transition. The raw Qtime field is NOT independently verified as elapsed time from Photo track-out. Archived original script derives Arrive_DT = base time - Qtime_min. No separate photo/metrology event fields are available in the inspected export. Core and prior experiments therefore remain conditional on this interpretation.
- Synthetic generator uses deadline = arrival + recipe Q-time. This is a zero intermediate-time approximation if interpreted under the confirmed industrial clock; do not label synthetic timestamps as measured events.
- Cost is modeled variable energy charge for completing all initial WIP. Weekday tariff assumptions 2.18/5.02/8.05 NTD/kWh are reused; no demand charge, idle power, cross-day initial-state preparation, or merge-handling time. No external tariff or measurement audit in this round.

## New files
- energy_sensitivity.csv: seven newly solved one-at-a-time power scenarios, zero-gap solver status plus independent schedule check, paired EDD and baseline schedule re-evaluation. `energy.py` and `cooling_power_model.py` reproduce the calculation from anonymized `core_input.txt`. Schedule outputs are included. Run `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python energy.py`.
- core_batch_audit.csv: all original reconstructed lot rows matched to original FIFO export on six fields; 28 batches matched to final model input; exact bin-packing witnesses with <=6 FOUPs per batch. Witnesses establish capacity feasibility, not actual FOUP historical allocation.
- status_inventory.csv: counts of selected main-model result files; no claim that the records are mutually independent, exhaustive of all historical runs, or all independently rerun. No pooling with old objective versions.
- infeasible_recheck.csv: all 14 previously infeasible DOE instances rerun with integer assignment and presolve disabled, all still reported infeasible. Input copies included. The result is solver evidence, not independently derived infeasibility certificates.
- doe_independent_audit.csv: all 250 DOE input records and all 236 saved schedules checked independently against archived lot, FOUP, batch and solver records. Checks use the original generated deadline semantics.
- `audit.py` and `verify_doe.py` require the original archived files in the parent directory (anneal_factorial_output, FIFO_baseline_test1.xlsx, anneal_doe, anneal_throughput_loss, anneal_final_ablation, anneal_final_validation, anneal_math_audit); they are not all redistributed in this ZIP. Unverified raw input semantics and data use permissions remain open. Timing/optimality claims apply only to respective model/scope and saved solver records; no automatic global freeze.

## Publication exclusions
Old no-Q-time and TBST results are historical exploration, not like-for-like main comparisons. Fixed machine tie-breaking B&B proofs do not imply full-model optimality. Report 3 M1 timeouts as timeouts, not infeasibility. Use repeated timing experiments for small/heterogeneous cases, and identify large-case short-limit comparison as pilot evidence. Continuous assignment need not be faster than integer assignment. Local power sensitivity does not prove global robustness. Synthetic and actual data must be labeled separately.
