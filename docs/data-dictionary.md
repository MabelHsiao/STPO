# Data dictionary

## Fixed-batch solver input

The first line contains `M nh nl`: furnace count, high-temperature batch count, low-temperature batch count. Each subsequent line contains `deadline wafers` (integers). The first `nh` rows use family 0 (950°C); the next `nl` use family 1 (750°C). Batch indices in solver schedules are zero-based. Deadlines are relative minutes at the station snapshot. A batch is fixed; the input does not encode upstream release or lot-level optimisation. All initial WIP is processed.

## Reconstruction CSV

`I1_fixed_batches_Table_S3.csv` records anonymised batch ID, temperature, wafers, deadline, lot count, product FOUP count and packing witness. A semicolon separates product FOUPs; plus signs separate partial lot quantities within one FOUP. These are reconstructed packing witnesses, not raw lot identifiers. `edd_schedule.csv` and `stpo_schedule.csv` contain batch index, furnace, temperature, deadline, wafer count, processing start (Track-in) and end. Furnace identifiers are one-based.

## Core archive schedule CSV

`batch`, `machine`, `family`, `deadline`, `wafers`, `trackin`, `completion`. All times are integer minutes, furnace ID starts at 1, batch starts at 0. Track-in is after thermal transition; completion equals Track-in plus processing duration. The independent verifier checks uniqueness, completeness, deadline compliance, family, processing and transition durations, work-conserving common-cut condition, throughput and integer-scaled electricity cost and energy.

## Results

`W`: daily wafer throughput; `C`: full-workload modelled cost (NTD); `E`: full-workload energy (kWh); `C_num` and `E_num`: integer numerators (divide by 6,000,000 and 60,000 respectively in the core archived schedule records). `variables`, `integer`, `assignment`, `constraints`, `nnz`, `groups`: pre-solve model counts. `build_sec`, `solve_sec`, `heap_sec`: elapsed seconds. `stages.csv` includes `status`, incumbent (`inc`), bound, time, numerical certification flag and presolve. Status 0 means reported optimal, 1 means limit, 2 means reported infeasible in the standard core status convention; review archived backend documentation for details. An optimal status is subject to numerical tolerances, not an exact-arithmetic certificate.

`unit_metrics.csv`: scope, method, wafer count, energy in kWh, cost in NTD, specific energy (kWh/wafer), average tariff (NTD/kWh), and unit cost (NTD/wafer). Distinguish full-workload and 24-hour windows.
