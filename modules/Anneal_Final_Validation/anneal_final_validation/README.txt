Anneal final validation: fixed-batch, deterministic, static WIP, initially high-temperature furnaces.

Six instances: homogeneous, empirical paired lot-size/age resampling, and heterogeneous synthetic open snapshots, at two sizes. Synthetic historical pilot completion is a scenario assumption, not a simulated historical furnace schedule. Triangular arrival lag (180,240,360) is an assumed distribution with user-confirmed typical mode 240. Q-time is provisionally measured from arrival to process start. All costs use assumed powers and fixed weekday 2024 tariff; no measured-energy claim.

benchmark.csv: 90 runs (6 cases x 5 formulations x 3 timing replicates), one thread, 15-second limit per stage, lexicographic objective. Repetitions reuse the same input; not independent WIP instances. M1 is a machine-indexed state-transition network, not representative of all direct MILPs. M2 ungrouped integer, M3 grouped integer, M4 ungrouped continuous, M5 grouped continuous. Timing values include build, solve, and schedule reconstruction/write. Saved assignments are overwritten by repeated runs, so only the final saved schedule per case/model is independently audited, not all 90 historical schedules.

cooling.csv: 35 theoretical instances and 7 original-case sensitivity runs. The column 'bound' is the original single-cooling upper bound; for 49-88 min in the theoretical cases the round-trip transition bound is tighter. The 48 min round-trip threshold requires the specific urgent-low-temperature scenario; it is not a universal cooling threshold.

saved_schedule_audit.csv: independent audit of 72 saved schedules (30 six-instance final schedules, 42 cooling sensitivity schedules). Verifies assignment uniqueness, capacity and lot genealogy mapping where lot files exist, deadlines, thermal timing, work-conservation, moves and tariff cost. This does not independently prove solver optimality; statuses provide that evidence. Core cooling schedules validated at batch level.

Reproduce from included inputs (Python, numpy, pandas, scipy):
  python verify_saved.py
  python run_validation.py 1 all  # or rep 2, 3; separate m1/path options available
  python run_validation.py cool 48  # repeat 49,60,88,89,103,120
  python verify_saved.py
The supplied benchmark.csv and cooling.csv are combined results from original runs; if running new tests, combine corresponding per-run outputs before auditing. The optional init command requires the external original reconstructed_lots.csv and core_input.txt paths; generated inputs are already included. Empirical reference files contain anonymized temperature, quantity and waiting age only. Review industrial data-use rights before external sharing.
