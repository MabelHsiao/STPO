# Execution environment

The original v8 core `environment.json` records Python 3.13.5, NumPy 2.3.5, pandas 2.2.3, SciPy 1.17.0, CasADi 3.7.2, CBC 2.10.11 and one solver thread on Linux x86_64. CBC uses the CasADi-distributed native library; SciPy uses its bundled HiGHS. The exact HiGHS version was not recovered. The historical benchmark also records C++17; a particular compiler release is not established for all modules. The packaging runtime used Python 3.13.5; `g++` is required for decoder replay. Different solver builds, CPUs and operating systems can yield different runtimes or numerical behaviour.

| Package | Pin | Role | Provenance |
| --- | --- | --- | --- |
| numpy | 2.3.5 | numerical arrays | archived |
| pandas | 2.2.3 | tabular experiment records | archived |
| scipy | 1.17.0 | MILP, sparse matrices, assignment | archived |
| casadi | 3.7.2 | packaged CBC backend | archived |
| PyYAML | 6.0.3 | new config loader | packaging runtime |
| python-dateutil | 2.9.0.post0 | pandas dependency | packaging runtime |
| pytz | 2026.2 | pandas dependency | packaging runtime |
| tzdata | 2026.2 | pandas dependency | packaging runtime |
| six | 1.17.0 | dateutil dependency | packaging runtime |

Pins cover the detected third-party imports and their resolved dependencies. These do not guarantee every historical external-source script is runnable. Use `python -m pip check` after installation. A clean installation on GitHub Actions is configured but not yet executed. The new wrapper sets OpenBLAS, OpenMP and MKL thread counts to one. The historical solver settings remain in the archived model source. No GPU or CUDA dependency is required.
