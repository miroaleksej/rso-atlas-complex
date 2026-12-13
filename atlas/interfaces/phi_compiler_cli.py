#!/usr/bin/env python3
"""Thin CLI for Φ-Compiler current-state external qualification; no scientific algorithms."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evaluation.lawspace_qualification import run_lawspace_qualification
from evaluation.phi_bench import run_hardware_digital_twin_benchmark, run_multiseed_benchmark
from evaluation.phi_physical_exam import (
    run_adapter_relay_contract,
    run_prebuild_qualification,
    run_real_device_open_loop_qualification,
)
from source.lawspace.api import LawSpaceAPI
from source.lawspace.runtime import LawSpaceRuntime
from source.lawspace.candidates import CandidateGenerationPipeline, regenerate_candidates, load_candidate_spot_checks, regenerate_quantum_method_routes
from source.lawspace.schema import digest_payload
from source.lawspace.resident_cognitive import ResidentStateLedgerOwner, validate_external_state_path
from evaluation.read_only_audit import run as run_read_only_audit


def main() -> None:
    parser = argparse.ArgumentParser(description="Run ΦCompiler current-state qualification, query or autonomous research")
    legacy_modes = ("lawspace", "lawspace-query", "candidate-query", "candidate-scan", "candidate-regenerate", "quantum-method-scan", "quantum-method-query", "synthetic", "hardware-twin", "physical-prebuild", "physical-adapter", "physical-open-loop", "all-offline")
    parser.add_argument("command", nargs="?", choices=("research","resident-state-restore","audit-read-only","self-diagnose","analytic-evolution"), help="Modern terminal command; legacy modes remain available through --mode")
    parser.add_argument("question", nargs="?", help="Human research question for the research command")
    parser.add_argument("--mode", choices=legacy_modes, default=None)
    parser.add_argument("--full", action="store_true", help="Compatibility alias for the same single operational self-diagnosis")
    parser.add_argument("--dimension", type=int, default=3, help="Galerkin coefficient dimension (2..4)")
    parser.add_argument("--derive-missing-axis", action="store_true", help="Use existing structural analytic engine in the native research cycle (local PDE certificate only)")
    parser.add_argument("--derive-dynamic-axis", action="store_true", help="Derive exact triadic non-identifiability from 3D periodic Fourier fields inside the native research cycle")
    parser.add_argument("--derive-commutator", action="store_true", help="Explore exact Fourier mode-pair commutator geometry inside the native research cycle")
    parser.add_argument("--derive-integrated-flux", action="store_true", help="Prove signed integrated cutoff flux bound and preserve weighted-sum hypotheses")
    parser.add_argument("--model-json", type=str, help="Exact research model as inline JSON; one shared route for polynomial ODEs and Fourier-Galerkin flows")
    parser.add_argument("--navier-stokes-directed", action="store_true", help="Exact PDE axes with backward dependency and witness-driven mathematical birth; no axis scan")
    parser.add_argument("--research-steps", type=int, default=64, help="Evidence-limited directed research budget; never fills with fake discoveries")
    parser.add_argument("--resume-open-frontier", action="store_true", help="Continue a verified frozen mathematical frontier without mutating it")
    parser.add_argument("--epoch-budget", type=int, default=1, help="Finite compute budget for one continuation tranche")
    parser.add_argument("--axis-budget", type=int, default=12, help="Local research axis budget per epoch")
    parser.add_argument("--candidate-budget", type=int, default=5, help="Local proof-program budget per epoch")
    parser.add_argument("--coordinates", default="e_low,e_high,flux,d_low,d_high,nu", help="Names of symbolic coordinates")
    parser.add_argument("--vector-field", default="-flux-nu*d_low;flux-nu*d_high;0;0;0;0", help="Semicolon-delimited exact polynomial derivatives")
    parser.add_argument("--observable", default="e_low+4*e_high", help="Typed polynomial research coordinate expression")
    parser.add_argument("--axis-id", default="zeta_shell", help="Typed research-local coordinate name")
    parser.add_argument("--derive-flux-dynamics", action="store_true", help="Compute exact initial Fourier flux time derivative including newly born PDE modes")
    parser.add_argument("--derive-multiscale-flux", action="store_true", help="Evaluate exact multiscale Fourier transfer and locate the open infinite-network closure")
    parser.add_argument("--shell-scales", default="1,4", help="Comma-separated separated integer Fourier scales; at most three")
    parser.add_argument("--shell-amplitudes", default="1,1/2", help="Comma-separated exact rational shell amplitudes")
    parser.add_argument("--triad-mediator", type=int, default=2, help="Wavevector magnitude of triad mediator P")
    parser.add_argument("--triad-receiver", type=int, default=8, help="Transverse wavevector magnitude Q")
    parser.add_argument("--triad-offset", type=int, default=-1, help="Longitudinal component L of donor wavevector")
    parser.add_argument("--triad-amplitudes", default="1,1,1", help="Three exact rational polarization amplitudes")
    parser.add_argument("--axis-amplitude", default="2", help="Positive rational amplitude of structural non-identifiability witness")
    parser.add_argument("--wiener-shells", type=int, default=5, help="C78 exact rational dyadic witness shell count")
    parser.add_argument("--residual-axis-audit", action="store_true", help="C74 L2/Hminus1 residual, born modes and phase/polarization decomposition")
    parser.add_argument("--continuous-signed-variation-certificate", action="store_true", help="C87-C88 exact rational continuous signed Bernstein positive-transfer certificate")
    parser.add_argument("--shell-temporal-compensation", action="store_true", help="C92 exact rational mediator-shell signed temporal cancellation on the existing C88 comparator")
    parser.add_argument("--causal-heat-time-scan", action="store_true", help="C97 actual Galerkin source causal heat phase correlation, numerical temporal reconstruction (not a PDE certificate)")
    parser.add_argument("--source-lie-heat-scan", action="store_true", help="C98 exact Galerkin nonlinear-source Lie derivative and numerical Hermite causal heat diagnostic")
    parser.add_argument("--mediator-scan-radii-json", type=str, default=None, help="C90 existing Fourier triad joint phase-tail scan; JSON list of positive rational radii")
    parser.add_argument("--lie-derivative-order", type=int, choices=(1,2,3), default=1, help="C90 exact born high-mediator Lie derivative order (existing Fourier organ)")
    parser.add_argument("--shell-jet-scan", action="store_true", help="C91 exact born mediator shell-resolved signed Lie jets; reuse existing Galerkin operator")
    parser.add_argument("--compare-native-closures", action="store_true", help="Compare Stokes and exact-heat Picard closures on real Galerkin trajectories")
    parser.add_argument("--galerkin-time-samples", type=int, default=21, help="Sample actual Galerkin trajectories")
    parser.add_argument("--galerkin-integration-method", choices=("DOP853","RK45"), default="DOP853")
    parser.add_argument("--quartet-audit", action="store_true", help="Audit signed quartets in the existing C68 analytic route (cost scales with active Fourier support)")
    parser.add_argument("--helical-field", choices=("C48_PHASE_SIGNED", "C48_PHASE_REVERSED", "SINGLE_SPHERE_MIXED_HELICITY", "EXACT_BELTRAMI", "MULTIRADIUS_SHEAR"), default="C48_PHASE_SIGNED", help="Frozen solenoidal Fourier field for exact C57 dual-depletion audit")
    parser.add_argument("--phase-cutoff-squared",type=int,default=None,help="Explicit squared Galerkin cutoff for signed phase evolution; omitted retains all first-born modes")
    parser.add_argument("--helical-modes-json", type=str, default=None, help="Typed arbitrary finite Fourier controls: JSON array with k, cos, sin (exact rational entries)")
    parser.add_argument("--initial-energy", default="2", help="C60 nonnegative normalized L2 energy upper bound (exact rational)")
    parser.add_argument("--initial-enstrophy", default="3", help="C60 positive initial H1 enstrophy upper bound")
    parser.add_argument("--high-frequency-radius", default="8", help="C60 positive Fourier radius threshold")
    parser.add_argument("--low-mediator-radius", default="2", help="Diagnostic low mediator wavenumber L; NOT an upper bound on Fourier axis order")
    parser.add_argument("--time-horizon", default="1", help="Positive time T for an integrated conditional or uniform budget")
    parser.add_argument("--relative-excess-threshold", default="1/2", help="C60 positive dissipation-normalized phase excess threshold")
    parser.add_argument("--high-tail-threshold", default="1/4", help="C60 positive high-frequency critical energy threshold")
    parser.add_argument("--space-exponent", default="6", help="Exact rational q>3 for conditional 3D Serrin exponent check")
    parser.add_argument("--viscosity", default="1", help="Exact positive rational viscosity")
    parser.add_argument("--analytic-stage", choices=("finite", "periodic-weak-limit", "critical-serrin", "missing-axis", "triadic-dynamic-axis", "multiscale-triad-network", "fourier-commutator", "fourier-flux-dynamics", "integrated-flux-budget", "typed-coordinate-evolution", "helical-radial-double-depletion", "signed-phase-dynamics", "real-galerkin-source-trajectory", "critical-residence-budget", "critical-wiener-frontier", "causal-heat-history-audit"), default="finite", help="Choose existing analytic research stage")
    parser.add_argument("--boundary", choices=("PERIODIC", "NO_SLIP"), default="PERIODIC")
    parser.add_argument("--forcing", choices=("NONE", "L2_TIME_V_DUAL"), default="NONE")
    parser.add_argument("--repeats", type=int, default=10)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--shard-size", type=int, default=60)
    parser.add_argument("--contract", type=Path, default=ROOT / "hardware" / "PHYSICAL_STAND.json")
    parser.add_argument("--query", type=str, default="")
    parser.add_argument("--domain", type=str)
    parser.add_argument("--generator", type=str)
    parser.add_argument("--category", type=str)
    parser.add_argument("--risk", type=str)
    parser.add_argument("--source-owner", type=str)
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--max-order", type=int, default=None, help="Optional explicit prefix order; omitted means all registered method orders")
    parser.add_argument("--combination-budget", type=int, default=None, help="Fail-closed upper bound for method combinations; omitted means the exact finite full scan")
    parser.add_argument("--capability", type=str)
    parser.add_argument("--host", type=str)
    parser.add_argument("--expected-serial", type=str)
    parser.add_argument("--operator-approved", action="store_true")
    parser.add_argument("--raw-output", type=Path)
    parser.add_argument("--state-dir", type=Path, help="External mutable workspace for Resident state; defaults to PHI_STATE_DIR/XDG state")
    parser.add_argument("--read-only-state", action="store_true", help="Run research without committing Resident state")
    parser.add_argument("--snapshot", type=Path, help="Resident state snapshot JSON for resident-state-restore")
    parser.add_argument("--expected-sha256", type=str, help="Optional expected SHA-256 of the resident snapshot")
    parser.add_argument("--overwrite-state", action="store_true", help="Explicitly allow replacement of an existing external resident state")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    mode = args.command or args.mode or "all-offline"
    if args.full and mode != "self-diagnose":
        parser.error("--full requires self-diagnose")
    # Fail closed before executing research if a sealed runtime was modified.
    # This protects cooperative CLI workflows; it is not an OS file permission.
    from evaluation.change_authority import verify_release
    signed_runtime = verify_release(ROOT, verify_contents=True)
    if signed_runtime.get('status') != 'PASS_SIGNED_RELEASE':
        print(json.dumps(signed_runtime, ensure_ascii=False, indent=2), file=sys.stderr)
        raise SystemExit(4)
    # The Math-Only runtime is authoritative; no fallback imports of absent AI.
    startup = LawSpaceAPI(ROOT).get_phi_runtime_startup_diagnostic()
    if startup.get("status") != "PASS_STARTUP_HEALTH":
        print(json.dumps(startup, ensure_ascii=False, indent=2), file=sys.stderr)
        raise SystemExit(3)
    result = {}
    exit_code = 0
    if mode == "self-diagnose":
        from evaluation.unified_release_qualification import run_system_self_diagnostic
        result["self_diagnosis"] = run_system_self_diagnostic(ROOT)
        if result["self_diagnosis"].get("status") != "PASS_OPERATIONAL_CRITICAL_PATH":
            exit_code = 2
    if mode == "analytic-evolution" and args.analytic_stage == "typed-coordinate-evolution":
        coordinates = [v.strip() for v in args.coordinates.split(",")]
        components = [v.strip() for v in args.vector_field.split(";")]
        if len(components) != len(coordinates):
            parser.error("--vector-field must supply one derivative per coordinate")
        result["analytic_evolution"] = LawSpaceAPI(ROOT).derive_typed_coordinate_evolution({
            "coordinates":coordinates, "evolution":dict(zip(coordinates, components)),
            "observable":args.observable, "axis_id":args.axis_id})
    if mode == "analytic-evolution" and args.analytic_stage != "typed-coordinate-evolution":
        result["analytic_evolution"] = LawSpaceAPI(ROOT).analyze_phi_functional_estimate({"kind": {"finite":"EXACT_GALERKIN_EVOLUTION_ENERGY", "periodic-weak-limit":"PERIODIC_NAVIER_STOKES_WEAK_GALERKIN", "critical-serrin":"CONDITIONAL_3D_SERRIN_EXPONENT_CERTIFICATE", "missing-axis":"STRUCTURAL_MISSING_AXIS_DISCOVERY", "triadic-dynamic-axis":"TRIADIC_DYNAMIC_MISSING_AXIS_DISCOVERY", "multiscale-triad-network":"MULTISCALE_FOURIER_TRIAD_NETWORK", "fourier-commutator":"FOURIER_TRIAD_COMMUTATOR_GEOMETRY", "fourier-flux-dynamics":"FOURIER_FLUX_TIME_DERIVATIVE", "integrated-flux-budget":"INTEGRATED_FOURIER_CUTOFF_FLUX_BUDGET", "helical-radial-double-depletion":"HELICAL_RADIAL_DOUBLE_DEPLETION", "signed-phase-dynamics":"SIGNED_PHASE_COHERENCE_EVOLUTION", "real-galerkin-source-trajectory":"REAL_GALERKIN_SIGNED_SOURCE_TRAJECTORY", "critical-residence-budget":"CRITICAL_PHASE_GATE_RESIDENCE_BUDGET", "critical-wiener-frontier":"CRITICAL_WIENER_FRONTIER", "causal-heat-history-audit":"CAUSAL_HEAT_HISTORY_PHASE_AUDIT"}[args.analytic_stage], "dimension":args.dimension, "viscosity":args.viscosity, **({"max_explicit_shells":args.wiener_shells,"time_horizon":args.time_horizon} if args.analytic_stage == "critical-wiener-frontier" else {}), **({"field":args.helical_field,"modes":json.loads(args.helical_modes_json) if args.helical_modes_json else None,"boundary":args.boundary,"forcing":args.forcing,"high_frequency_radius":args.high_frequency_radius,"low_mediator_radius":args.low_mediator_radius,"lie_cutoff_squared":args.phase_cutoff_squared,"lie_derivative_order":args.lie_derivative_order,"shell_jet_scan":args.shell_jet_scan} if args.analytic_stage == "helical-radial-double-depletion" else {}), **({"field":args.helical_field,"modes":json.loads(args.helical_modes_json) if args.helical_modes_json else None,"boundary":args.boundary,"forcing":args.forcing,"high_frequency_radius":args.high_frequency_radius,"low_mediator_radius":args.low_mediator_radius,"quartet_audit":args.quartet_audit} if args.analytic_stage == "signed-phase-dynamics" else {}), **({"initial_energy":args.initial_energy,"initial_enstrophy":args.initial_enstrophy,"high_frequency_radius":args.high_frequency_radius,"relative_excess_threshold":args.relative_excess_threshold,"high_tail_threshold":args.high_tail_threshold,"boundary":args.boundary,"forcing":args.forcing} if args.analytic_stage == "critical-residence-budget" else {}), **({"cutoff_squared":args.phase_cutoff_squared} if args.analytic_stage == "signed-phase-dynamics" else {}), **({"boundary":args.boundary,"forcing":args.forcing,"initial_energy":args.initial_energy,"low_mediator_radius":args.low_mediator_radius,"high_frequency_radius":args.high_frequency_radius,"time_horizon":args.time_horizon} if args.analytic_stage == "integrated-flux-budget" else {}), **({"boundary":args.boundary,"forcing":args.forcing} if args.analytic_stage == "periodic-weak-limit" else {}), **({"spatial_exponent":args.space_exponent} if args.analytic_stage == "critical-serrin" else {}), **({"amplitude":args.axis_amplitude,"boundary":args.boundary,"forcing":args.forcing} if args.analytic_stage in ("missing-axis", "triadic-dynamic-axis") else {}), **({"viscosity":args.viscosity} if args.analytic_stage == "triadic-dynamic-axis" else {}), **({"scales":args.shell_scales,"shell_amplitudes":args.shell_amplitudes,"boundary":args.boundary,"forcing":args.forcing} if args.analytic_stage == "multiscale-triad-network" else {}), **({"mediator_scale":args.triad_mediator,"receiver_scale":args.triad_receiver,"longitudinal_offset":args.triad_offset,"amplitudes":args.triad_amplitudes,"boundary":args.boundary,"forcing":args.forcing} if args.analytic_stage in ("fourier-commutator", "fourier-flux-dynamics") else {}), **({"field":args.helical_field,"modes":json.loads(args.helical_modes_json) if args.helical_modes_json else None,"boundary":args.boundary,"forcing":args.forcing,"high_frequency_radius":args.high_frequency_radius,"low_mediator_radius":args.low_mediator_radius,"cutoff_squared":args.phase_cutoff_squared if args.phase_cutoff_squared is not None else 4,"time_horizon":args.time_horizon,"time_samples":args.galerkin_time_samples,"integration_method":args.galerkin_integration_method,"closure_comparison":args.compare_native_closures,"residual_axis_audit":args.residual_axis_audit,"continuous_signed_variation_certificate":args.continuous_signed_variation_certificate,"mediator_scan_radii":json.loads(args.mediator_scan_radii_json) if args.mediator_scan_radii_json else None,"shell_temporal_compensation":args.shell_temporal_compensation,"causal_heat_time_scan":args.causal_heat_time_scan,"source_lie_heat_scan":args.source_lie_heat_scan} if args.analytic_stage == "real-galerkin-source-trajectory" else {})})
    if mode == "research":
        question = str(args.question or args.query or "").strip()
        if args.model_json:
            if args.navier_stokes_directed or args.resume_open_frontier:
                parser.error("--model-json is the generic research route and cannot be combined with legacy directed stages")
            specification = json.loads(args.model_json)
            if not isinstance(specification, dict):
                parser.error("--model-json requires a JSON object")
            if not question:
                parser.error("universal research requires an explicit question")
            if args.state_dir is not None:
                import os
                os.environ["PHI_STATE_DIR"] = str(args.state_dir.resolve())
            modeling_request=specification.pop('axis_modeling_request',None)
            result["research"] = LawSpaceAPI(ROOT).run_universal_dynamics_research(
                question=question, specification=specification,
                research_budget=args.research_steps, persist=not args.read_only_state,
                axis_modeling_request=modeling_request)
        elif args.navier_stokes_directed:

            if args.resume_open_frontier or any((args.derive_missing_axis, args.derive_dynamic_axis,
                  args.derive_multiscale_flux, args.derive_commutator, args.derive_flux_dynamics,
                  args.derive_integrated_flux)):
                parser.error("directed physical-axis research cannot be mixed with scan/manual analytic stages")
            if not question:
                from source.lawspace.research_cycle import PersistentResearchPortfolioOwner
                question = PersistentResearchPortfolioOwner(LawSpaceRuntime(ROOT)).continued_research_question()
            if args.state_dir is not None:
                import os
                os.environ["PHI_STATE_DIR"] = str(args.state_dir.resolve())
            result["research"] = LawSpaceAPI(ROOT).run_directed_navier_stokes_research(
                question=question, viscosity=args.viscosity, research_budget=args.research_steps,
                persist=not args.read_only_state)
        elif args.resume_open_frontier:
            if not args.read_only_state:
                parser.error("--resume-open-frontier requires --read-only-state; archive promotion is a separate attested release action")
            if not question:
                from source.lawspace.research_cycle import PersistentResearchPortfolioOwner
                question = PersistentResearchPortfolioOwner(LawSpaceRuntime(ROOT)).continued_research_question()
            result["research"] = LawSpaceAPI(ROOT).continue_attested_mathematical_frontier(
                question=question, epoch_budget=args.epoch_budget,
                axis_budget=args.axis_budget, candidate_budget=args.candidate_budget)
        else:
            if not question:
                parser.error('research requires a question: phi-compiler research "..."')
            request = {"question": question, "commit_resident_state": not args.read_only_state}
            if sum((args.derive_missing_axis, args.derive_dynamic_axis, args.derive_multiscale_flux, args.derive_commutator, args.derive_flux_dynamics, args.derive_integrated_flux)) > 1:
                parser.error("choose one analytic certificate per research call")
            if args.derive_missing_axis or args.derive_dynamic_axis or args.derive_multiscale_flux or args.derive_commutator or args.derive_flux_dynamics or args.derive_integrated_flux:
                request["structural_axis_spec"] = {
                    "kind":("INTEGRATED_FOURIER_CUTOFF_FLUX_BUDGET" if args.derive_integrated_flux else "FOURIER_FLUX_TIME_DERIVATIVE" if args.derive_flux_dynamics
                            else "FOURIER_TRIAD_COMMUTATOR_GEOMETRY" if args.derive_commutator
                            else "MULTISCALE_FOURIER_TRIAD_NETWORK" if args.derive_multiscale_flux
                            else "TRIADIC_DYNAMIC_MISSING_AXIS_DISCOVERY" if args.derive_dynamic_axis
                            else "STRUCTURAL_MISSING_AXIS_DISCOVERY"),
                    "dimension":args.dimension, "amplitude":args.axis_amplitude,
                    "boundary":args.boundary, "forcing":args.forcing,
                    "viscosity":args.viscosity,
                    **({"scales":args.shell_scales,"shell_amplitudes":args.shell_amplitudes}
                       if args.derive_multiscale_flux else {}),
                    **({"mediator_scale":args.triad_mediator,"receiver_scale":args.triad_receiver,"longitudinal_offset":args.triad_offset,"amplitudes":args.triad_amplitudes} if args.derive_commutator or args.derive_flux_dynamics else {})}
            if args.state_dir is not None:
                request["resident_state_path"] = str(args.state_dir / "resident_cognitive_state.json")
            result["research"] = LawSpaceAPI(ROOT).run_autonomous_research(request)
    if mode == "resident-state-restore":
        if args.snapshot is None:
            parser.error("resident-state-restore requires --snapshot")
        runtime=LawSpaceRuntime(ROOT)
        dest=(args.state_dir / "resident_cognitive_state.json") if args.state_dir is not None else runtime.external_state_path("resident_cognitive_state")
        dest=validate_external_state_path(runtime,dest)
        ledger=ResidentStateLedgerOwner(dest,system_release=runtime.current_release_id())
        result["resident_state_restore"]=ledger.restore_snapshot(args.snapshot,expected_sha256=args.expected_sha256,overwrite=args.overwrite_state)
    if mode == "audit-read-only":
        result["read_only_audit"]=run_read_only_audit(ROOT)
    if mode in ("lawspace", "all-offline"):
        result["lawspace"] = run_lawspace_qualification(ROOT)
    if mode == "lawspace-query":
        if not args.query.strip():
            parser.error("lawspace-query requires --query")
        result["lawspace_query"] = {"query": args.query, "domain": args.domain, "results": LawSpaceAPI(ROOT).search_entities(args.query, args.domain, args.limit)}
    if mode == "candidate-query":
        api = LawSpaceAPI(ROOT)
        result["candidate_query"] = {
            "domain": args.domain, "generator": args.generator, "category": args.category,
            "risk": args.risk, "source_owner": args.source_owner,
            "results": api.search_candidates(
                domain_id=args.domain, generator_id=args.generator, category=args.category,
                risk_class=args.risk, source_owner_id=args.source_owner, limit=args.limit,
            ),
        }
    if mode == "candidate-scan":
        runtime = LawSpaceRuntime(ROOT)
        regenerated, summary = CandidateGenerationPipeline(runtime.catalog, runtime.bridges, load_candidate_spot_checks(ROOT)).run()
        persisted_ids = [row.get("candidate_id") for row in runtime.candidates]
        persisted_digests = [row.get("digest") for row in runtime.candidates]
        summary = dict(summary)
        summary["persisted_count"] = len(runtime.candidates)
        summary["ids_match_persisted"] = [row["candidate_id"] for row in regenerated] == persisted_ids
        summary["digests_match_persisted"] = [row["digest"] for row in regenerated] == persisted_digests
        summary["status"] = "PASS" if summary["ids_match_persisted"] and summary["digests_match_persisted"] else "FAIL"
        summary["all_acceptance_gates_pass"] = summary["status"] == "PASS"
        summary["sha256"] = digest_payload({k: v for k, v in summary.items() if k != "sha256"})
        result["candidate_scan"] = summary
    if mode == "candidate-regenerate":
        runtime = LawSpaceRuntime(ROOT)
        result["candidate_regenerate"] = regenerate_candidates(ROOT, runtime.catalog, runtime.bridges)
    if mode == "quantum-method-scan":
        try:
            result["quantum_method_scan"] = regenerate_quantum_method_routes(
                ROOT, max_order=args.max_order, limit=args.limit, combination_budget=args.combination_budget
            )
        except RuntimeError as exc:
            if not str(exc).startswith("SCAN_BUDGET_INSUFFICIENT:"):
                raise
            result["quantum_method_scan"] = {
                "schema": "phi-quantum-method-scan-block/v4.5",
                "status": "BLOCKED_INSUFFICIENT_COMBINATION_BUDGET",
                "error": str(exc),
                "max_order": args.max_order,
                "combination_budget": args.combination_budget,
                "all_registered_orders_scanned": False,
            }
            exit_code = 2
    if mode == "quantum-method-query":
        api = LawSpaceAPI(ROOT)
        result["quantum_method_query"] = {
            "capability": args.capability,
            "results": api.search_quantum_method_routes(capability=args.capability, limit=args.limit),
        }
    if mode in ("synthetic", "all-offline"):
        result["synthetic"] = run_multiseed_benchmark(repeats_per_hypothesis=args.repeats, workers=args.workers, shard_size=args.shard_size)
    if mode in ("hardware-twin", "all-offline"):
        result["hardware_twin"] = run_hardware_digital_twin_benchmark()
    if mode in ("physical-prebuild", "all-offline"):
        result["physical_prebuild"] = run_prebuild_qualification(args.contract)
    if mode in ("physical-adapter", "all-offline"):
        result["physical_adapter"] = run_adapter_relay_contract(args.contract)
    if mode == "physical-open-loop":
        if not args.host or not args.expected_serial or args.raw_output is None:
            parser.error("physical-open-loop requires --host, --expected-serial and --raw-output")
        result["physical_open_loop"] = run_real_device_open_loop_qualification(
            args.contract, host=args.host, expected_serial=args.expected_serial,
            operator_approved=args.operator_approved, raw_output_path=args.raw_output,
        )

    payload = result[next(iter(result))] if len(result) == 1 else result
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(payload, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
        print(json.dumps({
            "output": str(args.output), "mode": mode,
            "reports": {key: {"status": value.get("status") if isinstance(value, dict) else None, "sha256": value.get("sha256") if isinstance(value, dict) else None, "all_acceptance_gates_pass": value.get("all_acceptance_gates_pass") if isinstance(value, dict) else None} for key, value in result.items()},
        }, indent=2, ensure_ascii=False))
    else:
        print(json.dumps(payload, indent=2, ensure_ascii=False, default=str))
    if exit_code:
        raise SystemExit(exit_code)


if __name__ == "__main__":
    main()
