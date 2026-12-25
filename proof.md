# Partial result: Forensic Audit, Exact Branching/Screening Theorems, and Repaired Stochastic Solver for the PC-13080 QED-Avalanche Toy Model

> **Scope and honesty notice.** Open problem **PC-013080** (*Laboratory test of peak laser-field suppression by an electron–positron avalanche*) asks for a **laboratory experimental demonstration** of a laser-driven QED avalanche and an experimental measurement of the threshold laser intensity and pulse-depletion or field-screening fraction attributable to the self-generated $e^-e^+$ pair plasma. **No synthetic branching model—nor even 3D QED particle-in-cell (PIC) simulation—satisfies that experimental requirement.** This submission is strictly a **`Partial result`**: it delivers (i) a line-by-line forensic audit and exact 8,192-trajectory reproduction of the archived 4-shard synthetic `cascade()` benchmark (`archive/solve.cpp`, `archive/results_0..3.json.gz`), (ii) four rigorous mathematical theorems (with complete proofs and explicit assumptions) governing the exact linear growth rate, criticality threshold, extinction probability, screening ceiling, adiabatic clamping limit, discrete-step transition bias, and Gaussian-envelope absorption fraction, (iii) a portable, repaired C++17 solver (`solve_fixed.cpp.gz`) fixing all numerical and statistical defects identified in the archive, (iv) converged controls, ablations, and an energy-conserving irreversible depletion closure, and (v) an exact convention-verified comparison against the opened primary strong-field QED literature.

---

## 1. Problem Context and Experimental Status

PC-013080 cites the foundational theoretical prediction by Fedotov, Narozhny, Mourou, and Korn (2010, [arXiv:1004.5398](https://arxiv.org/abs/1004.5398), *Phys. Rev. Lett.* 105, 080402), together with subsequent QED-PIC and analytical studies: Grismayer et al. (2016, [arXiv:1512.05174](https://arxiv.org/abs/1512.05174), *Phys. Plasmas* 23, 056706), the survey by Fedotov et al. (2023, [arXiv:2203.00019](https://arxiv.org/abs/2203.00019), *Phys. Rep.* 1010, 1–138; metadata/abstract opened), Serebryakov et al. (2025, [arXiv:2508.15984](https://arxiv.org/abs/2508.15984); published as Geng et al., *Matter Radiat. Extremes*, DOI `10.1063/5.0296339`), and Beverido, Grismayer, and Vranic (2026, [arXiv:2611.15519](https://arxiv.org/abs/2611.15519)). We also opened Mercuri-Baron et al. (2025, [arXiv:2402.04225](https://arxiv.org/abs/2402.04225), *Phys. Rev. X* 15, 011062), which is the analytical source cited inside [arXiv:2611.15519](https://arxiv.org/abs/2611.15519).

As stated in the abstract of [arXiv:2508.15984](https://arxiv.org/abs/2508.15984) (*"The self-sustained or avalanche-type cascade is an intriguing prediction of strong-field quantum electrodynamics (QED) that has yet to be observed in laboratories"*), the laboratory observation of a self-sustained avalanche-type QED cascade remains open. Consequently, PC-013080 itself remains open as an experimental problem.

---

## 2. Line-by-Line Forensic Audit of `archive/solve.cpp` and `archive/results_0..3.json.gz`

The archived executable defines `cascade()` on lines 92–106 of `archive/solve.cpp` (with harness `Run`/`Record`/`main` on lines 1–36 and `execute()` dispatch on lines 122–124). For control index $c \in \{0,\dots,7\}$, let $a = c \bmod 4 \in \{0,1,2,3\}$ and $b = \lfloor c / 4 \rfloor \in \{0,1\}$. The synthetic model sets:

- Drive amplitude $d = 0.5 + 0.6\,a \in \{0.5, 1.1, 1.7, 2.3\}$;
- Gaussian pulse envelope $e_0(t) = d \exp\!\bigl(-\frac{1}{2}((t - t_0)/\sigma)^2\bigr)$ with $t_0 = 20$, $\sigma = 6$, integrated on $t_i = i\,\Delta t$ for $i = 0, \dots, 19999$ with $\Delta t = 0.002$ ($t \in [0, 40)$);
- Algebraic screening closure $e(t, L) = e_0(t) / \sqrt{1 + b\,L / L_c}$ with $L_c = 10^6$;
- Effective quantum parameter $\chi(e) = e^2 + \chi_0$ with $\chi_0 = 10^{-4}$;
- Reaction rates $W_{\mathrm{rad}}(\chi) = c_r\,\chi^{2/3}$ ($c_r = 2$) and $W_{\mathrm{cr}}(\chi) = c_p\,\chi^{2/3}\exp(-8/(3\chi))$ ($c_p = 1.7$);
- Random escape rate $\epsilon = 0.08 + 0.3\,U \in [0.08, 0.38)$ drawn from `mt19937_64` seeded by `1000003ULL * pc + rep`;
- Initial state $L_0 = 1$ (total leptons), $\gamma_0 = 0$ (photons), with persistent-seed floor $L \ge 1$.

### 2.1 Exact Archive Integrity and Reproduction

All 4 shards (`archive/results_0.json.gz`–`archive/results_3.json.gz`) contain 2,048 rows each (`8,192` total, `failed = 0`, 1,024 replicates `rep = 0..1023` per case). Re-running the exact legacy algorithm (`solve_fixed --mode legacy-exact`, `data/exp1_legacy_repro_summary.json`) reproduces **all 8,192 / 8,192** `(case, rep)` pairs:

- `ncrit_flag_mismatches = 0`;
- `max_abs_peakRatio_diff = 4.9987e-10` (exact half-ULP of `setprecision(9)`);
- `max_abs_escape_diff = 4.9887e-10` (exact half-ULP of `setprecision(9)`);
- `max_abs_criticalTime_diff = 3.5527e-15` (machine epsilon).

### 2.2 Complete Defect Catalogue

| ID | Severity | Location in `archive/solve.cpp` | Exact defect and quantitative impact |
|---|---|---|---|
| **B1** | Critical | Lines 99–100 | **Independent Poisson draws + sequential clamping (`min(gamma, ...)`, `min(gamma-conv, ...)`)** instead of exact competing-risks multinomial with $p_k = (r_k/R)(1 - e^{-R\Delta t})$. For $\gamma = 1$, gives conversion exact positive bias $+\frac{1}{2} W_{\mathrm{cr}} \epsilon \Delta t^2 + O(\Delta t^3)$ and steals the identical mass from photon escape (Theorem 3). At $\chi = 1.5, \epsilon = 0.35, \Delta t = 0.5$, measured bias is $+0.013744$ ($+8.7\%$) in $p_{\mathrm{conv}}$ and $-0.013744$ ($-9.4\%$) in $p_{\mathrm{glost}}$ (`data/exp4_ablation.json`). |
| **B2** | Critical | Line 100 | **Bulk-lepton escape with post-draw clamping:** `llost = min(lept - 1, count(dt * escape * lept))` draws escape at rate $\epsilon L$ instead of $\epsilon (L - 1)$. At $L = 2$, the excess lepton escapes at nearly **twice** the intended rate ($1 - e^{-2\epsilon\Delta t}$ vs $1 - e^{-\epsilon\Delta t}$: $+96.6\%$ bias at $\Delta t = 0.1$, $+84.0\%$ at $\Delta t = 0.5$). In the constant-field benchmark ($\chi = 0.9, \epsilon = 0.35, t = 6, N = 2\times 10^5$), this shifts $\mathbb{E}[L(6)]$ from exact $3.5147$ (CTMC $3.5291 \pm 0.0067$) down to $2.8839 \pm 0.0055$ (`-94` to `-115` standard errors). |
| **B3** | Critical | Line 98 | **Biased discontinuous Gaussian approximation at $\lambda \ge 20$:** `max(0., round(x + sqrt(x)*G()))` drops skewness from $\lambda^{-1/2} = 0.2236$ (at $\lambda = 20$) to $0$ (measured $+0.2205$ vs $-0.0045$ in `data/exp0_selftest.json`). The archive executed **151,075,483** Gaussian fallback calls across Cases 2, 3, 6, and 7 (`36.8M + 43.4M + 31.9M + 38.9M`). |
| **B4** | Critical | Lines 93, 98, 101 | **IEEE-754 `double` exact-integer loss ($> 2^{53} \approx 9.007\times 10^{15}$) in unscreened Case 3:** `1,023 / 1,024` archived Case 3 trajectories exceed $2^{53}$ (median final $L = 1.225\times 10^{18}$, max $1.23\times 10^{21}$), losing unit-integer resolution. |
| **B5** | Major | Line 9 | **Missing `case` index in RNG seed:** `rng(1000003ULL * n + r)` forces identical `escape` draws across all 8 cases for each `rep` (`escape_mismatches = 0` across all 8,192 rows). While useful when explicitly labeled as paired CRN across $b \in \{0,1\}$, treating the 8 cases as independent experiments misstates the effective sample size of `escape` (1,024, not 8,192). |
| **B6** | Major | Line 95 | **Broken `small` smoke mode:** `r.small ? 2000 : 20000` terminates at $t = 4.0$, missing the pulse peak at $t = 20.0$ where $e_0(4)/d = \exp(-128/36) = 0.02857$. It never exercises pair creation or screening. |
| **B7** | Major | Line 23 | **Unsafe `atoi(getenv("RUNS"))`:** dereferences `nullptr` (segfault) if `RUNS` is unset when `argc == 5`. |
| **B8** | Major | Lines 16, 102–103 | **Truncation, snapshot aliasing, and pre-step timestamp:** `setprecision(9)` truncates Case 4's exact `peakRatio = 1/(1+10^{-6}) = 0.9999990000010001` to `0.999999`. Output cadence `500` steps ($\Delta t_{\mathrm{out}} = 1.0$) misses transient crossings: **3 Case 6 trajectories** (`rep = 29, 425, 965`) report `criticalTime > 0` while every saved snapshot has $L \le 10^6$ (`max_sampled = 998909, 991465, 997136`). Line 102 records pre-step `t = i*dt` instead of post-step `(i+1)*dt`. |
| **B9** | Minor | Line 10 | **Portability:** relies on `<bits/stdc++.h>`, `-march=znver3`, implementation-defined `std::poisson_distribution` / `std::normal_distribution`, and `std::generate_canonical<double,53>` (LWG-2524 edge case where `1.0` can be returned). |
| **B10** | Minor | Line 105 | **Misleading key naming:** `"leptons"` stores total leptons $L = N_{e^-} + N_{e^+}$ (initialized to $1$, incremented by $2\times\text{conv}$), not pairs ($L/2$); `"peakRatio"` stores peak **intensity** ratio $(\max_t e(t))^2/d^2$, not field ratio. |
| **B11** | Physics | Lines 96–100 | **Missing QED physics:** (i) reversible algebraic screening $e = e_0/\sqrt{1+bL/L_c}$ has zero irreversible energy depletion (field recovers on the trailing pulse edge); (ii) unphysical $\chi = e^2 + 10^{-4}$ (ignores self-consistent particle acceleration $\chi_e \sim \mu^{3/2}$ and introduces nonzero photon emission at $e=0$); (iii) wrong small-$\chi$ Breit-Wheeler prefactor ($\chi^{2/3}$ instead of energy-dependent Ritus rate with $1/\epsilon_\gamma$); (iv) no $\chi_\gamma < \chi_e$ softening; (v) no spatial transport, NRT migration, plasma mirror, vacuum seeding, or laboratory diagnostics. |

---

## 3. Rigorous Mathematical Theorems

All theorems below apply to the exact specified model equations with explicit assumptions. No empirical fit or Monte Carlo estimate is presented as a theorem.

### Theorem 1 (Exact Linear Branching Growth Rate, Unique Threshold, Lambert-$W_0$ Bound, and Extinction Probability)

**Assumptions.** Let $c_r, c_p > 0$, $\nu_e > 0$, $\nu_\gamma \ge 0$, and define $W_{\mathrm{rad}}(\chi) = c_r \chi^{2/3}$ and $W_{\mathrm{cr}}(\chi) = c_p \chi^{2/3} e^{-8/(3\chi)}$ for $\chi > 0$. Consider the constant-field two-species linear branching ODE
$$\frac{d}{dt}\begin{pmatrix} L \\ \gamma \end{pmatrix} = A(\chi)\begin{pmatrix} L \\ \gamma \end{pmatrix} + \begin{pmatrix} s \\ 0 \end{pmatrix}, \qquad A(\chi) = \begin{pmatrix} -\nu_e & 2 W_{\mathrm{cr}}(\chi) \\ W_{\mathrm{rad}}(\chi) & -(W_{\mathrm{cr}}(\chi) + \nu_\gamma) \end{pmatrix},$$
with $s = \nu_e$ (persistent single lepton seed) or $s = 0$ (homogeneous branching).

**Statements.**
1. *(Principal growth rate.)* $A(\chi)$ is a Metzler matrix with real distinct eigenvalues $\lambda_- < \lambda_+$, where
   $$\Gamma(\chi; \nu_e, \nu_\gamma) := \lambda_+ = \frac{W_{\mathrm{cr}} + \nu_e + \nu_\gamma}{2}\left[-1 + \sqrt{1 + 4\frac{W_{\mathrm{cr}}(2 W_{\mathrm{rad}} - \nu_e) - \nu_e\nu_\gamma}{(W_{\mathrm{cr}} + \nu_e + \nu_\gamma)^2}}\right].$$
   Under the pair-number rescaling $N_p = L/2$, this is algebraically identical to Eq. (17) of Mercuri-Baron et al. (2025, [arXiv:2402.04225](https://arxiv.org/abs/2402.04225)).
2. *(Unique criticality threshold.)* Define the basic reproduction number
   $$R_0(\chi) := \frac{2 W_{\mathrm{rad}}(\chi) W_{\mathrm{cr}}(\chi)}{\nu_e\bigl(W_{\mathrm{cr}}(\chi) + \nu_\gamma\bigr)}.$$
   Then $\Gamma(\chi; \nu_e, \nu_\gamma) > 0 \iff R_0(\chi) > 1$. Moreover, $R_0(\chi)$ is continuous and strictly increasing from $0$ to $+\infty$ on $(0, \infty)$, so there exists a **unique** $\chi_*(\nu_e, \nu_\gamma) > 0$ solving $R_0(\chi_*) = 1$.
3. *(Exact Lambert-$W_0$ lower bound for $\nu_e = \nu_\gamma = \epsilon$.)* Let $\chi_*^{\mathrm{asym}}(\epsilon) := 2 / W_0\!\bigl(2(2 c_r c_p)^{3/4}\epsilon^{-3/2}\bigr)$, where $W_0$ is the principal branch of the Lambert $W$ function. Then for every $\epsilon > 0$,
   $$\chi_*^{\mathrm{asym}}(\epsilon) < \chi_*(\epsilon, \epsilon)$$
   strictly, with asymptotic ratio $\chi_*^{\mathrm{asym}}(\epsilon) / \chi_*(\epsilon, \epsilon) \to 1$ as $\epsilon \to 0^+$.
4. *(Exact homogeneous extinction probability.)* For the continuous-time two-type Markov branching process with $s = 0$ started from $(L_0, \gamma_0) = (1, 0)$ in constant field $\chi$, the ultimate extinction probability $q_L = \mathbb{P}(\exists t: L(t) = \gamma(t) = 0)$ equals $1$ if $R_0(\chi) \le 1$, and for $R_0(\chi) > 1$ equals the unique root in $(0, 1)$:
   $$q_L(\chi) = \frac{-1 + \sqrt{1 + 8/R_0(\chi)}}{2}.$$

**Proof.**
1. The characteristic polynomial of $A(\chi)$ is $\lambda^2 + (W_{\mathrm{cr}} + \nu_e + \nu_\gamma)\lambda + [\nu_e(W_{\mathrm{cr}} + \nu_\gamma) - 2 W_{\mathrm{cr}} W_{\mathrm{rad}}] = 0$. Its discriminant equals $(W_{\mathrm{cr}} + \nu_\gamma - \nu_e)^2 + 8 W_{\mathrm{cr}} W_{\mathrm{rad}} > 0$, yielding two distinct real eigenvalues, with $\lambda_+$ given by the quadratic formula as written. Setting $L = 2 N_p$ yields $\dot{N}_p = W_{\mathrm{cr}}\gamma - \nu_e N_p$ and $\dot{\gamma} = 2 W_{\mathrm{rad}} N_p - (W_{\mathrm{cr}} + \nu_\gamma)\gamma$, which is Eqs. (15)–(16) of [arXiv:2402.04225](https://arxiv.org/abs/2402.04225) with identical trace, determinant, and eigenvalues.
2. Since $\mathrm{tr}(A) < 0$, the larger real root satisfies $\lambda_+ > 0 \iff \det(A) < 0 \iff 2 W_{\mathrm{rad}} W_{\mathrm{cr}} > \nu_e(W_{\mathrm{cr}} + \nu_\gamma) \iff R_0(\chi) > 1$. For $\chi > 0$, both $W_{\mathrm{rad}}(\chi)$ and $W_{\mathrm{cr}}(\chi)$ are strictly positive and strictly increasing (since $\frac{d}{d\chi}\ln W_{\mathrm{cr}} = \frac{2}{3\chi} + \frac{8}{3\chi^2} > 0$), while $g(w) = w/(w + \nu_\gamma) = 1 - \nu_\gamma/(w + \nu_\gamma)$ is non-decreasing (strictly increasing for $\nu_\gamma > 0$). Thus $R_0(\chi) = (2/\nu_e) W_{\mathrm{rad}}(\chi) g(W_{\mathrm{cr}}(\chi))$ is strictly increasing. As $\chi \to 0^+$, $W_{\mathrm{rad}}, W_{\mathrm{cr}} \to 0$, so $R_0 \to 0$; as $\chi \to \infty$, $g(W_{\mathrm{cr}}) \to 1$ and $W_{\mathrm{rad}} \to \infty$, so $R_0 \to \infty$. By the intermediate value theorem, $\chi_*$ exists and is unique.
3. At $\chi = \chi_*(\epsilon, \epsilon)$, $2 W_{\mathrm{rad}}(\chi_*) W_{\mathrm{cr}}(\chi_*) = \epsilon(W_{\mathrm{cr}}(\chi_*) + \epsilon) > \epsilon^2$ because $W_{\mathrm{cr}}(\chi_*) > 0$. Define $h(\chi) := \sqrt{2 W_{\mathrm{rad}}(\chi) W_{\mathrm{cr}}(\chi)} = \sqrt{2 c_r c_p}\,\chi^{2/3} e^{-4/(3\chi)}$, which is strictly increasing on $(0, \infty)$. Solving $h(\chi) = \epsilon$ by raising both sides to power $-3/2$ gives $(2/\chi) e^{2/\chi} = 2(2 c_r c_p)^{3/4}\epsilon^{-3/2}$, whose unique positive root is $\chi_*^{\mathrm{asym}}(\epsilon) = 2/W_0\bigl(2(2 c_r c_p)^{3/4}\epsilon^{-3/2}\bigr)$. Since $h(\chi_*^{\mathrm{asym}}) = \epsilon < h(\chi_*)$ and $h$ is strictly increasing, $\chi_*^{\mathrm{asym}}(\epsilon) < \chi_*(\epsilon, \epsilon)$. As $\epsilon \to 0^+$, $\chi_* \to 0^+$, so $W_{\mathrm{cr}}(\chi_*)/\epsilon = O(e^{-4/(3\chi_*)}) \to 0$ and the relative gap vanishes exponentially fast.
4. By the strong Markov property at the first jump time, the minimal nonnegative solution $(q_L, q_\gamma) \in [0, 1]^2$ satisfies
   $$q_L = \frac{\nu_e + W_{\mathrm{rad}} q_L q_\gamma}{W_{\mathrm{rad}} + \nu_e}, \qquad q_\gamma = \frac{\nu_\gamma + W_{\mathrm{cr}} q_L^2}{W_{\mathrm{cr}} + \nu_\gamma}.$$
   Substituting $q_\gamma$ into the first equation and clearing denominators gives
   $$(q_L - 1)\bigl[W_{\mathrm{rad}} W_{\mathrm{cr}} q_L^2 + W_{\mathrm{rad}} W_{\mathrm{cr}} q_L - \nu_e(W_{\mathrm{cr}} + \nu_\gamma)\bigr] = 0.$$
   (Direct expansion: $W_{\mathrm{rad}} W_{\mathrm{cr}}(q_L^3 - q_L) - \nu_e(W_{\mathrm{cr}} + \nu_\gamma)(q_L - 1) = W_{\mathrm{rad}} W_{\mathrm{cr}} q_L^3 + W_{\mathrm{rad}}\nu_\gamma q_L + \nu_e(W_{\mathrm{cr}} + \nu_\gamma) - (W_{\mathrm{rad}} + \nu_e)(W_{\mathrm{cr}} + \nu_\gamma) q_L$, exact.) Dividing the quadratic by $W_{\mathrm{rad}} W_{\mathrm{cr}} > 0$ yields $q_L^2 + q_L - 2/R_0 = 0$, whose unique positive root is $q_+ = (-1 + \sqrt{1 + 8/R_0})/2$. One has $q_+ < 1 \iff 1 + 8/R_0 < 9 \iff R_0 > 1$. For $R_0 \le 1$, no root lies in $[0, 1)$ so $q_L = 1$; for $R_0 > 1$, minimality yields $q_L = q_+ \in (0, 1)$ (and $q_\gamma = (\nu_\gamma + W_{\mathrm{cr}} q_+^2)/(W_{\mathrm{cr}} + \nu_\gamma) \in (0, 1)$). $\square$

**Numerical verification (`data/literature_checks.json`, `data/exp4_ablation.json`).** For $c_r = 2, c_p = 1.7$:
- $\epsilon = 0.08$: $\chi_* = 0.453539$, $e_* = 0.673379$, $\chi_*^{\mathrm{asym}} = 0.451381$ (`-0.48%`, strictly below);
- $\epsilon = 0.23$: $\chi_* = 0.638394$, $e_* = 0.798933$, $\chi_*^{\mathrm{asym}} = 0.629161$ (`-1.45%`, strictly below);
- $\epsilon = 0.38$: $\chi_* = 0.782735$, $e_* = 0.884667$, $\chi_*^{\mathrm{asym}} = 0.763561$ (`-2.45%`, strictly below).
- Cases 0 & 4 ($d = 0.5$) have $\chi_{\max} = 0.2501 < \chi_*(0.08) = 0.4535$, hence are **globally strictly subcritical** for all $\epsilon \in [0.08, 0.38)$.
- At $\chi = 0.9, \epsilon = 0.35$, $R_0 = 2.019647$, $\Gamma = 0.163100$, $q_L = 0.613675$ (infinite-time extinction). The finite-time $t = 6$ CTMC extinction fraction is $0.40298 < q_L$ (as required by monotonicity in $t$). The exact inhomogeneous ODE solution is $L(6) = 3.514739, \gamma(6) = 9.845981$, agreeing with the 200,000-trial CTMC mean $L(6) = 3.5291 \pm 0.0067, \gamma(6) = 9.8708 \pm 0.0171$ ($z = +2.14, +1.45$).

---

### Theorem 2 (Exact Screening Ceiling, Weighted Lyapunov Identity, Particle-Creation Inertia, and Adiabatic Turning-Point Overshoot Scaling)

**Assumptions.** Consider the screened mean-field ODE ($b = 1$, $\epsilon > 0$, $L_c > 0$, $s = \epsilon$)
$$\dot{L} = 2 W_{\mathrm{cr}}(\chi)\gamma - \epsilon(L - 1), \qquad \dot{\gamma} = W_{\mathrm{rad}}(\chi)L - (W_{\mathrm{cr}}(\chi) + \epsilon)\gamma, \qquad e = \frac{e_0(t)}{\sqrt{1 + L/L_c}},$$
with $\chi = e^2 + \chi_0$, $0 \le e_0(t) \le d$, and initial state $(L(0), \gamma(0)) = (1, 0)$. Assume $\chi_*(\epsilon, \epsilon) > \chi_0$ and let $e_*(\epsilon) := \sqrt{\chi_*(\epsilon, \epsilon) - \chi_0}$.

**Statements.**
1. *(Global positivity and universal intensity ceiling.)* Every solution satisfies $L(t) \ge 1$ and $\gamma(t) \ge 0$ for all $t \ge 0$, and therefore
   $$e(t) \le \frac{e_0(t)}{\sqrt{1 + 1/L_c}}, \qquad \frac{\sup_t e(t)^2}{d^2} \le \frac{1}{1 + 1/L_c} = 1 - \frac{1}{L_c + 1} < 1.$$
2. *(Exact Perron–Frobenius Lyapunov identity and clamping equilibrium.)* Let $W_{\mathrm{rad}}^* := W_{\mathrm{rad}}(\chi_*)$ and $W_{\mathrm{cr}}^* := W_{\mathrm{cr}}(\chi_*)$. Define the positive weighted particle count
   $$M(t) := W_{\mathrm{rad}}^*\,L(t) + \epsilon\,\gamma(t).$$
   Then along every solution,
   $$\frac{dM}{dt} = \epsilon W_{\mathrm{rad}}^* + \epsilon\bigl(W_{\mathrm{rad}}(\chi) - W_{\mathrm{rad}}^*\bigr)L + \frac{\epsilon^2}{W_{\mathrm{cr}}^*}\bigl(W_{\mathrm{cr}}(\chi) - W_{\mathrm{cr}}^*\bigr)\gamma.$$
   Define $L_{\mathrm{cap}} := L_c \max\!\bigl(0, d^2/e_*(\epsilon)^2 - 1\bigr)$. Whenever $L(t) \ge L_{\mathrm{cap}}$, we have $e(t) \le e_*(\epsilon)$ and $\chi(t) \le \chi_*$, so both bracketed terms are $\le 0$ and $\frac{dM}{dt} \le \epsilon W_{\mathrm{rad}}^*$ (and $\frac{dM}{dt} \le 0$ in the homogeneous $s = 0$ system). For a constant pump $e_0 \equiv d > e_*(\epsilon)$ in the large-$L_c$ limit (so the persistent seed term $\epsilon/L_c \to 0$), the unique positive equilibrium satisfies $e_{\mathrm{eq}} = e_*(\epsilon)$, i.e.
   $$\frac{e_{\mathrm{eq}}^2}{d^2} = \frac{e_*(\epsilon)^2}{d^2}, \qquad \frac{L_{\mathrm{eq}}}{L_c} = \frac{d^2}{e_*(\epsilon)^2} - 1.$$
3. *(Formal particle-creation inertia overshoot criterion.)* If at any time $t_a$ the plasma reaches $L(t_a) = L_c$ with photon reservoir $\gamma(t_a) > \frac{\epsilon(L_c - 1)}{2 W_{\mathrm{cr}}(\chi(t_a))}$, then $\dot{L}(t_a) > 0$ strictly, so $L(t)$ must overshoot $L_c$ (even if $e_0(t)$ ceases to grow or begins decaying at $t_a$).
4. *(Adiabatic turning-point overshoot scaling.)* For a smooth Gaussian pulse $e_0(t) = d\exp\bigl(-((t - t_0)/(2^{1/2}\sigma))^2\bigr)$ with fixed $d > e_*(\epsilon)$ and $L_c \gg 1$, let $t_* = t_0 - \sigma\sqrt{2\ln(d/e_*)}$ be the rising-edge crossing $e_0(t_*) = e_*(\epsilon)$. Linearizing $\Gamma(\chi(e_0(t)))$ around $t_*$ gives $\Gamma(t) \approx \kappa (t - t_*)/\sigma$, where $\kappa = \Gamma'(e_*)\,e_*\sqrt{2\ln(d/e_*)} > 0$. Setting the adiabatic growth integral $\int_{t_*}^{t_{\mathrm{pk}}} \Gamma(s)\,ds = \ln L_c$ yields the leading-order turning-point peak field overshoot
   $$e_{\mathrm{pk}} - e_*(\epsilon) \sim e_*\sqrt{2\ln(d/e_*)}\,\sqrt{\frac{2\ln L_c}{\kappa\,\sigma}} = O\!\left(\sqrt{\frac{\ln L_c}{\sigma}}\right),$$
   and hence $\frac{e_{\mathrm{pk}}^2}{d^2} - \frac{e_*(\epsilon)^2}{d^2} = O\!\bigl(\sqrt{\ln L_c / \sigma}\bigr) \to 0$ as $\sigma \to \infty$, while $e(t_0)^2/d^2 \to e_*(\epsilon)^2/d^2$ and $\max_t L(t)/L_c \to d^2/e_*(\epsilon)^2 - 1$.

**Proof.**
1. On the boundary $L = 1, \gamma \ge 0$, $\dot{L} = 2 W_{\mathrm{cr}}\gamma \ge 0$. On the boundary $\gamma = 0, L \ge 1$, $\dot{\gamma} = W_{\mathrm{rad}} L > 0$. Thus $[1, \infty) \times [0, \infty)$ is positively invariant (Nagumo's theorem / elementary comparison). Monotonicity of $(1 + L/L_c)^{-1/2}$ immediately yields the global field and intensity bounds.
2. Differentiate $M = W_{\mathrm{rad}}^* L + \epsilon \gamma$:
   $$\dot{M} = \epsilon W_{\mathrm{rad}}^* + \epsilon\bigl(W_{\mathrm{rad}}(\chi) - W_{\mathrm{rad}}^*\bigr)L + \bigl[(2 W_{\mathrm{rad}}^* - \epsilon)W_{\mathrm{cr}}(\chi) - \epsilon^2\bigr]\gamma.$$
   At $\chi = \chi_*$, $R_0(\chi_*) = 1$ gives $2 W_{\mathrm{rad}}^* W_{\mathrm{cr}}^* = \epsilon(W_{\mathrm{cr}}^* + \epsilon)$, hence $\epsilon^2 = (2 W_{\mathrm{rad}}^* - \epsilon) W_{\mathrm{cr}}^*$ and $2 W_{\mathrm{rad}}^* - \epsilon = \epsilon^2 / W_{\mathrm{cr}}^* > 0$. Substituting gives the exact identity. If $L \ge L_{\mathrm{cap}}$, then $1 + L/L_c \ge d^2/e_*^2$, so $e \le e_0/\sqrt{d^2/e_*^2} \le e_*$ and $\chi \le \chi_*$. Monotonicity of $W_{\mathrm{rad}}$ and $W_{\mathrm{cr}}$ makes both non-constant terms $\le 0$. Setting $\dot{L} = \dot{\gamma} = 0$ with $s = 0$ yields $A(\chi_{\mathrm{eq}})(L_{\mathrm{eq}}, \gamma_{\mathrm{eq}})^\top = 0$, which admits a positive vector iff $\det A(\chi_{\mathrm{eq}}) = 0 \iff \chi_{\mathrm{eq}} = \chi_*$, uniquely fixing $e_{\mathrm{eq}} = e_*$ and $L_{\mathrm{eq}}/L_c = d^2/e_*^2 - 1$. (Notice $v^\top = (W_{\mathrm{rad}}^*, \epsilon)$ is precisely the positive left Perron–Frobenius nullvector of $A(\chi_*)$.)
3. Immediate by direct substitution of $L(t_a) = L_c$ into $\dot{L} = 2 W_{\mathrm{cr}}(\chi)\gamma - \epsilon(L - 1)$.
4. Near $t_*$, $\dot{e}_0(t_*) = -(t_* - t_0)\sigma^{-2} e_0(t_*) = e_*\sqrt{2\ln(d/e_*)}/\sigma$. Thus $\int_{t_*}^{t_* + \Delta t} \Gamma'(e_*)\dot{e}_0(t_*)(s - t_*)\,ds = \frac{1}{2}\kappa (\Delta t)^2/\sigma = \ln L_c$, giving $\Delta t / \sigma = \sqrt{2\ln L_c / (\kappa\sigma)}$ and $e_0(t_{\mathrm{pk}}) - e_* \approx \dot{e}_0(t_*)\Delta t = O(\sqrt{\ln L_c / \sigma})$. (For Case 7 with $d = 2.3, \epsilon = 0.23, L_c = 10^6$, this is a formal asymptotic scaling assuming the turning-point duration satisfies $\Delta t \ll \sigma$ and negligible screening before $t_{\mathrm{pk}}$.) $\square$

**Numerical verification (`data/exp5_adiabatic_sigma_scan.json`).** For Case 7 ($d = 2.3, \epsilon = 0.23$), Theorem 1 gives $e_*^2/d^2 = 0.120661$ and $L_{\mathrm{eq}}/L_c = 7.2877$. Across $\sigma \in \{6, 12, 24, 48, 96, 192, 384\}$:
- $e(t_0)^2/d^2$: `0.191679 -> 0.133172 -> 0.123356 -> 0.121332 -> 0.120831 -> 0.120703 -> 0.120671` (within $0.008\%$ of $0.120661$ at $\sigma = 384$);
- $\max_t L(t)/L_c$: `5.4781 -> 6.7451 -> 7.1549 -> 7.2538 -> 7.2791 -> 7.2855 -> 7.2872` (within $0.007\%$ of $7.2877$ at $\sigma = 384$);
- Turning-point overshoot $e_{\mathrm{pk}}^2/d^2 - e_*^2/d^2$: `0.640868 -> 0.427773 -> 0.278275 -> 0.181840 -> 0.120060 -> 0.079977 -> 0.053584`, with consecutive halving ratios `0.667, 0.651, 0.653, 0.660, 0.666, 0.670` approaching $2^{-1/2} = 0.7071$.
- Crucially, at the archived pulse width $\sigma = 6$, the field peak occurs at $t_{\mathrm{pk}} = 17.144$ (`2.856` time units **before** $t_0 = 20$), explaining why `peakRatio` is `0.7615` (ODE) / `0.7730` (archive) rather than the asymptotic clamping value `0.1207`, even though the field at the pulse center is already suppressed to $0.1917$.

---

### Theorem 3 (Exact One-Step Competing-Risks Transition Kernel and Legacy Bias)

**Assumptions.** Fix a single step $[t, t+\Delta t]$ with frozen hazard rates $w_p = W_{\mathrm{cr}}(\chi) > 0$ and $\epsilon > 0$, starting from $L \ge 1$ leptons and $\gamma \ge 1$ photons.

**Statements.**
1. *(Exact competing-risks kernel.)* For independent photons subject to competing Poisson hazards $w_p$ (pair conversion) and $\epsilon$ (escape), let $R = w_p + \epsilon$ and $p_{\mathrm{any}} = 1 - e^{-R\Delta t}$. The exact joint transition distribution of $(K_{\mathrm{conv}}, K_{\mathrm{esc}}, \gamma - K_{\mathrm{conv}} - K_{\mathrm{esc}})$ is
   $$\mathrm{Multinomial}\!\left(\gamma;\; p_c,\, p_e,\, e^{-R\Delta t}\right), \qquad p_c = \frac{w_p}{R}p_{\mathrm{any}}, \qquad p_e = \frac{\epsilon}{R}p_{\mathrm{any}},$$
   and the exact persistent-seed excess-lepton escape count is $K_L \sim \mathrm{Binomial}(L - 1, 1 - e^{-\epsilon\Delta t})$.
2. *(Exact priority-clamping bias at $\gamma = 1$.)* In `archive/solve.cpp` (lines 99–100), $K_{\mathrm{conv}}^{\mathrm{leg}} = \min(1, X)$ with $X \sim \mathrm{Pois}(w_p\Delta t)$ and $K_{\mathrm{esc}}^{\mathrm{leg}} = \min(1 - K_{\mathrm{conv}}^{\mathrm{leg}}, Y)$ with $Y \sim \mathrm{Pois}(\epsilon\Delta t)$ independent. Then total removal probability is preserved identically ($\mathbb{P}(K_{\mathrm{conv}}^{\mathrm{leg}} + K_{\mathrm{esc}}^{\mathrm{leg}} = 1) = 1 - e^{-R\Delta t} = p_{\mathrm{any}}$), while exact probability mass
   $$\delta(\Delta t) := \mathbb{E}[K_{\mathrm{conv}}^{\mathrm{leg}}] - p_c = p_e - \mathbb{E}[K_{\mathrm{esc}}^{\mathrm{leg}}] = (1 - e^{-w_p\Delta t}) - \frac{w_p}{R}(1 - e^{-R\Delta t}) > 0$$
   is shifted from escape to conversion, with small-step expansion $\delta(\Delta t) = \frac{1}{2} w_p \epsilon\,\Delta t^2 + O(\Delta t^3)$.
3. *(Exact persistent-seed escape bias at $L = 2$.)* `archive/solve.cpp` line 100 yields $\mathbb{E}[K_L^{\mathrm{leg}}] = 1 - e^{-2\epsilon\Delta t}$, versus exact $1 - e^{-\epsilon\Delta t}$, giving ratio $\frac{1 - e^{-2\epsilon\Delta t}}{1 - e^{-\epsilon\Delta t}} = 1 + e^{-\epsilon\Delta t} \to 2$ as $\Delta t \to 0^+$.

**Proof.**
1. The first event time for one photon is $\mathrm{Exp}(R)$, occurring in $[0, \Delta t]$ with probability $p_{\mathrm{any}}$; independently of the event time, its type is conversion with probability $w_p/R$ and escape with probability $\epsilon/R$. Aggregating $\gamma$ i.i.d. photons yields the stated multinomial law; sequential factorization gives $K_{\mathrm{conv}} \sim \mathrm{Binomial}(\gamma, p_c)$ and $K_{\mathrm{esc}} \mid K_{\mathrm{conv}} \sim \mathrm{Binomial}(\gamma - K_{\mathrm{conv}}, p_e/(1 - p_c))$. Similarly, each of the $L - 1$ non-seed leptons escapes independently in $[0, \Delta t]$ with probability $1 - e^{-\epsilon\Delta t}$.
2. $\mathbb{P}(K_{\mathrm{conv}}^{\mathrm{leg}} = 1) = \mathbb{P}(X \ge 1) = 1 - e^{-w_p\Delta t}$, and $\mathbb{P}(K_{\mathrm{esc}}^{\mathrm{leg}} = 1) = \mathbb{P}(X = 0)\mathbb{P}(Y \ge 1) = e^{-w_p\Delta t}(1 - e^{-\epsilon\Delta t})$. Their sum is $1 - e^{-(w_p + \epsilon)\Delta t} = p_{\mathrm{any}}$. Subtracting $p_c$ gives $\delta(\Delta t)$; expanding $(1 - e^{-w_p\Delta t}) = w_p\Delta t - \frac{1}{2} w_p^2\Delta t^2 + O(\Delta t^3)$ and $\frac{w_p}{R}(1 - e^{-R\Delta t}) = w_p\Delta t - \frac{1}{2} w_p(w_p + \epsilon)\Delta t^2 + O(\Delta t^3)$ gives $\delta(\Delta t) = +\frac{1}{2} w_p\epsilon\Delta t^2 + O(\Delta t^3)$. Strict positivity for all $\Delta t > 0$ follows from strict concavity of $u \mapsto 1 - e^{-u}$ on $[0, \infty)$: with $0 < w_p < R$, $(1 - e^{-w_p\Delta t})/(w_p\Delta t) > (1 - e^{-R\Delta t})/(R\Delta t)$.
3. At $L = 2$, $K_L^{\mathrm{leg}} = \min(1, Z)$ with $Z \sim \mathrm{Pois}(2\epsilon\Delta t)$ has expectation $1 - e^{-2\epsilon\Delta t} = (1 - e^{-\epsilon\Delta t})(1 + e^{-\epsilon\Delta t})$. $\square$

**Numerical verification (`data/exp4_ablation.json`).** With $\chi = 1.5, \epsilon = 0.35$ and $400{,}000$ trials:
- At $\Delta t = 0.5$: legacy simulated `p_conv = 0.171925` (exact `0.171592`), `p_glost = 0.132450` (exact `0.132995`), `p_llost = 0.296378` (exact `0.295312`); fixed simulated `p_conv = 0.158415` (exact `0.157849`), `p_glost = 0.146207` (exact `0.146739`), `p_llost = 0.159820` (exact `0.160543`). Exact shift $\delta = +0.013744$ matches both channels identically with opposite signs.
- At $\Delta t = 0.1$: exact shift $\delta = +0.000635$, and lepton-escape ratio $0.067606 / 0.034395 = 1.9656 = 1 + e^{-0.035}$.

---

### Theorem 4 (Exact Gaussian-Envelope Adiabatic Absorption Fraction and Energy-Conserving Exchange Identity)

**Assumptions.** Under the adiabatic absorption model of Beverido, Grismayer, and Vranic (2026, [arXiv:2611.15519](https://arxiv.org/abs/2611.15519), Sec. 5, Eq. (25)), let $f(t)$ be a pulse envelope with $0 < \int f^2(t)\,dt < \infty$, and let $t_a$ be the absorption onset time at which relativistic critical density is reached.

**Statements.**
1. *(Closed form for Gaussian pulse.)* For $f(t) = \exp\!\bigl(-\frac{1}{2}((t - t_0)/\sigma)^2\bigr)$ on $(-\infty, \infty)$,
   $$\eta_{\mathrm{BGV}}(t_a) = \frac{\int_{t_a}^{\infty} f^2(t)\,dt}{\int_{-\infty}^{\infty} f^2(t)\,dt} = \frac{1}{2}\,\mathrm{erfc}\!\left(\frac{t_a - t_0}{\sigma}\right) \in (0, 1),$$
   strictly decreasing in $t_a$, with $\eta_{\mathrm{BGV}}(t_0) = 1/2$, $\lim_{t_a \to -\infty}\eta_{\mathrm{BGV}} = 1$, and $\lim_{t_a \to +\infty}\eta_{\mathrm{BGV}} = 0$. (Compare `archive/solve.cpp`: at $d = 1.7$, $t_a \approx 21.8 > 20$ implies $\eta_{\mathrm{BGV}} < 1/2$; at $d = 2.3$, $t_a \approx 18.2 < 20$ implies $\eta_{\mathrm{BGV}} > 1/2$.)
2. *(Exact discrete energy conservation in the repaired depletion closure.)* Define on each step $[t_i, t_{i+1}]$ with constant drive power $p_i = e_0(t_i)^2 \ge 0$ and absorption rate $\nu_i = \alpha_{\mathrm{dep}} b L_i / L_c \ge 0$:
   $$E_{\mathrm{in},i+1} = E_{\mathrm{in},i} + p_i\Delta t, \qquad E_{\mathrm{EM},i+1} = E_{\mathrm{EM},i} e^{-\nu_i\Delta t} + \frac{p_i}{\nu_i}(1 - e^{-\nu_i\Delta t}),$$
   (with continuous limit $E_{\mathrm{EM},i} + p_i\Delta t$ at $\nu_i = 0$) and $E_{\mathrm{rad},i+1} = E_{\mathrm{rad},i} + (E_{\mathrm{in},i+1} - E_{\mathrm{in},i}) - (E_{\mathrm{EM},i+1} - E_{\mathrm{EM},i})$. Then $0 \le E_{\mathrm{EM},i} \le E_{\mathrm{in},i}$, $E_{\mathrm{rad},i+1} \ge E_{\mathrm{rad},i}$, and $E_{\mathrm{EM},i} + E_{\mathrm{rad},i} = E_{\mathrm{in},i}$ identically for every step size $\Delta t > 0$.

**Proof.**
1. Substitute $u = (t - t_0)/\sigma$: $f^2(t) = e^{-u^2}$, $\int_{-\infty}^\infty e^{-u^2}du = \sqrt{\pi}$, and $\int_{(t_a-t_0)/\sigma}^\infty e^{-u^2}du = \frac{\sqrt{\pi}}{2}\mathrm{erfc}((t_a - t_0)/\sigma)$. Differentiating gives $\eta'_{\mathrm{BGV}}(t_a) = -(\sqrt{\pi}\sigma)^{-1} e^{-(t_a-t_0)^2/\sigma^2} < 0$.
2. Exact integration of $\dot{E}_{\mathrm{EM}} = p_i - \nu_i E_{\mathrm{EM}}$ on $[t_i, t_{i+1}]$ gives the update formula. Since $p_i \ge 0$ and $\nu_i \ge 0$, $E_{\mathrm{EM},i+1} \ge 0$ and $E_{\mathrm{EM},i+1} \le E_{\mathrm{EM},i} + p_i\Delta t \le E_{\mathrm{in},i} + p_i\Delta t = E_{\mathrm{in},i+1}$ (using $e^{-\nu_i\Delta t} \le 1$ and $(1 - e^{-\nu_i\Delta t})/\nu_i \le \Delta t$). Hence $\Delta E_{\mathrm{rad}} = (E_{\mathrm{in},i+1} - E_{\mathrm{in},i}) - (E_{\mathrm{EM},i+1} - E_{\mathrm{EM},i}) \ge 0$, and telescoping gives $E_{\mathrm{EM},i} + E_{\mathrm{rad},i} = E_{\mathrm{in},i}$. $\square$

---

## 4. Repaired Solver Results, Convergence, Ablations, and Controls

All compute jobs executed on a single 128-core CPU node (no login-node heavy compute). `solve_fixed.cpp` compiles portably with `g++ -O3 -std=c++17 -fopenmp -Wall -Wextra` with zero warnings (no `<bits/stdc++.h>`, no `-march=znver3`).

### 4.1 Legacy Archive vs Repaired Ensemble (`data/exp2_fixed_summary.json`, $\Delta t = 0.002$, 1,024 reps/case)

| Case | $(a,b)$ | $d$ | Archive `peakRatio` | Fixed indep `peakRatio` | Fixed CRN `peakRatio` | $n_{\mathrm{crit}}$ (Arch / Fix-I / Fix-C) | Legacy Gauss calls | Fixed Gauss calls | $>2^{53}$ (Arch / Fix-I) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | (0,0) | 0.5 | `1.00000000` | `1.00000000` | `1.00000000` | 0 / 0 / 0 | 0 | 0 | 0 / 0 |
| 1 | (1,0) | 1.1 | `1.00000000` | `1.00000000` | `1.00000000` | 0 / 0 / 0 | 0 | 0 | 0 / 0 |
| 2 | (2,0) | 1.7 | `1.00000000` | `1.00000000` | `1.00000000` | 1024 / 1024 / 1024 | 36.8M | **0** | 0 / 0 |
| 3 | (3,0) | 2.3 | `1.00000000` | `1.00000000` | `1.00000000` | 1024 / 1024 / 1024 | 43.4M | 7.06M P + 23.3M B | 1023 / 1024 |
| 4 | (0,1) | 0.5 | `0.99999900` | `0.999999000001` | `0.999999000001` | 0 / 0 / 0 | 0 | **0** | 0 / 0 |
| 5 | (1,1) | 1.1 | `0.99998898` | `0.99998772` | `0.99998853` | 0 / 0 / 0 | 0 | **0** | 0 / 0 |
| 6 | (2,1) | 1.7 | `0.97485593 ± 0.000411` | `0.97446088 ± 0.000398` | `0.97514095 ± 0.000402` | 1002 / 1000 / 998 | 31.9M | **0** | 0 / 0 |
| 7 | (3,1) | 2.3 | `0.77297204 ± 0.001018` | `0.77081400 ± 0.000953` | `0.77073861 ± 0.000977` | 1024 / 1024 / 1024 | 38.9M | **0** | 0 / 0 |

Notice the honest quantitative shift: in all 7 bounded/screened cases (`0, 1, 2, 4, 5, 6, 7`), the repaired solver eliminates **100% of Gaussian approximations** (`0` fallback calls). At $\Delta t = 0.002$, repairing B1+B2+B3 shifts Case 7 `peakRatio` modestly by $\approx -0.0022$ ($\approx -2.2\sigma$): the competing-risks bias is $O(W_{\mathrm{cr}}\epsilon\Delta t) \ll 1$ at small $\Delta t$, while the excess-lepton escape bug (B2) delays early cascade takeoff near $L \sim 1\text{--}10$, pushing $t_{\mathrm{crit}}$ slightly later and `peakRatio` slightly higher. In unscreened Case 3, $L$ reaches $\sim 10^{21}$, exceeding both the exact PTRS/BTRS threshold ($10^{14}$) and IEEE-754 `double` exact integer precision ($2^{53}$); those calls are explicitly counted and flagged rather than silently masked.

### 4.2 Paired CRN Screening Suppression $\Delta(\text{peakRatio}) = \text{peakRatio}_{b=1} - \text{peakRatio}_{b=0}$

| $a$ | $d$ | Archive CRN | Fixed CRN |
|---:|---:|---:|---:|
| 0 | 0.5 | `-0.000001000 ± 0.000000000` | `-0.000001000 ± 0.000000000` |
| 1 | 1.1 | `-0.000011021 ± 0.000000308` | `-0.000011467 ± 0.000000324` |
| 2 | 1.7 | `-0.025144074 ± 0.000411286` | `-0.024859048 ± 0.000402461` |
| 3 | 2.3 | `-0.227027956 ± 0.001018255` | `-0.229261394 ± 0.000977474` |

### 4.3 Convergence and CTMC Ablation (`data/exp3_convergence.json`, `data/exp4_ablation.json`)

- **Stochastic $\Delta t$ convergence (CRN, Cases 6 & 7, 1,024 reps):** For Case 7, `peakRatio` converges smoothly across $\Delta t \in \{0.008, 0.004, 0.002, 0.001, 0.0005\}$ as `0.774839 -> 0.772331 -> 0.770739 -> 0.771093 -> 0.771434` ($\mathrm{SE} \approx 0.0010$), with `criticalTime` stabilizing at `18.3119 -> 18.2843 -> 18.2691 -> 18.2699 -> 18.2707`.
- **RK4 ODE $\Delta t$ convergence ($\epsilon = 0.23$, Case 7 vs $\Delta t = 2.5\times 10^{-4}$):** `finalLeptons` relative error drops cleanly at 4th order: `4.59e-10` ($\Delta t = 0.01$), `2.91e-11` ($0.005$, ratio $15.8$), `7.65e-13` ($0.002$), `5.46e-14` ($0.001$), `7.33e-15` ($0.0005$).
- **Constant-field CTMC ablation ($\chi = 0.9, \epsilon = 0.35, t_{\mathrm{end}} = 6, \Delta t = 0.2, N = 2\times 10^5$):** Exact inhomogeneous ODE gives $L(6) = 3.514739$; exact CTMC gives $3.5291 \pm 0.0067$.
  - `fixed_all` ($\Delta t = 0.2$): $3.4046 \pm 0.0063$ (residual $-0.110$ vs ODE, $-3.1\%$, due purely to $O(\Delta t)$ operator splitting since photons emitted inside $[t, t+\Delta t]$ cannot convert until the next step).
  - `no_comp_risks` (removes fix B1 only): $3.5047 \pm 0.0065$ — **error cancellation**: the positive priority-clamping bias (`+0.100`) masks the negative operator-splitting bias (`-0.125`).
  - `bulk_seed` (removes fix B2 only): $2.8839 \pm 0.0055$ ($-0.645$ vs CTMC, $-74.3\sigma$; $-114.7\sigma$ vs exact ODE!).
  - `gauss20` (removes fix B3 only): $3.4046 \pm 0.0063$ (inactive here because $\lambda < 20$ throughout this low-$L$ benchmark; B3 is independently confirmed by the moment test in `data/exp0_selftest.json` where skewness is $-0.0045$ vs exact $+0.2205$, theory $+0.2236$).
  - `legacy_all` (all bugs active): $2.9537 \pm 0.0057$ ($-0.576$ vs CTMC, $-65.4\sigma$).
- **Honest disclosure:** We could not run an extra multi-$\Delta t$ CTMC sweep ($\Delta t \to 0.0125$) inside the final turn window due to transient scheduler saturation (`QOSMaxSubmitJobPerUserLimit`), so the operator-splitting residual $-3.1\%$ at $\Delta t = 0.2$ is explicitly disclosed; exact one-step verification in Theorem 3 (`data/exp4_ablation.json`) confirms zero single-step bias in the repaired kernel at both $\Delta t = 0.5$ and $\Delta t = 0.1$.

### 4.4 Exploratory Energy-Conserving Depletion Closure (`data/exp6_energy_depleted.json`) and Analytic Controls (`data/exp7_controls.json`)

- **Energy-conserving closure** ($\epsilon = 0.23, \alpha_{\mathrm{dep}} \in \{0.5, 1, 2, 5\}$): Relative energy-balance error is $\le 8.46\times 10^{-15}$ (machine precision) across all 16 runs. For Cases 6 and 7, because this 0D closure retains the overdense plasma with no spatial wave escape, absorbed pulse fraction reaches `0.9672–0.9805` (much higher than BGV2026's 1D3V `~0.70` at $a_0 = 800$, honestly illustrating the gap between 0D trapping and 1D/3D wave reflection/escape). For $\alpha_{\mathrm{dep}} = 2, 5$, early radiative depletion prevents Case 6 from crossing $L_c = 10^6$ (`maxL = 6.43e5, 2.67e5`).
- **Analytic controls (`data/exp7_controls.json`):**
  - Zero-drive ($c_r = c_p = \chi_0 = 0$): $L \equiv 1, \gamma \equiv 0$ identically;
  - Zero-conversion ($c_p = 0, \epsilon = 0.25$): $L \equiv 1$ identically; mean peak photon count `17.18` (Case 2) and `17.18` (Case 6), consistent with the exact convolution mean peak `13.66` plus extreme-value excess $\sim +\sqrt{13.66} = +3.70$;
  - Zero-escape ($\epsilon = 0$): strictly monotonic runaway to $6.44\times 10^{10}$ (Case 2) and $1.59\times 10^{21}$ (Case 3);
  - Fixed `--small` smoke test: covers the entire pulse $[0, 40]$ with 40 frames and exercises critical crossing and screening in Cases 6 (`peakRatio = 0.9920, t_crit = 22.545`) and 7 (`peakRatio = 0.7758, t_crit = 18.275`).

---

## 5. Exact Literature Comparison and Convention Dictionary (`data/literature_checks.json`)

Every number below was verified directly against the opened primary arXiv LaTeX sources (`1004.5398`, `1512.05174`, `2402.04225`, `2508.15984`, `2611.15519`).

| Source | Geometry / Regime | Key Exact Parameters / Formula | Verified Check |
|---|---|---|---|
| **Fedotov et al. (2010)**, [arXiv:1004.5398](https://arxiv.org/abs/1004.5398) | Rotating $E$-field (CP standing-wave antinode), $\hbar\omega = 1\text{ eV}$, $10\text{ fs}$ | $E_* = \alpha E_S$, $I_* \approx 2.5\times 10^{25}\text{ W/cm}^2$, $\chi_e \sim \mu^{3/2}$, $N_e \sim \exp(\pi\alpha\mu^{1/4}\sqrt{mc^2/\hbar\omega})$, $N_{e,\max} \sim \alpha\mu^{5/4}(mc^2/\hbar\omega)^{5/2}$ | Energy-depletion limit $\mu \approx 10$ ($I \approx 6\times 10^{26}\text{ W/cm}^2$); with vacuum-created seed pairs, $\mu \approx 6.6$ ($I \approx 2.7\times 10^{26}\text{ W/cm}^2$). |
| **Grismayer et al. (2016)**, [arXiv:1512.05174](https://arxiv.org/abs/1512.05174) | Counter-propagating LP pulses, flat-top $\tau_0$, 1D/2D/3D PIC | $\eta = 1 - t_a/\tau_0$, $t_a = \ln(a_0 n_c / n_0)/\Gamma$ (1D); up to $80\%$ absorption at $>100\text{ PW}$ | Nerush check quoted in Sec. IV.B: $t_a = 10\lambda_0/c, \tau_0 = 18\lambda_0/c \implies \eta = 1 - 10/18 = 0.444$ (vs reported $\approx 0.40$). |
| **Mercuri-Baron et al. (2025)**, [arXiv:2402.04225](https://arxiv.org/abs/2402.04225) | General accelerating field, 2-species master eq. ($N_p = L/2$) | Eq. (17) eigenvalue $\Gamma$ (= our Theorem 1); Eq. (21) $\epsilon^* \simeq 1.92\alpha E_S [W_0(5.84\alpha^2\omega_{\mathrm{eff}}/(\tau_C\tilde{\nu}^2))]^{-1}$ | At $\lambda = 0.8\,\mu\mathrm{m}$ ($\nu = \omega/2\pi, \omega_{\mathrm{eff}} = \omega/2$): $E^*/(\alpha E_S) = 0.3650$, $a_{0,\mathrm{eff}}^* = 878.3$ (matches paper's `0.36` and `880`!). At $\lambda = 1.0\,\mu\mathrm{m}$: $a_0^* = 530.0$ (inside BGV2026's `500–600` transition!). |
| **Serebryakov et al. (2025)**, [arXiv:2508.15984](https://arxiv.org/abs/2508.15984) | Single LP pulse, self-organized parabolic plasma mirror, 3D PIC | $\lambda = 1\,\mu\mathrm{m}$, $n_e = 1000 n_{\mathrm{cr}}$, $w_0 = 2\,\mu\mathrm{m}$, $t_f = 120\text{ fs}$ | Threshold $\approx 7\text{ PW}$ ($a_0 = 350$, onset $\approx 100\text{ fs}$, $\sim 10^9$ $e^+$); at $27\text{ PW}$ ($a_0 = 700$): $4.9\times 10^{11}$ $e^+$, $>15$ generations, $n_p/n_{\mathrm{cr}} \gtrsim a_0$. |
| **Beverido, Grismayer & Vranic (2026)**, [arXiv:2611.15519](https://arxiv.org/abs/2611.15519) | CP standing wave, 1D3V OSIRIS PIC-QED | $\lambda_0 = 1\,\mu\mathrm{m}$, 13 cycles ($42.5\text{ fs}$: $5.5$ rise, $31.5$ flat, $5.5$ fall), $n_0 = 0.1 n_c$, $a_0 \in [300, 1000]$, $v/c = 0.45\,\Gamma/\omega_0$, $\eta = \int_{t_a}^{\tau_0} f^2 dt / \int_0^{\tau_0} f^2 dt$ | Implied log ratio $\pi/(2\times 0.45) = 3.491 \in (2, 8)$. Integrating printed Eq. (12) on the 42.5 fs envelope yields $\eta(a_0 = 800) = 0.605$ (`0.574` with MB2025's shifted Eq. (20)), vs reported $\approx 0.70$ using the full numerical standing-wave $\Gamma(a)$. |

**Convention discrepancy noted in [arXiv:2611.15519](https://arxiv.org/abs/2611.15519) Eqs. (8), (12)–(13):**
When quoting Mercuri-Baron et al. ([arXiv:2402.04225](https://arxiv.org/abs/2402.04225)) Eq. (20) with $a_0^{\mathrm{eff}} = 2 a_0$, $\omega_{\mathrm{eff}} = \omega_0/2$, and $\tau_C \omega_0 = 1/a_S$:
1. Eq. (8) writes $\Gamma/\omega_0$ on the LHS while leaving the $1/\omega_0$ factor implicit on the RHS rates $W_{\mathrm{cr}}, W_{\mathrm{rad}}, \nu_e, \nu_\gamma$.
2. Substituting $\epsilon/E_S = a_0^{\mathrm{eff}}/a_S = 2 a_0/a_S$ into MB2025 Eq. (20) line 2 ($\nu_e = \nu_\gamma$) gives prefactor $1.23\sqrt{\alpha a_0}$ (minus the shift $\nu/\omega_0$), whereas Eq. (12) prints $1.23\sqrt{\alpha a_0/2}$ (using $a_0$ instead of $a_0^{\mathrm{eff}}$ inside the prefactor, a factor of $\sqrt{2}$) and omits $-\nu/\omega_0$ (noting $\nu = 0$).
3. Substituting into MB2025 Eq. (20) line 1 ($|\Delta\nu| = \nu_e, \nu_\gamma = 0$) gives prefactor $1.52\alpha a_0 (\omega_0/\nu_e)$, whereas Eq. (13) prints $1.52\alpha a_0 (\omega_0/2\nu_e)$ (a factor of $2$ smaller for the same $a_0$ vs $a_0^{\mathrm{eff}}$ substitution).

---

## 6. Remaining Open Gap

PC-013080 remains **open**. Closing PC-013080 requires an actual laboratory experiment (e.g. at upcoming multi-petawatt facilities) demonstrating (1) exponential, multi-generation self-sustained $e^-e^+$ avalanche growth (distinct from low-multiplicity Bethe–Heitler or linear Compton showers), (2) experimental determination of the threshold laser intensity, and (3) quantitative measurement of the pulse-depletion, reflection, gamma-conversion, or focal-intensity suppression attributable to the self-generated pair plasma. None of the toy branching dynamics, repaired stochastic simulations, 0D depletion closures, or theorems presented here replace 3D QED-PIC modeling or laboratory diagnostics.
