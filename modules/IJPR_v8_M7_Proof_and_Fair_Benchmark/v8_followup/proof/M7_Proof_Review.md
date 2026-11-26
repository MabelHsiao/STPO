# M7 (STPO-AD) projection: independent mathematical review

## Scope
Fixed batches, all available at time zero, family-specific nested Track-in deadlines, processing duration independent of batch size, thermal-state costs independent of batch identity, and original M6 fleet-wide common-cut/flow restrictions. The proof applies to mixed initial thermal states as well, provided the original M6 flow representation is correct; the archived M7 numerical implementation presently uses all-high initial states. The stress test varies common processing duration, not the underlying dispatch policy.

## Proposition (exact projection)
For each family f, group gamma has n_gamma batches of weight w_gamma and an effective deadline d_gamma (the largest candidate eligible Track-in, or -1 for an empty eligible set). Define slot multiplicity y_s(x) from thermal arc flows x. Partition slots into E and L by whether completion is no later than T_day. For each group let z_gamma be its early mass. Set z in [0,n]. Require total family slot supply = total family group supply. At every distinct effective deadline d, impose

    sum_{gamma: d_gamma<=d} z_gamma <= sum_{s in E_f: h_s<=d} y_s(x),
    sum_{gamma: d_gamma<=d} (n_gamma-z_gamma) <= sum_{s in L_f: h_s<=d} y_s(x).

The resulting feasible (x,z) set is exactly the projection of M6's continuous assignment constraints, with the same retained thermal constraints. In particular, this is a polyhedral result for nonnegative real slot multiplicities, not only for integral x.

Necessity: sum the group assignment variables over E slots to define z. For each prefix of deadlines, all demand in that prefix must use slots in the corresponding prefix. Group balance gives late mass n-z; slot balance gives total family supply.

Sufficiency: fix x,z satisfying the projected constraints. For each family and each class E/L, order group demands by increasing effective deadline. At the earliest deadline, allocate demand to any available eligible slots, allowing fractional splits. At step k all previously used mass belongs to the current prefix, so remaining supply in that prefix is at least the next demand by its cumulative inequality. Inductively all demands can be assigned. The final prefix inequality ensures total early demand <= early supply and total late demand <= late supply (even if some candidate slots were outside the largest effective deadline). Because both demands together equal total supply by family balance, the two inequalities must be equalities; all slot capacities are saturated. Empty eligibility is handled by a zero-capacity prefix at -1, forcing infeasibility for positive demand. The constructions for E and L combine into a feasible original M6 assignment matrix. No integrality assumption is needed.

## Lexicographic optimum and physical reconstruction
For fixed integral thermal flow, slot multiplicities are integral, so the original bipartite transportation polytope with integer margins has integral vertices. The first-stage linear wafer objective therefore has an integral maximizer. By projection, M7 and M6 have identical continuous assignment objective values for each thermal flow and identical global first-stage optimum W*. For any integral thermal flow that is feasible in stage 2 at W*, the maximum attainable throughput is >= W* (because its projected assignment is feasible) and <= W* (by global optimality). An integral maximizing assignment hence attains exactly W*. The second-stage cost depends only on the thermal flow and is unchanged by replacement. The reverse-time heap reconstruction can choose such a maximum-weight physical assignment; it does not need to reproduce individual fractional z values.

The argument does NOT imply that an arbitrary fractional z is integral, nor does it guarantee integral reconstruction for a prescribed nonoptimal weighted target. It also does not imply a third-stage assignment-dependent objective is preserved unless separately proved. Solver flags alone do not certify the hypotheses: verify reconstructed throughput equals the reported global W*, and compare bounds/alternative solvers. A reconstructed value greater than a claimed W* is evidence of numerical/implementation inconsistency and must invalidate the claim, not be rounded away.

## Size and limitations
M7 replaces the eligible group-slot pair variables by one z per group. Integer thermal variables are unchanged. The number of additional cumulative rows is 2 per distinct effective deadline per family plus one family balance. Prefix rows may have many nonzeros; complexity of the whole model is not constant in batch count. Report model counts before presolve, and distinguish model build, solver and reconstruction wall time. The new result is the exact projection coupled to the specific thermal scheduling and lexicographic objective, not a claim that nested matching or transportation integrality themselves are novel.

## Reviewer recommendation
Add a proposition after Theorem 2, with proof above, only after author verification. Keep M6 as an ablation. No change to the original Q-time, thermal assumptions or objectives. The numerical implementation and proof are separate evidence; a solver discrepancy must remain visible in the numerical audit.
