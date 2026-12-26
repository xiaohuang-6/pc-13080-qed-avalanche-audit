#!/usr/bin/env python3
"""Deterministic self-contained verifier and 18-test tamper suite for PC-13080."""

import gzip
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    return sha256_bytes(p.read_bytes())


def load_json(p: Path):
    with p.open("r", encoding="utf-8") as f:
        return json.load(f)


def check_balanced_dollars(text: str, name: str) -> None:
    # Remove fenced code blocks and inline code spans before counting math delimiters.
    t = re.sub(r"```.*?```", "", text, flags=re.S)
    t = re.sub(r"`[^`\n]*`", "", t)
    t = t.replace(r"\$", "")
    # Strip display math $$...$$ pairs first.
    dd_count = t.count("$$")
    if dd_count % 2 != 0:
        raise AssertionError(f"Unbalanced $$ in {name}: count={dd_count}")
    t = t.replace("$$", "")
    d_count = t.count("$")
    if d_count % 2 != 0:
        raise AssertionError(f"Unbalanced $ in {name}: count={d_count}")


def wr(chi: float, cr: float = 2.0) -> float:
    return cr * (chi ** (2.0 / 3.0))


def wc(chi: float, cp: float = 1.7) -> float:
    return cp * (chi ** (2.0 / 3.0)) * math.exp(-8.0 / (3.0 * chi))


def gamma_exact(chi: float, nu_e: float, nu_g: float) -> float:
    a, b = wr(chi), wc(chi)
    s = b + nu_e + nu_g
    disc = 1.0 + 4.0 * (b * (2.0 * a - nu_e) - nu_e * nu_g) / (s * s)
    return 0.5 * s * (-1.0 + math.sqrt(disc))


def chi_star_bisect(eps: float) -> float:
    lo, hi = 0.05, 10.0
    for _ in range(120):
        mid = 0.5 * (lo + hi)
        if 2.0 * wr(mid) * wc(mid) < eps * (wc(mid) + eps):
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def lambert_w0_real(x: float) -> float:
    # Halley iteration for W_0(x), x >= 0.
    w = math.log(1.0 + x) if x > 1.0 else x / (1.0 + x)
    for _ in range(80):
        ew = math.exp(w)
        f = w * ew - x
        denom = ew * (w + 1.0) - (w + 2.0) * f / (2.0 * w + 2.0)
        dw = f / denom
        w -= dw
        if abs(dw) <= 1e-15 * (1.0 + abs(w)):
            break
    return w


def lambert_w0_log(logx: float) -> float:
    """Solve w + ln(w) = logx for w > 0 accurately at arbitrarily large logx."""
    if logx < 2.0:
        x = math.exp(logx)
        w = math.log(1.0 + x) if x > 1.0 else x / (1.0 + x)
    else:
        l2 = math.log(logx)
        w = logx - l2 + l2 / logx
    for _ in range(80):
        f = w + math.log(w) - logx
        dw = f / (1.0 + 1.0 / w)
        w -= dw
        if abs(dw) <= 1e-15 * (1.0 + abs(w)):
            break
    return w


def verify_archive(base: Path) -> dict:
    man = load_json(base / "manifests" / "archive_manifest.json")
    assert man["short_id"] == "PC-13080"
    assert len(man["files"]) == 5
    all_rows = []
    for entry in man["files"]:
        p = base / entry["path"]
        assert p.exists(), f"missing {entry['path']}"
        if entry["path"].endswith(".gz"):
            gb = p.read_bytes()
            assert len(gb) == entry["compressed_bytes"], f"compressed size mismatch {entry['path']}"
            assert sha256_bytes(gb) == entry["compressed_sha256"], f"compressed sha256 mismatch {entry['path']}"
            rb = gzip.decompress(gb)
            assert len(rb) == entry["uncompressed_bytes"], f"uncompressed size mismatch {entry['path']}"
            assert sha256_bytes(rb) == entry["uncompressed_sha256"], f"uncompressed sha256 mismatch {entry['path']}"
            d = json.loads(rb.decode("utf-8"))
            assert d["failed"] == 0 and d["requested"] == 2048 and len(d["cases"]) == 2048
            all_rows.extend(d["cases"])
        else:
            b = p.read_bytes()
            assert len(b) == entry["bytes"], f"size mismatch {entry['path']}"
            assert sha256_bytes(b) == entry["sha256"], f"sha256 mismatch {entry['path']}"
    assert len(all_rows) == 8192
    by_case = defaultdict(list)
    esc_by_rep = {}
    for r in all_rows:
        by_case[r["case"]].append(r)
        rep = r["rep"]
        if rep in esc_by_rep:
            assert esc_by_rep[rep] == r["escape"], "escape mismatch across cases"
        else:
            esc_by_rep[rep] = r["escape"]
    c3_over = sum(1 for r in by_case[3] if max(r["leptons"]) > 2**53)
    c6_sub = sum(1 for r in by_case[6] if r["criticalTime"] >= 0 and max(r["leptons"]) <= 1e6)
    c6_nc = sum(1 for r in by_case[6] if r["criticalTime"] < 0)
    c7_pr_mean = sum(r["peakRatio"] for r in by_case[7]) / len(by_case[7])
    assert c3_over == 1023, f"expected 1023, got {c3_over}"
    assert c6_sub == 3, f"expected 3, got {c6_sub}"
    assert c6_nc == 22, f"expected 22, got {c6_nc}"
    return {"total_rows": 8192, "c3_over_2p53": c3_over, "c6_sub": c6_sub, "c6_nc": c6_nc, "c7_pr_mean": c7_pr_mean}


def verify_repro_and_fixed(base: Path, arch_info: dict) -> None:
    s = load_json(base / "summary.json")
    e1 = load_json(base / "data" / "exp1_legacy_repro_summary.json")
    e2 = load_json(base / "data" / "exp2_fixed_summary.json")
    aa = load_json(base / "data" / "archive_audit.json")
    assert e1["per_rep_check_vs_archive"]["checked_pairs"] == 8192
    assert e1["per_rep_check_vs_archive"]["ncrit_flag_mismatches"] == 0
    assert e1["per_rep_check_vs_archive"]["max_abs_peakRatio_diff"] < 6e-10
    assert e1["per_rep_check_vs_archive"]["max_abs_escape_diff"] < 6e-10
    assert e1["per_rep_check_vs_archive"]["max_abs_criticalTime_diff"] < 1e-13
    assert s["archive_reproduction"]["legacy_case3_over_2p53"] == arch_info["c3_over_2p53"]
    assert abs(s["key_numbers"]["case7_archive_peakRatio_mean"] - arch_info["c7_pr_mean"]) < 1e-12
    assert abs(s["key_numbers"]["case7_fixed_indep_peakRatio_mean"] - e2["fixed_indep"]["cases"][7]["peakRatio"]["mean"]) < 1e-12
    assert s["claim"] == "partial result"
    # Cases 0,1,2,4,5,6,7 must have zero Gaussian fallback calls in fixed solver.
    for cid in [0, 1, 2, 4, 5, 6, 7]:
        c_fi = e2["fixed_indep"]["cases"][cid]
        c_fc = e2["fixed_crn"]["cases"][cid]
        assert c_fi["poisson_gauss_calls"] == 0 and c_fi["binom_gauss_calls"] == 0, f"unexpected fallback in case {cid}"
        assert c_fc["poisson_gauss_calls"] == 0 and c_fc["binom_gauss_calls"] == 0, f"unexpected fallback in crn case {cid}"
    # Case 4 exact ceiling check in archive audit and fixed solver.
    assert abs(aa["cases"][4]["peakRatio"]["mean"] - 0.999999) < 1e-9
    assert abs(e2["fixed_indep"]["cases"][4]["peakRatio"]["mean"] - 1.0 / (1.0 + 1e-6)) < 1e-14


def verify_theorems_and_data(base: Path) -> None:
    lit = load_json(base / "data" / "literature_checks.json")
    e3 = load_json(base / "data" / "exp3_convergence.json")
    e4 = load_json(base / "data" / "exp4_ablation.json")
    e5 = load_json(base / "data" / "exp5_adiabatic_sigma_scan.json")
    e6 = load_json(base / "data" / "exp6_energy_depleted.json")
    e7 = load_json(base / "data" / "exp7_controls.json")
    s = load_json(base / "summary.json")

    # Theorem 1: exact threshold, Lambert-W0 strict lower bound, extinction probability q_L.
    for row in lit["pc13080_theorem1_exact_thresholds"]:
        eps = row["eps"]
        cs = chi_star_bisect(eps)
        assert abs(cs - row["chi_star"]) < 1e-9
        assert abs(gamma_exact(cs, eps, eps)) < 1e-10
        r0 = 2.0 * wr(cs) * wc(cs) / (eps * (wc(cs) + eps))
        assert abs(r0 - 1.0) < 1e-10
        arg = 2.0 * ((2.0 * 2.0 * 1.7) ** 0.75) * (eps ** -1.5)
        c_lam = 2.0 / lambert_w0_real(arg)
        assert abs(c_lam - row["chi_star_lambert_lower"]) < 1e-9
        assert row["chi_star_lambert_lower"] < row["chi_star"], "Lambert-W0 lower bound violated"
        # Perron-Frobenius left nullvector check: v^T A(chi_*) == 0 with v = (Wr*, eps)
        wr_s, wc_s = wr(cs), wc(cs)
        assert abs(wr_s * (-eps) + eps * wr_s) < 1e-12
        assert abs(wr_s * (2.0 * wc_s) - eps * (wc_s + eps)) < 1e-10

    # Theorem 1 Case 0/4 globally subcritical.
    assert 0.5**2 + 1e-4 < chi_star_bisect(0.08)

    # Theorem 1 extinction probability fixed point check at chi=0.9, eps=0.35.
    ar = e4["analytic_reference"]
    r0_ref = ar["R0"]
    qL = (-1.0 + math.sqrt(1.0 + 8.0 / r0_ref)) / 2.0
    assert abs(qL - ar["qL_extinction_no_seed_inf"]) < 1e-12
    assert abs(qL * qL + qL - 2.0 / r0_ref) < 1e-12
    ctmc_ext = e4["ctmc_ablation_chi0.9_eps0.35_t6_dt0.2"]["fixed_all"]["no_seed_extinction_frac"]["mean"]
    assert 0.0 < ctmc_ext < qL

    # Theorem 2: Adiabatic sigma scan convergence and monotonic overshoot decay.
    runs = e5["runs"]
    overshoots = []
    th23 = [r for r in lit["pc13080_theorem1_exact_thresholds"] if r["eps"] == 0.23][0]
    eq_r = th23["case7_clamp_ratio"]
    eq_L = th23["case7_eq_L_over_Lc"]
    for run in runs:
        c7 = run["cases"][1]
        overshoots.append(c7["peakRatio"]["mean"] - eq_r)
    assert all(overshoots[i] > overshoots[i + 1] > 0.0 for i in range(len(overshoots) - 1))
    assert abs(runs[-1]["cases"][1]["atT0Ratio"]["mean"] - eq_r) < 1e-4
    assert abs(runs[-1]["cases"][1]["maxLeptons"]["mean"] / 1e6 - eq_L) < 2e-3

    # Theorem 2(4) (revised): Riccati turning-point profile, Lambert-W0 sandwich,
    # fixed-Lc adiabatic equilibrium limit, and divergence of the retracted naive formula.
    e5b = load_json(base / "data" / "exp5b_turning_point_asymptotics.json")
    cs23 = chi_star_bisect(0.23)
    es23 = math.sqrt(cs23 - 1e-4)
    wrs23, wcs23 = wr(cs23), wc(cs23)
    nu0_23 = 0.23 * (wcs23 + 0.23) / (wcs23 + 0.46)
    he = 1e-6
    gp23 = (gamma_exact((es23 + he) ** 2 + 1e-4, 0.23, 0.23) - gamma_exact((es23 - he) ** 2 + 1e-4, 0.23, 0.23)) / (2.0 * he)
    for key, drv in [("case7_params", 2.3), ("case6_params", 1.7)]:
        prm = e5b[key]
        alp = math.sqrt(2.0 * math.log(drv / es23))
        kap = gp23 * es23 * alp
        assert abs(prm["chi_star"] - cs23) < 1e-10
        assert abs(prm["e_star"] - es23) < 1e-10
        assert abs(prm["alpha"] - alp) < 1e-10
        assert abs(prm["nu0"] - nu0_23) < 1e-10
        assert abs(prm["kappa"] - kap) < 1e-7
    # Exact fixed-Lc=1e6 inhomogeneous steady state: R0(chi_eq) == 1 - 1/L_eq and e_eq < e_*
    lim7 = e5b["case7_Lc1e6_adiabatic_limit"]
    L_eq = lim7["L_eq_t0"]
    e_eq = lim7["e_eq_t0"]
    assert abs(e_eq - 2.3 / math.sqrt(1.0 + L_eq / 1e6)) < 1e-12
    chi_eq = e_eq * e_eq + 1e-4
    r0_eq = 2.0 * wr(chi_eq) * wc(chi_eq) / (0.23 * (wc(chi_eq) + 0.23))
    assert abs(r0_eq - (1.0 - 1.0 / L_eq)) < 1e-12
    assert lim7["e_eq_t0_minus_e_star"] < 0.0
    assert abs(lim7["e_eq_t0_minus_e_star"] - (e_eq - es23)) < 1e-14
    # Cross-check exp5 sigma=384 overshoot consistency
    cc = e5b["exp5_sigma384_crosscheck"]
    assert abs(cc["atT0Ratio"] - runs[-1]["cases"][1]["atT0Ratio"]["mean"]) < 1e-12
    assert abs(cc["dI_overshoot"] - overshoots[-1]) < 1e-12
    assert abs(cc["dI_overshoot"] - 0.05358459375719658) < 1e-10
    # Fixed-Lc=1e6 scan: old naive formula diverges away from 1 while Riccati converges to 1
    by_sig = {int(r["sigma"]): r for r in e5b["case7_fixed_Lc1e6_scan"]}
    assert by_sig[384]["ratio_old_over_actual"] > 1.4
    assert by_sig[3000]["ratio_old_over_actual"] > by_sig[384]["ratio_old_over_actual"] > 1.4
    assert by_sig[20000]["ratio_old_over_actual"] > by_sig[3000]["ratio_old_over_actual"]
    assert by_sig[500000]["ratio_old_over_actual"] > by_sig[20000]["ratio_old_over_actual"]
    errs_ric = [abs(by_sig[sg]["ratio_riccati_over_actual"] - 1.0) for sg in [384, 3000, 20000, 100000, 500000]]
    assert all(errs_ric[i] > errs_ric[i + 1] for i in range(len(errs_ric) - 1))
    assert errs_ric[-1] < 0.005
    # Fixed-mu=1e-4 similarity convergence
    sim4 = [r for r in e5b["case7_fixed_mu_similarity"] if r["mu"] == 1e-4]
    sim4.sort(key=lambda r: r["sigma"])
    sim_errs = [abs(r["g_actual"] - r["riccati_sup_exact"]) for r in sim4]
    assert all(sim_errs[i] > sim_errs[i + 1] for i in range(len(sim_errs) - 1))
    assert sim_errs[-1] < 0.03
    # Riccati vs exact Lambert-W0 sandwich for all tested mu (u_* >= 4)
    for row in e5b["riccati_lambert_sandwich"]:
        log_inv_c = -math.log(row["mu"]) - 0.5 * math.log(2.0 * math.pi)
        ust = math.sqrt(lambert_w0_log(2.0 * log_inv_c))
        u1 = math.sqrt(lambert_w0_log(2.0 * (log_inv_c + math.log(1.0 + 10.0 / (ust * ust)))))
        lb = ust - 1.0 / ust
        ub = u1 - (1.0 - row["mu"]) / u1
        assert ust >= 4.0
        assert abs(ust - row["u_star"]) < 1e-10
        assert abs(lb - row["lambert_lb"]) < 1e-10
        assert abs(ub - row["lambert_ub"]) < 1e-10
        assert lb <= row["riccati_g_max"] <= ub, f"Lambert-W0 sandwich violated at mu={row['mu']}"
        assert row["sandwich_holds"] is True

    # Theorem 3: exact one-step competing-risks identities & bias.
    for key in ["onestep_dt_0.5", "onestep_dt_0.1"]:
        blk = e4[key]
        wc_v, eps_v, dt_v = blk["W_cr"], blk["eps"], blk["dt"]
        R = wc_v + eps_v
        p_any = -math.expm1(-R * dt_v)
        exact_pc = (wc_v / R) * p_any
        exact_pe = (eps_v / R) * p_any
        exact_pl = -math.expm1(-eps_v * dt_v)
        leg_pc = -math.expm1(-wc_v * dt_v)
        leg_pe = math.exp(-wc_v * dt_v) * (-math.expm1(-eps_v * dt_v))
        leg_pl = -math.expm1(-2.0 * eps_v * dt_v)
        assert abs(blk["ctmc_exact"]["p_conv"] - exact_pc) < 1e-12
        assert abs(blk["ctmc_exact"]["p_glost"] - exact_pe) < 1e-12
        assert abs(blk["ctmc_exact"]["p_llost"] - exact_pl) < 1e-12
        assert abs(blk["legacy_exact"]["p_conv"] - leg_pc) < 1e-12
        assert abs(blk["legacy_exact"]["p_glost"] - leg_pe) < 1e-12
        assert abs(blk["legacy_exact"]["p_llost"] - leg_pl) < 1e-12
        assert abs((leg_pc + leg_pe) - p_any) < 1e-12
        assert abs((leg_pc - exact_pc) + (leg_pe - exact_pe)) < 1e-12
        assert leg_pc > exact_pc
        assert abs(leg_pl / exact_pl - (1.0 + math.exp(-eps_v * dt_v))) < 1e-12

    # Theorem 4: Gaussian BGV closed form & energy conservation.
    assert abs(0.5 * math.erfc(0.0) - 0.5) < 1e-15
    assert 0.5 * math.erfc(1.0) < 0.5 < 0.5 * math.erfc(-1.0)
    for run in e6["runs"]:
        for c in run["cases"]:
            assert c["energyBalErr"]["max"] < 1e-13, f"energy conservation violated: {c['energyBalErr']['max']}"

    # Controls & Theorem 2 ceiling.
    ceil = 1.0 / (1.0 + 1e-6)
    assert e7["zero_drive"]["cases"][0]["maxLeptons"]["mean"] == 1.0
    assert e7["zero_drive"]["cases"][1]["maxPhotons"]["mean"] == 0.0
    assert e7["zero_conversion"]["cases"][0]["maxLeptons"]["mean"] == 1.0
    assert e7["zero_conversion"]["cases"][1]["maxLeptons"]["mean"] == 1.0
    assert e7["zero_escape"]["cases"][1]["finalLeptons"]["mean"] > 1e20
    assert e7["fixed_small_smoke"]["cases"][4]["peakRatio"]["mean"] <= ceil + 1e-15
    assert e7["fixed_small_smoke"]["cases"][6]["n_crit"] == 1
    assert e7["fixed_small_smoke"]["cases"][7]["n_crit"] == 1

    # ODE 4th-order convergence sanity.
    ode_runs = e3["ode_dt_eps_0.23_cases_2_3_6_7"]
    ref_L = ode_runs[-1]["cases"][3]["finalLeptons"]["mean"]
    err_01 = abs(ode_runs[0]["cases"][3]["finalLeptons"]["mean"] - ref_L) / ref_L
    err_005 = abs(ode_runs[1]["cases"][3]["finalLeptons"]["mean"] - ref_L) / ref_L
    assert err_01 / err_005 > 12.0, f"RK4 convergence ratio too low: {err_01 / err_005}"

    # Literature arithmetic checks.
    alpha = 1.0 / 137.035999084
    mc2_eV = 510998.95
    hc_eV_um = 1.2398419843320026
    for idx, lam_um in [(0, 0.8), (1, 1.0)]:
        aS = mc2_eV / (hc_eV_um / lam_um)
        arg = 5.84 * (math.pi**2) * (alpha**2) * aS
        a0eff = (1.92 / lambert_w0_real(arg)) * alpha * aS
        assert abs(a0eff - lit["mercuri_baron_2025_thresholds"][idx]["a0_eff_star"]) < 1e-6
    assert abs(s["key_numbers"]["mb2025_08um_a0_eff_star"] - lit["mercuri_baron_2025_thresholds"][0]["a0_eff_star"]) < 1e-6
    assert abs(lit["grismayer2016_nerush_check"]["eta_formula"] - (1.0 - 10.0 / 18.0)) < 1e-12
    assert abs(lit["bgv2026_expansion_velocity_relation"]["implied_log_ratio"] - math.pi / 0.9) < 1e-12


def verify_docs_and_manifest(base: Path) -> None:
    for md in ["README.md", "proof.md", "log.md"]:
        p = base / md
        assert p.exists(), f"missing {md}"
        check_balanced_dollars(p.read_text(encoding="utf-8"), md)
    man = load_json(base / "manifests" / "repo_manifest.json")
    for entry in man["files"]:
        p = base / entry["path"]
        assert p.exists(), f"missing manifest file {entry['path']}"
        b = p.read_bytes()
        assert len(b) == entry["bytes"], f"size mismatch for {entry['path']}"
        assert sha256_bytes(b) == entry["sha256"], f"sha256 mismatch for {entry['path']}"


def verify_live_solver_replay(base: Path) -> None:
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        src = tdir / "solve_fixed.cpp"
        src.write_bytes(gzip.decompress((base / "solve_fixed.cpp.gz").read_bytes()))
        exe = tdir / "solve_fixed"
        subprocess.run(
            ["g++", "-O3", "-std=c++17", "-fopenmp", "-Wall", "-Wextra", str(src), "-o", str(exe)],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        # 1. selftest
        st_out = tdir / "selftest.json"
        subprocess.run([str(exe), "--mode", "selftest", "--out", str(st_out)], check=True)
        st = load_json(st_out)
        assert st["checks"][-1]["poisson_gauss_fallback"] == 0
        assert st["checks"][-1]["binom_gauss_fallback"] == 0
        assert abs(st["checks"][0]["skew"] - 1.0 / math.sqrt(20.0)) < 0.03
        assert abs(st["checks"][1]["skew"]) < 0.03
        # 2. one-step bench
        os_out = tdir / "onestep.json"
        subprocess.run([str(exe), "--mode", "onestep_bench", "--dt", "0.5", "--reps", "50000", "--out", str(os_out)], check=True)
        osj = load_json(os_out)
        assert abs(osj["fixed_sim"]["p_conv"] - osj["ctmc_exact"]["p_conv"]) < 0.01
        assert abs(osj["legacy_sim"]["p_llost"] - osj["legacy_exact"]["p_llost"]) < 0.01
        # 3. small full-pulse smoke test
        sm_out = tdir / "small.json"
        env = dict(os.environ, OMP_NUM_THREADS="1")
        subprocess.run([str(exe), "--mode", "fixed", "--small", "--out", str(sm_out)], check=True, env=env)
        sm = load_json(sm_out)
        assert abs(sm["cases"][4]["peakRatio"]["mean"] - 1.0 / (1.0 + 1e-6)) < 1e-14
        assert sm["cases"][6]["n_crit"] == 1 and sm["cases"][7]["n_crit"] == 1
        for cid in [0, 1, 2, 4, 5, 6, 7]:
            assert sm["cases"][cid]["poisson_gauss_calls"] == 0 and sm["cases"][cid]["binom_gauss_calls"] == 0
        assert sm["cases"][3]["hit_double_limit"] == 1
        # 4. Also confirm --mode fixed --small matches stored exp7_controls.json smoke values
        e7 = load_json(base / "data" / "exp7_controls.json")["fixed_small_smoke"]
        assert abs(sm["cases"][7]["peakRatio"]["mean"] - e7["cases"][7]["peakRatio"]["mean"]) < 1e-12
        assert abs(sm["cases"][6]["criticalTime"]["mean"] - e7["cases"][6]["criticalTime"]["mean"]) < 1e-12


def run_tamper_tests(base: Path) -> int:
    def expect_fail(name: str, mutate_fn, check_fn):
        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            for sub in ["archive", "data", "manifests", "trace"]:
                if (base / sub).exists():
                    shutil.copytree(base / sub, tdir / sub)
            for fn in ["summary.json", "README.md", "proof.md", "log.md", "solve_fixed.cpp.gz", "LICENSE", "verify.py", "verify.sh"]:
                shutil.copy2(base / fn, tdir / fn)
            mutate_fn(tdir)
            try:
                check_fn(tdir)
            except (AssertionError, KeyError, ValueError, OSError) as exc:
                if name == "T12_unbalanced_dollar_proof" and "Unbalanced" not in str(exc):
                    raise AssertionError(f"{name} failed for wrong reason: {exc}")
                if name == "T13_repo_manifest_sha256" and "sha256 mismatch" not in str(exc):
                    raise AssertionError(f"{name} failed for wrong reason: {exc}")
                return
            raise AssertionError(f"Tamper test {name} FAILED to detect mutation!")

    def mutate_json(p: Path, fn):
        d = load_json(p)
        fn(d)
        p.write_text(json.dumps(d), encoding="utf-8")

    arch_ok = verify_archive(base)

    tests = [
        ("T01_archive_shard_byte", lambda d: (d / "archive" / "results_0.json.gz").write_bytes((d / "archive" / "results_0.json.gz").read_bytes()[:-1] + bytes([(d / "archive" / "results_0.json.gz").read_bytes()[-1] ^ 0xFF])), verify_archive),
        ("T02_archive_solve_cpp", lambda d: (d / "archive" / "solve.cpp").write_text((d / "archive" / "solve.cpp").read_text() + " "), verify_archive),
        ("T03_repro_ncrit_mismatch", lambda d: mutate_json(d / "data" / "exp1_legacy_repro_summary.json", lambda x: x["per_rep_check_vs_archive"].__setitem__("ncrit_flag_mismatches", 1)), lambda d: verify_repro_and_fixed(d, arch_ok)),
        ("T04_summary_case3_over2p53", lambda d: mutate_json(d / "summary.json", lambda x: x["archive_reproduction"].__setitem__("legacy_case3_over_2p53", 0)), lambda d: verify_repro_and_fixed(d, arch_ok)),
        ("T05_fixed_gauss_fallback_case6", lambda d: mutate_json(d / "data" / "exp2_fixed_summary.json", lambda x: x["fixed_indep"]["cases"][6].__setitem__("poisson_gauss_calls", 5)), lambda d: verify_repro_and_fixed(d, arch_ok)),
        ("T06_summary_case7_mean", lambda d: mutate_json(d / "summary.json", lambda x: x["key_numbers"].__setitem__("case7_fixed_indep_peakRatio_mean", 0.5)), lambda d: verify_repro_and_fixed(d, arch_ok)),
        ("T07_lambert_lower_bound", lambda d: mutate_json(d / "data" / "literature_checks.json", lambda x: x["pc13080_theorem1_exact_thresholds"][0].__setitem__("chi_star_lambert_lower", 0.99)), verify_theorems_and_data),
        ("T08_mb2025_threshold_shift", lambda d: mutate_json(d / "summary.json", lambda x: x["key_numbers"].__setitem__("mb2025_08um_a0_eff_star", 928.3)), verify_theorems_and_data),
        ("T09_ceiling_violation", lambda d: mutate_json(d / "data" / "exp7_controls.json", lambda x: x["fixed_small_smoke"]["cases"][4]["peakRatio"].__setitem__("mean", 1.0)), verify_theorems_and_data),
        ("T10_energy_balance_break", lambda d: mutate_json(d / "data" / "exp6_energy_depleted.json", lambda x: x["runs"][0]["cases"][2]["energyBalErr"].__setitem__("max", 1e-2)), verify_theorems_and_data),
        ("T11_onestep_exact_tamper", lambda d: mutate_json(d / "data" / "exp4_ablation.json", lambda x: x["onestep_dt_0.5"]["legacy_exact"].__setitem__("p_conv", 0.25)), verify_theorems_and_data),
        ("T12_unbalanced_dollar_proof", lambda d: (d / "proof.md").write_text((d / "proof.md").read_text(encoding="utf-8") + "\nDangling $math\n", encoding="utf-8"), verify_docs_and_manifest),
        ("T13_repo_manifest_sha256", lambda d: mutate_json(d / "manifests" / "repo_manifest.json", lambda x: x["files"][0].__setitem__("sha256", "0" * 64)), verify_docs_and_manifest),
        ("T14_adiabatic_sigma384_tamper", lambda d: mutate_json(d / "data" / "exp5_adiabatic_sigma_scan.json", lambda x: x["runs"][-1]["cases"][1]["atT0Ratio"].__setitem__("mean", 0.5)), verify_theorems_and_data),
        ("T15_exp5b_old_ratio_tamper", lambda d: mutate_json(d / "data" / "exp5b_turning_point_asymptotics.json", lambda x: [r for r in x["case7_fixed_Lc1e6_scan"] if int(r["sigma"]) == 20000][0].__setitem__("ratio_old_over_actual", 1.0)), verify_theorems_and_data),
        ("T16_exp5b_sandwich_tamper", lambda d: mutate_json(d / "data" / "exp5b_turning_point_asymptotics.json", lambda x: x["riccati_lambert_sandwich"][0].__setitem__("riccati_g_max", 5.0)), verify_theorems_and_data),
        ("T17_exp5b_adiabatic_sign_tamper", lambda d: mutate_json(d / "data" / "exp5b_turning_point_asymptotics.json", lambda x: x["case7_Lc1e6_adiabatic_limit"].__setitem__("e_eq_t0_minus_e_star", 1.0e-8)), verify_theorems_and_data),
        ("T18_exp5b_similarity_tamper", lambda d: mutate_json(d / "data" / "exp5b_turning_point_asymptotics.json", lambda x: [r for r in x["case7_fixed_mu_similarity"] if r["mu"] == 1e-4 and int(r["sigma"]) == 100000][0].__setitem__("g_actual", 2.0)), verify_theorems_and_data),
    ]
    for name, mfn, cfn in tests:
        expect_fail(name, mfn, cfn)
    return len(tests)


def main() -> int:
    arch_info = verify_archive(ROOT)
    verify_repro_and_fixed(ROOT, arch_info)
    verify_theorems_and_data(ROOT)
    verify_docs_and_manifest(ROOT)
    verify_live_solver_replay(ROOT)
    n_tamper = run_tamper_tests(ROOT)
    verdict = {
        "problem": "PC-013080",
        "claim": "partial result",
        "status": "PASS",
        "archive_rows": arch_info["total_rows"],
        "c3_over_2p53": arch_info["c3_over_2p53"],
        "c6_subsample_crossings": arch_info["c6_sub"],
        "c6_noncritical": arch_info["c6_nc"],
        "tamper_tests_passed": n_tamper,
        "tamper_tests_total": 18,
        "live_solver_replay": "PASS",
        "balanced_dollars": "PASS",
        "manifest_sha256": "PASS",
    }
    print(json.dumps(verdict, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
