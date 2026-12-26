# Research Log — PC-13080 (Redacted)

All timestamps are UTC. Internal filesystem paths, hostnames, scheduler job identifiers, usernames, and email addresses are omitted.

## 2026-12-25T23:08Z–23:11Z — Problem Intake, Deduplication, and Primary Literature Reading
- Read `PC-013080` entry in the Founding Physics Commons dataset (*Laboratory test of peak laser-field suppression by an electron–positron avalanche*, status `open`, `type: numerical_bound`, `needs_data: true`).
- Confirmed via GitHub `--state all` query on `OpenRSI-Foundation/physics-commons` that no prior submission existed for `PC-13080`.
- Verified live `submit-solution.yml` issue template matches the local reference copy byte-for-byte.
- Opened and read primary arXiv e-print LaTeX sources directly:
  - `arXiv:1004.5398` (Fedotov, Narozhny, Mourou, Korn, *Phys. Rev. Lett.* 105, 080402, 2010)
  - `arXiv:1512.05174` (Grismayer, Vranic, Martins, Fonseca, Silva, *Phys. Plasmas* 23, 056706, 2016)
  - `arXiv:2402.04225` (Mercuri-Baron, Mironov, Riconda, Grassi, Grech, *Phys. Rev. X* 15, 011062, 2025)
  - `arXiv:2508.15984` (Serebryakov, Nerush, Ji, Geng, Kostyukov, 2025; published *Matter Radiat. Extremes*, DOI `10.1063/5.0296339`)
  - `arXiv:2611.15519` (Beverido, Grismayer, Vranic, 2026 — all six LaTeX section files and `ref.bib`)
  - `arXiv:2203.00019` (Fedotov et al., *Phys. Rep.* 1010, 1–138, 2023 — abstract and metadata only; disclosed)
- Confirmed via recent literature search that laboratory demonstration of an avalanche-type QED cascade remains unobserved as of 2026, so this work is strictly a `Partial result`.
- Identified convention discrepancies in `arXiv:2611.15519` Eqs. (8), (12)–(13) relative to `arXiv:2402.04225` Eq. (20) (implicit `1/omega_0` in Eq. (8); `a_0` vs `a_0^eff = 2 a_0` in prefactors yielding factors of `sqrt(2)` and `2`; omitted `-nu/omega_0` shift in Eq. (12)).

## 2026-12-25T23:10Z–23:14Z — Forensic Audit and Theorem Formulation
- Audited all 124 lines of archived `solve.cpp` (focusing on `Run`, `Record`, `main`, and `cascade()` lines 92–106) and all 4 precomputed shards (`8,192` rows, `failed = 0`).
- Identified defects `B1–B10` and physics gaps `B11`, including: competing-risks priority clamping (`B1`), bulk-lepton escape clamping at `L-1` (`B2`), biased Gaussian switch at `lambda >= 20` (`B3`), `1,023/1,024` Case 3 trajectories exceeding `2^53` (`B4`), shared per-rep RNG seed across all 8 cases (`B5`), `small` mode truncating at `t = 4.0` (`B6`), unsafe `atoi(getenv("RUNS"))` (`B7`), `setprecision(9)` truncation and `3` Case 6 sub-sample critical crossings (`B8`), non-portability (`B9`), and misleading JSON keys (`B10`).
- Derived and proved Theorems 1–4 analytically: exact eigenvalue and Lambert-$W_0$ threshold lower bound + closed-form extinction probability $q_L$ (Theorem 1), screening ceiling + positive Perron–Frobenius Lyapunov identity + particle-creation inertia criterion + adiabatic turning-point overshoot scaling $O(\sqrt{\ln L_c / \sigma})$ (Theorem 2), exact competing-risks multinomial kernel and legacy bias laws (Theorem 3), and closed-form Gaussian adiabatic absorption $\eta_{\mathrm{BGV}} = \frac{1}{2}\mathrm{erfc}((t_a - t_0)/\sigma)$ + exact discrete energy conservation (Theorem 4).
- Packaged verbatim `archive/solve.cpp`, deterministic gzipped `archive/results_0..3.json.gz`, `manifests/archive_manifest.json`, `data/archive_audit.json`, and `data/literature_checks.json`.

## 2026-12-25T23:13Z–23:16Z — Repaired Solver Build and Compute-Node Verification Suite
- Wrote portable C++17 `solve_fixed.cpp` implementing explicit `mt19937_64` 53-bit uniform RNG, `splitmix64` per-case seeding (`--crn` opt-in), Box-Muller normal, exact Knuth + Hörmann PTRS Poisson (with `long double` acceptance test up to `1e14`), exact geometric + Hörmann BTRS Binomial, exact competing-risks multinomial photon kernel, exact excess-lepton binomial escape, precision/fallback counters, safe CLI defaults, full-pulse `--small` mode, exact RK4 mean-field ODE, exact Gillespie CTMC benchmark, and energy-conserving irreversible depletion closure.
- Compiled cleanly with `g++ -O3 -std=c++17 -fopenmp -Wall -Wextra` (zero warnings).
- Initial batch submission to the `debug` queue hit `QOSMaxJobsPerUserLimit` (cancelled that redundant pending job once an interactive 128-core CPU node allocation started).
- Executed all 13 verification experiments on a single 128-core CPU compute node in 38 s compute time (51 s wall time), exit code 0:
  - Sampler moment selftest (`exp0`), exact 8,192/8,192 legacy reproduction (`exp1`), repaired independent & CRN 8×1,024 ensembles (`exp2`), stochastic and RK4 ODE `dt` convergence (`exp3`), exact one-step bias + 5-way CTMC ablation (`exp4`), adiabatic pulse-width scan `sigma = 6..384` (`exp5`), energy-conserving depletion closure (`exp6`), and analytic controls + full-pulse `--small` smoke test (`exp7`).
- Attempted one optional follow-up fine-`dt` CTMC sweep (`dt = 0.2 -> 0.0125`), which was blocked by transient `QOSMaxSubmitJobPerUserLimit`; rather than delaying or hiding the residual, the $-3.1\%$ operator-splitting residual at `dt = 0.2` is disclosed explicitly in `proof.md`, `README.md`, and `summary.json`.
- Verified exact inhomogeneous `expm(M*t)` match against the CTMC benchmark (`L(6) = 3.514739` vs `3.5291 ± 0.0067`) and `151,075,483` legacy Gaussian calls vs `0` in repaired Cases 0, 1, 2, 4, 5, 6, 7.

## 2026-12-25T23:16Z–23:20Z — Packaging, Redaction, Verification, and Tamper Testing
- Exported compact JSON datasets in `data/`, synced `summary.json` directly from saved JSON values, built redacted `trace/events.jsonl` from the session tool log, generated `manifests/repo_manifest.json`, and wrote `verify.py` / `verify.sh` with 14 isolated tamper tests.
- Executed double `PYTHONDONTWRITEBYTECODE=1 bash verify.sh` checking byte-identical stdout, `PYC_COUNT=0`, balanced `$` delimiters, and `LEAK_HITS=0` across all plain and gzipped repository files before publication.

## 2026-12-26T06:39Z–06:55Z — Revision 1 (Addressing Reviewer Comments 1–3)
- **Point 1 (Theorem 2(4) correction):** Confirmed numerically on a CPU compute node (`data/exp5b_turning_point_asymptotics.json`) that the earlier naive turning-point formula `e_* alpha sqrt(2 ln L_c / (kappa sigma))` diverges away from the exact Case 7 ODE overshoot at fixed `L_c = 1e6`: ratio old/actual = `1.4469` (`sigma = 384`), `1.5844` (`3000`), `1.8412` (`20000`), `2.2293` (`100000`), `2.9774` (`500000`). Derived and proved exact properties of the universal Riccati turning-point profile `w_mu' = (u - w_mu) w_mu + mu` (`mu = nu_0 sigma / (2 alpha L_c)`), including existence, uniqueness, positivity, unique maximum `g_mu > 0` for `0 < mu < 1`, `g_mu = 0` for `mu >= 1`, the exact two-sided Lambert-$W_0$ sandwich `u_* - 1/u_* <= g_mu < u_1 - (1 - mu)/u_1` (`u_* >= 4`), and the exact fixed-`L_c` inhomogeneous steady-state limit `R_0(chi_eq) = 1 - 1/L_eq < 1` (`e_eq(t_0) - e_* = -1.068e-8` at `L_c = 1e6`). Labeled the 2D-to-1D slow-manifold link explicitly as a leading-order matched-asymptotic reduction (verified `ric/act = 1.0871 -> 1.0349 -> 1.0140 -> 1.0063 -> 1.0029` at fixed `L_c = 1e6`, and `O(sigma^{-1/2})` error scaling at fixed `mu = 1e-4`).
- **Point 2 (`0.008%` mislabeling):** Separated pulse-center intensity agreement (`0.120671` vs `0.120661`, exact `+0.0089%`) and `max L/L_c` agreement (`7.2872` vs `7.2877`, exact `-0.0075%`) from the peak overshoot itself (`e_pk^2/d^2 - e_*^2/d^2 = 0.053585`, actual `e_pk - e_* = 0.161148` vs old naive `0.233173` [`+44.7%`] vs corrected Riccati `0.175180` [`+8.7%`]). Also fixed 6th-decimal rounding in the `exp5` overshoot sequence.
- **Point 3 (Archive provenance):** Added plain provenance disclosures in `proof.md`, `README.md`, `summary.json`, and the GitHub issue body stating that `archive/solve.cpp` and `archive/results_0..3.json.gz` are our own earlier unpublished internal exploratory sweep (2026-12-18/19, shared 6-problem scoping harness), not an external or established public benchmark.
- Expanded `verify.py` with independent `exp5b` analytical/numerical verification and 4 regression tamper tests (`T15`–`T18`, total `18 / 18`).
