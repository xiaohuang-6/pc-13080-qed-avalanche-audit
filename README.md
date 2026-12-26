# Partial result: PC-13080 Forensic Audit, Exact Branching/Screening Theorems, and Repaired Stochastic Solver

This repository contains a **partial result** for Physics Commons **PC-013080** (*Laboratory test of peak laser-field suppression by an electron–positron avalanche*).

> **Honest scope and archive provenance:** PC-013080 asks for a **laboratory experimental demonstration** of a laser-driven QED avalanche and experimental measurement of its threshold intensity and field-screening/depletion fraction. That open experimental problem is **not solved** here. Moreover, `archive/solve.cpp` and `archive/results_0..3.json.gz` are **our own earlier unpublished internal exploratory sweep** (written and run on 2026-12-18/19 inside a shared multi-problem synthetic scoping harness covering six problems: `PC-3143`, `PC-3144`, `PC-3149`, `PC-2632`, `PC-13080`, `PC-1155`). They were **not** public prior to this submission and are **not** an external dataset or established public benchmark; defects `B1–B10` are bugs in our own earlier prototype script, not corrections to a published benchmark or QED paper. Auditing them establishes a reproducible, defect-free baseline for our reduced 0D toy model alongside four exact theorems with full proofs (`proof.md`), a portable repaired C++17 solver (`solve_fixed.cpp.gz`), converged controls/ablations and turning-point asymptotic checks (`data/`), convention-verified comparisons against five opened primary arXiv sources, and a deterministic tamper-tested verifier (`verify.sh`).

## Key Findings

1. **Exact archive reproduction:** `solve_fixed --mode legacy-exact` reproduces all `8,192 / 8,192` archived `(case, rep)` rows (`archive/results_0..3.json.gz`) to the exact rounding limit of `setprecision(9)` (`max |ΔpeakRatio| = 4.999e-10`, `max |ΔcriticalTime| = 3.55e-15`, `0` critical-flag mismatches).
2. **Defects repaired (`B1–B10`) and physics gaps disclosed (`B11`):**
   - Competing photon conversion vs escape priority-clamping bias (`B1`): exact multinomial transition eliminates `+0.013744` / `-0.013744` single-step bias at $\Delta t = 0.5$ ($\chi = 1.5, \epsilon = 0.35$).
   - Bulk-lepton escape bug (`B2`): `min(L-1, Pois(eps*dt*L))` escapes at nearly twice the intended rate at $L = 2$ (`1 + exp(-eps*dt)` ratio), shifting constant-field $\mathbb{E}[L(6)]$ by `-94σ` (`2.8839 ± 0.0055` vs CTMC `3.5291 ± 0.0067`, exact ODE `3.5147`).
   - Discontinuous Gaussian switch at $\lambda \ge 20$ (`B3`): eliminates all `151,075,483` legacy Gaussian calls in Cases 0–2 and 4–7 (`0` fallback calls in repaired solver using exact Knuth/Hörmann PTRS Poisson and geometric/BTRS Binomial).
   - IEEE-754 `double` exact-integer loss ($> 2^{53}$) in unscreened Case 3 (`B4`): explicitly flagged (`1,023 / 1,024` archive, `1,024 / 1,024` fixed).
   - Shared per-rep RNG seed across cases (`B5`), broken `small` smoke test stopping at $t = 4$ (`B6`), `atoi(getenv("RUNS"))` segfault (`B7`), truncation/aliasing (`3` Case 6 sub-sample crossings) and pre-step `criticalTime` (`B8`), non-portable headers/distributions/`-march=znver3` (`B9`), misleading `"leptons"`/`"peakRatio"` labels (`B10`).
3. **Four exact theorems proved (`proof.md`):**
   - **Theorem 1:** Exact principal eigenvalue $\Gamma(\chi; \nu_e, \nu_\gamma)$ (matching Mercuri-Baron et al. 2025, `arXiv:2402.04225`, Eq. (17) under $L = 2N_p$), unique threshold $\chi_*$, strict Lambert-$W_0$ lower bound $\chi_*^{\mathrm{asym}} < \chi_*$, and closed-form extinction probability $q_L = (-1 + \sqrt{1 + 8/R_0})/2$.
   - **Theorem 2:** Global positivity & universal intensity ceiling $I_{\mathrm{peak}}/I_0 \le 1/(1 + 1/L_c)$, exact positive Perron–Frobenius Lyapunov identity for $M = W_{\mathrm{rad}}^* L + \epsilon\gamma$, exact finite-$L_c$ inhomogeneous steady state $R_0(\chi_{\mathrm{eq}}) = 1 - 1/L_{\mathrm{eq}} < 1$ ($e_{\mathrm{eq}} < e_*$ strictly), formal particle-creation inertia criterion, and *(revised)* universal Riccati turning-point profile $w_\mu' = (u - w_\mu)w_\mu + \mu$ ($\mu = \nu_0\sigma/(2\alpha L_c)$) with exact two-sided Lambert-$W_0$ bounds $u_* - u_*^{-1} \le g_\mu < u_1 - (1-\mu)/u_1$ ($u_* \ge 4$) and $g_\mu = 0$ for $\mu \ge 1$. The 2D$\to$1D slow-manifold link to the full ODE is explicitly labeled a leading-order matched-asymptotic reduction (verified to $O(\sigma^{-1/2})$ in `data/exp5b_turning_point_asymptotics.json`). At Case 7, $L_c = 10^6, \sigma = 384$: pulse-center intensity $e(t_0)^2/d^2 = 0.120671$ is within `+0.0089%` of $e_*^2/d^2 = 0.120661$ and $\max_t L/L_c = 7.2872$ is within `-0.0075%` of $7.2877$, whereas the **peak intensity overshoot** $e_{\mathrm{pk}}^2/d^2 - e_*^2/d^2$ is still `0.0536` (`0.053585`) and the actual field overshoot $e_{\mathrm{pk}} - e_* = 0.161148$ is `1.4469×` below the retracted naive formula (`0.233173`, which diverges to `1.5844×` at $\sigma = 3000$ and `1.8412×` at $\sigma = 20000$) vs `1.0871×` below the corrected Riccati law (`0.175180`, converging to `1.0349×`, `1.0140×`, `1.0029×` at $\sigma = 3000, 20000, 500000$).
   - **Theorem 3:** Exact one-step competing-risks multinomial kernel and closed-form bias laws for legacy priority clamping and bulk-seed escape.
   - **Theorem 4:** Closed-form Gaussian adiabatic absorption fraction $\eta_{\mathrm{BGV}}(t_a) = \frac{1}{2}\mathrm{erfc}((t_a - t_0)/\sigma)$ and exact discrete energy conservation ($|\Delta E|/E \le 8.46\times 10^{-15}$).
4. **Literature checks (`data/literature_checks.json`):** Direct verification of `arXiv:1004.5398`, `arXiv:1512.05174`, `arXiv:2402.04225` (`a_0,eff* = 878.3` at $0.8\,\mu\mathrm{m}$; `a_0* = 530.0` at $1.0\,\mu\mathrm{m}$), `arXiv:2508.15984`, and `arXiv:2611.15519` (including explicit disclosure of the factor-of-$\sqrt{2}$, factor-of-$2$, and omitted-shift discrepancies in Eqs. (8), (12)–(13) of `2611.15519`).

## Repository Layout

| Path | Description |
|---|---|
| `archive/solve.cpp` | Original verbatim solver from our own earlier unpublished internal exploratory sweep |
| `archive/results_0..3.json.gz` | Outputs of that earlier unpublished 4-shard internal sweep (8,192 rows total, gzipped) |
| `solve_fixed.cpp.gz` | Repaired portable C++17 solver (gzipped) |
| `proof.md` | Complete forensic audit, Theorems 1–4 with proofs, turning-point asymptotics, and literature comparison |
| `log.md` | Chronological redacted research log |
| `summary.json` | Machine-readable canonical summary |
| `data/` | Compact JSON outputs from audit, selftest, ensemble, convergence, ablation, $\sigma$-scan, turning-point asymptotics (`exp5b`), depletion, controls, and literature checks |
| `manifests/` | SHA-256 manifests for `archive/` and all repository files |
| `trace/events.jsonl` | Redacted tool-call trajectory with timestamps |
| `verify.py` / `verify.sh` | Deterministic self-contained verifier + 18 tamper tests |
| `check_output.txt` | Recorded stdout of `PYTHONDONTWRITEBYTECODE=1 bash verify.sh` |
| `LICENSE` | Apache-2.0 (code) / CC BY 4.0 (text & data) |

## Reproduction

```bash
PYTHONDONTWRITEBYTECODE=1 bash verify.sh
```

`verify.sh` verifies all archive and file SHA-256 hashes, reproduces the forensic audit directly from `archive/results_0..3.json.gz`, checks Theorems 1–4 (including `exp5b` Riccati/Lambert-$W_0$ sandwich, fixed-$L_c$ equilibrium sign, and similarity convergence) analytically and numerically, verifies primary-source literature arithmetic, compiles `solve_fixed.cpp.gz` with `g++ -O3 -std=c++17 -fopenmp`, replays deterministic smoke/control/one-step checks, checks balanced `$` math delimiters in markdown, runs 18 tamper tests in temporary copies, and emits a deterministic JSON verdict line. Two consecutive runs are byte-identical.

## Disclosures & Limitations

- The repaired solver does **not** replace 1D/3D QED-PIC simulations or laboratory experiments; `PC-013080` remains experimentally open.
- At $\Delta t = 0.2$ in the constant-field CTMC benchmark, operator splitting leaves a $-3.1\%$ residual relative to exact inhomogeneous ODE (`3.4046` vs `3.5147`); a fine-$\Delta t$ CTMC sweep was omitted due to transient scheduler limits and is disclosed openly.
- In Case 3 (`b = 0, d = 2.3`), unscreened exponential runaway exceeds $2^{53}$ in all repaired replicates and uses flagged large-mean fallbacks above $10^{14}$.
- In `exp6`, the 0D irreversible depletion closure retains all plasma without wave escape (`96.7%–98.1%` absorption vs BGV2026's `~70%` 1D3V value at $a_0 = 800$).
- `arXiv:2203.00019` (*Phys. Rep.* 1010, 1–138, 2023) was consulted only at the abstract/metadata level; all quoted equations come from the five full-source arXiv papers listed in `proof.md`.
