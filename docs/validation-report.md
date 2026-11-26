# Release-candidate validation

Checks executed in the packaging environment (Python 3.13.5):

| Check | Result |
| --- | --- |
| SHA-256 manifest | 3,245 preserved archive members verified |
| Unit tests | 4 passed |
| Archived independent schedule verification | 123 passed |
| YAML I1 M7 HiGHS solve | 2,400 daily wafers; NTD 6,663.206833333334; two stages reported optimal |
| I7 original decoder replay | 12,450 daily wafers; NTD 36,786.14020833333; identical family Track-in multisets |
| Numerical smoke assertions | passed |

This is a targeted validation, not a clean-environment installation or full reproduction of all paper results. No GitHub Actions run has occurred. Source and data disclosure approval and licence decisions remain pending. The packaging host has unrelated preinstalled packages; its global pip check reports a moviepy/Pillow conflict outside this repository's requirements. Use the isolated environment specified in the README.
