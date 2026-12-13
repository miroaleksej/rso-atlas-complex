from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from evaluation.turbulence_dns_closure_experiment import (
    MANIFEST_SCHEMA,
    DIM_LENGTH, DIM_VELOCITY, DIM_ACCELERATION,
    _sgs_residual,
    run_experiment, run_scale_invariant_extension,
)


def _snapshot(path: Path, amplitude: float, wave: float, n: int = 24) -> None:
    length = 2.0 * np.pi
    x = np.arange(n, dtype=float) * length / n
    X, Y, Z = np.meshgrid(x, x, x, indexing="ij")
    # Deliberately mix retained and filtered-out Fourier content so the exact
    # coarse-graining residual is non-zero in the adapter qualification test.
    u = amplitude * (np.sin(wave * X) + 0.35 * np.sin((wave + 5.0) * Y))
    v = amplitude * (np.cos(wave * Y) + 0.25 * np.sin((wave + 4.0) * Z))
    w = amplitude * 0.20 * np.cos((wave + 3.0) * X)
    np.savez_compressed(path, u=u, v=v, w=w, dx=length / n)


def test_sgs_residual_is_finite_and_nontrivial(tmp_path: Path) -> None:
    path = tmp_path / "one.npz"
    _snapshot(path, 1.0, 2.0)
    with np.load(path) as data:
        velocity = tuple(np.asarray(data[k], dtype=float) for k in ("u", "v", "w"))
        dx = float(data["dx"])
    filtered, residual, delta = _sgs_residual(velocity, (dx, dx, dx), 2)
    assert delta > 0
    assert all(arr.shape == velocity[0].shape for arr in filtered)
    assert all(np.all(np.isfinite(arr)) for arr in residual)
    assert max(float(np.max(np.abs(arr))) for arr in residual) > 1.0e-8


def test_dns_closure_harness_completes_without_auto_promotion(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    rows = []
    cases = [
        ("d1", "DISCOVERY", "REGIME-A", 1.0, 1.0),
        ("d2", "DISCOVERY", "REGIME-A", 0.8, 2.0),
        ("d3", "DISCOVERY", "REGIME-A", 1.2, 1.5),
        ("h1", "SEALED_HOLDOUT", "REGIME-B", 0.95, 2.5),
    ]
    for sid, role, regime, amp, wave in cases:
        path = data_dir / f"{sid}.npz"
        _snapshot(path, amp, wave)
        rows.append({
            "study_id": sid,
            "role": role,
            "regime_id": regime,
            "path": str(path),
            "subcube_offset": [0, 0, 0],
        })
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps({
        "schema": MANIFEST_SCHEMA,
        "filter_ratio": 2,
        "atlas_grid_points": 9,
        "datasets": rows,
    }), encoding="utf-8")

    report = run_experiment(
        manifest_path=manifest_path,
        components=("x",),
        fit_tolerance=0.25,
        rank_shell_budget=3,
        factor_depth_budget=2,
        axis_birth_trial_budget=512,
        run_null_control=False,
    )
    assert report["protocol_status"] == "PASS_PROTOCOL_INTEGRITY"
    assert report["protocol_passed"] == report["protocol_total"]
    assert report["freeze"]["regimes_disjoint"] is True
    assert report["components"][0]["summary"]["atlas_native"] is True
    assert report["components"][0]["summary"]["scientific_law_established"] is False
    assert report["claim_boundary"]["new_turbulence_law_claimed"] is False


def test_scale_representation_birth_is_discovery_only_and_dimension_balanced() -> None:
    from source.lawspace.mathematical_invention import ScaleInvariantRepresentationBirthOwner

    owner = ScaleInvariantRepresentationBirthOwner()
    shape = (5, 5, 5)
    base = np.ones(shape, dtype=float)
    studies = [
        {
            "study_id": "d1", "role": "DISCOVERY",
            "coordinate_order": ["r1", "r2", "r3"],
            "coordinates": {"r1": list(range(5)), "r2": list(range(5)), "r3": list(range(5))},
            "fields": {
                "g0": (2.0 * base).tolist(), "g1": (3.0 * base).tolist(), "g2": (4.0 * base).tolist(),
                "g3": (0.25 * base).tolist(), "q0": (999.0 * base).tolist(),
            },
        },
        {
            "study_id": "d2", "role": "DISCOVERY",
            "coordinate_order": ["r1", "r2", "r3"],
            "coordinates": {"r1": list(range(5)), "r2": list(range(5)), "r3": list(range(5))},
            "fields": {
                "g0": (4.0 * base).tolist(), "g1": (1.0 * base).tolist(), "g2": (2.0 * base).tolist(),
                "g3": (0.5 * base).tolist(), "q0": (-999.0 * base).tolist(),
            },
        },
    ]
    chart = owner.invent(
        discovery_studies=studies,
        coordinate_dimensions={"r1": DIM_LENGTH, "r2": DIM_LENGTH, "r3": DIM_LENGTH},
        field_dimensions={"g0": DIM_VELOCITY, "g1": DIM_VELOCITY, "g2": DIM_VELOCITY, "g3": DIM_LENGTH, "q0": DIM_ACCELERATION},
        target_field="q0", predictor_fields=("g0", "g1", "g2", "g3"),
    )
    assert chart["status"] == "SCALE_INVARIANT_REPRESENTATION_BORN"
    assert chart["claim_boundary"]["sealed_studies_used_for_birth"] is False
    assert chart["claim_boundary"]["target_values_used_for_scale_estimation"] is False
    exponents = chart["target_scale_exponents"]
    rule_by_id = {row["rule_id"]: row for row in chart["rules"]}
    # Reconstruct the dimension of the born target scale and verify acceleration.
    out = np.zeros(7, dtype=float)
    for rid, exponent in exponents.items():
        out += int(exponent) * np.asarray(rule_by_id[rid]["dimension"], dtype=float)
    assert np.allclose(out, np.asarray(DIM_ACCELERATION, dtype=float))



def test_scale_extension_requires_and_records_fresh_holdout_boundary(tmp_path: Path) -> None:
    data_dir = tmp_path / "data2"
    data_dir.mkdir()
    rows = []
    cases = [
        ("d1", "DISCOVERY", "REGIME-A", 1.0, 1.0),
        ("d2", "DISCOVERY", "REGIME-A", 0.8, 2.0),
        ("d3", "DISCOVERY", "REGIME-A", 1.2, 1.5),
        ("h1", "SEALED_HOLDOUT", "REGIME-B", 0.95, 2.5),
    ]
    for sid, role, regime, amp, wave in cases:
        path = data_dir / f"{sid}.npz"
        _snapshot(path, amp, wave)
        rows.append({"study_id": sid, "role": role, "regime_id": regime, "path": str(path), "subcube_offset": [0, 0, 0]})
    manifest_path = tmp_path / "manifest2.json"
    manifest_path.write_text(json.dumps({"schema": MANIFEST_SCHEMA, "filter_ratio": 2, "atlas_grid_points": 9, "datasets": rows}), encoding="utf-8")
    raw = run_experiment(
        manifest_path=manifest_path, components=("x",), fit_tolerance=0.25,
        rank_shell_budget=3, factor_depth_budget=2, axis_birth_trial_budget=128,
        run_null_control=False,
    )
    prior_path = tmp_path / "prior.json"
    prior_path.write_text(json.dumps(raw), encoding="utf-8")
    scaled = run_scale_invariant_extension(
        manifest_path=manifest_path, components=("x",), fit_tolerance=0.25,
        rank_shell_budget=3, factor_depth_budget=2, axis_birth_trial_budget=128,
        run_null_control=False, prior_report_path=prior_path,
    )
    assert scaled["protocol_status"] == "PASS_PROTOCOL_INTEGRITY"
    assert scaled["components"][0]["summary"]["representation_chart_status"] == "SCALE_INVARIANT_REPRESENTATION_BORN"
    assert scaled["holdout_reuse_assessment"]["fresh_sealed_evidence"] is False
    assert scaled["claim_boundary"]["previously_exposed_holdout_can_establish_new_transfer_claim"] is False
    assert scaled["components"][0]["execution_receipt"]["atlas_claim"]["atlas_native"] is True


def test_signed_spacetime_heat_second_normal_form_and_noncoercivity():
    """Reuse the exact Atlas Fourier organ: quartic cancellation and a genuine negative control."""
    import sympy as sp
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus
    owner = FunctionalEstimateCalculus()
    v = [
        {'k': [0, 0, 1], 'cos': ['1', '0', '0']},
        {'k': [1, 0, 0], 'cos': ['0', '1', '0']},
        {'k': [0, 1, 0], 'cos': ['0', '0', '1']},
    ]
    w = [
        {'k': [2, 1, 0], 'cos': ['1', '-2', '0']},
        {'k': [-2, 0, 1], 'cos': ['0', '1', '0']},
    ]
    def exact(modes=None, field=None):
        kw = {'modes': modes} if modes is not None else {'field': field}
        a = owner.derive_signed_phase_coherence_evolution(
            viscosity='1/10', high_frequency_radius='1/2',
            low_mediator_radius='1/2', quartet_audit=True, **kw)
        return a, a['signed_quartet_audit']['second_heat_normal_form']

    a, ax = exact(field='C48_PHASE_SIGNED')
    b, bx = exact(field='C48_PHASE_REVERSED')
    for data in (ax, bx):
        assert data['second_heat_grouped_crosscheck_residual'] == '0'
        assert data['second_normal_form_balance_residual'] == '0'
        assert data['source_order'] == 5
    assert sp.simplify(sp.sympify(ax['second_heat_corrector_H4_exact'])-
                       sp.sympify(bx['second_heat_corrector_H4_exact'])) == 0
    assert sp.simplify(sp.sympify(ax['quintic_source_T5_exact'])+
                       sp.sympify(bx['quintic_source_T5_exact'])) == 0
    # Reuse the same native operator to invert the quintic Stokes source.
    # Signed cancellation at equal heat rates is not enough: C48 has a
    # single nonzero quintic rate.  The odd terminal correction cannot
    # give a global positive critical energy.
    j5=sp.sympify(ax['third_heat_resolvent_J5_exact'])
    assert ax['quintic_Stokes_rate_coefficients'].keys()=={'6'}
    assert sp.simplify(6*sp.Rational(1,10)*j5-
                       sp.sympify(ax['quintic_source_T5_exact']))==0
    assert sp.simplify(j5+sp.sympify(bx['third_heat_resolvent_J5_exact']))==0
    assert ax['third_heat_F5_amplitude_2_sign_exact']=='-1'
    assert sp.sign(sp.sympify(ax['third_heat_F5_amplitude_2_exact']))==-1
    _, vy = exact(modes=v)
    _, wy = exact(modes=w)
    assert sp.sympify(vy['quintic_source_T5_exact']) == 0
    assert sp.sympify(wy['quintic_source_T5_exact']) == 0
    assert sp.sympify(vy['third_heat_resolvent_J5_exact']) == 0
    assert sp.sympify(wy['third_heat_resolvent_J5_exact']) == 0
    assert sp.sympify(vy['second_heat_corrector_H4_exact']) > 0
    assert sp.sympify(wy['second_heat_corrector_H4_exact']) < 0
    w3 = [{**row, 'cos': [str(3*sp.Rational(z)) for z in row['cos']]} for row in w]
    c, cx = exact(modes=w3)
    expr = (sp.sympify(c['exact']['X'])+
            sp.sympify(cx['first_heat_corrector_K3_exact'])+
            sp.sympify(cx['second_heat_corrector_H4_exact']))
    assert float(expr.evalf(30)) < -1


def test_atlas_critical_mediator_signed_split_is_exact():
    """C89: existing Fourier/Leray organ, paired anti-symmetry and tail birth."""
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus
    from sympy import simplify, sympify, sqrt

    organ=FunctionalEstimateCalculus()
    p=organ.derive_helical_radial_double_depletion(
        field="C48_PHASE_SIGNED", viscosity="1/20",
        high_frequency_radius="3/2", low_mediator_radius="3/2")
    row=p["critical_mediator_tail_gate"]
    assert row["Q_split_residual_exact_zero"]
    assert row["low_skew_commutator_residual_exact_zero"]
    assert simplify(sympify(row["Q_full_signed"])-(-1+sqrt(2))/2)==0
    assert row["high_advector_critical_tail_X_exact"] == "0"
    assert row["full_lattice_low_squared_weight_sum"] == 30
    assert row["untruncated_first_born_high_mode_count"] == 6
    assert simplify(sympify(row["untruncated_X_tail_second_time_derivative_if_initially_zero"])
                    -sqrt(5)/4-sqrt(3)/3)==0
    assert row["high_tail_condition_proved_for_arbitrary_data"] is False


def test_atlas_critical_mediator_decomposition_phase_and_low_frequency():
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus
    from sympy import simplify,sympify,sqrt

    organ=FunctionalEstimateCalculus()
    negative=organ.derive_helical_radial_double_depletion(
        field="C48_PHASE_REVERSED",viscosity="1/20",
        high_frequency_radius="3/2",low_mediator_radius="3/2")
    old=organ.derive_helical_radial_double_depletion(
        field="C48_PHASE_SIGNED",viscosity="1/20",
        high_frequency_radius="3/2",low_mediator_radius="1")
    assert simplify(sympify(negative["critical_mediator_tail_gate"]["Q_full_signed"])
                    +(sqrt(2)-1)/2)==0
    assert simplify(sympify(old["critical_mediator_tail_gate"]["high_advector_critical_tail_X_exact"])
                    -sqrt(2)/2)==0
    assert old["critical_mediator_tail_gate"]["Q_split_residual_exact_zero"]


def test_atlas_joint_phase_tail_scan_reuses_all_signed_fourier_edges():
    """C90: same Galerkin field; all mediator radii reuse one native ODE."""
    from source.organs.orchestration.api import LawSpaceAPI
    from pathlib import Path
    import numpy as np
    root=Path(__file__).resolve().parents[1]
    r=LawSpaceAPI(root).analyze_phi_functional_estimate({
        'kind':'REAL_GALERKIN_SIGNED_SOURCE_TRAJECTORY',
        'field':'C48_PHASE_SIGNED','viscosity':'1/20',
        'cutoff_squared':6,'time_horizon':'1/20','time_samples':9,
        'high_frequency_radius':'3/2','low_mediator_radius':'3/2',
        'mediator_scan_radii':['1','3/2','2','3']})
    s=r['joint_critical_tail_phase_scan']
    assert s['max_signed_commutator_residual']<1e-10
    assert s['max_original_restricted_I_residual']<1e-10
    assert s['all_thresholds_reuse_same_galerkin_trajectory']
    q=np.asarray(r['observed_axes']['Q'])
    for row in s['rows'].values():
        assert np.max(np.abs(np.asarray(row['Q_low_advector'])+
                  np.asarray(row['Q_high_advector'])-q))<1e-10
        assert all(abs(w)<=1+1e-10 for w in row['high_advector_signed_cancellation_ratio'])
        assert all(m>=-1e-12 for m in row['X_high_advector_critical_tail'])
        assert row['sampled_tail_X_time_integral']<= (
            row['energy_only_tail_X_time_upper_E0_over_2nuL']+1e-10)
    assert abs(s['rows']['3/2']['Q_high_advector'][0])<1e-12
    assert s['claim_boundary']['uniform_N_excess_budget_proved'] is False


def test_atlas_exact_third_lie_changes_sign_with_cutoff():
    """C90: same input u0; born tail positive, signed Qhigh''' flips."""
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus
    from sympy import sympify,simplify,sqrt,sign
    organ=FunctionalEstimateCalculus()
    raw=organ._frozen_dual_geometry_fourier_fields()['C48_PHASE_SIGNED']
    modes=[{'k':[2*z for z in k], 'cos':[str(z) for z in c],
            'sin':[str(z) for z in d]} for k,c,d in raw]
    outputs=[]
    for cut in (12,24):
        out=organ.derive_helical_radial_double_depletion(
            modes=modes, viscosity='1/1000',
            high_frequency_radius='3/2',low_mediator_radius='3',
            lie_cutoff_squared=cut,lie_derivative_order=3)
        row=out['critical_mediator_tail_gate']
        assert row['high_advector_critical_tail_X_exact']=='0'
        d=row['birth_quartic_signed_mediator_lie']
        assert sympify(d['signed_high_advector_first_lie_derivative_exact'])==0
        assert sympify(d['higher_signed_mediator_time_derivatives']['2']['exact_derivative'])==0
        assert sign(sympify(d['born_high_tail_second_derivative_exact']))==1
        outputs.append(sympify(d['higher_signed_mediator_time_derivatives']['3']['exact_derivative']))
    assert simplify(outputs[0]-(16*sqrt(2)-16)/3)==0
    assert sign(outputs[0])==1 and sign(outputs[1])==-1


def test_atlas_signed_shell_birth_axes_exact_backreaction_c91():
    """Every born shell contributes exact signed jets; older shell changes with N."""
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus
    from sympy import sqrt, simplify, sympify, sign
    organ=FunctionalEstimateCalculus()
    frozen=organ._frozen_dual_geometry_fourier_fields()['C48_PHASE_SIGNED']
    typed=[{'k':[2*z for z in k],'cos':[str(z) for z in c],
            'sin':[str(z) for z in d]} for k,c,d in frozen]
    scans={}
    for cutoff in (12,24):
        out=organ.derive_helical_radial_double_depletion(
            modes=typed, viscosity='1/1000', high_frequency_radius='3/2',
            low_mediator_radius='3',lie_cutoff_squared=cutoff,
            lie_derivative_order=3,shell_jet_scan=True)
        scan=out['critical_mediator_tail_gate']['birth_quartic_signed_mediator_lie']['signed_shell_birth_jet_scan']
        assert scan['sum_recovers_full_C90_derivatives_exactly']
        assert all(z=='0' for z in scan['residuals_exact'].values())
        assert scan['global_N_uniform_regularity_proved'] is False
        scans[cutoff]={a['shell_radius_squared']:a for a in scan['shells']}
    assert sorted(scans[12])==[12]
    assert sorted(scans[24])==[12,20,24]
    at12=sympify(scans[12][12]['time_derivatives_at_zero_exact']['3'])
    at24=sympify(scans[24][12]['time_derivatives_at_zero_exact']['3'])
    assert sign(at12)==1 and sign(at24)==-1
    assert simplify(at24-at12-4*(1-sqrt(6)))==0
    assert sign(sympify(scans[24][20]['time_derivatives_at_zero_exact']['3']))==-1
    assert sign(sympify(scans[24][24]['time_derivatives_at_zero_exact']['3']))==1
    assert all(a['first_nonzero_signed_jet_order']==3 for a in scans[24].values())


def test_atlas_signed_shell_deep_axis_scan_exposes_phase_dark_birth_c91():
    """At larger cutoff, not every born Fourier shell carries signed cubic onset."""
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus
    from sympy import simplify,sympify,sqrt
    organ=FunctionalEstimateCalculus()
    frozen=organ._frozen_dual_geometry_fourier_fields()['C48_PHASE_SIGNED']
    typed=[{'k':[2*z for z in k],'cos':[str(z) for z in c],
            'sin':[str(z) for z in d]} for k,c,d in frozen]
    out=organ.derive_helical_radial_double_depletion(
        modes=typed, viscosity='1/1000', high_frequency_radius='3/2',
        low_mediator_radius='3',lie_cutoff_squared=48,
        lie_derivative_order=3,shell_jet_scan=True)
    data=out['critical_mediator_tail_gate']['birth_quartic_signed_mediator_lie']['signed_shell_birth_jet_scan']
    assert data['sum_recovers_full_C90_derivatives_exactly']
    assert len(data['shells'])==8
    assert data['zero_third_jet_born_shells']==[32,40,44,48]
    rows={z['shell_radius_squared']:z for z in data['shells']}
    assert simplify(sympify(rows[36]['time_derivatives_at_zero_exact']['3'])-
                    4*(sqrt(2)-sqrt(3))/27)==0
    assert rows[36]['born_modes_by_jet_order']['1']==0
    assert rows[36]['born_modes_by_jet_order']['2']>0
    assert data['signed_positive_budget_from_shell_coherence_proved'] is False


def test_atlas_c92_exact_shell_temporal_cancellation_on_rational_comparator():
    """C92: signed shells must be summed before taking positive part."""
    from fractions import Fraction
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus

    calc = FunctionalEstimateCalculus()
    out = calc.derive_signed_source_galerkin_trajectory(
        field='C48_PHASE_REVERSED', viscosity='1/1000',
        cutoff_squared=8, high_frequency_radius='1/2',
        low_mediator_radius='1/2', time_horizon='1/20',
        time_samples=9, shell_temporal_compensation=True)
    certificate = out['continuous_signed_variation_certificate']
    assert certificate['status'].startswith('RIGOROUS_CONTINUOUS_TIME')
    shells = certificate['shell_temporal_compensation']
    assert shells['exact_shell_sum_segments'] == 8
    assert Fraction(shells['joint_signed_positive_upper_rational']) == 0
    assert Fraction(shells['shell_positive_sum_lower_rational']) > Fraction(1, 7000)
    assert Fraction(shells['certified_cancellation_lower_rational']) > 0
    assert Fraction(shells['true_finite_N_high_signed_positive_upper_rational']) >= 0
    assert shells['true_galerkin_high_mediator_budget_certified'] is True
    assert shells['true_galerkin_shellwise_cancellation_lower_certified'] is False
    assert shells['uniform_in_cutoff_budget_proved'] is False


def test_atlas_c92_born_shells_compensate_at_fixed_data_higher_cutoff():
    """C91 fixed-data shell birth, now with whole-interval signed enclosures."""
    from fractions import Fraction
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus

    calc = FunctionalEstimateCalculus()
    raw = calc._frozen_dual_geometry_fourier_fields()['C48_PHASE_SIGNED']
    typed = [{'k': [2*z for z in k], 'cos': [str(z) for z in c],
              'sin': [str(z) for z in s]} for k,c,s in raw]
    out = calc.derive_signed_source_galerkin_trajectory(
        modes=typed, viscosity='1/1000', cutoff_squared=24,
        high_frequency_radius='3/2', low_mediator_radius='3',
        time_horizon='1/20', time_samples=9,
        shell_temporal_compensation=True)
    c = out['continuous_signed_variation_certificate']
    assert c['status'].startswith('RIGOROUS_CONTINUOUS_TIME')
    shells = c['shell_temporal_compensation']
    assert shells['exact_shell_sum_segments'] == 8
    assert len(shells['shell_rows']) >= 3
    assert Fraction(shells['shell_positive_sum_lower_rational']) > Fraction(1, 2_000_000)
    assert Fraction(shells['joint_signed_positive_upper_rational']) < Fraction(1, 10**11)
    assert Fraction(shells['certified_cancellation_lower_rational']) > Fraction(1, 2_000_000)
    assert shells['uniform_in_cutoff_budget_proved'] is False


def test_c93_high_mediator_signed_first_variation_and_critical_bridge():
    """C93: preserve original shell polynomial and replace ONLY the error transfer."""
    from fractions import Fraction as F
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus
    out = FunctionalEstimateCalculus().derive_signed_source_galerkin_trajectory(
        field='C48_PHASE_REVERSED', viscosity='1/1000', cutoff_squared=8,
        high_frequency_radius='1/2', low_mediator_radius='1/2',
        time_horizon='1/20', time_samples=9, shell_temporal_compensation=True)
    c=out['continuous_signed_variation_certificate']
    shell=c['shell_temporal_compensation']
    first=shell['c93_signed_shell_first_variation']
    critical=shell['c93_critical_error_bootstrap']
    assert F(first['phase_error_total_rational']) < F(first['old_energy_ball_error_rational'])
    assert F(first['chosen_error_rational']) == F(first['phase_error_total_rational'])
    assert F(shell['joint_signed_positive_upper_rational']) == 0
    assert F(shell['true_finite_N_high_signed_positive_upper_rational']) == F(first['chosen_error_rational'])
    assert F(critical['residual_Hminus_half_squared_integral_upper_rational'])>0
    assert F(critical['comparator_Hthree_half_squared_integral_upper_rational'])>0
    assert critical['optimistic_C_equal_1_without_growth_pass'] is False
    assert critical['bootstrap_for_all_data_proved'] is False
    assert first['full_dissipative_gate_uniform_in_cutoff_proved'] is False


def test_c93_empty_mediator_gate_and_nonuniform_dissipation_obstruction():
    """Zero high mediator is exact; no L2-only H^3/2 modulus can be uniform."""
    from fractions import Fraction as F
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus
    out=FunctionalEstimateCalculus().derive_signed_source_galerkin_trajectory(
        field='C48_PHASE_SIGNED',viscosity='1/1000',cutoff_squared=8,
        high_frequency_radius='1/2',low_mediator_radius='4',
        time_horizon='1/20',time_samples=9,shell_temporal_compensation=True)
    s=out['continuous_signed_variation_certificate']['shell_temporal_compensation']
    assert F(s['true_finite_N_high_signed_positive_upper_rational'])==0
    assert F(s['true_finite_N_high_signed_minus_full_viscosity_positive_upper_rational'])==0
    # Two conjugate Fourier coefficients at +/- n e1, polarization e2,
    # each amplitude 1/(sqrt(2)*n): ||e_n||_2^2=1/n^2, Y(e_n)=n.
    for n in (4,16,64,256):
        l2_squared=F(1,n*n)
        Y=F(n)
        assert l2_squared<1 and Y>1
        assert Y/l2_squared==n**3


def test_c94_cutoff_free_signed_gate_critical_norm_stability_coefficients():
    """Exact seven-term trilinear polarization, including the viscous difference."""
    from fractions import Fraction as F
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus as C
    c=C._critical_shell_transfer_bridge(
        high_comparator_X_upper=F(1,16),
        comparator_Y_integral_upper=F(1,4),
        critical_error_Xsup_upper=F(1,256),
        critical_error_Y_integral_upper=F(1,1024),
        viscosity=F(1,100))
    H=F(1,4); E=F(1,16); Dv=F(1,4); De=F(1,1024); W=F(1,64)
    exact_nonlinear=2*((2*H+2*E)*W+E*Dv+(H+E)*De)
    exact_visc=F(1,100)*(2*W+De)
    assert F(c['nonlinear_coefficient_of_C3_cubed_rational'])==exact_nonlinear
    assert F(c['viscous_additive_coefficient_rational'])==exact_visc
    assert c['strictly_cutoff_free_operator_inequality'] is True
    assert c['C3_numerically_certified'] is False
    larger=C._critical_shell_transfer_bridge(
        high_comparator_X_upper=F(1,16),
        comparator_Y_integral_upper=F(1,4),
        critical_error_Xsup_upper=F(1,64),
        critical_error_Y_integral_upper=F(1,1024),
        viscosity=F(1,100))
    assert F(larger['nonlinear_coefficient_of_C3_cubed_rational'])>=exact_nonlinear


def test_c94_exact_empty_high_mediator_and_native_c93_recovery():
    """Preserve C92/C93 signed zero controls and never claim a verified Sobolev C3."""
    from fractions import Fraction as F
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus as C
    native=C().derive_signed_source_galerkin_trajectory(
       field='C48_PHASE_REVERSED',viscosity='1/1000',cutoff_squared=8,
       high_frequency_radius='1/2',low_mediator_radius='1/2',
       time_horizon='1/20',time_samples=9,shell_temporal_compensation=True)
    s=native['continuous_signed_variation_certificate']['shell_temporal_compensation']
    bridge=s['c94_critical_signed_shell_transfer']
    assert s['c93_signed_shell_first_variation']['strictly_improves_previous'] is True
    assert F(s['joint_signed_positive_upper_rational'])==0
    assert F(bridge['nonlinear_coefficient_of_C3_cubed_rational'])>0
    assert bridge['input_bounds_may_depend_on_cutoff'] is True
    assert bridge['global_regularity_proved'] is False
    empty=C().derive_signed_source_galerkin_trajectory(
       field='C48_PHASE_SIGNED',viscosity='1/1000',cutoff_squared=8,
       high_frequency_radius='1/2',low_mediator_radius='4',
       time_horizon='1/20',time_samples=9,shell_temporal_compensation=True)
    x=empty['continuous_signed_variation_certificate']['shell_temporal_compensation']
    assert x['c94_critical_signed_shell_transfer']['status']=='EXACT_ZERO_HIGH_MEDIATOR_GATE'
    assert F(x['c94_critical_signed_shell_transfer']['nonlinear_coefficient_of_C3_cubed_rational'])==0
    assert F(x['true_finite_N_high_signed_minus_full_viscosity_positive_upper_rational'])==0


def test_c94_energy_equality_only_falsifier_same_initial_data():
    """Exact abstract energy-balance counterexample, explicitly NOT an NSE solution."""
    from fractions import Fraction as F
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus as C
    result=C._energy_identity_only_critical_tail_no_go()
    assert result['status']=='EXACT_ANALYTIC_COUNTEREXAMPLE_TO_ENERGY_ONLY_INFERENCE'
    assert result['fixed_initial_kinetic_energy']=='1'
    assert F(result['minimum_low_energy_rational'])>F(99,100)
    krows=result['certified_cases']
    assert len(krows)>=5
    for row in krows:
       K=row['K']
       assert F(row['integrated_weighted_tail_lower_rational'])==F(K,2000)
       assert F(row['high_tail_X_on_plateau_rational'])==F(1,100)
    assert result['global_3d_nse_regularity_proved'] is False


def test_c94_energy_path_symbolic_differential_identity():
    """Verify E_low'+E_high'+2nu(E_low+K² E_high)=0 without a guessed bump."""
    import sympy as s
    t=s.Symbol('t',real=True);nu=s.Symbol('nu',positive=True)
    K=s.Symbol('K',integer=True,positive=True)
    a=s.Function('a')(t);I=s.Function('I')(t)
    El=s.exp(-2*nu*t)-a-2*nu*(K*K-1)*I
    identity=s.diff(El+a,t)+2*nu*(El+K*K*a)
    assert s.simplify(identity.subs(s.diff(I,t),a-2*nu*I))==0


def test_c95_energy_nonlinear_source_endpoint_exact_scaling():
    """Correct 4/3 energy-source time exponent; heat map has no endpoint bound."""
    from fractions import Fraction as F
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus as C
    d=C._energy_nonlinear_source_heat_endpoint_audit()
    assert d['schema']=='atlas-c95-energy-nonlinear-source-heat-endpoint/v1'
    assert d['global_regularity_proved'] is False
    assert d['GN_constant_numerically_certified'] is False
    for row in d['certified_cases']:
        K=row['wavenumber']
        assert F(row['forcing_L4over3_Hminus1_upper_rational'])==2
        assert F(row['heat_response_Hhalf_lower_rational'])==F(K)*F(999,1000)/3
        assert F(row['frequency_time_support_length_rational'])==F(1,K*K)
        assert row['forcing_is_NS_quadratic_source'] is False
    assert F(d['certified_cases'][-1]['heat_response_Hhalf_lower_rational'])>F(300)

def test_c95_source_heat_endpoint_exponent_and_hminus1_no_hidden_K():
    """Symbolic dimensional check, including divergence-free high wave."""
    import sympy as s
    K=s.Symbol('K',positive=True)
    # For amplitude K^(5/2), ||f_K||_{H^-1}=K^(3/2)*phi,
    # dt support length K^-2 and L^(4/3) exponent 3/4.
    assert s.simplify(K**s.Rational(3,2)*
                     (K**-2)**s.Rational(3,4))==1
    # Heat response amplitude K^(5/2)*K^-2 = K^(1/2),
    # H^(1/2) spatial weighting K^(1/2) gives K.
    assert s.simplify(K**s.Rational(5,2)*K**-2*K**s.Rational(1,2))==K
    # For any fixed T, the formal Holder kernel power is 3, non-integrable.
    assert s.Rational(3,4)*4==3


def test_c96_causal_heat_history_phase_exact_symbolic_ode():
    import sympy as sy
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus as C
    nu,m,t=sy.symbols('nu m t',positive=True)
    y=sy.sqrt(m)*(nu*sy.sin(m*t)-m*sy.cos(m*t)+m*sy.exp(-nu*t))/(nu**2+m**2)
    assert sy.simplify(sy.diff(y,t)+nu*y-sy.sqrt(m)*sy.sin(m*t))==0
    assert sy.simplify(y.subs(t,0))==0
    report=C._causal_heat_history_phase_audit()
    assert report['global_3d_nse_regularity_proved'] is False
    assert report['uniform_Gamma_equivalent_to_uniform_X_given_fixed_u0'] is True
    from fractions import Fraction as F
    for row in report['certified_analytic_cases']:
        assert F(row['normalized_response_upper_rational']) <= 3
        assert row['source_is_true_NSE_nonlinearity'] is False


def test_c96_current_lawspace_api_routes_existing_owner():
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus as C
    d=C().analyze({'kind':'CAUSAL_HEAT_HISTORY_PHASE_AUDIT','viscosity':'1/1000'})
    assert d['schema']=='atlas-c96-causal-heat-history-phase-audit/v1'
    assert len(d['certified_analytic_cases'])==6
    assert d['further_dynamical_nse_estimate_from_gram_proved'] is False
    from fractions import Fraction as F
    from pytest import raises
    with raises(ValueError): C._causal_heat_history_phase_audit(viscosity='0')
    with raises(ValueError): C._causal_heat_history_phase_audit(time_oscillations=[0])


def test_c97_causal_cell_triangle_identity_and_exact_constant_source():
    """Independent heat convolution algebra; not an NSE regularity certificate."""
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus as C
    k=[(1,0,0),(-1,0,0)]
    nu=0.1;T=0.5;times=np.linspace(0,T,9)
    f=np.zeros((len(times),2,3),complex);f[:,:,1]=2.
    state=np.zeros_like(f)
    state[:,:,1]=2*(-np.expm1(-nu*times[:,None]))/nu
    init=np.zeros((2,3),complex)
    res=C._causal_heat_history_from_galerkin_samples(
        wavevectors=k,initial=init,samples=state,sources=f,
        viscosity=nu,time_horizon=T,band_squared=(1,))
    d=res['bands']['1']['time_series'][-1]
    assert abs(d['coherence_ratio']-1.) < 1e-12
    assert abs(d['between_cell_cancellation'])<1e-12
    assert d['convexity_envelope_majorant']>=d['critical_causal_response']-1e-11
    assert res['max_duhamel_reconstruction_residual_Hhalf']<1e-12


def test_c97_true_galerkin_source_causal_refinement_and_controls():
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus as C
    owner=C()
    def run(field,nt):
        r=owner.derive_signed_source_galerkin_trajectory(
            field=field,cutoff_squared=8,viscosity='1/1000',
            time_horizon='1/20',time_samples=nt,
            high_frequency_radius='1/2',low_mediator_radius='1/2',
            causal_heat_time_scan=True)
        return r['causal_heat_time_coherence']
    c9=run('C48_PHASE_SIGNED',9)
    c17=run('C48_PHASE_SIGNED',17)
    c33=run('C48_PHASE_SIGNED',33)
    assert c33['max_duhamel_reconstruction_residual_Hhalf'] < c17['max_duhamel_reconstruction_residual_Hhalf'] < c9['max_duhamel_reconstruction_residual_Hhalf']
    for c in (c9,c17,c33):
        final=c['bands']['12']['time_series'][-1]
        assert 0 < final['critical_causal_response'] <= final['absolute_cell_majorant']+1e-12
        assert final['absolute_cell_majorant']<=final['convexity_envelope_majorant']+1e-12
        assert final['critical_causal_response']<=final['energy_only_low_mode_bound']
        assert c['global_3d_nse_regularity_proved'] is False
    for f in ('EXACT_BELTRAMI','MULTIRADIUS_SHEAR'):
        c=run(f,9)
        final=c['bands']['12']['time_series'][-1]
        assert final['critical_causal_response']<1e-22
        assert final['between_cell_cancellation']<1e-22


def test_c98_native_source_lie_causal_hermite_exact_resonance_and_phase_jet():
    """Exact independent sympy witness checked in C98 receipt; native test.

    C98 is a finite-N source-jet and interpolation audit, not NSE closure.
    """
    import math
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus
    calc=FunctionalEstimateCalculus()
    r=calc.derive_signed_source_galerkin_trajectory(
        field='C48_PHASE_SIGNED',cutoff_squared=8,viscosity='1/1000',
        time_horizon='1/20',time_samples=9,
        causal_heat_time_scan=True,source_lie_heat_scan=True)
    d=r['source_lie_causal_hermite']
    edge=d['heat_resonance_edges']
    assert abs(edge['resonant_initial_signed_work']-math.sqrt(2)/2)<2e-14
    assert abs(edge['nonresonant_initial_signed_work']+0.5)<2e-14
    assert abs(edge['all_initial_signed_critical_work']-(math.sqrt(2)-1)/2)<2e-14
    assert edge['initial_nonzero_resonant_edges']>0
    assert abs(d['weighted_initial_phase_deficit_t4_coefficient']-5*math.sqrt(2)/864)<2e-14
    assert d['source_temporal_transverse_modes']==8
    assert d['max_hermite_duhamel_residual_Hhalf'] < r['causal_heat_time_coherence']['max_duhamel_reconstruction_residual_Hhalf']/1000
    lie=d['signed_critical_lie_bridge']
    assert abs(lie['Qprime_total_initial']-lie['Qprime_viscous_cubic_initial']-lie['Qprime_nonlinear_quartic_initial'])<1e-12
    assert d['global_high_frequency_bound_proved'] is False
    rr=calc.derive_signed_source_galerkin_trajectory(
        field='C48_PHASE_REVERSED',cutoff_squared=8,viscosity='1/1000',
        time_horizon='1/20',time_samples=9,source_lie_heat_scan=True)
    dr=rr['source_lie_causal_hermite']
    assert abs(dr['heat_resonance_edges']['resonant_initial_signed_work']+math.sqrt(2)/2)<2e-14
    assert abs(dr['weighted_initial_phase_deficit_t4_coefficient']-d['weighted_initial_phase_deficit_t4_coefficient'])<2e-14


def test_c98_source_phase_jet_no_go_with_nonzero_orthogonal_signed_work():
    """Three-wave orthogonal heat resonance: Q(0)>0 but D/t^4 ->0."""
    import math
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus
    calc=FunctionalEstimateCalculus()
    modes=[{'k':[1,0,0],'cos':[0,1,0]},
           {'k':[0,1,0],'cos':[0,0,1]},
           {'k':[1,1,0],'sin':[0,0,1]}]
    r=calc.derive_signed_source_galerkin_trajectory(
        modes=modes,cutoff_squared=4,viscosity='1/1000',
        time_horizon='1/20',time_samples=9,source_lie_heat_scan=True)
    d=r['source_lie_causal_hermite'];q=d['heat_resonance_edges']
    assert abs(q['all_initial_signed_critical_work']-(math.sqrt(2)-1)/2)<2e-14
    assert q['initial_nonzero_resonant_edges']>0
    assert d['weighted_initial_phase_deficit_t4_coefficient']<1e-13
    assert d['source_temporal_transverse_modes']==0
    assert d['max_hermite_duhamel_residual_Hhalf']<1e-8
    for field in ('EXACT_BELTRAMI','MULTIRADIUS_SHEAR'):
        z=calc.derive_signed_source_galerkin_trajectory(
            field=field,cutoff_squared=8,viscosity='1/1000',
            time_horizon='1/20',time_samples=9,source_lie_heat_scan=True)
        dz=z['source_lie_causal_hermite']
        assert dz['weighted_initial_phase_deficit_t4_coefficient']==0
        assert dz['heat_resonance_edges']['all_initial_signed_critical_work']==0


def test_c98_source_lie_higher_resolution_and_temporal_order():
    """Same initial field across N and h: algebraic invariants, h^4 order."""
    import math
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus
    calc=FunctionalEstimateCalculus()
    rows=[]
    for nt in (9,17,33):
        r=calc.derive_signed_source_galerkin_trajectory(
            field='C48_PHASE_SIGNED',cutoff_squared=8,viscosity='1/1000',
            time_horizon='1/20',time_samples=nt,source_lie_heat_scan=True)
        rows.append(r['source_lie_causal_hermite']['max_hermite_duhamel_residual_Hhalf'])
    assert 8*rows[1]<rows[0]
    assert 8*rows[2]<rows[1]
    for N in (12,24):
        r=calc.derive_signed_source_galerkin_trajectory(
            field='C48_PHASE_SIGNED',cutoff_squared=N,viscosity='1/1000',
            time_horizon='1/20',time_samples=9,source_lie_heat_scan=True)
        d=r['source_lie_causal_hermite']
        assert abs(d['weighted_initial_phase_deficit_t4_coefficient']-5*math.sqrt(2)/864)<1e-12
        assert abs(d['signed_critical_lie_bridge']['Q_at_t0']-(math.sqrt(2)-1)/2)<1e-12
        assert d['max_hermite_duhamel_residual_Hhalf']<1e-8


def test_c98_independent_symbolic_three_wave_heat_resonance_no_go():
    """Independent SymPy convolution, not a call to the native Fourier engine."""
    import sympy as s
    from collections import defaultdict
    I=s.I;R=s.Rational
    ks=[(1,0,0),(0,1,0),(1,1,0)]
    cs=[(0,1,0),(0,0,1),(0,0,0)]
    ds=[(0,0,0),(0,0,0),(0,0,1)]
    a={}
    for k,c,d in zip(ks,cs,ds):
        a[k]=s.Matrix([(R(v)-I*R(w))/2 for v,w in zip(c,d)])
        a[tuple(-v for v in k)]=s.Matrix([(R(v)+I*R(w))/2 for v,w in zip(c,d)])
    dot=lambda p,q:sum(x*y for x,y in zip(p,q))
    conjdot=lambda x,y:(s.conjugate(x).T*y)[0]
    def bil(x,y):
        out=defaultdict(lambda:s.zeros(3,1))
        for p,ap in x.items():
            for q,aq in y.items():
                k=tuple(p[j]+q[j] for j in range(3)); n=dot(k,k)
                if not (0<n<=4):continue
                raw=-I*dot(q,tuple(ap))*aq
                out[k]+=raw-s.Matrix(k)*(s.Matrix(k).dot(raw)/n)
        return {k:v for k,v in out.items() if any(z!=0 for z in v)}
    f=bil(a,a);nu=R(1,1000)
    g={k:-nu*dot(k,k)*v+f.get(k,s.zeros(3,1)) for k,v in a.items()}
    for k,v in f.items():g.setdefault(k,v)
    A,B=bil(g,a),bil(a,g)
    fp={k:A.get(k,s.zeros(3,1))+B.get(k,s.zeros(3,1)) for k in set(A)|set(B)}
    res=nonres=s.S.Zero
    for p,ap in a.items():
        for q,aq in a.items():
            k=tuple(p[j]+q[j] for j in range(3));n=dot(k,k)
            if k not in a or n==0:continue
            raw=-I*dot(q,tuple(ap))*aq
            b=raw-s.Matrix(k)*(s.Matrix(k).dot(raw)/n)
            term=2*s.sqrt(n)*s.re(conjdot(a[k],b))
            if dot(p,q)==0:res+=term
            else:nonres+=term
    assert s.simplify(res-s.sqrt(2)/2)==0
    assert s.simplify(nonres+s.Rational(1,2))==0
    assert s.simplify(res+nonres-(s.sqrt(2)-1)/2)==0
    coeff=s.S.Zero
    for k,v in f.items():
        n=s.expand(conjdot(v,v))
        if n==0:continue
        dv=fp.get(k,s.zeros(3,1))
        transverse=s.simplify(conjdot(dv,dv)-s.re(conjdot(v,dv))**2/n)
        coeff+=s.sqrt(dot(k,k))*transverse/12
    assert s.simplify(coeff)==0


def test_c99_native_signed_critical_variation_scan_same_frozen_fourier_dynamics():
    """C99: positive critical variation is not a proof of uniform N bounds.

    Same Galerkin operator, same C48 initial data, same signed interactions.
    Reversing phases must not be conflated with changing the energy spectrum.
    """
    import numpy as np
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus

    calc = FunctionalEstimateCalculus()
    positive, reversed_positive = [], []
    for N in (8, 12, 24):
        records = []
        for field in ('C48_PHASE_SIGNED', 'C48_PHASE_REVERSED'):
            result = calc.derive_signed_source_galerkin_trajectory(
                field=field, cutoff_squared=N, viscosity='1/1000',
                time_horizon='1/4', time_samples=33,
                method='DOP853', source_lie_heat_scan=True)
            a = result['critical_positive_variation_audit']
            assert a['max_sampled_abs_Q_minus_internal_I'] < 3e-12
            assert a['critical_balance_trapezoid_residual'] < 1e-5
            assert a['claim_boundary']['uniform_in_N_bound_proved'] is False
            assert a['claim_boundary']['continuous_time_positive_integral_quadrature_certified'] is False
            assert np.isfinite(a['sampled_positive_variation_of_X'])
            assert a['sampled_positive_variation_of_X'] >= 0
            records.append(a)
        positive.append(records[0]['sampled_internal_high_high_positive_gate_trapezoid'])
        reversed_positive.append(records[1]['sampled_internal_high_high_positive_gate_trapezoid'])
        assert records[0]['positive_internal_growth_nodes'] == 33
        assert records[1]['signed_internal_I_crossings'] == 1
    assert min(positive) / max(reversed_positive) > 250
    # Fixed finite N is not a bound uniform as N goes to infinity.
    assert abs(positive[2] - positive[1]) < 5e-6


def test_c99_beltrami_shear_and_solver_independent_numerical_controls():
    """Beltrami/shear controls are zero; RK45 and DOP853 agree at fixed N."""
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus
    calc = FunctionalEstimateCalculus()
    for field in ('EXACT_BELTRAMI', 'MULTIRADIUS_SHEAR'):
        r = calc.derive_signed_source_galerkin_trajectory(
            field=field, cutoff_squared=8, viscosity='1/1000',
            time_horizon='1/4', time_samples=33, source_lie_heat_scan=True)
        a = r['critical_positive_variation_audit']
        assert a['sampled_positive_variation_of_X'] == 0
        assert a['sampled_full_positive_gate_trapezoid'] == 0
    numerics = []
    for method in ('DOP853', 'RK45'):
        r = calc.derive_signed_source_galerkin_trajectory(
            field='C48_PHASE_SIGNED', cutoff_squared=8,
            viscosity='1/1000', time_horizon='1/4', time_samples=33,
            method=method, source_lie_heat_scan=True)
        numerics.append(r['critical_positive_variation_audit']['sampled_full_positive_gate_trapezoid'])
    assert abs(numerics[0] - numerics[1]) < 1e-8


def test_c100_exact_signed_interband_ledger_and_third_lie_birth():
    """Real 0<K<L<N_R: crossing + low mediator + high mediator, signed.

    Zero initial I and first two Lie derivatives do not imply permanent
    suppression: the third derivative is negative and resolution-sensitive.
    """
    import numpy as np
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus
    calc = FunctionalEstimateCalculus()
    exact_third = {8: (2**0.5 - 3**0.5)/2,
                   12: -109*3**0.5/216 - 1/36 + 37*2**0.5/72,
                   24: -109*3**0.5/216 - 1/36 + 37*2**0.5/72}
    for N in (8, 12, 24):
        for field, direction in (('C48_PHASE_SIGNED', 1),
                                 ('C48_PHASE_REVERSED', -1)):
            r = calc.derive_signed_source_galerkin_trajectory(
                field=field, cutoff_squared=N, viscosity='1/1000',
                high_frequency_radius='1', low_mediator_radius='3/2',
                mediator_scan_radii=['3/2'], time_horizon='1/4',
                time_samples=33)
            a = r['interband_signed_flux_audit']
            assert a['fixed_thresholds']['strict_0_lt_K_lt_L_lt_Nradius']
            assert abs(a['initial']['Q_high'] - direction/2**0.5) < 1e-12
            assert a['initial']['I_high_mediator'] == 0
            assert a['initial']['Iprime_viscous'] == 0
            assert a['initial']['Iprime_nonlinear'] == 0
            assert a['initial']['Isecond_full_galerkin'] == 0
            assert abs(a['initial']['Ithird_full_galerkin'] - exact_third[N]) < 2e-12
            assert a['initial']['Ithird_full_galerkin'] < 0
            assert a['max_abs_high_flux_reconstruction_residual'] < 3e-12
            assert a['max_abs_restricted_I_reconstruction_residual'] < 3e-12
            assert a['max_abs_full_Q_minus_restricted_I'] > 0.1
            s = a['series']
            high = np.array(s['Q_high']); restricted = np.array(s['I_restricted'])
            crossing=np.array(s['crossing']); low=np.array(s['internal_low_mediator'])
            assert np.allclose(high, restricted+crossing+low, atol=3e-12, rtol=0)
            assert np.max(np.abs(restricted)) > 1e-6
            assert np.min(restricted) < -1e-6
            assert a['claim_boundary']['uniform_in_cutoff_bound_proved'] is False
            assert a['claim_boundary']['continuous_time_interval_quadrature_certified'] is False
            budgets=a['sampled_time_integrals']
            assert abs(budgets['positive_part_gate_difference_signed']) <= (
                budgets['positive_part_gate_difference_abs_upper_by_L1'] + 2e-12)
            if direction==1:
                assert budgets['full_high_true_positive_variation_trapezoid'] > 0.2
                assert budgets['internal_high_P19_half_viscous_gate_trapezoid'] == 0.
            else:
                assert budgets['full_high_true_positive_variation_trapezoid'] == 0.


def test_c100_lower_K_signed_high_mediator_phase_contrast_disappears():
    """Separate actual mediator band from the C99 full critical gate."""
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus
    calc=FunctionalEstimateCalculus()
    results=[]
    for field in ('C48_PHASE_SIGNED','C48_PHASE_REVERSED'):
        r=calc.derive_signed_source_galerkin_trajectory(
            field=field, cutoff_squared=8, viscosity='1/1000',
            high_frequency_radius='1/2', low_mediator_radius='11/10',
            mediator_scan_radii=['11/10'], time_horizon='1/4',
            time_samples=33)
        a=r['interband_signed_flux_audit']
        assert a['fixed_thresholds']['strict_0_lt_K_lt_L_lt_Nradius']
        assert a['max_abs_high_flux_reconstruction_residual'] < 3e-12
        assert a['sampled_time_integrals']['crossing_abs_integral'] < 1e-12
        results.append(a['sampled_time_integrals'])
    full_ratio=(results[0]['full_high_true_positive_variation_trapezoid'] /
                results[1]['full_high_true_positive_variation_trapezoid'])
    internal_ratio=(results[0]['internal_high_P19_half_viscous_gate_trapezoid'] /
                    results[1]['internal_high_P19_half_viscous_gate_trapezoid'])
    assert full_ratio > 250
    assert .9 < internal_ratio < 1.1


def test_c101_uniform_full_source_reduction_and_actual_fourier_axes():
    """C101: P.6/P.13 imply the finite-N full-vs-internal reduction.

    This checks the existing analytic constants against real Galerkin data;
    it does NOT assume or assert a new bound on the high-mediator remainder.
    """
    import numpy as np
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus
    calc=FunctionalEstimateCalculus()
    for squared in (8,12):
        r=calc.derive_signed_source_galerkin_trajectory(
            field='C48_PHASE_SIGNED',cutoff_squared=squared,
            viscosity='1/1000',time_horizon='1/4',time_samples=33,
            high_frequency_radius='1',low_mediator_radius='3/2',
            mediator_scan_radii=['3/2'],
            emit_fourier_coordinate_observations=True)
        b=r['c101_full_source_reduction_audit'];obs=r['c101_full_fourier_observations']
        assert b['checks']['signed_positive_part_lipschitz']
        assert b['checks']['sampled_l1_below_analytic_bound']
        assert b['limitations']['bound_on_I_high_proved'] is False
        assert b['limitations']['uniform_in_N_full_source_proved'] is False
        assert obs['axis_count']==6*r['axis_space']['retained_signed_fourier_coefficients']
        assert obs['axis_count']==len(obs['axis_metadata'])
        assert len(obs['time_major_observations'])==33
        assert np.isfinite(obs['time_major_observations']).all()
        assert b['sampled_quadrature']['absolute_bridge_budget'] < b['cutoff_independent_constants']['full_to_restricted_positive_gate']
        assert abs(b['sampled_quadrature']['signed_budget_difference']) <= b['sampled_quadrature']['absolute_bridge_budget']+1e-11
        assert obs['claim_boundary']['no_synthetic_padding']
        assert not obs['claim_boundary']['no_inferred_new_law'] is False


def test_c101_preserved_research_candidates_not_mistaken_for_falsified_laws():
    """C101 research failure to promote is not a counterexample to all laws."""
    import json
    from source.organs.foundation.schema import digest_payload
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    report=json.loads((root/'reports/ATLAS_NSE_INTERBAND_CURRENT.json').read_text(encoding='utf8'))
    assert report['digest']==digest_payload({k:v for k,v in report.items() if k!='digest'})
    pool=report['c101_discovery_portfolio']
    assert pool['digest']==digest_payload({k:v for k,v in pool.items() if k!='digest'})
    assert len(pool['candidates'])==5
    for candidate in pool['candidates']:
        assert candidate['digest']==digest_payload({k:v for k,v in candidate.items() if k!='digest'})
        assert not candidate['millennium_problem_solved']
        assert not candidate['globally_novel_proved']
        assert candidate['next_obligation']
    replay=report['c101_real_multidimensional_probe']['actual_replayed_search_budgets']
    assert [x['search_budget'] for x in replay]==[12,36,80,160]
    assert [x['attempts_evaluated'] for x in replay]==[0,3,3,3]
    assert all(not x['general_hypothesis_falsified'] for x in replay)
    assert all(x['selected_axis_training_variances']==[0.,0.] for x in replay[1:])
    assert report['c101_full_source_reduction']['new_uniform_positive_internal_bound_proved'] is False


def test_c102_historical_support_excludes_constant_axes_and_keeps_full_carrier():
    """No zero-spread axes selected; unchosen scientific axes are not deleted."""
    import numpy as np
    from source.organs.mathematics.mathematical_invention import FunctionLanguageBirthEngine as F
    from source.ai.cognitive_genesis import _evidence_directed_interaction_shells
    rng = np.random.default_rng(102)
    X = np.zeros((96, 552), float)
    X[:, 17] = np.linspace(0, 1, 96)
    X[:, 443] = np.sin(np.linspace(0, 4, 96))
    X[:, 550] = rng.normal(size=96)
    y = X[:, 17] * X[:, 443]
    idx = F.historical_supported_axis_indices(X[:56])
    assert idx == (17, 443, 550)
    assert set(F.select_historical_axis_support(X[:56], y[:56], size=28)) == set(idx)
    shells = list(_evidence_directed_interaction_shells(X[:56], y[:56], 48))
    assert shells and all(set(axes).issubset(idx) for axes, _ in shells)
    # The observation carrier and the unopened future are not pruned or read.
    modified = X.copy()
    modified[56:, 0] = 1e9
    assert F.historical_supported_axis_indices(modified[:56]) == idx
    assert modified.shape == X.shape


def test_c102_born_phase_coordinates_are_translation_invariant_and_causal():
    """Use the ACTUAL unforced Fourier solver, not synthetic padding."""
    import numpy as np
    from source.organs.mathematics.mathematical_invention import (
        FunctionalEstimateCalculus, FunctionLanguageBirthEngine as F)
    r = FunctionalEstimateCalculus().derive_signed_source_galerkin_trajectory(
        field='C48_PHASE_SIGNED', cutoff_squared=8, viscosity='1/1000',
        time_horizon='1/4', time_samples=65,
        high_frequency_radius='1/2', low_mediator_radius='11/10',
        mediator_scan_radii=['11/10'], emit_fourier_coordinate_observations=True)
    o = r['c101_full_fourier_observations']
    X = np.asarray(o['time_major_observations'], float)
    t = np.asarray(r['time_samples'], float)
    metadata = o['axis_metadata']
    frozen = F.freeze_fourier_phase_time_representation(
        t[:52], X[:52], metadata, historical_count=52, max_modes=12, max_triads=24)
    Z = F.apply_fourier_phase_time_representation(t, X, metadata, frozen)
    assert X.shape[1] == 552 and Z.shape[1] == len(frozen['descriptors'])
    assert frozen['selected_triad_count'] > 0 and not frozen['future_inputs_or_answers_read']
    assert not frozen['candidate_selection_reads_targets']
    # A future perturbation cannot change any historical causal coordinate.
    shifted = X.copy()
    shifted[52:] += 0.02
    Z_future = F.apply_fourier_phase_time_representation(t, shifted, metadata, frozen)
    assert np.array_equal(Z[:52], Z_future[:52])
    # Fourier translation multiplies mode k by exp(i k·a).
    axes = {(tuple(m['wavevector']), int(m['component']), m['part']):i
            for i, m in enumerate(metadata)}
    translated = X.copy()
    a = np.array([0.21, -0.18, 0.12])
    for (k, comp, part), i in axes.items():
        if part != 'real':
            continue
        j = axes[k, comp, 'imag']
        v = X[:, i] + 1j * X[:, j]
        v = v * np.exp(1j * np.dot(k, a))
        translated[:, i] = v.real
        translated[:, j] = v.imag
    Z_shift = F.apply_fourier_phase_time_representation(t, translated, metadata, frozen)
    assert np.max(np.abs(Z - Z_shift)) < 1e-10


def test_c102_research_candidates_are_preserved_with_no_uniform_claim():
    """Validation failures cannot be recast as global PDE counterexamples."""
    import json
    from pathlib import Path
    from source.organs.foundation.schema import digest_payload
    root = Path(__file__).resolve().parents[1]
    r = json.loads((root/'reports/ATLAS_NSE_INTERBAND_CURRENT.json').read_text())
    assert r['digest'] == digest_payload({k:v for k,v in r.items() if k!='digest'})
    c = r['c102_supported_phase_temporal_search']
    assert c['digest'] == digest_payload({k:v for k,v in c.items() if k!='digest'})
    assert c['raw_axis_count'] == 552
    assert c['raw_varying_train_count'] > 0
    assert c['translation_invariance_max_abs_error'] < 1e-10
    assert not c['limitations']['finite_one_resolution_no_N_uniform_bound'] is False
    assert len(r['c101_discovery_portfolio']['candidates']) == 5
    assert len(c['candidate_frontier_additions']) == 3
    assert all(row['keep_in_research_memory'] and
               row['digest'] == digest_payload({k:v for k,v in row.items() if k!='digest'})
               for row in c['candidate_frontier_additions'])
    models = {x['model']:x for x in c['model_comparison']}
    assert models['FULL_FOURIER_RAW']['sealed_future_mse'] < models['TIME_CUBIC']['sealed_future_mse']
    assert models['FULL_FOURIER_RAW']['independent_phase_mse'] > models['TIME_CUBIC']['independent_phase_mse']
    assert models['PHASE_TIME_BORN']['sealed_future_mse'] > models['TIME_CUBIC']['sealed_future_mse']
    assert not c['claim_boundary']['uniform_N_positive_budget_estimate_proved']


def test_c103_signed_shell_carrier_phase_blind_no_go_and_multidimensional_birth():
    """True unforced Galerkin dynamics, all signed triads and exact parity witness.

    The theorem excludes *exact reconstruction* by amplitude-only functions;
    it does not exclude a loose amplitude-based upper inequality.
    """
    import math
    import numpy as np
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus
    calc = FunctionalEstimateCalculus()
    base = [
        {'k': [1,1,0], 'cos': [1,-1,0]},
        {'k': [1,0,0], 'cos': [0,1,0]},
        {'k': [2,1,0], 'sin': [-1,2,0]},
    ]
    exact_i = math.sqrt(5) + (math.sqrt(2)-3)/2
    exact_y = .5 + 2*math.sqrt(2) + 12.5*math.sqrt(5)
    rows = {}
    counts = {}
    for squared in (8,12,24):
        for sign in (-1,1):
            modes = [{'k': d['k'], **{k: [sign*v for v in vec]
                     for k,vec in d.items() if k != 'k'}} for d in base]
            ans = calc.derive_signed_source_galerkin_trajectory(
                modes=modes, cutoff_squared=squared, viscosity='1/1000',
                time_horizon='1/50', time_samples=3,
                high_frequency_radius='1/2', low_mediator_radius='11/10',
                mediator_scan_radii=['11/10'], phase_carrier_audit=True,
                emit_fourier_coordinate_observations=(squared==8))
            out = ans['c103_signed_phase_carrier_audit']
            i = np.asarray(ans['observed_axes']['restricted_I'])
            y = np.asarray(ans['observed_axes']['Y_high'])
            assert out['signed_reconstruction_residual_max'] < 2e-12
            assert np.max(np.abs(np.sum(out['shell_signed_time_major'],axis=1)-i)) < 2e-12
            assert math.isclose(i[0],sign*exact_i,rel_tol=1e-12)
            assert math.isclose(y[0],exact_y,rel_tol=1e-12)
            assert max(i[0]-.001*y[0],0) > 1 if sign==1 else max(i[0]-.001*y[0],0)==0
            rows[(squared,sign)] = (ans,i,y)
            counts[squared] = (out['input_fourier_real_axes'],out['signed_shell_axes'])
        if squared==8:
            positive = np.asarray(rows[(8,1)][0]['c101_full_fourier_observations']['time_major_observations'])[0]
            negative = np.asarray(rows[(8,-1)][0]['c101_full_fourier_observations']['time_major_observations'])[0]
            assert np.array_equal(positive*positive,negative*negative)
        assert math.isclose(rows[(squared,1)][1][0],-rows[(squared,-1)][1][0],abs_tol=1e-12)
    assert counts == {8:(552,74),12:(1068,286),24:(2904,1912)}
    # A genuine physical spatial shift changes modal phases but not any
    # translation-invariant signed triadic channel; no target fit is involved.
    # Translation by (pi/2,0,0) has exact rational trigonometric phases.
    trig=((1,0),(0,1),(-1,0),(0,-1))
    translated=[]
    for row in base:
        co,si=trig[row['k'][0] % 4]
        c=np.asarray(row.get('cos',[0,0,0]),float)
        d=np.asarray(row.get('sin',[0,0,0]),float)
        translated.append({'k':row['k'],'cos':(c*co+d*si).tolist(),
                           'sin':(d*co-c*si).tolist()})
    shifted=calc.derive_signed_source_galerkin_trajectory(
        modes=translated,cutoff_squared=8,viscosity='1/1000',
        time_horizon='1/50',time_samples=3,high_frequency_radius='1/2',
        low_mediator_radius='11/10',phase_carrier_audit=True)
    expected=rows[(8,1)][0]['c103_signed_phase_carrier_audit']
    observed=shifted['c103_signed_phase_carrier_audit']
    assert expected['shell_axes']==observed['shell_axes']
    assert np.max(abs(np.asarray(expected['shell_signed_time_major'])[0]-
                      np.asarray(observed['shell_signed_time_major'])[0]))<2e-12


def test_c103_frozen_phase_robust_shell_candidates_preserved_without_false_promotion():
    """Check publication ledger; budget rankings are not selected on withheld worlds."""
    import json
    from pathlib import Path
    from source.organs.foundation.schema import digest_payload
    root=Path(__file__).resolve().parents[1]
    report=json.loads((root/'reports/ATLAS_NSE_INTERBAND_CURRENT.json').read_text())
    assert report['digest']==digest_payload({k:v for k,v in report.items() if k!='digest'})
    assert len(report['c101_discovery_portfolio']['candidates'])==5
    assert len(report['c102_supported_phase_temporal_search']['candidate_frontier_additions'])==3
    c=report['c103_multidimensional_signed_phase_carrier']
    assert c['digest']==digest_payload({k:v for k,v in c.items() if k!='digest'})
    assert len(c['measured_carriers'])==6
    assert [m['budget'] for m in c['frozen_shell_compression']]==[4,8,12,24,48,74]
    assert all(len(m['heldout'])==6 for m in c['frozen_shell_compression'])
    assert all(row['max_abs_shell_reconstruction_error'] < 2e-12 for row in c['measured_carriers'])
    assert c['boundaries']['N_uniform_bound_proved'] is False
    assert c['boundaries']['global_3d_unforced_regularity_proved'] is False
    assert c['boundaries']['new_worldwide_discovery_proved'] is False
