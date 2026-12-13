from pathlib import Path
from functools import lru_cache
import hashlib
import json

from source.lawspace.api import LawSpaceAPI
from source.lawspace.runtime import LawSpaceRuntime
from source.lawspace.domains import DOMAIN_REGISTRIES, canonical_axis_count
from source.lawspace.black_hole import BlackHoleLabOwner
from source.lawspace.einstein_dynamics import EinsteinDynamicsOwner
from source.lawspace.neutrino import NeutrinoPhenomenologyOwner
from source.lawspace.particle_space import ParticleSpaceOwner
from source.lawspace.pharmaceutical import PharmaceuticalDomainOwner
from source.lawspace.aeronautics import AeronauticsLawIntersectionClosureOwner
from source.lawspace.quantum_vacuum import QuantumVacuumGravityIntersectionOwner
from source.lawspace.mathematical_invention import MathematicalInventionKernel
from source.lawspace.theory_compiler import TheoryCompilerKernel
from source.lawspace.knowledge_evolution import CrossDomainBridgeOwner
from source.lawspace.schema import digest_payload

ROOT = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=1)
def _frontier_replay_readonly():
    from evaluation.lawspace_qualification import run_frontier_scan_current
    ledger = ROOT / "data/frontiers/ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl"
    before = hashlib.sha256(ledger.read_bytes()).hexdigest()
    result = run_frontier_scan_current(ROOT, pair_frontier_limit=256, persist_ledger=False)
    after = hashlib.sha256(ledger.read_bytes()).hexdigest()
    return result, before, after


def test_current_runtime_registry_is_snapshot_not_ceiling():
    runtime = LawSpaceRuntime(ROOT)
    count = canonical_axis_count()
    assert count == sum(len(reg.axes) for reg in DOMAIN_REGISTRIES.values())
    assert count > 0
    assert len(DOMAIN_REGISTRIES) == 13
    # The registry is a coherent current snapshot, never a fixed science ceiling.
    # New verified law passports must not make qualification obsolete.
    passports = runtime.catalog.passports
    assert len(passports) >= len(DOMAIN_REGISTRIES)
    assert all(key == passport.owner_id and passport.digest
               for key, passport in passports.items())
    assert len(runtime.candidates) == 0
    assert len(runtime.evidence) == 0
    assert len(runtime.quantum_method_routes) == 0
    assert len(runtime.constants) == 26
    assert len(runtime.computational_methods) >= 22


def test_preexisting_domain_owners_remain_live():
    contracts = [
        BlackHoleLabOwner().contract(),
        EinsteinDynamicsOwner().contract(),
        NeutrinoPhenomenologyOwner().contract(),
        ParticleSpaceOwner().contract(),
        PharmaceuticalDomainOwner().contract(),
        AeronauticsLawIntersectionClosureOwner(ROOT).contract(),
        QuantumVacuumGravityIntersectionOwner(ROOT).contract(),
        MathematicalInventionKernel(ROOT).contract(),
        TheoryCompilerKernel(ROOT).contract(),
    ]
    assert all(c.get('owner_id') for c in contracts)
    assert len({c['owner_id'] for c in contracts}) == len(contracts)


def test_closed_loop_research_is_registered_as_mutation_tool():
    from source.lawspace.api import LawSpaceAPI
    assert "run_closed_loop_research" in LawSpaceAPI.MUTATION_TOOLS
    assert "run_closed_loop_research" not in LawSpaceAPI.READ_TOOLS


def test_theory_compiler_exposes_hierarchical_observational_owner():
    contract = TheoryCompilerKernel(ROOT).contract()
    owner = contract["hierarchical_observational_theory_owner"]
    assert owner["owner_id"].startswith("HIERARCHICAL-OBSERVATIONAL-THEORY/")
    assert owner["candidate_evaluation"] == "ATTACK_PLUS_DEFENSE"
    assert owner["group_latent_state_must_make_prediction"] is True
    assert owner["representation_mechanism_may_be_identified_before_causal_origin"] is True
    assert owner["causal_origin_resolution_required_for_scientific_promotion"] is True


def test_typed_bridge_can_transfer_or_refuse_without_merging_axes():
    owner = CrossDomainBridgeOwner()
    positive = owner.certify_typed_law_bridge(
        source={'dimension_signature':'FIELD_PER_SOURCE','validity_tags':['inverse_square'],'operator_family':'DIVIDE_BY_TEST_SOURCE'},
        target={'dimension_signature':'FIELD_PER_SOURCE','validity_tags':['inverse_square'],'operator_family':'DIVIDE_BY_TEST_SOURCE'},
        mapping={'SOURCE':'SOURCE','TEST_SOURCE':'TEST_SOURCE'}, consequence_transfer=True,
    )
    # Matching labels and the caller's claim do not prove operator commutation.
    assert positive['status'] == 'MATHEMATICAL_ANALOGY_ONLY'
    assert not positive['scientific_promotion_allowed']
    assert 'EXACT_TYPED_OPERATOR_COMMUTATION' in positive['proof_obligations']
    negative = owner.certify_typed_law_bridge(
        source={'dimension_signature':'DIMENSIONLESS','validity_tags':['chemical_activity'],'operator_family':'NEG_LOG'},
        target={'dimension_signature':'DIMENSIONLESS','validity_tags':['independent_probability'],'operator_family':'NEG_LOG'},
        mapping={'ARG':'ARG'}, consequence_transfer=False,
    )
    assert negative['status'] == 'MATHEMATICAL_ANALOGY_ONLY'
    assert negative['canonical_axes_merged'] is False


def test_current_api_exposes_adaptive_kernel_and_preserves_domain_surfaces():
    api = LawSpaceAPI(ROOT)
    adaptive = {
        'get_adaptive_research_kernel_contract', 'advance_adaptive_research',
        'search_observations_for_function_forms',
        'get_claim_provenance_firewall_contract', 'run_energy_space_temperature_axis_control',
        'run_temperature_energy_adaptive_control',
        'run_adaptive_research_kernel_qualification', 'synthesize_phi_executable_representation',
    }
    preserved = {
        'get_black_hole_lab_contract','get_einstein_dynamics_contract','get_neutrino_owner_contract',
        'get_particle_space_contract','get_pharmaceutical_domain_contract','get_quantum_vacuum_gravity_contract',
        'get_science_atlas_core_qualification','get_tensor_geometry_contract',
    }
    assert adaptive | preserved <= set(api.READ_TOOLS)


def test_current_release_tree_and_book_are_single_authority():
    assert not (ROOT/'docs/history').exists()
    hist = ROOT/'reports/history'
    if hist.exists():
        assert [p.name for p in hist.iterdir()] == ['version-control']
        assert all(p.is_file() for p in (hist/'version-control').iterdir())
    books = list(ROOT.glob('MATHEMATICAL_BOOK*.md'))
    assert books == [ROOT/'MATHEMATICAL_BOOK.md']
    text = books[0].read_text(encoding='utf-8')
    assert 'CURRENT 0.15.29.0' in text
    assert 'Adaptive Research Kernel' in text
    # Sealed SC8/SC9 distribution uses digest and manifest_digest aliases
    # for the SAME canonical body. Valid historical reports must remain
    # visible to the unified release qualifier rather than be marked residue.
    from evaluation.unified_release_qualification import run_release_qualification
    qualification=run_release_qualification(ROOT)
    assert qualification['checks']['no_unexpected_report_residue'] is True


def test_global_axis_space_is_open_ended_not_619_fundamental():
    from source.lawspace.candidates import global_axis_combination_contract
    contract = global_axis_combination_contract()
    current = contract['current_registered_axis_count']
    assert current == canonical_axis_count()
    assert int(contract['total_nonempty_registered_axis_subsets']) == (1 << current) - 1
    assert contract['fixed_axis_combination_order_ceiling'] is None
    assert contract['claim_boundary']['all_possible_scientific_axes_known'] is False
    birth = LawSpaceAPI(ROOT).get_atlas_law_space_search_contract()['axis_birth_cardinality_contract']
    assert birth['axis_birth_cardinality'] == 'ADAPTIVE'
    assert birth['multi_axis_birth'] == 'ALLOWED'
    assert birth['higher_order_interaction_axes'] == 'ALLOWED'
    assert birth['fixed_axis_count_per_cycle'] is None
    assert birth['search'] == ['SPARSE', 'ADAPTIVE', 'OPEN_ENDED']
    assert birth['problem_structure_selects_birth_cardinality'] is True
    assert birth['single_axis_greedy_growth_required'] is False
    assert birth['finite_execution_cycle_materializes_finite_axis_set'] is True
    assert birth['each_axis_requires_individual_typed_admission_and_promotion_receipts'] is True
    assert birth['batch_birth_bypasses_axis_lifecycle'] is False


def test_owner_connected_search_reuses_existing_strong_gravity_owners():
    from source.lawspace.candidates import DirectedResearchQuery, directed_owner_hypergraph_research
    from source.lawspace.research_cycle import ScientificResearchCycleOwner
    runtime = LawSpaceRuntime(ROOT)
    surfaces = ScientificResearchCycleOwner(runtime)._runtime_owner_search_surfaces()
    query = DirectedResearchQuery(
        question='stationary axisymmetric black hole horizon gauge tensor geometry',
        required_domains=('physics',),
        target_axis_ids=('coordinate_frame','curvature_regime','gauge_group','perturbation_order'),
        seed_owner_ids=('TENSOR-GEOMETRY-OWNER/12.6.0','EINSTEIN-DYNAMICS-OWNER/12.6.0'),
    )
    result = directed_owner_hypergraph_research(runtime.catalog, runtime.bridges, query, owner_surfaces=surfaces)
    selected = set(result.get('selected_runtime_owner_ids', []))
    assert {'TENSOR-GEOMETRY-OWNER/12.6.0','EINSTEIN-DYNAMICS-OWNER/12.6.0'} <= selected


def test_atomic_frontier_is_regression_owner_not_persisted_seed():
    path = ROOT/'reports/SEQUENTIAL_PHI_ATOMIC_FRONTIER_CURRENT.json'
    assert not path.exists()
    assert (ROOT/'source/organs/adapters/atomic_frontier.py').exists()


def test_adaptive_research_kernel_is_current_authority_without_fixed_ceiling():
    from source.lawspace.research_cycle import AdaptiveResearchKernelOwner, ProvenanceClaimFirewallOwner
    kernel = AdaptiveResearchKernelOwner(LawSpaceRuntime(ROOT)).contract()
    assert kernel['authoritative_research_orchestration'] is True
    assert kernel['space_policy']['canonical_axis_count_is_ceiling'] is False
    assert kernel['space_policy']['fixed_hypothesis_complexity_ceiling'] is None
    assert kernel['space_policy']['fixed_competitor_count_as_truth_gate'] is False
    firewall = ProvenanceClaimFirewallOwner().contract()
    assert firewall['rules']['assistant_can_stamp_atlas_native'] is False


def test_temperature_axis_is_added_to_space_before_any_formula_coupling():
    result = LawSpaceAPI(ROOT).run_energy_space_temperature_axis_control()
    assert result['status'] == 'PASS_ENERGY_SPACE_TEMPERATURE_AXIS_AUGMENTATION_CONTROL'
    checks = result['checks']
    assert checks['temperature_not_in_initial_formula_space'] is True
    assert checks['temperature_present_as_dormant_axis'] is True
    assert checks['coupled_residual_selects_temperature'] is True
    assert checks['coupled_control_activates_temperature'] is True
    assert checks['coupled_control_improves_after_activation'] is True
    assert checks['coupled_control_born_relation_uses_temperature_only_post_activation'] is True
    assert checks['coupled_sealed_holdout_passes_after_freeze'] is True
    assert checks['null_control_does_not_activate_temperature'] is True
    assert checks['null_control_keeps_temperature_out_of_effective_formula_space'] is True
    assert checks['both_controls_not_claimed_as_physical_law'] is True


def test_representation_activation_is_explicitly_not_causal_establishment():
    from evaluation.navier_stokes_blind_experiment import MASK, _kernel_request, _world_rows
    api = LawSpaceAPI(ROOT)
    receipt = api.advance_adaptive_research(
        _kernel_request("x", _world_rows("x", "discovery"), _world_rows("x", "sealed"))
    )
    activation = receipt["axis_activation"]
    result = receipt["result"]
    assert activation["activated_axes"] == [MASK["diffusion"]]
    assert activation["representation_status"] == "REPRESENTATION_ACTIVATED"
    assert activation["causal_status"] == "CAUSALLY_NOT_ESTABLISHED"
    assert activation["causal_ready_axes"] == []
    assert activation["causally_established_axes"] == []
    assert activation["automatic_causal_axis_selection_allowed"] is False
    assert activation["representation_activated_does_not_equal_causally_established"] is True
    assert result["representation_activation_is_causal_establishment"] is False
    assert result["causally_established_axis_variables"] == []
    assert receipt["claim_boundary"]["representation_activation_is_causal_proof"] is False


def test_assistant_cannot_assign_atlas_native_claim_origin():
    api = LawSpaceAPI(ROOT)
    try:
        api.propose_candidate({'epistemic_state':'PENDING_PROPOSAL','claim_origin':'ATLAS_NATIVE','statement':'fabricated'})
    except PermissionError:
        pass
    else:
        raise AssertionError('proposal API assigned ATLAS_NATIVE')
    row = api.propose_candidate({'epistemic_state':'PENDING_PROPOSAL','statement':'temperature may matter'})
    assert row['claim_origin'] == 'ASSISTANT_HYPOTHESIS'
    assert row['atlas_native'] is False


def test_representation_gap_can_synthesize_executable_operator_without_named_law():
    qualification = LawSpaceAPI(ROOT).run_phi_theory_compiler_qualification()
    assert qualification['status'] == 'PASS_PHI_THEORY_COMPILER_QUALIFICATION'
    checks = {row['check']: row['status'] for row in qualification['checks']}
    assert checks['operator_candidate_synthesized'] == 'PASS'
    assert checks['operator_holdout_never_used_for_term_selection'] == 'PASS'
    assert checks['operator_backward_pruning_never_reads_holdout'] == 'PASS'
    assert checks['direct_gap_rejects_unattested_operator_rows'] == 'PASS'
    assert checks['direct_gap_accepts_digest_bound_operator_provenance'] == 'PASS'
    assert checks['operator_compiles'] == 'PASS'
    assert checks['operator_executes'] == 'PASS'
    assert checks['generalized_eigenproblem_executes'] == 'PASS'
    assert checks['self_consistent_fixed_point_executes'] == 'PASS'
    assert checks['insufficient_operator_evidence_fails_closed'] == 'PASS'
    assert checks['no_named_law_required'] == 'PASS'
    assert checks['atomic_world_owner_contract'] == 'PASS'
    assert checks['atomic_world_cycle_atlas_redesigns_carrier_after_typed_feedback'] == 'PASS'
    assert checks['atomic_world_cycle_responses_from_independent_owner'] == 'PASS'
    assert checks['atomic_world_cycle_probe_attestation_is_digest_bound'] == 'PASS'
    assert checks['atomic_world_cycle_synthesizes_executable_representation'] == 'PASS'
    assert checks['atomic_world_cycle_sealed_holdout_passes'] == 'PASS'
    assert checks['atomic_world_cycle_execution_residual_small'] == 'PASS'
    assert checks['atomic_world_cycle_does_not_establish_table_upper_index_or_law'] == 'PASS'


def test_representation_gap_entry_is_executable_without_fabricated_observations():
    api = LawSpaceAPI(ROOT)
    receipt = api.advance_adaptive_research({
        "problem_id":"TEST-GAP-ENTRY",
        "domain_id":"physics",
        "question":"Continue from an attested representation gap without a named law or fabricated observations.",
        "representation_gap":True,
        "gap_kind":"REPRESENTATION_CAPABILITY_GAP",
        "gap_evidence":{
            "source":"CURRENT_TEST_CAPABILITY_ATTESTATION",
            "status":"REPRESENTATION_INSUFFICIENT_FOR_CONTROL",
            "world_measurement":False,
        },
        "blind_no_named_law_catalog":True,
        "operator_probe_rows":(),
    })
    assert receipt['entry_mode'] == 'ATTESTED_REPRESENTATION_GAP'
    assert receipt['observations_origin'] == 'NONE_REQUIRED_FOR_GAP_ENTRY'
    assert receipt['phi_space']['named_law_catalog_read'] is False
    assert receipt['result']['status'] == 'REPRESENTATION_GAP_OPERATOR_PROBE_PROTOCOL_FROZEN_AWAITING_ATTESTED_RESPONSES'
    assert receipt['executable_representation_synthesis']['reason'] == 'NO_ATTESTED_OPERATOR_RESPONSE_VALUES_AVAILABLE'
    assert receipt['operator_probe_design']['design_certificate']['full_rank_for_current_grammar'] is True
    assert receipt['operator_probe_design']['claim_boundary']['atlas_generated_probe_inputs'] is True
    assert receipt['operator_probe_design']['claim_boundary']['atlas_generated_operator_responses'] is False
    assert receipt['claim_boundary']['missing_operator_probe_values_filled_by_assistant'] is False
    assert receipt['claim_boundary']['fixed_upper_index_used'] is False
    assert receipt['atlas_claim']['atlas_native'] is True
    assert receipt['result']['scientific_law_established'] is False


def test_formal_mathematical_verification_and_common_proof_memory_are_universal():
    api = LawSpaceAPI(ROOT)
    contract = api.get_phi_formal_mathematical_verification_contract()
    assert contract["owner_id"] == "FORMAL-MATHEMATICAL-VERIFICATION/1.0.0"
    assert contract["scope"] == "DOMAIN_NEUTRAL_FORMALIZABLE_CLAIMS"
    proof = {
        "theorem_id": "UNIVERSAL-ALGEBRA-CONTROL", "statement": "(x+1)^2=x^2+2*x+1",
        "assumptions": [{"id": "A1", "statement": "x is real"}],
        "lemmas": [{
            "id": "L1", "statement": "(x+1)^2=x^2+2*x+1", "depends_on": ["A1"],
            "verification": {"method": "EXACT_SYMBOLIC_IDENTITY", "symbols": ["x"], "lhs": "(x+1)**2", "rhs": "x**2+2*x+1"},
        }],
        "conclusion_id": "L1",
    }
    unbound=api.verify_phi_proof({**proof,"statement":"Polynomial identity"})
    assert unbound["verified"] is False and unbound["status"]=="GOAL_BINDING_UNRESOLVED"
    verified = api.verify_phi_proof(proof)
    assert verified["verified"] is True
    assert verified["status"] == "FORMAL_DERIVATION_VERIFIED_RELATIVE_TO_DECLARED_ASSUMPTIONS"
    cex = api.search_phi_counterexample_regions({"variables": {"x": [-2,-1,0,1,2]}, "claim": "x**2 < 2"})
    assert cex["counterexample_found"] is True
    handoff = api.prepare_phi_formal_kernel_handoff(proof, target_kernel="LEAN")
    assert handoff["frozen_before_kernel_execution"] is True
    external = api.verify_phi_external_formal_attestation({
        "attestation_id": "GENERIC-LEAN-REPLAY-CONTROL",
        "source_identity": {"repository": "https://example.invalid/formal", "commit": "0123456789abcdef0123456789abcdef01234567"},
        "toolchain": {"kernel": "LEAN", "version": "4.x-pinned"},
        "permitted_axioms": ["Classical.choice", "Quot.sound", "propext"],
        "theorems": [{"theorem_id": "Example.theorem", "accepted": True, "actual_axioms": ["propext", "Classical.choice"]}],
        "replay_checks": [{
            "check_id": "FRESH-KERNEL", "checker": "independent-checker", "accepted": True,
            "source_unchanged": True, "formal_kernel_evidence": True,
            "evidence_digest": "a" * 64,
        }],
        "provenance": {"issuer": "independent-auditor", "source_url": "https://example.invalid/receipt", "receipt_digest": "b" * 64},
    })
    assert external["status"] == "EXTERNAL_FORMAL_ATTESTATION_ACCEPTED"
    assert external["external_attestation_accepted"] is True
    assert external["verified"] is False and external["locally_kernel_verified"] is False
    bad_external = api.verify_phi_external_formal_attestation({
        "attestation_id": "BAD-AXIOM-CONTROL",
        "source_identity": {"repository": "https://example.invalid/formal", "commit": "0123456789abcdef0123456789abcdef01234567"},
        "toolchain": {"kernel": "LEAN", "version": "4.x-pinned"},
        "permitted_axioms": ["propext"],
        "theorems": [{"theorem_id": "Example.theorem", "accepted": True, "actual_axioms": ["propext", "UNDECLARED_AXIOM"]}],
        "replay_checks": [{"check_id": "K", "checker": "checker", "accepted": True, "source_unchanged": True, "formal_kernel_evidence": True, "evidence_digest": "c" * 64}],
        "provenance": {"issuer": "auditor", "source_url": "https://example.invalid/bad", "receipt_digest": "d" * 64},
    })
    assert bad_external["status"] == "EXTERNAL_FORMAL_ATTESTATION_REJECTED"
    assert "Example.theorem" in bad_external["unexpected_axioms"]
    memory = api.get_phi_universal_proof_mechanisms()
    assert memory["mechanism_count"] >= 11
    assert all(row["domain_specific"] is False and row["theorem_truth_carried"] is False for row in memory["mechanisms"])
    autonomous = api.run_autonomous_research({
        "question": "verify a domain-neutral formal claim",
        "proof_artifact": proof,
        "formal_kernel_target": "LEAN",
        "commit_resident_state": False,
    })
    assert autonomous["status"] == "AUTONOMOUS_RESEARCH_FORMAL_DERIVATION_VERIFIED_RELATIVE_TO_ASSUMPTIONS"
    assert autonomous["universal_proof_mechanism_memory"]["mechanism_count"] >= 11
    assert "PM-DEPENDENCY-DAG" in autonomous["universal_proof_mechanism_memory"]["mechanism_ids"]
    assert autonomous["claim_boundary"]["proof_mechanism_reuse_transfers_theorem_truth"] is False
    rules = api.get_common_scientific_rules_contract()["generic_rules"]
    assert rules["proof_dependency_graph_is_not_itself_proof"] is True
    assert rules["external_formal_kernel_attestation_is_evidence_not_local_kernel_verification"] is True
    assert rules["formal_statement_alignment_is_distinct_from_kernel_acceptance"] is True
    assert rules["proof_mechanism_may_transfer_across_domains_but_theorem_truth_may_not"] is True


def test_public_api_surface_is_complete_and_regressions_are_quarantined():
    api = LawSpaceAPI(ROOT)
    public = {
        name for name, value in LawSpaceAPI.__dict__.items()
        if callable(value) and not name.startswith("_")
    }
    read = set(api.READ_TOOLS)
    mutation = set(api.MUTATION_TOOLS)
    regression = set(api.REGRESSION_TOOLS)
    assert public == read | mutation | regression
    assert not (read & mutation)
    assert not (read & regression)
    assert not (mutation & regression)
    assert {"get_quantity", "compile_neutrino_multidomain_candidate"} <= read
    answer_bearing_atomic = {
        "run_element_compactness_frontier_probe", "run_blind_per_element_reconstruction",
        "run_phi_space_atomic_interior_hole_qualification", "run_autonomous_atomic_frontier",
        "get_frontier_world_attestation", "get_frontier_higher_order_expansion",
    }
    assert answer_bearing_atomic == regression
    for name in sorted(regression):
        try:
            getattr(api, name)()
        except PermissionError as exc:
            assert "regression_mode=True" in str(exc)
        else:
            raise AssertionError(f"regression surface {name} did not fail closed")
    from source.lawspace.candidates import CandidateGenerationPipeline
    pipeline = CandidateGenerationPipeline(api.runtime.catalog, api.runtime.bridges)
    for name in (
        "run_element_compactness_frontier_probe",
        "run_blind_per_element_reconstruction",
        "run_phi_space_atomic_interior_hole_qualification",
    ):
        try:
            getattr(pipeline, name)(ROOT)
        except PermissionError as exc:
            assert "regression_mode=True" in str(exc)
        else:
            raise AssertionError(f"candidate owner regression surface {name} did not fail closed")




def test_open_ended_periodic_frontier_has_no_numeric_z_ceiling_and_fails_closed_without_prefix():
    api = LawSpaceAPI(ROOT)
    physical = api.run_open_ended_periodic_frontier()
    assert physical["status"] == "BLOCKED_CLEAN_BASELINE_REQUIRES_ATTESTED_CLOSED_PREFIX"
    assert physical["fixed_Zmax_used"] is False
    assert physical["historical_172_boundary_used"] is False
    assert physical["scan"]["fixed_upper_Z"] is None
    assert physical["scan"]["numeric_iteration_or_visit_ceiling"] is None
    assert physical["scan"]["physical_frontier_advanced"] is False
    # Arbitrary requested views are symbolic, not a claim that those elements exist.
    exploratory = api.run_open_ended_periodic_frontier(z_values=(119, 124, 169, 200, 1000, 10000))
    assert exploratory["status"] == "PASS_OPEN_ENDED_SYMBOLIC_FRONTIER_VIEW"
    assert exploratory["scan"]["fixed_upper_Z"] is None
    rows = {int(row["Z"]): row for row in exploratory["results"]}
    assert set(rows) == {119, 124, 169, 200, 1000, 10000}
    assert rows[169]["dynamically_born_channel_count"] > 0
    assert rows[1000]["status"] == "IDENTIFIABILITY_GAP"
    assert rows[10000]["symbolic_candidate_count"] > 1
    assert all(row["physical_object_existence"] == "UNATTESTED" for row in rows.values())


def test_every_current_source_module_imports_cleanly():
    import importlib
    modules = []
    for path in (ROOT / "source").rglob("*.py"):
        rel = path.relative_to(ROOT).with_suffix("")
        module = ".".join(rel.parts)
        if module.endswith(".__init__"):
            module = module[:-9]
        modules.append(module)
    failures = {}
    for module in sorted(set(modules)):
        try:
            importlib.import_module(module)
        except Exception as exc:  # pragma: no cover - failure receipt only
            failures[module] = f"{type(exc).__name__}: {exc}"
    assert set(modules)
    assert len(set(modules)) == len(modules)
    assert failures == {}

    # Exercise the integration path used by the all-offline benchmark. NumPy
    # 2.4 no longer exposes the legacy np.trapz alias.
    from source.phi_compiler_owner import candidate_experiment_specs
    specs = candidate_experiment_specs()
    assert specs and all(spec.safe() for spec in specs)

    from evaluation.phi_bench import _handler_connectivity
    connectivity = _handler_connectivity()
    assert connectivity["registry_size"] == connectivity["expected_registry_size"] == 8
    assert connectivity["all_handlers_registered"] is True
    assert connectivity["within_family_all_pass"] is True


def test_post118_identifiability_is_set_valued_and_relativistic_axis_active():
    result = LawSpaceAPI(ROOT).run_post118_configuration_identifiability_experiment_design()
    assert result["status"] == "PASS_OPEN_ENDED_SYMBOLIC_FRONTIER_VIEW"
    assert result["post118_reference_configurations_used"] is False
    assert result["seen_correction_label_vocabulary_used"] is False
    rows = {int(r["Z"]): r for r in result["results"]}
    assert set(rows) == set(range(119, 125))
    for z, row in rows.items():
        assert row["status"] == "IDENTIFIABILITY_GAP"
        assert row["relativistic_axis_active"] is True
        assert row["configuration_mixture_allowed"] is True
        assert row["single_answer_promoted"] is False
        assert row["candidate_count"] > 1
        assert row["discriminating_experiments"][0]["observable"] == "FIRST_IONIZATION_POTENTIAL"
    z121 = rows[121]
    supports = {tuple(c["frontier_support"]) for c in z121["candidate_set"]}
    assert ("8p",) in supports
    assert ("7d",) in supports
    assert ("6f",) in supports
    assert ("5g",) in supports


def test_open_ended_nuclear_world_is_evidence_first_and_has_no_numeric_ceiling():
    api = LawSpaceAPI(ROOT)
    result = api.run_open_ended_nuclear_binding_decay_world()
    assert result["status"] == "STOPPED_AT_FIRST_UNRESOLVED_NUCLEAR_EXISTENCE_GATE"
    assert result["scan"]["fixed_upper_Z"] is None
    assert result["scan"]["fixed_upper_N"] is None
    assert result["scan"]["numeric_iteration_or_visit_ceiling"] is None
    assert result["scan"]["first_unresolved_Z"] == 119
    assert result["scan"]["Zmax_identified"] is False
    row = result["results"][0]
    assert row["attestation"]["physical_object_existence"] == "UNATTESTED"
    ref = row["reference_world"]
    assert ref["reference_simulation_is_empirical_world"] is False
    assert ref["total_half_life_identified"] is False
    candidate = ref["reference_candidate"]
    assert candidate["fixed_N_ceiling"] is None
    assert 130 <= candidate["N_model"] <= 230
    assert candidate["Q_alpha_model_MeV"] > 0.0
    assert candidate["spontaneous_fission_half_life_s"] is None
    assert result["claim_boundary"]["physical_Zmax_identified"] is False


def test_nuclear_world_advances_only_with_attested_lifetime_and_never_treats_absence_as_nonexistence():
    api = LawSpaceAPI(ROOT)
    synthetic_attestation = [{
        "Z": 119, "N": 180, "A": 299,
        "source_kind": "WORLD_ATTESTED",
        "estimated_or_systematics": False,
        "z_identity_attested": True,
        "half_life_s": 1.0e-9,
        "qualification_fixture": True,
    }]
    result = api.run_open_ended_nuclear_binding_decay_world(attested_nuclides=synthetic_attestation)
    assert [r["Z"] for r in result["results"]] == [119, 120]
    assert result["results"][0]["attestation"]["physical_object_existence"] == "ATTESTED"
    assert result["results"][1]["attestation"]["physical_object_existence"] == "UNATTESTED"
    assert result["scan"]["first_unresolved_Z"] == 120
    assert result["scan"]["Zmax_identified"] is False

    too_short = [{
        "Z": 119, "N": 180, "A": 299,
        "source_kind": "WORLD_ATTESTED",
        "estimated_or_systematics": False,
        "z_identity_attested": True,
        "half_life_s": 1.0e-16,
        "qualification_fixture": True,
    }]
    short = api.run_open_ended_nuclear_binding_decay_world(attested_nuclides=too_short)
    assert short["results"][0]["attestation"]["physical_object_existence"] == "UNATTESTED"
    assert short["results"][0]["attestation"]["absence_is_nonexistence_proof"] is False
    assert short["claim_boundary"]["absence_of_attestation_establishes_nonexistence"] is False


def test_first_post_clean_atlas_native_experiment_replays_and_stays_not_law():
    from evaluation.first_atlas_native_experiment import run
    result = run(ROOT)
    assert result['status'] == 'PASS_FIRST_POST_CLEAN_ATLAS_EXPERIMENT'
    assert result['passed'] == result['total'] == 15
    summary = result['result_summary']
    assert summary['activated_axes'] == ['medium_state']
    assert summary['born_expression'] == 'c0 + c1*drive + c2*drive*medium_state'
    assert float(summary['sealed_holdout_nrmse']) < 1e-12
    assert result['execution_receipt']['atlas_claim']['atlas_native'] is True
    assert result['execution_receipt']['atlas_claim']['scientific_truth_established'] is False



def test_low_frequency_gust_anomaly_is_quantified_without_false_mechanism_promotion():
    from source.lawspace.constraint_atlas import ConstraintAtlasOwner
    result = ConstraintAtlasOwner(ROOT).analyze_low_frequency_gust_anomaly_public_evidence()
    assert result['status'] == 'PASS_LOW_FREQUENCY_GUST_ANOMALY_PUBLIC_EVIDENCE_ANALYSIS'
    low = result['bands']['low_4_8_hz']
    assert 1.7 < float(low['mean_residual_db']) < 1.8
    assert 0.80 < float(low['mean_conditional_effective_input_magnitude_ratio']) < 0.84
    assert abs(float(result['bands']['resonance_9_hz']['mean_residual_db'])) < 0.2
    pairs = result['multispeed_scalar_gain_shape_test']['pair_metrics']
    p3050 = next(row for row in pairs if row['speed_pair_m_s'] == [30.0, 50.0])
    assert float(p3050['normalized_shape_max_abs_difference_db']) > 5.0
    assert result['multispeed_scalar_gain_shape_test']['formal_falsification_claimed'] is False
    assert 'TENSIONED_AS_COMPLETE_EXPLANATION' in result['candidate_consequences']['H-AERO-REAL-001']
    assert result['flap_to_wrbm_negative_control']['structural_mechanism_falsified'] is False
    experiment = result['discriminating_experiment']
    assert [row['state'] for row in experiment['states']] == ['NO_WING', 'RIGID_WING', 'FLEXIBLE_WING']
    assert experiment['status'] == 'EXPERIMENT_DESIGNED_REAL_SYNCHRONIZED_DATA_PENDING'
    assert result['claim_boundary']['new_physical_mechanism_established'] is False


def test_frontier_scan_preserves_every_materialized_candidate_without_promotion():
    result, persisted_before, _ = _frontier_replay_readonly()
    assert result['status'] == 'PASS_ATLAS_FRONTIER_CANDIDATE_SCAN', {
        'failed_checks': sorted(name for name, passed in result.get('checks', {}).items() if not passed),
        'generated_ledger_sha256': result.get('active_candidate_ledger', {}).get('replay_sha256'),
        'persisted_ledger_sha256': persisted_before,
    }
    assert result['scan_summary']['cross_domain_pair_regions_scanned'] == 183996
    assert result['scan_summary']['materialized_pair_frontier_candidates'] == 256
    assert result['scan_summary']['algebraic_generated_candidates'] == 116
    assert result['scan_summary']['adaptive_multidimensional_subspace_candidates'] >= 900
    assert result['scan_summary']['adaptive_subspace_minimum_axis_order'] >= 2
    assert result['scan_summary']['adaptive_subspace_maximum_axis_order'] > 15
    hist = result['scan_summary']['adaptive_subspace_axis_order_histogram']
    assert all(str(k) in hist for k in (3,4,5,6,7))
    assert result['scan_summary']['operator_generated_candidates'] == 11
    assert result['scan_summary']['real_data_mechanism_candidates'] == 5
    assert result['scan_summary']['provisional_axis_candidates'] == 1
    assert result['scan_summary']['probe_to_wing_full_real_execution'] is False
    assert result['scan_summary']['probe_to_wing_public_data_status'] == 'PARTIAL_REAL_EVIDENCE_FULL_COMPLEX_DISCRIMINATOR_BLOCKED'
    assert result['incomplete_frontiers']['probe_to_wing_physical_measurement']['posterior_update_allowed'] is False
    assert result['checks']['probe_to_wing_discriminator_method_qualified'] is True
    assert result['checks']['probe_to_wing_real_data_fail_closed'] is True
    assert result['checks']['low_frequency_anomaly_quantified'] is True
    assert result['checks']['tri_state_complex_transfer_experiment_designed'] is True
    assert 1.7 < float(result['scan_summary']['low_frequency_mean_residual_db']) < 1.8
    active_count = result['active_candidate_ledger']['record_count']
    assert active_count == sum(result['candidate_class_counts'].values())
    assert result['candidate_status_counts']['CANDIDATE_ACTIVE'] == active_count
    assert result['policy']['ranking_is_deletion_policy'] is False
    assert result['policy']['unknown_candidate_is_false'] is False
    assert result['claim_boundary']['new_scientific_law_established_by_scan'] is False
    assert result['incomplete_frontiers']['algebraic_search']['status'] == 'CURRENT_POLYNOMIAL_IDEAL_BASIS_SATURATED'
    assert result['incomplete_frontiers']['algebraic_search']['fixed_execution_visit_ceiling'] is None
    assert result['incomplete_frontiers']['adaptive_multidimensional_subspace_search']['fixed_axis_order_ceiling'] is None
    assert result['checks']['adaptive_subspaces_include_pure_higher_order_nominations'] is True
    assert result['checks']['adaptive_subspaces_can_cross_order_15_without_ceiling'] is True
    assert result['checks']['postfreeze_prior_art_receipt_present_and_digest_valid'] is True
    assert result['checks']['postfreeze_prior_art_bound_to_frozen_current_ledger'] is True
    assert result['checks']['replay_candidate_identities_match_frozen_current_ledger'] is True
    assert result['checks']['postfreeze_prior_art_absence_never_means_false'] is True
    assert result['postfreeze_prior_art_review']['review_count'] >= 6
    assert result['checks']['adaptive_candidates_have_problem_applicability_and_experiment_contracts'] is True



def test_algebraic_frontier_polynomial_identity_is_global_sign_canonical():
    import sympy as sp
    from source.lawspace.constraint_atlas import _normalize_polynomial

    R_s, T, T0, V, gamma = sp.symbols('R_s T T0 V gamma')
    a = T * (2*R_s*T*gamma - 2*R_s*T0*gamma + V**2*gamma - V**2)
    b = -T * (-2*R_s*T*gamma + 2*R_s*T0*gamma - V**2*gamma + V**2)
    na = _normalize_polynomial(a)
    nb = _normalize_polynomial(b)
    assert sp.srepr(na) == sp.srepr(nb)
    assert str(na) == str(nb)


def test_frontier_replay_is_read_only_for_persisted_candidate_ledger():
    ledger = ROOT / "data/frontiers/ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl"
    replay, before, after = _frontier_replay_readonly()
    assert replay["status"] == "PASS_ATLAS_FRONTIER_CANDIDATE_SCAN", {
        "failed_checks": sorted(name for name, passed in replay.get("checks", {}).items() if not passed),
        "generated_ledger_sha256": replay.get("active_candidate_ledger", {}).get("replay_sha256"),
        "persisted_ledger_sha256": before,
    }
    assert before == after
    assert replay["active_candidate_ledger"]["replay_candidate_identities_match_frozen"] is True
    assert replay["active_candidate_ledger"]["record_count"] == len([line for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip()])


def test_frontier_candidate_ledger_is_current_research_state_not_baseline_registry():
    runtime = LawSpaceRuntime(ROOT)
    assert len(runtime.candidates) == 0
    ledger = ROOT/'data/frontiers/ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl'
    assert ledger.exists()
    rows = [json.loads(line) for line in ledger.read_text(encoding='utf-8').splitlines() if line.strip()]
    assert len(rows) > 0
    assert len({row['candidate_id'] for row in rows}) == len(rows)
    assert all('CANDIDATE_ACTIVE' in row['epistemic_statuses'] for row in rows)
    classes = {row['candidate_class'] for row in rows}
    assert classes == {'CROSS_DOMAIN_AXIS_FRONTIER','ADAPTIVE_MULTIDIMENSIONAL_SUBSPACE_FRONTIER','ALGEBRAIC_SOURCE_DERIVED_FRONTIER','OPERATOR_COMPOSITION_FRONTIER','REAL_DATA_MECHANISM_COMPETITION','PROVISIONAL_RESEARCH_AXIS','RESEARCH_AXIS_PROPOSAL'}


def test_every_current_frontier_candidate_has_one_valid_fail_closed_promotion_path():
    from source.lawspace.scientific_promotion import ScientificPromotionCore, FRONTIER_GATE_SEQUENCE
    ledger = ROOT / 'data/frontiers/ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl'
    rows = [json.loads(line) for line in ledger.read_text(encoding='utf-8').splitlines() if line.strip()]
    assert len(rows) > 0
    for row in rows:
        path = row.get('promotion_path')
        status = ScientificPromotionCore.frontier_path_status(path)
        assert status['valid'] is True
        assert tuple(path['gate_sequence']) == tuple(FRONTIER_GATE_SEQUENCE)
        assert path['promotion_allowed'] is False
        assert path['candidate_is_false'] is False
        assert 'U8_WHOLE_PIPELINE_PERMUTATION_NULL' in path['gates']
    source_derived = [r for r in rows if r['candidate_class'] in {'ALGEBRAIC_SOURCE_DERIVED_FRONTIER','OPERATOR_COMPOSITION_FRONTIER'}]
    assert source_derived
    assert all(r['promotion_path']['terminal_status'] == 'SOURCE_DERIVED_CANDIDATE_RETAINED_NOT_NEW_LAW_PROMOTION' for r in source_derived)
    axis_rows = [r for r in rows if r['candidate_class'] == 'PROVISIONAL_RESEARCH_AXIS']
    assert len(axis_rows) == 1
    assert axis_rows[0]['promotion_path']['terminal_status'] == 'AXIS_PROMOTION_ROUTE_PENDING_WORLD_EVIDENCE'


def test_whole_pipeline_null_is_computed_and_unified_path_can_become_prepromotion_ready():
    from source.lawspace.scientific_promotion import ScientificPromotionCore
    owner = 'SCIENTIFIC-PROMOTION-QUALIFICATION'
    core = ScientificPromotionCore()
    record = {
        'candidate_id': 'CAND',
        'candidate_class': 'REAL_DATA_MECHANISM_COMPETITION',
        'domain_ids': ['qualification'],
        'source_owner_ids': ['QUALIFICATION-SOURCE'],
        'epistemic_statuses': ['CANDIDATE_ACTIVE'],
        'payload': {
            'candidate_id': 'CAND',
            'formula_source': 'dimensionless qualification relation',
            'mechanism_family': 'QUALIFICATION_MECHANISM',
            'training_rmse_db': 0.0,
        },
    }
    base = {'owner_id': owner, 'method': 'deterministic qualification fixture', 'evidence_digest': 'a' * 64}
    controls = {
        'exact_dimensional_qualification': {**base, 'status': 'NOT_APPLICABLE_DIMENSIONLESS_WITH_JUSTIFICATION'},
        'convention_audit': {**base, 'status': 'NOT_APPLICABLE_WITH_JUSTIFICATION'},
        'known_derivability_audit': {**base, 'status': 'PASS_NOT_DERIVED_FROM_ACCEPTED_LAWS'},
        'collapse_or_invariance': {**base, 'status': 'PASS_COLLAPSE_OR_INVARIANCE'},
        'regime_ood': {**base, 'status': 'PASS_DISTINCT_REGIME_OOD'},
        'cross_system_replication': {**base, 'status': 'PASS_INDEPENDENT_CROSS_SYSTEM_REPLICATION'},
        'whole_pipeline_null': {
            **base,
            'pipeline_digest': 'b' * 64,
            'observed_metric': 0.0,
            'null_best_metrics': [1.0 + i / 1000.0 for i in range(200)],
            'smaller_is_better': True,
        },
        'discriminating_experiment': {**base, 'status': 'PASS_DISCRIMINATING_EXPERIMENT_OBSERVED'},
    }
    receipt = core.qualify_frontier_record(record, controls=controls)
    assert core.frontier_path_status(receipt)['valid'] is True
    assert receipt['gates']['U8_WHOLE_PIPELINE_PERMUTATION_NULL']['pass'] is True
    assert receipt['gates']['U8_WHOLE_PIPELINE_PERMUTATION_NULL']['evidence']['null_permutation_count'] == 200
    assert receipt['gates']['U8_WHOLE_PIPELINE_PERMUTATION_NULL']['evidence']['empirical_p_value'] < 0.01
    assert receipt['prepromotion_ready'] is True
    assert receipt['gates']['U10_NUMERIC_PROMOTION_CORE']['pass'] is True


def test_numeric_scientific_promotion_cannot_bypass_unified_frontier_receipt():
    import numpy as np
    from evaluation.scientific_promotion_benchmark import _fixed_request, _alt_rows
    from source.lawspace.scientific_promotion import ScientificPromotionCore
    y = np.linspace(1.0, 2.0, 30)
    sigma = np.full_like(y, 0.05)
    replication = {
        'y': [float(v) for v in y + 1.0],
        'sigma': [float(v) for v in sigma],
        'predictions': [float(v) for v in y + 1.0],
        'regime_id': 'REPLICATION',
        'provenance': 'independent deterministic qualification',
        'independent': True,
    }
    request = _fixed_request(
        run_id='UNIFIED-PATH-BYPASS-CANARY', y_train=y, sigma_train=sigma, pred_train=y,
        y_ood=y + 0.5, sigma_ood=sigma, pred_ood=y + 0.5,
        alternatives=_alt_rows(y, y), replication=replication,
    )
    receipt = ScientificPromotionCore().evaluate(request)
    assert receipt['gate_results']['G_MINUS2_UNIFIED_FRONTIER_QUALIFICATION']['pass'] is False
    assert receipt['PROMOTION_ALLOWED'] is False
    assert receipt['FINAL_STATUS'] != 'LAW_CANDIDATE'


def test_fair_dovetail_release_snapshot_preserves_15_13_frontier_and_has_no_hidden_ceiling():
    from source.lawspace.candidates import DOVETAIL_STATE_RELATIVE_PATH, load_dovetail_state_file, dovetail_state_status
    result, _, _ = _frontier_replay_readonly()
    fair = result['fair_open_ended_traversal']
    summary = result['scan_summary']
    assert fair['state_valid'] is True
    assert fair['legacy_15_13_candidate_set_deleted'] is False
    assert fair['preserved_15_13_candidate_count'] == 1005
    assert fair['dovetail_continuation_candidate_count'] == 2175
    assert summary['active_candidate_ledger_count'] == 4106
    assert summary['dovetail_preserved_15_13_candidate_count'] == 1005
    state = load_dovetail_state_file(ROOT / DOVETAIL_STATE_RELATIVE_PATH)
    status = dovetail_state_status(state)
    assert status['valid'] is True
    contract = state['fairness_contract']
    assert contract['fixed_global_step_ceiling'] is None
    assert contract['fixed_pair_seed_ceiling'] is None
    assert contract['fixed_node_visit_ceiling'] is None
    assert contract['fixed_axis_order_ceiling'] is None
    assert contract['axis_birth_order_is_append_only'] is True
    assert contract['coverage_lane'].startswith('EVERY_MISSING_AXIS_EDGE_IS_ADDRESSABLE')


def test_fair_dovetail_runtime_advance_is_external_append_only_and_does_not_modify_seal(tmp_path, monkeypatch):
    from source.lawspace.candidates import DOVETAIL_STATE_RELATIVE_PATH
    sealed = ROOT / DOVETAIL_STATE_RELATIVE_PATH
    sealed_before = hashlib.sha256(sealed.read_bytes()).hexdigest()
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path / 'state'))
    api = LawSpaceAPI(ROOT)
    before = api.get_atlas_dovetail_traversal_state()
    assert before['source'] == 'SEALED_RELEASE_SNAPSHOT'
    assert before['state_status']['node_count'] == 3706
    advance = api.advance_atlas_dovetail_traversal(step_budget=2)
    assert advance['status'] == 'DOVETAIL_TRANCHE_COMMITTED'
    assert advance['step_budget_this_call'] == 2
    assert advance['fixed_global_step_ceiling'] is None
    assert advance['old_nodes_deleted'] is False
    assert advance['node_count'] >= 3706
    assert advance['last_advance']['pair_visits_added'] == 1
    assert advance['last_advance']['node_visits_added'] == 1
    after = api.get_atlas_dovetail_traversal_state()
    assert after['source'] == 'EXTERNAL_MUTABLE_RUNTIME_STATE'
    assert after['state_status']['steps_executed'] == before['state_status']['steps_executed'] + 2
    assert after['state_status']['node_count'] >= before['state_status']['node_count']
    assert hashlib.sha256(sealed.read_bytes()).hexdigest() == sealed_before


def test_owner_axis_binding_overlay_recovers_only_qualified_existing_owner_semantics():
    from source.lawspace.knowledge_evolution import KnowledgeEvolutionKernel
    runtime=LawSpaceRuntime(ROOT); state=KnowledgeEvolutionKernel(ROOT).state(); rows=list(state.get('owner_axis_bindings',()))
    assert len(rows)==3 and all(row['status']=='OWNER_AXIS_BINDING_QUALIFIED' for row in rows)
    assert all(row['digest']==digest_payload({k:v for k,v in row.items() if k!='digest'}) for row in rows)
    assert 'aeronautics_and_aerostation.actuator_bandwidth' in runtime.catalog.effective_owner_axis_bindings('AERO-AEROSERVOELASTIC-STATE-SPACE')
    assert 'aeronautics_and_aerostation.actuator_bandwidth' in runtime.catalog.effective_owner_axis_bindings('AERO-STATE-FEEDBACK-CONTROL')
    assert 'chemistry.photochemical_regime' in runtime.catalog.effective_owner_axis_bindings('OCH-035')
    overlay={axis for values in runtime.catalog.owner_axis_bindings.values() for axis in values}
    assert 'aeronautics_and_aerostation.directional_stability' not in overlay
    assert 'aeronautics_and_aerostation.aeroelastic_divergence' not in overlay
    assert 'physics.detector_coupling' not in overlay

def test_materialized_relational_hypotheses_reach_u4_and_fail_closed_at_u5_world_evidence():
    from source.lawspace.knowledge_evolution import KnowledgeEvolutionKernel
    hypotheses={row['candidate_id']:row for row in KnowledgeEvolutionKernel(ROOT).state().get('hypothesis_materializations',())}
    assert len(hypotheses)==447
    rows=[json.loads(line) for line in (ROOT/'data/frontiers/ATLAS_ACTIVE_CANDIDATES_CURRENT.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    bound=[row for row in rows if row['candidate_id'] in hypotheses]; assert len(bound)==447
    for row in bound:
        g=row['promotion_path']['gates']; assert g['U1_TYPED_HYPOTHESIS_BINDING']['pass'] is True; assert g['U2_EXACT_DIMENSIONAL_QUALIFICATION']['pass'] is True; assert g['U3_CONVENTION_ARTIFACT_AUDIT']['pass'] is True; assert g['U4_KNOWN_DERIVABILITY_AUDIT']['pass'] is True; assert g['U5_COLLAPSE_OR_INVARIANCE']['pass'] is False
        assert row['promotion_path']['promotion_allowed'] is False and row['promotion_path']['candidate_is_false'] is False

def test_current_frontier_advances_by_depth_without_auto_promotion():
    result,before,after=_frontier_replay_readonly(); assert before==after; summary=result['scan_summary']; q=result['qualification_runtime']
    assert summary['active_candidate_ledger_count']==4106 and summary['dovetail_preserved_15_13_candidate_count']==1005 and summary['dovetail_extra_candidate_count']==2175
    assert summary['typed_hypothesis_materializations_persisted']==447 and summary['typed_hypothesis_materializations_bound_to_current_records']==447
    assert q['gate_pass_counts']['U2_EXACT_DIMENSIONAL_QUALIFICATION']==447 and q['gate_pass_counts']['U3_CONVENTION_ARTIFACT_AUDIT']==447 and q['gate_pass_counts']['U4_KNOWN_DERIVABILITY_AUDIT']==447 and q['gate_pass_counts']['U5_COLLAPSE_OR_INVARIANCE']==0
    assert q['promotion_allowed_count']==0 and q['candidate_false_count']==0


def test_resident_state_versions_are_separate_and_snapshot_restore_is_digest_bound(tmp_path):
    from source.lawspace.resident_cognitive import (
        ResidentStateLedgerOwner, COMPONENT_SCHEMA_VERSION, STATE_SCHEMA_VERSION,
        AI_ACCEPTANCE_VERSION, STATE_SCHEMA,
    )
    runtime=LawSpaceRuntime(ROOT)
    source=tmp_path/'source.json'
    src_ledger=ResidentStateLedgerOwner(source,system_release='15.16.0')
    state=src_ledger.empty(); state['heartbeat_count']=7; src_ledger.commit(state)
    raw=source.read_bytes(); source_sha=hashlib.sha256(raw).hexdigest()
    dest=tmp_path/'external'/'resident_cognitive_state.json'
    ledger=ResidentStateLedgerOwner(dest,system_release=runtime.current_release_id())
    receipt=ledger.restore_snapshot(source,expected_sha256=source_sha)
    restored=ledger.load()
    assert receipt['status']=='RESIDENT_STATE_RESTORED'
    assert restored['schema']==STATE_SCHEMA
    assert restored['heartbeat_count']==7
    ident=ledger.version_identity()
    assert ident['component_schema_version']==COMPONENT_SCHEMA_VERSION=='6.0.0'
    assert ident['state_schema_version']==STATE_SCHEMA_VERSION=='5'
    assert ident['ai_acceptance_version']==AI_ACCEPTANCE_VERSION=='15.10.6'
    assert ident['system_release']==runtime.current_release_id()
    assert ident['system_release'] not in {ident['component_schema_version'],ident['state_schema_version'],ident['ai_acceptance_version']}


def test_materialized_hypotheses_execute_u4_and_fail_closed_at_world_evidence():
    scan,_,_=_frontier_replay_readonly()
    assert scan['scan_summary']['typed_hypothesis_materializations_bound_to_current_records']==447
    assert scan['scan_summary']['materialized_relational_u4_pass_count']==447
    assert scan['scan_summary']['materialized_relational_u5_pass_count']==0
    assert scan['scan_summary']['candidate_response_projection_count']==1
    assert scan['scan_summary']['candidate_measurement_execution_count']==1
    assert scan['scan_summary']['measurement_executable_contract_count']==1
    assert scan['scan_summary']['scientifically_discriminating_measurement_count']==0
    assert scan['scan_summary']['world_attestation_count']==0
    assert scan['scan_summary']['automatic_scientific_promotion_count']==0
    execution=scan['data_binding_diagnostic']['measurement_execution']
    assert execution['status']=='PASS_EXECUTABLE_MEASUREMENT_RESPONSE_ACQUIRED_CANDIDATE_DISCRIMINATION_PENDING'
    assert execution['response']['value']==595.1908738041352 and execution['response']['auxiliary']['ndf']==518
    assert execution['candidate_specific_prediction_used'] is False and execution['scientific_discrimination_executed'] is False




def test_collective_coordination_is_resolved_generation_anchor():
    from source.lawspace.runtime import LawSpaceRuntime
    ledger=LawSpaceRuntime(ROOT).live_capability_ledger()
    assert ledger['capabilities']['collective_coordination']=='EXECUTABLE_READ_ROUTE'
    assert 'collective_coordination' not in ledger['open_architecture_obligations']
    assert 'collective_coordination' in ledger['resolved_architecture_obligations']


def test_collective_coordination_architecture_search_is_blind_and_holdout_separated():
    from source.lawspace.collective_coordination import CollectiveCoordinationOwner
    r=CollectiveCoordinationOwner().search_architecture()
    assert r['search_space']['candidate_count']==576
    assert r['search_space']['internet_used_for_selection'] is False
    assert r['search_space']['named_external_architectures_used'] is False
    assert r['holdout']['holdout_used_for_selection'] is False
    assert r['selection']['search_world_digest']!=r['holdout']['holdout_world_digest']
    h=r['holdout']['selected_candidate_result']
    assert h['invalid_plan_count']==0
    assert h['mean_oracle_ratio']>=0.90


def test_collective_coordination_selected_architecture_executes_fail_closed():
    from source.lawspace.collective_coordination import CollectiveCoordinationOwner
    owner=CollectiveCoordinationOwner(); a=owner.search_architecture()['selected_architecture']
    proposals=[
      {'proposal_id':'p1','action_id':'a1','core_id':'c1','domain':'d1','evidence_class':'e1','estimated_information':1.4,'calibration':0.9,'realized_information':1.0,'cost':0.7,'risk':0.1,'conflict_group':None},
      {'proposal_id':'p2','action_id':'a2','core_id':'c2','domain':'d2','evidence_class':'e2','estimated_information':1.2,'calibration':0.85,'realized_information':1.0,'cost':0.8,'risk':0.1,'conflict_group':None},
    ]
    r=owner.coordinate(proposals=proposals,budget=2.0,architecture=a)
    assert r['status']=='COLLECTIVE_PLAN_SELECTED'
    assert r['conflict_free'] is True
    assert r['resource_used']<=r['budget']


def test_hierarchical_observational_cycle_selects_before_measurement_and_revises_postfreeze():
    from source.lawspace.theory_compiler import HierarchicalObservationalTheoryOwner
    from source.lawspace.long_horizon_scientific_cycle import LongHorizonBlindScientificCycleKernel
    t=HierarchicalObservationalTheoryOwner().compile(
        theory_id='UNIT-HIERARCHICAL-CLOSED-LOOP',
        universal_layer={'law':'known'},host_layer={'alpha':'latent'},regime_layer={'f_R':'open'},feasible_domain_layer={'Omega':'interval'},
        competing_explanations=[{'id':'H1'},{'id':'H2'},{'id':'H3'}],
        predictions=[{'prediction':'discriminate','falsification':'wrong outcome','defense':'freeze before measurement','heldout_refit_allowed':False}],
        evidence_digest='UNIT-EVIDENCE',
        experimental_models=[
            {'experiment_id':'E-WEAK','observable':'o1','cost':1.0,'feasible':True,'predictions':{'H1':{'kind':'categorical','value':'A'},'H2':{'kind':'categorical','value':'A'},'H3':{'kind':'categorical','value':'B'}}},
            {'experiment_id':'E-STRONG','observable':'o2','cost':1.5,'feasible':True,'predictions':{'H1':{'kind':'categorical','value':'A'},'H2':{'kind':'categorical','value':'B'},'H3':{'kind':'categorical','value':'C'}}},
        ],
    )
    k=LongHorizonBlindScientificCycleKernel(ROOT, state_path=ROOT/'state'/'unit_observational_nonpersistent.json')
    f=k.freeze_observational_round(theory=t,cost_budget=2.0)
    assert f['status']=='HIERARCHICAL_OBSERVATIONAL_EXPERIMENT_FROZEN'
    assert f['selected_experiment']['experiment_id']=='E-STRONG'
    assert f['frozen']['measurement_inspected_before_selection'] is False
    m={'experiment_id':'E-STRONG','freeze_digest':f['freeze_digest'],'value':'B','measurement_id':'M-UNIT'}
    r=k.absorb_observational_measurement(frozen_experiment=f,measurement=m)
    assert r['status']=='HIERARCHICAL_EXPLANATION_IDENTIFIED_POSTFREEZE'
    assert r['leading_explanation_id']=='H2'
    assert r['claim_boundary']['postfreeze_evidence_reused_for_experiment_selection'] is False


def test_hierarchical_observational_cycle_blocks_incomplete_prediction_portfolio():
    from source.lawspace.theory_compiler import HierarchicalObservationalTheoryOwner
    from source.lawspace.long_horizon_scientific_cycle import LongHorizonBlindScientificCycleKernel
    t=HierarchicalObservationalTheoryOwner().compile(
        theory_id='UNIT-HIERARCHICAL-INCOMPLETE-PORTFOLIO',
        universal_layer={'law':'known'},host_layer={'alpha':'latent'},regime_layer={'f_R':'open'},feasible_domain_layer={'Omega':'interval'},
        competing_explanations=[{'id':'H1'},{'id':'H2'},{'id':'H3'},{'id':'H4'},{'id':'H5'}],
        predictions=[{'prediction':'discriminate','falsification':'wrong outcome','defense':'freeze before measurement','heldout_refit_allowed':False}],
        evidence_digest='UNIT-EVIDENCE-INCOMPLETE',
        experimental_models=[
            {'experiment_id':'E-INCOMPLETE','observable':'o','cost':1.0,'feasible':True,'predictions':{
                'H1':{'kind':'categorical','value':'A'},
                'H2':{'kind':'categorical','value':'B'},
                'H3':{'kind':'categorical','value':'C'},
            }},
        ],
    )
    k=LongHorizonBlindScientificCycleKernel(ROOT, state_path=ROOT/'state'/'unit_observational_incomplete_nonpersistent.json')
    f=k.freeze_observational_round(theory=t,cost_budget=2.0)
    assert f['status']=='BLOCKED_INCOMPLETE_EXPERIMENT_PREDICTIONS'
    assert f['selected_experiment'] is None
    assert f['missing_explanation_ids']==['H4','H5']
    assert f['unknown_explanation_ids']==[]


def test_hierarchical_observational_cycle_unknown_outcome_requires_representation_expansion():
    from source.lawspace.theory_compiler import HierarchicalObservationalTheoryOwner
    from source.lawspace.long_horizon_scientific_cycle import LongHorizonBlindScientificCycleKernel
    t=HierarchicalObservationalTheoryOwner().compile(
        theory_id='UNIT-HIERARCHICAL-UNKNOWN-OUTCOME',
        universal_layer={'law':'known'},host_layer={'alpha':'latent'},regime_layer={'f_R':'open'},feasible_domain_layer={'Omega':'interval'},
        competing_explanations=[{'id':'H1'},{'id':'H2'},{'id':'H3'}],
        predictions=[{'prediction':'discriminate','falsification':'wrong outcome','defense':'freeze before measurement','heldout_refit_allowed':False}],
        evidence_digest='UNIT-EVIDENCE-UNKNOWN',
        experimental_models=[
            {'experiment_id':'E-STRONG','observable':'o','cost':1.0,'feasible':True,'predictions':{
                'H1':{'kind':'categorical','value':'A'},
                'H2':{'kind':'categorical','value':'B'},
                'H3':{'kind':'categorical','value':'C'},
            }},
        ],
    )
    k=LongHorizonBlindScientificCycleKernel(ROOT, state_path=ROOT/'state'/'unit_observational_unknown_nonpersistent.json')
    f=k.freeze_observational_round(theory=t,cost_budget=2.0)
    assert f['status']=='HIERARCHICAL_OBSERVATIONAL_EXPERIMENT_FROZEN'
    r=k.absorb_observational_measurement(
        frozen_experiment=f,
        measurement={'experiment_id':'E-STRONG','freeze_digest':f['freeze_digest'],'value':'D','measurement_id':'M-UNKNOWN'},
    )
    assert r['status']=='REPRESENTATION_EXPANSION_REQUIRED'
    assert r['representation_expansion_required'] is True
    assert r['surviving_explanation_ids']==[]
    assert r['leading_explanation_id'] is None


def test_representation_birth_novelty_benchmark_passes_frozen_contract():
    from evaluation.representation_birth_novelty_benchmark import run_benchmark
    r=run_benchmark(ROOT)
    assert r['status']=='PASS_FROZEN_REPRESENTATION_NOVELTY_BENCHMARK'
    assert r['passed']==r['total']==10
    assert r['claim_boundary']['synthetic_benchmark_establishes_world_scientific_novelty'] is False
    tasks={x['task_id']:x for x in r['tasks']}
    assert tasks['PURE_JOINT_INTERACTION']['representation_birth_success'] is True
    assert tasks['DOUBLE_JOINT_INTERACTION']['representation_birth_success'] is True
    assert tasks['NULL_NO_BIRTH']['false_birth_count']==0
    assert tasks['HIERARCHICAL_CLOSED_LOOP']['pass'] is True


def test_functional_estimate_exact_interpolation_and_criticality_f2212():
    """The analytic rules are declared premises; exponent arithmetic is exact."""
    from source.lawspace.mathematical_invention import FormalMathematicalVerificationOwner
    formal = FormalMathematicalVerificationOwner(ROOT)
    for p, theta, q in [("3", "1/2", "4"), ("4", "3/4", "8/3"), ("6", "1", "2")]:
        rec = formal.analyze_functional_estimate({
            "kind": "ENERGY_TO_MIXED_NORM", "dimension": 3,
            "spatial_exponent": p, "asserted_theta": theta,
            "asserted_time_exponent": q,
        })
        assert rec["status"] == "CONDITIONAL_ANALYTIC_CHAIN_EXACT_EXPONENTS"
        assert rec["interpolation_identity_exact"] and rec["time_gradient_power_exact"]
        assert rec["serrin_sum_2_over_q_plus_d_over_p"] == "3/2"
        assert rec["serrin_critical_or_subcritical"] is False
        assert rec["verified"] is False and rec["theorem_verified"] is False
    two_dim = formal.analyze_functional_estimate({"kind": "ENERGY_TO_MIXED_NORM", "dimension": 2, "spatial_exponent": 4})
    assert two_dim["time_exponent"] == "4"
    assert two_dim["serrin_sum_2_over_q_plus_d_over_p"] == "1"


def test_functional_estimate_rejects_invalid_claimed_analytic_exponents_f2212():
    from source.lawspace.mathematical_invention import FormalMathematicalVerificationOwner
    formal = FormalMathematicalVerificationOwner(ROOT)
    bad = [
        {"kind": "ENERGY_TO_MIXED_NORM", "dimension": 3, "spatial_exponent": 3, "asserted_theta": "1/4"},
        {"kind": "ENERGY_TO_MIXED_NORM", "dimension": 3, "spatial_exponent": 3, "asserted_time_exponent": 8},
        {"kind": "ENERGY_TO_MIXED_NORM", "dimension": 3, "spatial_exponent": 7},
        {"kind": "ENERGY_TO_MIXED_NORM", "dimension": 1, "spatial_exponent": 3},
        {"kind": "ENERGY_TO_MIXED_NORM", "dimension": 3, "spatial_exponent": "__import__('os').system('echo bad')"},
    ]
    for request in bad:
        result = formal.analyze_functional_estimate(request)
        assert result["status"] == "BLOCKED_INVALID_FUNCTIONAL_PREMISES"
        assert result["verified"] is False


def test_functional_estimate_differential_comparison_does_not_pretend_pde_proof_f2212():
    from source.lawspace.mathematical_invention import FormalMathematicalVerificationOwner
    formal = FormalMathematicalVerificationOwner(ROOT)
    for exponent in ("3", "1", "1/2"):
        result = formal.analyze_functional_estimate({"kind": "DIFFERENTIAL_COMPARISON", "power": exponent})
        assert result["exact_ode_identity"] is True
        assert result["theorem_verified"] is False
        assert bool(result["comparison_singularity_time"]) == (exponent == "3")
        assert result["global_upper_bound_from_this_comparison"] == (exponent != "3")
    assert formal.analyze_functional_estimate({"kind": "DIFFERENTIAL_COMPARISON", "power": -1})["status"].startswith("BLOCKED")


def test_functional_estimate_public_api_and_proof_dag_fail_closed_f2212():
    from source.lawspace.mathematical_invention import FormalMathematicalVerificationOwner
    formal = FormalMathematicalVerificationOwner(ROOT)
    artifact = {
        "theorem_id": "PDE-REGULARITY-OPEN-F2212", "statement": "Unconditional global PDE regularity",
        "assumptions": [{"id": "A1", "statement": "Hypothetical energy inequality"}],
        "lemmas": [{"id": "L1", "statement": "Critical norm controlled",
                    "depends_on": ["A1"], "verification": {
                        "method": "CONDITIONAL_FUNCTIONAL_EXPONENT_CALCULUS",
                        "kind": "ENERGY_TO_MIXED_NORM", "dimension": 3, "spatial_exponent": 3,
                    }}],
        "conclusion_id": "L1",
    }
    proof = formal.verify(artifact)
    assert proof["verified"] is False
    assert proof["status"] == "FORMAL_PROOF_OBLIGATIONS_REMAIN"
    assert proof["verification_results"]["L1"]["interpolation_identity_exact"] is True
    api = LawSpaceAPI(ROOT)
    rec = api.analyze_phi_functional_estimate({"kind": "ENERGY_TO_MIXED_NORM", "dimension": 3, "spatial_exponent": 3})
    assert rec["time_exponent"] == "4" and rec["theorem_verified"] is False
    assert "analyze_phi_functional_estimate" in LawSpaceAPI.READ_TOOLS
    assert "analyze_phi_functional_estimate" not in LawSpaceAPI.MUTATION_TOOLS


# F22.13: structural evolution-functional birth reuses the existing mathematical
# calculus, exact algebraic verifier, DAG and Lean handoff (no PDE proof promotion).
def _f2213_energy_evolution():
    # One quadratic transfer has nonuniform cancellation weights, discovered
    # by linear nullspace constraints rather than enumerating possible weights.
    return {"evolution": [
        {"terms": [{"coefficient":"-1","powers":[1,0,0]}, {"coefficient":"1","powers":[0,1,1]}]},
        {"terms": [{"coefficient":"-2","powers":[0,1,0]}, {"coefficient":"-2","powers":[1,0,1]}]},
        {"terms": [{"coefficient":"-3","powers":[0,0,1]}]},
    ]}


def test_f2213_quadratic_functional_birth_and_exact_dissipation():
    from source.lawspace.mathematical_invention import FormalMathematicalVerificationOwner
    formal=FormalMathematicalVerificationOwner(ROOT)
    r=formal.analyze_functional_estimate({"kind":"QUADRATIC_EVOLUTION_FUNCTIONAL_BIRTH", **_f2213_energy_evolution()})
    assert r['status']=='CONDITIONAL_EVOLUTION_FUNCTIONAL_BORN'
    assert r['functional_weights']==['2','1','1']
    assert r['nonlinear_cancellation_exact'] and r['derivative_polynomial_identity_exact']
    assert r['dissipation_psd_exact']
    proof=formal.verify(r['proof_artifact'])
    assert proof['verification_results']['L-CANCELLATION']['verified']
    assert proof['verification_results']['L-ENERGY-POLYNOMIAL']['verified']
    assert proof['verification_results']['L-POSITIVITY']['verified']
    assert proof['status']=='FORMAL_PROOF_OBLIGATIONS_REMAIN' and not proof['verified']
    assert 'ring' in r['lean_algebraic_source_unverified']
    assert not r['claim_boundary']['pde_global_regularity_proved']


def test_f2213_nonconservative_cubic_and_unstable_generator_do_not_prove_energy():
    from source.lawspace.mathematical_invention import FormalMathematicalVerificationOwner
    formal=FormalMathematicalVerificationOwner(ROOT)
    # u0'=u1^2 is not cancellable by a strictly positive diagonal energy.
    reject=formal.analyze_functional_estimate({"kind":"QUADRATIC_EVOLUTION_FUNCTIONAL_BIRTH", "evolution":[
       {"terms":[{"coefficient":"1","powers":[0,2]}]},
       {"terms":[{"coefficient":"-1","powers":[0,1]}]},
    ]})
    assert reject['status']=='POSITIVE_QUADRATIC_FUNCTIONAL_NOT_IDENTIFIED'
    unstable=_f2213_energy_evolution()
    unstable['evolution'][0]['terms'][0]['coefficient']='1'
    rec=formal.analyze_functional_estimate({"kind":"QUADRATIC_EVOLUTION_FUNCTIONAL_BIRTH", **unstable})
    assert rec['status']=='REJECTED_ENERGY_DISSIPATION_CANDIDATE'
    assert rec['dissipation_psd_exact'] is False


def test_f2213_quadratic_psd_verifier_refutes_invalid_certificates():
    from source.lawspace.mathematical_invention import FormalMathematicalVerificationOwner
    f=FormalMathematicalVerificationOwner(ROOT)
    good=f._verify_rational_quadratic_form_psd({'matrix':[['2','0'],['0','0']]})
    bad=f._verify_rational_quadratic_form_psd({'matrix':[['1','2'],['2','1']]})
    spoof=f._verify_rational_quadratic_form_psd({'matrix':[['1','__import__("os")'],['0','1']]})
    assert good['verified'] and not bad['verified'] and not spoof['verified']
    assert bad['negative_minor']


def test_f2213_frontier_api_formal_handoff_and_no_pde_promotion():
    from source.lawspace.mathematical_invention import MathematicalInventionKernel
    kernel=MathematicalInventionKernel(ROOT)
    rec=kernel.advance_born_mathematical_frontier(question='Discover an evolution functional from measured generator terms',
        epoch_budget=1,proof_execution_budget=0,evolution_spec=_f2213_energy_evolution())
    generated=rec['generated_evolution_functional']
    assert generated['birth']['status']=='CONDITIONAL_EVOLUTION_FUNCTIONAL_BORN'
    assert generated['formal_verification']['verified'] is False
    assert generated['lean_handoff']['status']=='FORMAL_KERNEL_HANDOFF_READY'
    assert generated['pde_theorem_proved'] is False
    from source.lawspace.api import LawSpaceAPI
    api=LawSpaceAPI(ROOT)
    direct=api.analyze_phi_functional_estimate({'kind':'QUADRATIC_EVOLUTION_FUNCTIONAL_BIRTH', **_f2213_energy_evolution()})
    assert direct['functional_weights']==['2','1','1']
    assert 'analyze_phi_functional_estimate' in LawSpaceAPI.READ_TOOLS


def _f2214_typed_weak_pde(**overrides):
    basic = {
        'operator_family': 'VECTOR_TRANSPORT_DIFFUSION',
        'spatial_dimension': 3, 'field_components': 3,
        'transport_field': 'STATE', 'pressure_gradient': True,
        'viscosity': '1/2', 'damping': '0',
        'state_divergence_free': True, 'transport_divergence_free': True,
        'regularity': 'SMOOTH', 'boundary': 'PERIODIC', 'forcing': 'NONE',
    }
    basic.update(overrides)
    return basic


def test_f2214_weak_pde_local_leibniz_and_proof_obligations():
    from source.lawspace.mathematical_invention import FormalMathematicalVerificationOwner
    formal = FormalMathematicalVerificationOwner(ROOT)
    receipt = formal.analyze_functional_estimate({'kind':'TYPED_WEAK_PDE_FUNCTIONAL_BIRTH', **_f2214_typed_weak_pde()})
    assert receipt['status'] == 'CONDITIONAL_WEAK_PDE_ENERGY_IDENTITY'
    assert receipt['weights'] == ['1','1','1']
    assert receipt['pressure_constraints_rank'] == 2
    assert all(receipt['local_symbolic_verification']['exact'].values())
    assert receipt['conditional_energy_identity_admissible']
    formal_result = formal.verify(receipt['proof_artifact'])
    assert formal_result['verified_lemma_count'] == 4
    assert not formal_result['verified'] and len(formal_result['proof_obligations']) == 2
    assert 'FORMAL_KERNEL_REPLAY_LOCAL_LEIBNIZ_IDENTITIES' in receipt['open_obligations']
    assert not receipt['critical_estimate_found']
    assert receipt['energy_interpolation_assessment']['gap_above_critical_threshold']=='1/2'


def test_f2214_weak_pde_boundary_divergence_forcing_and_nonpositive_viscosity():
    from source.lawspace.mathematical_invention import FormalMathematicalVerificationOwner
    formal=FormalMathematicalVerificationOwner(ROOT)
    for override, needle in [
        ({'boundary':'UNKNOWN'}, 'MEASURE_OR_CONTROL_BOUNDARY_FLUXES'),
        ({'transport_divergence_free':False}, 'CONTROL_TRANSPORT_DIVERGENCE_REMAINDER'),
        ({'state_divergence_free':False}, 'CONTROL_PRESSURE_DIVERGENCE_REMAINDER'),
        ({'regularity':'WEAK'}, 'ESTABLISH_REGULARITY_TO_TEST_WITH_STATE'),
        ({'forcing':'UNRESOLVED'}, 'CONTROL_EXTERNAL_FORCE_WORK'),
    ]:
        result=formal.analyze_functional_estimate({'kind':'TYPED_WEAK_PDE_FUNCTIONAL_BIRTH', **_f2214_typed_weak_pde(**override)})
        assert result['status']=='LOCAL_WEAK_IDENTITIES_WITH_OPEN_ANALYTIC_OBLIGATIONS'
        assert not result['conditional_energy_identity_admissible']
        assert needle in result['open_obligations']
    bad=formal.analyze_functional_estimate({'kind':'TYPED_WEAK_PDE_FUNCTIONAL_BIRTH', **_f2214_typed_weak_pde(viscosity='-1')})
    assert bad['status']=='BLOCKED_INVALID_FUNCTIONAL_PREMISES'


def test_f2214_weak_pde_formal_replay_digest_binding_and_wrong_semantics():
    from source.lawspace.mathematical_invention import FormalMathematicalVerificationOwner
    formal=FormalMathematicalVerificationOwner(ROOT)
    a=formal.analyze_functional_estimate({'kind':'TYPED_WEAK_PDE_FUNCTIONAL_BIRTH', **_f2214_typed_weak_pde()})
    proof=a['proof_artifact']
    lemma=next(z for z in proof['lemmas'] if z['id']=='L-PRESSURE_LEIBNIZ')
    changed=dict(lemma['verification']); changed['operator_spec']=dict(changed['operator_spec'], spatial_dimension=2)
    assert not formal._verify_typed_weak_pde_leibniz(changed)['verified']
    changed=dict(lemma['verification']); changed['identity_name']='FALSE_IDENTITY'
    assert not formal._verify_typed_weak_pde_leibniz(changed)['verified']
    wrong=formal.analyze_functional_estimate({'kind':'TYPED_WEAK_PDE_FUNCTIONAL_BIRTH', **_f2214_typed_weak_pde(field_components=2)})
    assert wrong['status']=='BLOCKED_INVALID_FUNCTIONAL_PREMISES'


def test_f2214_api_existing_evolution_and_pde_in_one_mathematical_frontier():
    from source.lawspace.mathematical_invention import MathematicalInventionKernel
    from source.lawspace.api import LawSpaceAPI
    kernel=MathematicalInventionKernel(ROOT)
    out=kernel.advance_born_mathematical_frontier(
        question='derive the conditional energy functional of a typed weak evolution',
        epoch_budget=1, proof_execution_budget=0,
        evolution_spec=_f2213_energy_evolution(),
        weak_pde_spec=_f2214_typed_weak_pde())
    assert out['generated_evolution_functional']['birth']['functional_weights'] == ['2','1','1']
    pde=out['generated_weak_pde_functional']
    assert pde['birth']['status']=='CONDITIONAL_WEAK_PDE_ENERGY_IDENTITY'
    assert pde['formal_verification']['verified'] is False
    assert pde['lean_handoff']['status']=='FORMAL_KERNEL_HANDOFF_READY'
    assert not pde['global_regularity_proved']
    api=LawSpaceAPI(ROOT)
    out2=api.analyze_phi_functional_estimate({'kind':'TYPED_WEAK_PDE_FUNCTIONAL_BIRTH', **_f2214_typed_weak_pde()})
    assert out2['local_symbolic_verification']['exact']['TRANSPORT_LEIBNIZ']
    assert 'analyze_phi_functional_estimate' in LawSpaceAPI.READ_TOOLS


# F22.15 — the already present typed weak-PDE kernel owns both diagnostics.
def test_f2215_critical_functional_derived_from_scaling_not_enumeration():
    from source.lawspace.mathematical_invention import FormalMathematicalVerificationOwner
    formal=FormalMathematicalVerificationOwner(ROOT)
    out=formal.analyze_functional_estimate({'kind':'CRITICAL_SCALING_FUNCTIONAL_BIRTH','spatial_dimension':3})
    assert out['status']=='EXACT_SCALING_STRUCTURE_WITH_UNPROVED_CRITICAL_BOUND'
    assert out['critical_homogeneous_sobolev_s']=='1/2'
    assert out['critical_lebesgue_p']=='3'
    assert out['scaling_identity_exact']
    assert out['fixed_L2_concentration_critical_sobolev_norm_squared_growth_degree']=='1'
    assert out['L2_alone_cannot_uniformly_control_born_critical_norm_in_3D']
    assert not out['verified'] and not out['theorem_verified']
    assert formal.analyze_functional_estimate({'kind':'CRITICAL_SCALING_FUNCTIONAL_BIRTH','spatial_dimension':3,'asserted_s':'1'})['status']=='BLOCKED_INVALID_FUNCTIONAL_PREMISES'


def test_f2215_galerkin_weak_limit_requires_actual_analytic_premises():
    from source.lawspace.mathematical_invention import FormalMathematicalVerificationOwner
    formal=FormalMathematicalVerificationOwner(ROOT)
    base={'kind':'WEAK_GALERKIN_LIMIT_AUDIT','spatial_dimension':3,'boundary':'PERIODIC','viscosity':'1'}
    missing=formal.analyze_functional_estimate(base)
    assert missing['status']=='WEAK_LIMIT_PROOF_OBLIGATIONS_OPEN'
    assert 'strong_L2_spacetime' in missing['open_obligations']
    fields=list(missing['premise_evidence_status'])
    evidence={k:True for k in fields}
    declared=formal.analyze_functional_estimate(dict(base,galerkin_evidence=evidence))
    assert declared['status']=='CONDITIONAL_LERAY_HOPF_LIMIT_FROM_DECLARED_PREMISES'
    assert declared['all_premises_declared'] and not declared['verified']
    assert declared['weak_limit_yields_energy_equality'] is False
    assert not declared['claim_boundary']['declared_premises_are_proved']
    evidence['strong_L2_spacetime']=False
    assert formal.analyze_functional_estimate(dict(base,galerkin_evidence=evidence))['status']=='WEAK_LIMIT_PROOF_OBLIGATIONS_OPEN'
    assert formal.analyze_functional_estimate(dict(base,galerkin_evidence={'future_solution_answer':True}))['status']=='BLOCKED_INVALID_FUNCTIONAL_PREMISES'
    assert formal.analyze_functional_estimate(dict(base,boundary='UNKNOWN',galerkin_evidence={k:True for k in fields}))['status']=='WEAK_LIMIT_PROOF_OBLIGATIONS_OPEN'


def test_f2215_old_pde_receipt_integrates_critical_and_weak_limit_without_proof_promotion():
    from source.lawspace.mathematical_invention import FormalMathematicalVerificationOwner
    formal=FormalMathematicalVerificationOwner(ROOT)
    record=formal.analyze_functional_estimate({'kind':'TYPED_WEAK_PDE_FUNCTIONAL_BIRTH',**_f2214_typed_weak_pde()})
    assert record['conditional_energy_identity_admissible']
    assert record['scaling_derived_critical_functional']['critical_homogeneous_sobolev_s']=='1/2'
    assert record['weak_galerkin_transfer_audit']['status']=='WEAK_LIMIT_PROOF_OBLIGATIONS_OPEN'
    new_ids={x['id'] for x in record['research_extension_proof_obligations']}
    assert {'L-WEAK-GALERKIN-LIMIT','L-CRITICAL-BOUND'} <= new_ids
    checked=formal.verify(record['proof_artifact'])
    assert not checked['verified'] and checked['status']=='FORMAL_PROOF_OBLIGATIONS_REMAIN'
    assert len(checked['proof_obligations']) == 2  # historical F22.14 DAG unmodified


def test_f2215_public_api_and_old_finite_dimensional_functional_preserved():
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.mathematical_invention import FormalMathematicalVerificationOwner
    api=LawSpaceAPI(ROOT)
    assert api.analyze_phi_functional_estimate({'kind':'CRITICAL_SCALING_FUNCTIONAL_BIRTH','spatial_dimension':3})['critical_lebesgue_p']=='3'
    assert api.analyze_phi_functional_estimate({'kind':'WEAK_GALERKIN_LIMIT_AUDIT','spatial_dimension':3,'boundary':'NO_SLIP','viscosity':'1'})['status']=='WEAK_LIMIT_PROOF_OBLIGATIONS_OPEN'
    formal=FormalMathematicalVerificationOwner(ROOT)
    assert formal.analyze_functional_estimate({'kind':'QUADRATIC_EVOLUTION_FUNCTIONAL_BIRTH',**_f2213_energy_evolution()})['functional_weights']==['2','1','1']
    assert 'analyze_phi_functional_estimate' in LawSpaceAPI.READ_TOOLS
    assert 'analyze_phi_functional_estimate' not in LawSpaceAPI.MUTATION_TOOLS

# F22.16: critical-norm nonlinear estimate is conditional, not a global PDE proof.
def _f2216_critical_spec(**override):
    spec = {'kind':'CRITICAL_PDE_NONLINEAR_ESTIMATE',
            'operator_family':'INCOMPRESSIBLE_NAVIER_STOKES',
            'spatial_dimension':3,'domain':'R3','viscosity':'1/2',
            'divergence_free':True,'forcing':'NONE','solution_class':'SMOOTH_DECAYING'}
    spec.update(override)
    return spec


def test_f2216_critical_nonlinearity_exact_exponents_and_open_analytic_lemmas():
    from source.lawspace.mathematical_invention import FormalMathematicalVerificationOwner
    f=FormalMathematicalVerificationOwner(ROOT)
    result=f.analyze_functional_estimate(_f2216_critical_spec())
    assert result['status']=='CONDITIONAL_CRITICAL_NONLINEAR_ESTIMATE_WITH_OPEN_ANALYTIC_LEMMAS'
    assert result['critical_s']=='1/2'
    assert result['holder_exponents']==['6','3','2']
    assert result['holder_reciprocal_sum']=='1'
    assert result['interpolation_theta']=='1/2'
    assert result['algebraic_exponents_verified']
    assert result['conditional_margin_at_threshold']=='nu/2'
    assert result['large_data_case']=='OPEN_NO_UNCONDITIONAL_CRITICAL_BOUND'
    verification=f.verify(result['proof_artifact'])
    assert verification['verified_lemma_count']==3
    assert len(verification['proof_obligations']) >= 3 and not verification['verified']
    assert not result['claim_boundary']['global_all_data_regular_NS_proved']


def test_f2216_reject_missing_incompressibility_wrong_domain_and_false_exponents():
    from source.lawspace.mathematical_invention import FormalMathematicalVerificationOwner
    f=FormalMathematicalVerificationOwner(ROOT)
    for wrong in (
        {'domain':'TORUS'}, {'divergence_free':False}, {'forcing':'EXTERNAL'},
        {'solution_class':'WEAK'}, {'viscosity':'0'}, {'spatial_dimension':2},
        {'operator_family':'OTHER'}, {'asserted_interpolation_theta':'3/4'},
        {'asserted_holder_sum':'2'},
    ):
        receipt=f.analyze_functional_estimate(_f2216_critical_spec(**wrong))
        assert receipt['status']=='BLOCKED_INVALID_FUNCTIONAL_PREMISES', wrong
        assert not receipt['verified']


def test_f2216_same_mathematical_invention_frontier_and_old_evolution_survive():
    from source.lawspace.mathematical_invention import MathematicalInventionKernel, FormalMathematicalVerificationOwner
    math=MathematicalInventionKernel(ROOT)
    result=math.advance_born_mathematical_frontier(
        question='Critical derivative of the born energy without claiming a large-data theorem',
        epoch_budget=1,proof_execution_budget=0,
        critical_nonlinear_spec={k:v for k,v in _f2216_critical_spec().items() if k!='kind'},
    )
    critical=result['generated_critical_nonlinear_estimate']
    assert critical['birth']['critical_s']=='1/2'
    assert critical['formal_verification']['verified_lemma_count']==3
    assert not critical['formal_verification']['verified']
    assert not critical['all_data_regularity_proved']
    assert critical['lean_handoff']['status']=='FORMAL_KERNEL_HANDOFF_READY'
    f=FormalMathematicalVerificationOwner(ROOT)
    energy=f.analyze_functional_estimate({'kind':'QUADRATIC_EVOLUTION_FUNCTIONAL_BIRTH', **_f2213_energy_evolution()})
    assert energy['functional_weights']==['2','1','1']


def test_f2216_read_only_public_api_and_pde_receipt_original_graph_unchanged():
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.mathematical_invention import FormalMathematicalVerificationOwner
    api=LawSpaceAPI(ROOT)
    res=api.analyze_phi_functional_estimate(_f2216_critical_spec())
    assert res['critical_s']=='1/2'
    assert 'analyze_phi_functional_estimate' in LawSpaceAPI.READ_TOOLS
    assert 'analyze_phi_functional_estimate' not in LawSpaceAPI.MUTATION_TOOLS
    f=FormalMathematicalVerificationOwner(ROOT)
    old=f.analyze_functional_estimate({'kind':'TYPED_WEAK_PDE_FUNCTIONAL_BIRTH', **_f2214_typed_weak_pde()})
    assert len(f.verify(old['proof_artifact'])['proof_obligations'])==2
    assert old['local_symbolic_verification']['exact']['TRANSPORT_LEIBNIZ']

# F22.17 — geometric obstruction of global critical estimates; exact local jets,
# never a replacement for spacetime PDE regularity and no solution enumeration.
def _f2217_jet(direction='positive'):
    strain = [[1, 0, 0], [0, -1, 0], [0, 0, 0]]
    if direction == 'positive':
        return [[1, 0, 0], [0, -1, '-1/2'], [0, '1/2', 0]]
    if direction == 'negative':
        return [[1, 0, '1/2'], [0, -1, 0], ['-1/2', 0, 0]]
    return [[0, -1, 0], [1, 0, 0], [0, 0, 0]]


def test_f2217_exact_stretching_and_non_cancellation_for_3d_jets():
    from source.lawspace.mathematical_invention import FormalMathematicalVerificationOwner
    f = FormalMathematicalVerificationOwner(ROOT)
    positive = f.analyze_functional_estimate({'kind':'VORTICITY_STRETCHING_GEOMETRY', 'velocity_gradient':_f2217_jet('positive')})
    negative = f.analyze_functional_estimate({'kind':'VORTICITY_STRETCHING_GEOMETRY', 'velocity_gradient':_f2217_jet('negative')})
    assert positive['local_contraction_exact'] and negative['local_contraction_exact']
    assert positive['strain_tensor'] == negative['strain_tensor']
    assert positive['vorticity_norm_squared'] == negative['vorticity_norm_squared'] == '1'
    assert positive['vorticity_stretching'] == '1'
    assert negative['vorticity_stretching'] == '-1'
    assert positive['skew_contraction'] == negative['skew_contraction'] == '0'
    assert not positive['claim_boundary']['unconditional_large_data_bound_proved']
    assert 'ESTABLISH_NONCIRCULAR_SPACETIME_STRAIN_CONTROL_FOR_ALL_SMOOTH_DATA' in positive['open_obligations']


def test_f2217_planar_and_zero_stretching_control():
    from source.lawspace.mathematical_invention import FunctionalEstimateCalculus
    receipt = FunctionalEstimateCalculus().analyze({'kind':'VORTICITY_STRETCHING_GEOMETRY', 'velocity_gradient':_f2217_jet('planar')})
    assert receipt['vorticity'] == ['0', '0', '2']
    assert receipt['vorticity_stretching'] == '0'
    assert receipt['vorticity_stretching_sign'] == 'ZERO'
    assert receipt['local_contraction_exact']
    assert not receipt['verified']


def test_f2217_reject_divergence_and_tampered_claims():
    from source.lawspace.mathematical_invention import FormalMathematicalVerificationOwner
    f=FormalMathematicalVerificationOwner(ROOT)
    for spec in (
        {'velocity_gradient':[[1,0,0],[0,1,0],[0,0,1]]},
        {'velocity_gradient':_f2217_jet(), 'asserted_stretching':'0'},
        {'velocity_gradient':_f2217_jet(), 'future_experimental_truth':'1'},
        {'velocity_gradient':_f2217_jet(), 'dimension':2},
        {'velocity_gradient':[[1,0],[0,-1]]},
    ):
        record=f.analyze_functional_estimate({'kind':'VORTICITY_STRETCHING_GEOMETRY', **spec})
        assert record['status']=='BLOCKED_INVALID_FUNCTIONAL_PREMISES'
        assert not record['verified']


def test_f2217_public_read_api_old_critical_and_functional_routes_survive():
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.mathematical_invention import FormalMathematicalVerificationOwner
    api=LawSpaceAPI(ROOT)
    result=api.analyze_phi_functional_estimate({'kind':'VORTICITY_STRETCHING_GEOMETRY','velocity_gradient':_f2217_jet()})
    assert result['vorticity_stretching']=='1'
    assert 'analyze_phi_functional_estimate' in LawSpaceAPI.READ_TOOLS
    assert 'analyze_phi_functional_estimate' not in LawSpaceAPI.MUTATION_TOOLS
    f=FormalMathematicalVerificationOwner(ROOT)
    earlier=f.analyze_functional_estimate(_f2216_critical_spec())
    assert earlier['status']=='CONDITIONAL_CRITICAL_NONLINEAR_ESTIMATE_WITH_OPEN_ANALYTIC_LEMMAS'
    old=f.analyze_functional_estimate({'kind':'QUADRATIC_EVOLUTION_FUNCTIONAL_BIRTH',**_f2213_energy_evolution()})
    assert old['functional_weights']==['2','1','1']


def test_f2218_exact_nonlocal_biot_savart_multiplier_and_transversality():
    from source.lawspace.mathematical_invention import FunctionalEstimateCalculus
    c = FunctionalEstimateCalculus()
    for k, w in [([1, 2, 1], [2, -1, 0]), ([0, 0, 2], [3, 0, 0]), ([3, 2, 1], [-1, 1, 1])]:
        r = c.analyze({'kind': 'INCOMPRESSIBLE_NONLOCAL_MULTISCALE_AUDIT',
                       'mode': 'FOURIER_BIOT_SAVART', 'wavevector': k,
                       'vorticity_coefficient': w})
        assert r['status'] == 'EXACT_NONZERO_FOURIER_BIOT_SAVART_MULTIPLIER'
        assert r['curl_reconstruction_exact'] and r['divergence_free_exact']
        assert r['strain_trace_zero_exact'] and not r['theorem_verified']


def test_f2218_local_vorticity_and_strain_spectrum_do_not_determine_stretching():
    from source.lawspace.mathematical_invention import FunctionalEstimateCalculus
    c = FunctionalEstimateCalculus()
    for amplitude in ('1/3', '3/2', '7'):
        r = c.analyze({'kind': 'INCOMPRESSIBLE_NONLOCAL_MULTISCALE_AUDIT',
                       'mode': 'LOCAL_STRAIN_NONUNIQUENESS', 'amplitude': amplitude})
        assert r['status'] == 'EXACT_PERIODIC_LOCAL_STRAIN_NONUNIQUENESS_WITNESS'
        assert r['common_local_vorticity'] == ['1', '0', '0']
        assert r['exact_solenoidal_and_local_witness']
        assert r['positive_stretching'] != r['negative_stretching']
        assert not r['claim_boundary']['proves_all_data_regularization']


def test_f2218_scaling_obstruction_does_not_pretend_to_exclude_other_bounds():
    from source.lawspace.mathematical_invention import FunctionalEstimateCalculus
    r = FunctionalEstimateCalculus().analyze({
        'kind': 'INCOMPRESSIBLE_NONLOCAL_MULTISCALE_AUDIT',
        'mode': 'SCALING_INEQUALITY_OBSTRUCTION'})
    assert r['homogeneity_exact']
    assert r['necessary_exponents'] == {'alpha': '-1/2', 'beta': '3/2'}
    assert r['nonnegative_exponent_bound_possible'] is False
    assert r['claim_boundary']['rules_out_all_regularity_proofs'] is False


def test_f2218_fail_closed_invalid_nonlocal_and_untrusted_input():
    from source.lawspace.mathematical_invention import FunctionalEstimateCalculus
    c = FunctionalEstimateCalculus()
    bad = [
        {'mode':'FOURIER_BIOT_SAVART', 'wavevector':[0, 0, 0], 'vorticity_coefficient':[1, 0, 0]},
        {'mode':'FOURIER_BIOT_SAVART', 'wavevector':[1, 0, 0], 'vorticity_coefficient':[1, 0, 0]},
        {'mode':'LOCAL_STRAIN_NONUNIQUENESS', 'amplitude':'-1'},
        {'mode':'SCALING_INEQUALITY_OBSTRUCTION', 'future_answer':123},
    ]
    for row in bad:
        res = c.analyze({'kind':'INCOMPRESSIBLE_NONLOCAL_MULTISCALE_AUDIT', **row})
        assert res['status'] == 'BLOCKED_INVALID_FUNCTIONAL_PREMISES'
        assert not res['theorem_verified']


def test_f2218_new_functional_route_uses_existing_formal_api_without_new_owner():
    from pathlib import Path
    from source.lawspace.mathematical_invention import MathematicalInventionKernel
    from source.lawspace.api import LawSpaceAPI
    root = Path(__file__).resolve().parents[1]
    core = MathematicalInventionKernel(root)
    spec = {'kind': 'INCOMPRESSIBLE_NONLOCAL_MULTISCALE_AUDIT',
            'mode': 'SCALING_INEQUALITY_OBSTRUCTION'}
    direct = core.formal.analyze_functional_estimate(spec)
    through_api = LawSpaceAPI(root).analyze_phi_functional_estimate(spec)
    assert direct['status'] == through_api['status']
    assert direct['digest'] == through_api['digest']
    assert direct['theorem_verified'] is False


def test_f2219_preserved_mathematical_history_replay_and_novel_continuation():
    """Full archive is evidence of replayable research, not theorem proof."""
    from source.lawspace.schema import digest_payload
    archive_path = ROOT / 'reports/ATLAS_F2219_PRESERVED_OPEN_FRONTIER_CURRENT.json'
    archive = json.loads(archive_path.read_text(encoding='utf-8'))
    assert archive['digest'] == digest_payload({k:v for k,v in archive.items() if k!='digest'})
    assert archive['historical_replayed_blocks'] == archive['historical_digest_match_count'] == 90
    assert archive['historical_candidate_count'] == 1800
    assert archive['new_candidate_count'] == 360
    assert archive['candidate_count'] == archive['unique_candidate_ids'] == len(archive['candidates']) == 2160
    assert archive['open_proof_obligation_count'] == 11534
    assert archive['additional_epoch_count'] == 72
    for name, track in archive['tracks'].items():
        assert len(archive['history_replay'][name]) == 15
        assert all(block['match'] for block in archive['history_replay'][name])
        assert len(track['additional_blocks']) == 3
        assert track['new_candidate_count'] == 60
        assert track['current_continuation']['next_epoch'] == track['historical_continuation']['next_epoch'] + 12
        assert track['current_continuation']['digest'] == digest_payload({k:v for k,v in track['current_continuation'].items() if k!='digest'})
    assert not archive['claim_boundary']['verified_unconditional_3d_navier_stokes_result']
    for row in archive['candidates'].values():
        candidate = row['candidate']
        assert candidate['digest'] == digest_payload({k:v for k,v in candidate.items() if k!='digest'})
        assert candidate['status'] == 'UNRESOLVED_GENERATED_PROOF_PROGRAM'


def test_f2219_old_math_candidates_survive_portfolio_budget_and_are_revisited(tmp_path):
    from source.lawspace.research_cycle import PersistentResearchPortfolioOwner
    from source.lawspace.mathematical_invention import AutonomousMathematicalCandidateBirthEngine
    from source.lawspace.schema import digest_payload
    import pytest

    owner = PersistentResearchPortfolioOwner(LawSpaceRuntime(ROOT))
    owner.path = tmp_path / 'external_research_portfolio.json'
    engine = AutonomousMathematicalCandidateBirthEngine()
    question = 'Prove a global regularity invariant for an unknown nonlinear evolution'
    receipt = engine.search(question=question, epoch_budget=16,
                            axis_birth_budget_per_epoch=4, candidate_budget_per_epoch=5)
    original = list(receipt['candidates'])
    assert len(original) == 80
    imported = owner.import_mathematical_candidate_objects(
        candidates=original, continuations={question: receipt['continuation']}, persist=True)
    assert imported['imported_candidate_count'] == 80
    assert len(owner.mathematical_candidates_for_question(question)) == 80
    assert owner.load()['question_cursors'][digest_payload(question)]['research_continuation']['next_epoch'] == 16
    # A small compute budget is orthogonal to the epistemic ledger.
    owner.plan(question=question, eligible_candidates=[], ranked_candidate_ids=[],
               active_budget=2, persist=True)
    assert len(owner.mathematical_candidates_for_question(question)) == 80
    restored = engine.continuation_with_archived_attention(
        question=question, continuation=receipt['continuation'],
        archived_candidates=owner.mathematical_candidates_for_question(question), revisit_budget=12)
    assert restored['archive_attention']['available_candidate_count'] == 80
    assert len(restored['archive_attention']['revisited_candidate_ids']) == 12
    assert restored['archive_attention_next_index'] == 12
    assert all(x['candidate_id'] in {c['candidate_id'] for c in original}
               for x in restored['unresolved_obligation_seeds'][:12])
    resumed = engine.search(question=question, continuation=restored,
                            epoch_budget=1, axis_birth_budget_per_epoch=4,
                            candidate_budget_per_epoch=5)
    assert resumed['search_epoch_start'] == 16
    assert resumed['candidate_count'] == 5
    assert len(owner.mathematical_candidates_for_question(question)) == 80
    invalid = dict(original[0]); invalid['status'] = 'FAKED_PROOF'
    with pytest.raises(ValueError, match='unverified'):
        owner.import_mathematical_candidate_objects(candidates=[invalid])
    assert len(owner.mathematical_candidates_for_question(question)) == 80


def test_f2233_preserves_prior_open_ended_research_and_derives_typed_semantics(monkeypatch, tmp_path):
    import pytest
    from source.lawspace.research_cycle import PersistentResearchPortfolioOwner
    from source.lawspace.mathematical_invention import TypedObservableEvolutionCalculus
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "external_state"))
    owner = PersistentResearchPortfolioOwner(LawSpaceRuntime(ROOT))
    question = owner.continued_research_question()
    archived = owner.mathematical_candidates_for_question(question)
    assert len(archived) >= 212
    before = owner.research_continuation_for_question(question)
    assert before["next_epoch"] >= 20
    receipt = owner.continue_attested_mathematical_frontier(
        question=question, epoch_budget=1, axis_budget=6, candidate_budget=5)
    assert receipt["status"] == "OPEN_RESEARCH_CONTINUED_NO_PROOF_PROMOTION"
    assert receipt["prior_epoch"] == before["next_epoch"]
    assert receipt["new_epoch"] == before["next_epoch"] + 1
    assert receipt["candidate_theorems_proved"] == 0
    assert not owner.path.exists()
    sem = TypedObservableEvolutionCalculus.derive(
        coordinates=("e1", "e2", "phi", "d1", "d2", "nu"),
        evolution={"e1":"-phi-nu*d1", "e2":"phi-nu*d2", "phi":"0", "d1":"0", "d2":"0", "nu":"0"},
        observable="e1 + 4*e2", axis_id="zeta_flux")
    assert sem["exact_identity_verified"]
    assert sem["derivative"] == "-d1*nu - 4*d2*nu + 3*phi"
    assert not sem["claim_boundary"]["pde_global_regularization_proved"]
    with pytest.raises(ValueError):
        TypedObservableEvolutionCalculus.derive(
            coordinates=("x",), evolution={"x":"__import__('os').system('false')"}, observable="x")


def test_f2221_native_mathematical_frontier_connects_live_runtime_and_resumes_without_promotion(tmp_path, monkeypatch):
    """One organism contract: preserved archive, live API, fair history and seal remain aligned."""
    from source.lawspace.research_cycle import PersistentResearchPortfolioOwner
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "external-state"))
    runtime = LawSpaceRuntime(ROOT)
    owner = PersistentResearchPortfolioOwner(runtime)
    summary = runtime.formal_mathematical_frontier()
    assert summary["status"] == "ATTESTED_OPEN_FORMAL_FRONTIER"
    import json
    continued = json.loads((ROOT / "reports" / "ATLAS_F2233_CONTINUED_OPEN_FRONTIER_CURRENT.json").read_text(encoding="utf-8"))
    assert summary["sealed_candidate_count"] == summary["live_formal_object_count"] == 2160 + continued["candidate_count"]
    assert summary["open_proof_obligation_count"] == 11534 + sum(len(c["proof_obligations"]) for c in continued["candidates"])
    assert summary["theorems_proved_by_archive"] == 0
    assert summary["formal_objects_have_valid_graphs"]
    assert not owner.path.exists()  # read-only loading never mutates persistent state
    api = LawSpaceAPI(ROOT)
    first = api.get_persistent_formal_mathematical_frontier(limit=1)
    obj = first["objects"][0]
    native = api.get_persistent_formal_mathematical_candidate(candidate_id=obj["candidate_id"])
    assert native["digest"] == obj["native_candidate_digest"]
    assert obj["theorem_proved"] is False
    assert len(obj["proof_obligation_graph"]["nodes"]) == len(native["proof_obligations"])
    archive = owner._preserved_archive()
    qdigest = obj["frozen_problem_digest"]
    assert owner.mathematical_candidates_for_question(native["semantic_context"]["frozen_problem_statement"])
    assert qdigest in archive["continuations"]
    base_cursor = owner.research_continuation_for_question(native["semantic_context"]["frozen_problem_statement"])
    assert base_cursor["next_epoch"] >= 72
    assert runtime.qualify()["gates"]["G6_FORMAL_ANALYSIS_AND_INTEGRATION"]["status"] == "PASS"
    # Negative knowledge is retained in the ledger but cannot be reselected.
    owner.import_mathematical_candidate_objects(candidates=[native])
    state = owner.load()
    state["entries"][native["candidate_id"]]["epistemic_status"] = "FORM_FALSIFIED_CANDIDATE_PRESERVED"
    owner.commit(state)
    assert owner.formal_mathematical_objects()[native["candidate_id"]]["epistemic_status"] == "FORM_FALSIFIED_CANDIDATE_PRESERVED"
    assert native["candidate_id"] not in {x["candidate_id"] for x in owner.mathematical_candidates_for_question(native["semantic_context"]["frozen_problem_statement"])}
    assert runtime.qualify()["gates"]["G6_FORMAL_ANALYSIS_AND_INTEGRATION"]["status"] == "PASS"


def test_f2222_verified_exact_auxiliary_analytic_estimate_does_not_promote_open_nse_claims(tmp_path, monkeypatch):
    """One existing organism test: symbolic proof, formal replay, archive and API boundaries."""
    from source.lawspace.mathematical_invention import FunctionalEstimateCalculus
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "external-state"))
    for n, sharp in [(2,"1/2"), (3,"2/3"), (4,"3/4")]:
        lemma = FunctionalEstimateCalculus.derive_exact_tracefree_contraction_bound(dimension=n)
        assert lemma["verified"] and lemma["sharp_constant_squared"] == sharp
        assert lemma["polynomial_certificate"]["exact_difference_zero"]
        assert lemma["polynomial_certificate"]["sharpness_witness"]["equality_verified"]
        assert lemma["claim_boundary"]["navier_stokes_regularity_proved"] is False
    from source.lawspace.mathematical_invention import MathematicalInventionKernel
    kernel = MathematicalInventionKernel(ROOT)
    statement = FunctionalEstimateCalculus.derive_exact_tracefree_contraction_bound(dimension=3)["conclusion"]
    formal_proof = {
        "theorem_id":"EXACT-LOCAL-TENSOR", "statement":statement,
        "conclusion_id":"L1", "assumptions":[],
        "lemmas":[{"id":"L1", "statement":statement,
                   "depends_on":[],"verification":{"method":"EXACT_TRACEFREE_CONTRACTION_SOS","dimension":3,
                                                  "expected_conclusion":statement}}],
    }
    certified = kernel.formal.verify(formal_proof)
    assert certified["verified"]
    # Negative: valid algebra must NEVER verify an unrelated theorem label.
    unrelated = dict(formal_proof, statement="All 3D Navier Stokes solutions are globally regular")
    assert kernel.formal.verify(unrelated)["verified"] is False
    formal_proof["lemmas"][0]["verification"]["dimension"] = 1
    import pytest
    with pytest.raises(ValueError):
        kernel.formal.verify(formal_proof)
    archive_path = ROOT / "reports" / "ATLAS_F2219_PRESERVED_OPEN_FRONTIER_CURRENT.json"
    before = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    api = LawSpaceAPI(ROOT)
    out = api.derive_phi_archive_auxiliary_analytic_lemmas()
    import json
    continued = json.loads((ROOT / "reports" / "ATLAS_F2233_CONTINUED_OPEN_FRONTIER_CURRENT.json").read_text(encoding="utf-8"))
    assert out["archived_candidate_count"] == 2160 + continued["candidate_count"]
    assert out["examined_candidate_count"] == 6
    assert out["verified_auxiliary_lemma_count"] >= 1
    assert out["discharged_parent_obligation_count"] == 0
    assert out["original_archive_mutated"] is False
    for item in out["items"]:
        assert item["status"] in {"VERIFIED_AUXILIARY_LEMMA_UNBOUND_TO_PDE", "NO_TYPED_ANALYTIC_TARGET_FOUND"}
        assert not item.get("candidate_promoted_to_theorem", False)
        if "proof_receipt" in item:
            assert item["proof_receipt"]["verified"]
            assert item["parent_obligations_discharged"] == 0
    assert hashlib.sha256(archive_path.read_bytes()).hexdigest() == before
    assert kernel.runtime.formal_mathematical_frontier()["open_proof_obligation_count"] == 11534 + sum(len(c["proof_obligations"]) for c in continued["candidates"])
    with pytest.raises(KeyError):
        api.derive_phi_archive_auxiliary_analytic_lemmas(candidate_ids=["MATH-NOT-IN-ARCHIVE"])


def test_f2224_periodic_pde_galerkin_bridge_exact_and_claim_boundaries():
    """Existing functional-kernel route, not a one-off experimental engine."""
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.mathematical_invention import FunctionalEstimateCalculus
    from source.lawspace.schema import digest_payload
    api = LawSpaceAPI(ROOT)
    for d, expected_q in ((2, '2'), (3, '4/3')):
        for force in ('NONE', 'L2_TIME_V_DUAL'):
            spec = {'kind': 'PERIODIC_NAVIER_STOKES_WEAK_GALERKIN',
                    'dimension': d, 'viscosity': '3/2', 'boundary': 'PERIODIC', 'forcing': force}
            result = api.analyze_phi_functional_estimate(spec)
            assert result['status'] == 'EXACT_FOURIER_IDENTITIES_WITH_CLASSICAL_COMPACTNESS_DEPENDENCIES'
            assert result['digest'] == digest_payload({k:v for k,v in result.items() if k != 'digest'})
            assert all(result['spectral_projector_exact_certificate'][key] for key in
                       ('P_squared_equals_P', 'P_transpose_equals_P', 'P_times_k_equals_zero'))
            assert all(result['periodic_integration_by_parts_certificate'][key] for key in
                       ('transport_divergence_polynomial_identity', 'pressure_divergence_polynomial_identity'))
            assert result['uniform_time_derivative_structure']['nonlinear_time_integrability_power'] == expected_q
            assert result['uniform_time_derivative_structure']['exponent_closure_symbolically_verified']
            assert result['energy_bound_independent_of_cutoff_N']
            assert result['closed_archived_parent_obligations'] == 0
            assert not result['theorem_verified'] and not result['external_formal_kernel_executed']
            assert result['symbolic_certificate_verified'] and not result['verified']
            assert result['formal_dependency_graph']['status']=='PROOF_DEPENDENCY_GRAPH_FROZEN'
            assert result['formal_verification']['status']=='FORMAL_PROOF_OBLIGATIONS_REMAIN'
            assert result['formal_verification']['verified_lemma_count']==1
            assert result['unresolved_formal_lemma_count']==6
            assert not result['claim_boundary']['navier_stokes_global_regularity_proved']
            assert any(z['status'] == 'CLASSICAL_COMPACTNESS_THEOREM_USED' for z in result['proof_dependencies'])
    invalid = {'kind':'PERIODIC_NAVIER_STOKES_WEAK_GALERKIN','dimension':3,'viscosity':'1'}
    for change in ({'boundary':'NO_SLIP'}, {'viscosity':'0'}, {'dimension':4}, {'forcing':'UNKNOWN'}):
        assert api.analyze_phi_functional_estimate(dict(invalid, **change))['status'] == 'BLOCKED_INVALID_FUNCTIONAL_PREMISES'
    # Original finite-dimensional energy mechanism is not replaced.
    assert FunctionalEstimateCalculus.derive_exact_galerkin_evolution_energy(dimension=3)['exact_certificate']['symbolic_residual_zero']


def test_f2226_structural_missing_axis_is_necessary_locally_but_not_global_regularization():
    """Exercise the real module and CLI boundary, not a test-owned algorithm."""
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.schema import digest_payload
    api = LawSpaceAPI(ROOT)
    for a in ('1/2', '2', '5'):
        receipt = api.analyze_phi_functional_estimate({
            'kind':'STRUCTURAL_MISSING_AXIS_DISCOVERY', 'dimension':3,
            'amplitude':a, 'boundary':'PERIODIC','forcing':'NONE'})
        assert receipt['status'] == 'EXACT_LOCAL_MISSING_AXIS_IDENTIFIED__GLOBAL_PDE_OPEN'
        assert receipt['digest'] == digest_payload({k:v for k,v in receipt.items() if k != 'digest'})
        assert receipt['fiber_counterexample']['same_known_axes_exact']
        from sympy import Rational
        assert Rational(receipt['fiber_counterexample']['positive_target']) == Rational(a)
        assert Rational(receipt['fiber_counterexample']['negative_target']) == -Rational(a)
        assert receipt['certificate']['spectral_decomposition_polynomial_exact']
        assert receipt['certificate']['critical_local_scaling_zeta_to_lambda_squared']
        assert len(receipt['born_research_local_axes']) == 2
        assert receipt['closed_archived_parent_obligations'] == 0
        assert not receipt['global_3d_regularity_proved'] and not receipt['theorem_verified']
    linked = api.run_autonomous_research({
        'question':'Find structural underdetermination in periodic 3D vortex stretching',
        'commit_resident_state':False,
        'structural_axis_spec':{'kind':'STRUCTURAL_MISSING_AXIS_DISCOVERY',
                                'dimension':3,'amplitude':'2','boundary':'PERIODIC','forcing':'NONE'},
    })
    assert linked['local_axis_identified'] is True
    assert linked['research_cycle']['status'].startswith('AUTONOMOUS_RESEARCH_')
    assert linked['structural_axis_certificate']['fiber_counterexample']['same_known_axes_exact']
    assert linked['research_cycle_digest'] == linked['research_cycle']['digest']
    assert linked['candidate_global_PDE_proved'] is False
    assert linked['permanent_axis_promotion'] is False
    assert linked['digest'] == digest_payload({k:v for k,v in linked.items() if k != 'digest'})
    for kwargs in ({'boundary':'NO_SLIP'}, {'forcing':'L2_TIME_V_DUAL'},
                   {'dimension':2}, {'amplitude':'0'}, {'amplitude':'not-number'}):
        result = api.analyze_phi_functional_estimate({
            'kind':'STRUCTURAL_MISSING_AXIS_DISCOVERY', 'dimension':3,
            'amplitude':'2','boundary':'PERIODIC','forcing':'NONE', **kwargs})
        assert result['status']=='BLOCKED_INVALID_FUNCTIONAL_PREMISES'

    # F22.27: the same native mathematical organ now proves an INTEGRAL,
    # instantaneous dynamic obstruction rather than only local geometry.
    for rho, nu in (('1','1'),('20','1'),('3/2','1/10')):
        dynamic = api.analyze_phi_functional_estimate({
            'kind':'TRIADIC_DYNAMIC_MISSING_AXIS_DISCOVERY', 'dimension':3,
            'amplitude':rho,'viscosity':nu,'boundary':'PERIODIC','forcing':'NONE'})
        assert dynamic['status'] == 'EXACT_GLOBAL_ENSTROPHY_SIGN_NONIDENTIFIABILITY__REGULARITY_OPEN'
        assert dynamic['certificates']['symbolic_zero_mode_convolutions_exact']
        assert dynamic['fiber_witness']['same_quadratic_axes_different_derivative']
        assert not dynamic['result_boundary']['global_3d_navier_stokes_solved']
        assert dynamic['result_boundary']['closed_archived_parent_obligations'] == 0
        assert dynamic['digest'] == digest_payload({k:v for k,v in dynamic.items() if k!='digest'})
    assert dynamic['fiber_witness']['initial_growth_possible_for_amplitude_greater_than_14nu']
    fixed = api.analyze_phi_functional_estimate({'kind':'TRIADIC_DYNAMIC_MISSING_AXIS_DISCOVERY',
        'dimension':3,'amplitude':'20','viscosity':'1','boundary':'PERIODIC','forcing':'NONE'})
    assert fixed['fiber_witness']['shared_quadratic_axes'] == {
        'mean_velocity_norm_sq':'800','mean_enstrophy':'1000',
        'mean_vorticity_gradient_norm_sq':'1400'}
    assert fixed['fiber_witness']['opposite_stretching'] == ['2000','-2000']
    assert fixed['fiber_witness']['half_enstrophy_derivative_at_zero_if_smooth'] == ['600','-3400']
    for change in ({'dimension':2}, {'boundary':'NO_SLIP'}, {'forcing':'L2_TIME_V_DUAL'},
                   {'amplitude':'0'}, {'amplitude':'invalid'}, {'viscosity':'0'}):
        blocked=api.analyze_phi_functional_estimate({
            'kind':'TRIADIC_DYNAMIC_MISSING_AXIS_DISCOVERY', 'dimension':3,
            'amplitude':'1','viscosity':'1','boundary':'PERIODIC','forcing':'NONE',**change})
        assert blocked['status']=='BLOCKED_INVALID_FUNCTIONAL_PREMISES'
    dynamic_link = api.run_autonomous_research({
        'question':'Determine missing triadic phase coordinate in global enstrophy dynamics',
        'commit_resident_state':False,
        'structural_axis_spec':{'kind':'TRIADIC_DYNAMIC_MISSING_AXIS_DISCOVERY',
            'dimension':3,'amplitude':'20','viscosity':'1','boundary':'PERIODIC','forcing':'NONE'}})
    assert dynamic_link['axis_scope']=='GLOBAL_SPATIAL_AVERAGE_INSTANTANEOUS_DYNAMICS'
    assert len(dynamic_link['research_cycle']['open_ended_mathematical_search']['candidates'])>0
    assert dynamic_link['research_cycle_digest']==dynamic_link['research_cycle']['digest']
    assert dynamic_link['structural_axis_certificate']['digest']==fixed['digest']
    assert not dynamic_link['candidate_global_PDE_proved']



def test_f2228_multiscale_triad_network_exact_flux_and_infinite_closure_boundary():
    """A single integration check; all calculations live in the main math kernel."""
    from sympy import Rational
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.schema import digest_payload
    api = LawSpaceAPI(ROOT)
    for scales, weights, gains in (("1","1",["1/4"]),
                                    ("1,4","1,1/2",["1/4","1/8"]),
                                    ("1,4,16","1,1/2,1/4",["1/4","1/8","1/16"])):
        receipt = api.analyze_phi_functional_estimate({
            "kind":"MULTISCALE_FOURIER_TRIAD_NETWORK","dimension":3,
            "viscosity":"1","scales":scales,"shell_amplitudes":weights,
            "boundary":"PERIODIC","forcing":"NONE"})
        assert receipt['status']=='FINITE_NETWORK_IDENTITIES_EXACT__INFINITE_CRITICAL_CLOSURE_OPEN'
        assert receipt['digest']==digest_payload({k:v for k,v in receipt.items() if k!='digest'})
        cert=receipt['finite_fourier_galerkin_certificate']
        assert cert['net_nonlinear_energy_transfer']=='0'
        assert cert['vorticity_rhs_agrees_with_strain_stretching']
        assert cert['laplacian_weighted_transfer_equals_vortex_stretching']
        assert cert['laplacian_weighted_energy_transfer_defect']==cert['mean_vortex_stretching']
        assert [row['high_mode_energy_gain'] for row in cert['cutoff_fluxes']]==gains
        assert all(Rational(row['high_mode_energy_gain']) == -Rational(row['low_mode_energy_gain'])
                   for row in cert['cutoff_fluxes'])
        assert receipt['infinite_network_extension']['bound_not_derived_from_energy_class']
        assert not receipt['claim_boundary']['unconditional_infinite_triadic_stretching_bound_proved']
        assert not receipt['claim_boundary']['global_3d_regularity_proved']
        assert receipt['claim_boundary']['archived_parent_obligations_closed']==0
    for bad in ({'dimension':2},{'viscosity':'0'},{'scales':'1,2','shell_amplitudes':'1,1'},
                {'scales':'1,4','shell_amplitudes':'1'},
                {'scales':'1,4,16,64','shell_amplitudes':'1,1,1,1'},
                {'shell_amplitudes':'invalid,1'}, {'boundary':'NO_SLIP'}):
        assert api.analyze_phi_functional_estimate({
            'kind':'MULTISCALE_FOURIER_TRIAD_NETWORK','dimension':3,
            'viscosity':'1','scales':'1,4','shell_amplitudes':'1,1/2',
            'boundary':'PERIODIC','forcing':'NONE',**bad})['status']=='BLOCKED_INVALID_FUNCTIONAL_PREMISES'


def test_f2229_exact_fourier_commutator_geometry_and_native_research_routing():
    """Single integration check; all Fourier algebra executes in existing core."""
    from sympy import Rational
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.schema import digest_payload
    api = LawSpaceAPI(ROOT)
    for offset, expected in ((-2,"-8"),(-1,"0"),(0,"8")):
        row = api.analyze_phi_functional_estimate({
            "kind":"FOURIER_TRIAD_COMMUTATOR_GEOMETRY",
            "dimension":3,"viscosity":"1",
            "mediator_scale":2,"receiver_scale":8,
            "longitudinal_offset":offset,"amplitudes":"1,1,1",
            "boundary":"PERIODIC","forcing":"NONE"})
        assert row["status"]=="EXACT_FINITE_TRIAD_COMMUTATOR__UNIFORM_CRITICAL_BOUND_OPEN"
        assert row["digest"]==digest_payload({k:v for k,v in row.items() if k!="digest"})
        c=row["exact_fourier_certificate"]
        assert c["total_energy_transfer"]=="0"
        assert c["receiver_transfer"]=="2" and c["donor_transfer"]=="-2"
        assert c["weighted_enstrophy_defect"]==expected
        assert c["vorticity_rhs_equals_weighted_defect"]
        flux=row["dynamic_spectral_flux_reduction"]
        assert flux["arbitrary_four_shell_polynomial_certificate"]
        assert flux["cycle_currents_invisible_to_all_spectral_moments"]
        assert len(flux["moment_balances"]) == 4
        assert all(m["exact_telescoping_verified"] for m in flux["moment_balances"])
        assert flux["moment_balances"][0]["nonlinear_moment_transfer"] == "0"
        assert flux["moment_balances"][1]["nonlinear_moment_transfer"] == expected
        assert flux["moment_balances"][1]["spectral_moment"] == c["mean_enstrophy"]
        assert flux["moment_balances"][1]["viscous_dissipation_moment"] == c["mean_vorticity_gradient_norm_sq"]
        assert flux["moment_balances"][1]["half_instantaneous_moment_derivative_at_zero"] == c["half_enstrophy_derivative_at_zero"]
        assert flux["moment_balances"][2]["nonlinear_moment_transfer"] == { -2:"-1056", -1:"0", 0:"1056"}[offset]
        assert not flux["general_infinite_summability_proved"]
        assert flux["no_uniform_in_time_bound_inferred"]
        assert row["general_fourier_pairwise_mechanism"]["cauchy_schwarz_sum_of_squares_checked"]
        assert not row["claim_boundary"]["global_3d_regularity_proved"]
        assert row["claim_boundary"]["archived_parent_obligations_closed"]==0
    equal_a=api.analyze_phi_functional_estimate({"kind":"FOURIER_TRIAD_COMMUTATOR_GEOMETRY",
        "mediator_scale":2,"receiver_scale":8,"longitudinal_offset":-2})
    equal_b=api.analyze_phi_functional_estimate({"kind":"FOURIER_TRIAD_COMMUTATOR_GEOMETRY",
        "mediator_scale":2,"receiver_scale":8,"longitudinal_offset":0})
    for key in ("mean_velocity_norm_sq","mean_enstrophy","mean_vorticity_gradient_norm_sq"):
        assert equal_a["exact_fourier_certificate"][key]==equal_b["exact_fourier_certificate"][key]
    # F22.31 extends the same *working* calculus; this test contains no
    # physical algorithms. An isospectral exchange has all initial radial
    # fluxes zero but the PDE immediately generates new modes/flux dynamics.
    dynamic=api.analyze_phi_functional_estimate({
        "kind":"FOURIER_FLUX_TIME_DERIVATIVE", "dimension":3,
        "mediator_scale":2,"receiver_scale":8,"longitudinal_offset":-1,
        "viscosity":"1"})
    assert dynamic["status"]=="EXACT_INITIAL_FOURIER_FLUX_ACCELERATION__UNIFORM_BOUND_OPEN"
    evolution=dynamic["dynamic_fourier_flux_acceleration"]
    assert evolution["initial_active_modes"]==8
    assert evolution["generated_nonzero_velocity_modes_at_t_zero"]==16
    assert all(r["initial_flux"]=="0" for r in evolution["cutoff_flux_time_derivatives"])
    assert any(r["instantaneous_quartic_flux_derivative"]!="0" for r in evolution["cutoff_flux_time_derivatives"])
    assert evolution["nonlinear_quartic_enstrophy_transfer_derivative"]=="161"
    assert evolution["viscous_cubic_enstrophy_transfer_derivative"]=="0"
    assert evolution["time_differentiated_telescope_verified"]
    assert evolution["total_instantaneous_transfer_derivative_zero"]
    assert not evolution["global_regularity_proved"]
    assert dynamic["digest"]==digest_payload({k:v for k,v in dynamic.items() if k!="digest"})
    for invalid in ({"mediator_scale":0},{"receiver_scale":0},
                    {"longitudinal_offset":500},{"amplitudes":"1,0,1"},
                    {"dimension":2},{"boundary":"NO_SLIP"}):
        bad=api.analyze_phi_functional_estimate({"kind":"FOURIER_TRIAD_COMMUTATOR_GEOMETRY", **invalid})
        assert bad["status"]=="BLOCKED_INVALID_FUNCTIONAL_PREMISES"


def test_f2233_clean_directed_nse_physical_axis_continuity(tmp_path, monkeypatch):
    """Exact directed physical-axis birth, real portfolio integration and old integrity."""
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.schema import digest_payload
    from source.lawspace.runtime import LawSpaceRuntime
    from source.lawspace.research_cycle import PersistentResearchPortfolioOwner
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "external_state"))
    api = LawSpaceAPI(ROOT)
    portfolio = PersistentResearchPortfolioOwner(LawSpaceRuntime(ROOT))
    question = portfolio.continued_research_question()
    before = portfolio._preserved_archive()
    assert len(before["candidates"]) == 2382
    result = api.run_directed_navier_stokes_research(
        question=question, viscosity="1", research_budget=128, persist=True)
    assert result["status"] == "EXACT_NONIDENTIFIABILITY_FOUND__GLOBAL_PROOF_OPEN"
    assert result["digest"] == digest_payload({k:v for k,v in result.items() if k!="digest"})
    assert result["physical_initial_axes"] and result["new_derived_axes"]
    assert result["research_steps_with_new_evidence"] == 5
    assert set(result["frontier_selected_from_proof_dependencies"]) == {
        "NONCIRCULAR_PHASE_TIME_CONTROL", "INFINITE_RESONANCE_LIMIT"}
    witness = result["analytic_evidence"]["witness_pair"]
    assert witness["stretching_plus"] == "3375/4"
    assert witness["stretching_minus"] == "-3375/4"
    assert witness["enstrophy_half_derivatives"] == ["225/4", "-6525/4"]
    assert result["generated_candidate"]["claim_boundary"]["theorem_proved"] is False
    assert result["persistent_external_memory"]["imported_candidate_count"] == 1
    repeat = api.run_directed_navier_stokes_research(
        question=question, viscosity="1", research_budget=128, persist=True)
    assert repeat["persistent_external_memory"]["imported_candidate_count"] == 0
    assert len(portfolio._preserved_archive()["candidates"]) == 2382
    assert len(portfolio.mathematical_candidates_for_question(question)) >= 223


def test_sc17_convergence_dovetail_preserves_revisits_under_expanding_frontier(tmp_path):
    """Selection fairness must survive more new candidates per epoch than slots.

    This is a scheduling theorem test, not a theorem that the observations
    distinguish models or that the candidate space is universally complete.
    """
    from source.lawspace.research_cycle import PersistentResearchPortfolioOwner
    owner = PersistentResearchPortfolioOwner(LawSpaceRuntime(ROOT))
    owner.path = tmp_path / "external_portfolio.json"
    identifiers = ["BASE"]
    for epoch in range(20):
        identifiers.extend(f"NEW{epoch:02d}-{j}" for j in range(6))
        result = owner.plan(
            question="unbounded candidate growth fairness",
            eligible_candidates=[{"candidate_id": cid, "rank": rank} for rank, cid in enumerate(identifiers)],
            ranked_candidate_ids=identifiers,
            active_budget=5,
            persist=True,
        )
        assert result["active_candidate_count"] == 5
        assert result["dovetail_is_evidence_or_convergence_guarantee"] is False
        assert result["dovetail_candidate_id"] in result["active_candidate_ids"]
    entries = owner.load()["entries"]
    assert len(entries) == 121
    assert entries["NEW00-0"]["selection_count"] >= 4
    assert entries["NEW00-0"]["last_selected_epoch"] > 2
    assert all(cid in entries for cid in identifiers)  # no candidate forgotten
    assert any(entries[cid]["selection_count"] == 0 for cid in identifiers)  # limited resources


def test_sc17_convergence_identifiability_requires_full_rank_excitation():
    """Perfect heldout predictions cannot replace Gram-rank identifiability."""
    from source.lawspace.research_cycle import AdaptiveHypothesisSynthesisOwner
    synth = AdaptiveHypothesisSynthesisOwner()
    dims = {"x": (0, 0, 0, 0, 0, 0, 0), "y": (0, 0, 0, 0, 0, 0, 0)}

    def observations(xs):
        return [{"record_id": f"R{i}", "study_id": f"S{i}",
                 "values": {"x": float(x), "y": 1.3 + 2*x + 0.75*x*x}}
                for i, x in enumerate(xs)]

    rich = synth.synthesize(observations=observations([i / 4 for i in range(-12, 12)]),
                             predictor_variables=["x"], target_variable="y",
                             variable_dimensions=dims, complexity_level=2)
    exact = next(c for c in rich["candidates"] if c["expression"] == "c0 + c1*x + c2*x^2")
    assert exact["identifiable_on_train"]
    assert exact["design_rank"] == 3
    assert max(abs(a-b) for a,b in zip(exact["parameters"], (1.3, 2.0, 0.75))) < 1e-10

    flat = synth.synthesize(observations=observations([2.0]*24),
                             predictor_variables=["x"], target_variable="y",
                             variable_dimensions=dims, complexity_level=2)
    assert all(not c["identifiable_on_train"] for c in flat["candidates"])
    assert min(c["holdout_nrmse"] for c in flat["candidates"]) < 1e-10


# C11: the C9 -> SC1 transition uses the SAME authoritative research owner.
def _c11_typed_transition_input():
    chart = {
        'pp':{'u':'P','v':'P'}, 'pn':{'u':'P','v':'N'},
        'np':{'u':'N','v':'P'}, 'nn':{'u':'N','v':'N'},
    }
    return {
        'coordinates':['x','y','z'],
        'evolution':{'x':'z','y':'-x','z':'-z'},
        'observables':{'u':'x','v':'y'},
        'outcome_chart':chart,
        'known_protocols':[
            {'protocol_id':'u-P','observable_id':'u','category':'P',
             'event_outcomes':['pp','pn'],'probability':'1/2'},
            {'protocol_id':'v-P','observable_id':'v','category':'P',
             'event_outcomes':['pp','np'],'probability':'1/2'},
        ],
        'reference_distribution':{name:'1/4' for name in chart},
        'source_contract':{'provenance_id':'SYNTHETIC-C11-TEST',
                           'data_status':'SYNTHETIC'},
    }


def test_c11_c9_sc1_typified_cycle_exact_closure_without_duplicate_solver():
    api = LawSpaceAPI(ROOT)
    inp = _c11_typed_transition_input()
    assert 'run_phi_unknown_law_transition' in api.MUTATION_TOOLS
    output = api.run_phi_unknown_law_transition(**inp)
    assert output['operational_extension_fiber']['unobserved_fiber_dimension'] == 1
    assert output['original_closure']['status']=='PROVED_NOT_AUTONOMOUSLY_CLOSED'
    assert output['born_axis']['exact_expression']=='z'
    assert output['augmented_closure']['status']=='PROVED_EXACT_POLYNOMIAL_CLOSURE'
    assert output['proof_obligations']['augmented_polynomial_closure_proved']
    assert output['claim_boundary']['scientific_promotion'] is False
    assert output['typed_bridge']['operational_to_dynamics_implication'] is False
    assert output['digest']==digest_payload({k:v for k,v in output.items() if k!='digest'})


def test_c11_unresolved_and_invalid_bindings_remain_open():
    import pytest
    api = LawSpaceAPI(ROOT)
    inp = _c11_typed_transition_input()
    inp['coordinates']=['x','y','z','w']
    inp['evolution']={'x':'z','y':'-x','z':'w','w':'w'}
    output = api.run_phi_unknown_law_transition(**inp)
    assert output['status']=='OPEN_MORE_REPRESENTATION_RESEARCH_REQUIRED'
    assert output['augmented_closure']['status'] != 'PROVED_EXACT_POLYNOMIAL_CLOSURE'
    assert output['born_axis']['status']=='RESEARCH_LOCAL_UNPROMOTED'
    inp=_c11_typed_transition_input()
    inp['known_protocols'][0]['event_outcomes']=['pp','np']
    with pytest.raises(ValueError, match='do not match'):
        api.run_phi_unknown_law_transition(**inp)
    inp=_c11_typed_transition_input()
    inp['source_contract']['data_status']='EXTERNALLY_ATTESTED'
    with pytest.raises(ValueError, match='data_status'):
        api.run_phi_unknown_law_transition(**inp)


def test_c11_persistence_keeps_existing_knowledge_and_is_idempotent(tmp_path, monkeypatch):
    import shutil
    from source.ai.knowledge_evolution import _load_state
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path/'external_state'))
    api=LawSpaceAPI(ROOT)
    dest=api.runtime.external_state_path('universal_knowledge_state')
    dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(ROOT/'data/knowledge/knowledge_evolution_state.json',dest)
    before=_load_state(dest)
    first=api.run_phi_unknown_law_transition(**_c11_typed_transition_input(),persist=True)
    after=_load_state(dest)
    assert first['knowledge_commit']['status']=='RESEARCH_ORGAN_EXPERIENCE_COMMITTED'
    assert len(after['research_organ_experiences'])==len(before.get('research_organ_experiences',()))+1
    assert all(after[k]==before[k] for k in before if k not in ('digest','research_organ_experiences'))
    second=api.run_phi_unknown_law_transition(**_c11_typed_transition_input(),persist=True)
    assert second['knowledge_commit']['status']=='RESEARCH_ORGAN_EXPERIENCE_ALREADY_RECORDED'
    assert _load_state(dest)['digest']==after['digest']

# C12: full generator is withheld: the owner receives exact rational measured jets.
def _c12_exact_jets():
    from itertools import product
    def measured(x, y, z):
        return {'state': {'x': str(x), 'y': str(y), 'z': str(z)},
                'velocity': {'x': str(z), 'y': str(-x), 'z': str(x*x-z)}}
    return [measured(*point) for point in product((-1, 0, 1), repeat=3)]


def _c12_input():
    rows = _c12_exact_jets()
    return {'coordinates': ['x', 'y', 'z'], 'jet_observations': rows[:-4],
            'validation_jets': rows[-4:], 'observables': {'u': 'x', 'v': 'y'},
            'polynomial_degree': 2,
            'source_contract': {'data_status': 'SYNTHETIC',
                                'provenance_id': 'C12-EXACT-JET-QUALIFICATION'}}


def test_c12_observation_only_polynomial_generator_and_c11_exact_closure():
    api = LawSpaceAPI(ROOT)
    args = _c12_input()
    assert 'evolution' not in args
    assert 'run_phi_observation_inferred_generator_transition' in api.MUTATION_TOOLS
    result = api.run_phi_observation_inferred_generator_transition(**args)
    assert result['status'] == 'EXACT_GENERATOR_RECOVERED_AND_C11_EXECUTED'
    assert result['design_rank'] == result['design_columns'] == 10
    assert result['inferred_evolution'] == {'x':'z','y':'-x','z':'x**2 - z'}
    assert result['identifiability_certificate']['exact_validation_residual_zero']
    downstream = result['downstream_unified_cycle']
    assert downstream['operational_extension_fiber']['unobserved_fiber_dimension'] == 1
    assert downstream['original_closure']['status'] == 'PROVED_NOT_AUTONOMOUSLY_CLOSED'
    assert downstream['born_axis']['exact_expression'] == 'z'
    assert downstream['augmented_closure']['status'] == 'PROVED_EXACT_POLYNOMIAL_CLOSURE'
    assert result['digest'] == digest_payload({k:v for k,v in result.items() if k!='digest'})


def test_c12_rank_deficiency_and_contradiction_do_not_claim_identification():
    api=LawSpaceAPI(ROOT)
    args = _c12_input()
    args['jet_observations'] = [_c12_exact_jets()[0]] * 12
    result=api.run_phi_observation_inferred_generator_transition(**args)
    assert result['status'] == 'OPEN_GENERATOR_NOT_IDENTIFIABLE'
    assert result['nullspace_basis'] and result['downstream_unified_cycle'] is None
    bad = _c12_input()
    bad['jet_observations'][1]['velocity']['x'] = '999'
    result=api.run_phi_observation_inferred_generator_transition(**bad)
    assert result['status']=='REJECTED_INCONSISTENT_EXACT_JETS'
    assert result['downstream_unified_cycle'] is None


def test_c12_holdout_falsification_and_missing_measurement_contract():
    import pytest
    api=LawSpaceAPI(ROOT)
    args=_c12_input()
    args['validation_jets'][0]['velocity']['z']='300'
    result=api.run_phi_observation_inferred_generator_transition(**args)
    assert result['status'] == 'REJECTED_HOLDOUT_JET_FALSIFICATION'
    assert result['downstream_unified_cycle'] is None
    args=_c12_input()
    del args['jet_observations'][0]['velocity']['z']
    with pytest.raises(ValueError, match='bind every'):
        api.run_phi_observation_inferred_generator_transition(**args)


def test_c13_typed_open_law_inverse_fiber_and_sealed_reveal(tmp_path):
    """A law family is retained, not replaced by the solver's chosen witness."""
    from source.lawspace.api import LawSpaceAPI
    api = LawSpaceAPI(tmp_path)
    axes = [
        {'axis_id': 'a', 'kind':'real','origin':'observed','meaning':'readout A'},
        {'axis_id': 'b', 'kind':'real','origin':'observed','meaning':'readout B'},
        {'axis_id': 'latent_axis', 'kind':'real','origin':'proposed','meaning':'unresolved physical status'},
    ]
    evidence = {'provenance_id':'c13-unit-synthetic', 'data_status':'SYNTHETIC'}
    constraints = [{'constraint_id':'partial', 'coefficients':{'a':'1','b':'1'},'value':'1'}]
    root = api.run_phi_typed_open_law_reverse_cycle(
        axis_definitions=axes, constraints=constraints, source_contract=evidence)
    fiber = root['open_law_fiber']
    assert root['status']=='OPEN_UNKNOWN_LAW_FAMILY'
    assert fiber['free_dimension']==2
    assert fiber['feasibility_certificate']
    assert 'latent_axis' in fiber['proposed_unknown_axes']
    assert not root['extension_certificate']['physical_axis_discovered']
    selected = fiber['selected_probe']
    assert selected['rank_after_measurement']==2
    refined = api.run_phi_typed_open_law_reverse_cycle(
        axis_definitions=axes,
        constraints=constraints+[{'constraint_id':'measured',
                                  'coefficients':selected['coefficients'], 'value':'1/4'}],
        source_contract=evidence, prior_receipt=root,
        revealed_measurement={'protocol_id':selected['protocol_id'],
                              'source_id':'synthetic-holdout-1','prior_digest':root['digest'],
                              'value':'1/4'})
    assert refined['open_law_fiber']['free_dimension']==1
    assert refined['extension_certificate']['uncertainty_reduced']
    assert refined['revealed_measurement_binding']['measurement_attested_independently'] is False
    # A new potential axis leaves the previously known equations untouched.
    extended = api.run_phi_typed_open_law_reverse_cycle(
        axis_definitions=axes+[{'axis_id':'future','kind':'real',
                                  'origin':'proposed','meaning':'not yet measurable'}],
        constraints=constraints, source_contract=evidence, prior_receipt=root)
    assert extended['open_law_fiber']['free_dimension']==3
    assert extended['input']['constraints'][:len(root['input']['constraints'])] == root['input']['constraints']


def test_c13_open_law_rejects_inconsistent_and_unverified_witness(tmp_path):
    import pytest
    from source.lawspace.api import LawSpaceAPI
    api=LawSpaceAPI(tmp_path)
    axes=[{'axis_id':'z','kind':'nonnegative','origin':'proposed','meaning':'unknown'}]
    src={'provenance_id':'unit','data_status':'SYNTHETIC'}
    open_family=api.run_phi_typed_open_law_reverse_cycle(
        axis_definitions=axes, constraints=[], source_contract=src)
    assert open_family['status']=='OPEN_FEASIBILITY_UNATTESTED'
    inconsistent=api.run_phi_typed_open_law_reverse_cycle(
        axis_definitions=axes, source_contract=src,
        constraints=[{'constraint_id':'c1','coefficients':{'z':'1'},'value':'1'},
                     {'constraint_id':'c2','coefficients':{'z':'1'},'value':'2'}])
    assert inconsistent['status']=='INCONSISTENT_CONSTRAINTS'
    assert not inconsistent['proof_obligations']['finite_affine_slice_certified']
    with pytest.raises(ValueError,match='violates'):
        api.run_phi_typed_open_law_reverse_cycle(
            axis_definitions=axes, constraints=[], source_contract=src,
            reference_witness={'z':'-1'})
    bound=api.run_phi_typed_open_law_reverse_cycle(
        axis_definitions=axes, constraints=[{'constraint_id':'old',
            'coefficients':{'z':'1'},'value':'1'}], source_contract=src,
        reference_witness={'z':'1'})
    with pytest.raises(ValueError,match='rewrite'):
        api.run_phi_typed_open_law_reverse_cycle(
            axis_definitions=axes, constraints=[{'constraint_id':'changed',
            'coefficients':{'z':'1'},'value':'1'}], source_contract=src,
            prior_receipt=bound)
    corrupted={**open_family,'status':'PRETEND_PHYSICAL_LAW'}
    with pytest.raises(ValueError,match='corrupted'):
        api.run_phi_typed_open_law_reverse_cycle(
            axis_definitions=axes+[{'axis_id':'w','kind':'real','origin':'proposed','meaning':'hidden'}],
            constraints=[],source_contract=src,prior_receipt=corrupted)


def test_c13_open_law_api_is_old_organ_runtime_and_no_duplicate_on_persist(tmp_path):
    from source.lawspace.api import LawSpaceAPI as OldAPI
    from source.organs.orchestration.api import LawSpaceAPI as OrganAPI
    assert OldAPI is OrganAPI
    api=OldAPI(tmp_path)
    assert 'run_phi_typed_open_law_reverse_cycle' in api.MUTATION_TOOLS
    axes=[{'axis_id':'z','kind':'real','origin':'proposed','meaning':'open'}]
    src={'provenance_id':'persist-synthetic','data_status':'SYNTHETIC'}
    first=api.run_phi_typed_open_law_reverse_cycle(
        axis_definitions=axes, constraints=[],source_contract=src,persist=True)
    assert first['knowledge_commit']
    second=api.run_phi_typed_open_law_reverse_cycle(
        axis_definitions=axes, constraints=[],source_contract=src,persist=True)
    assert second['digest']==first['digest']
    assert second['knowledge_commit']

# C17: reuse the existing, digest-bound research memory rather than starting
# each sparse-jet inverse problem from an empty hypothesis set.
def test_c17_shared_memory_reuses_prior_on_sparse_jets(tmp_path, monkeypatch):
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path/'history'))
    api = LawSpaceAPI(ROOT)
    old = api.run_phi_observation_inferred_generator_transition(**_c12_input(), persist=True)
    assert old['status'] == 'EXACT_GENERATOR_RECOVERED_AND_C11_EXECUTED'
    small = _c12_input()
    small['jet_observations'] = _c12_exact_jets()[-3:]
    small['validation_jets'] = _c12_exact_jets()[-7:-3]
    small['source_contract'] = {'data_status':'SYNTHETIC','provenance_id':'C17-NEW-CONTEXT'}
    reused = api.run_phi_observation_inferred_generator_transition(**small, persist=True)
    assert reused['status'] == 'MEMORY_PRIOR_TRANSFERRED_SPARSE_JETS_CONSISTENT'
    assert reused['design_rank'] < reused['design_columns']
    assert reused['inferred_evolution'] == old['inferred_evolution']
    assert reused['memory_transfer']['source_receipt_digest'] == old['digest']
    assert reused['proof_obligations']['current_chart_uniquely_identifies_law'] is False
    again = api.run_phi_observation_inferred_generator_transition(**small, persist=True)
    assert again['knowledge_commit']['status'] == 'RESEARCH_ORGAN_EXPERIENCE_ALREADY_RECORDED'
    assert api.get_shared_research_organ_experiences()['count'] == 2


def test_c17_shared_memory_does_not_force_mismatched_law(tmp_path, monkeypatch):
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path/'history'))
    api = LawSpaceAPI(ROOT)
    api.run_phi_observation_inferred_generator_transition(**_c12_input(),persist=True)
    small = _c12_input()
    small['jet_observations'] = [dict(row) for row in _c12_exact_jets()[-3:]]
    small['jet_observations'][0] = {
        **small['jet_observations'][0],
        'velocity':{**small['jet_observations'][0]['velocity'], 'z':'991/17'}}
    small['validation_jets'] = []
    rejected = api.run_phi_observation_inferred_generator_transition(**small)
    assert rejected['status'] == 'OPEN_GENERATOR_NOT_IDENTIFIABLE'
    assert rejected['inferred_evolution'] is None


def test_c17_shared_memory_keeps_competing_priors_open(tmp_path, monkeypatch):
    from fractions import Fraction
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path/'history'))
    api = LawSpaceAPI(ROOT)
    base = _c12_input()
    one = api.run_phi_observation_inferred_generator_transition(**base,persist=True)
    other = dict(base)
    other['source_contract'] = {'data_status':'SYNTHETIC','provenance_id':'C17-ALTERNATIVE-LAW'}
    def shift(row):
        out = {'state':dict(row['state']), 'velocity':dict(row['velocity'])}
        out['velocity']['x'] = str(Fraction(out['velocity']['x']) + Fraction(out['state']['x']))
        return out
    other['jet_observations'] = [shift(r) for r in base['jet_observations']]
    other['validation_jets'] = [shift(r) for r in base['validation_jets']]
    two = api.run_phi_observation_inferred_generator_transition(**other,persist=True)
    assert one['inferred_evolution'] != two['inferred_evolution']
    assert two['status'] == 'EXACT_GENERATOR_RECOVERED_AND_C11_EXECUTED'
    sparse = dict(base)
    sparse['source_contract'] = {'data_status':'SYNTHETIC','provenance_id':'C17-UNRESOLVED-TRANSFER'}
    sparse['jet_observations'] = [r for r in _c12_exact_jets() if r['state']['x'] == '0'][:3]
    sparse['validation_jets'] = []
    result = api.run_phi_observation_inferred_generator_transition(**sparse)
    assert result['status'] == 'OPEN_COMPETING_MEMORY_GENERATORS'
    assert result['distinct_prior_count'] == 2
    assert result['inferred_evolution'] is None


def test_galerkin_critical_residual_stability_retains_c74_routes_and_exposes_no_false_certificate():
    """Native C74/C75 organ, signed cross-check and exact-time Stokes reference."""
    from source.lawspace.api import LawSpaceAPI
    import math
    api = LawSpaceAPI(ROOT)
    receipt = api.analyze_phi_functional_estimate({
        'kind': 'REAL_GALERKIN_SIGNED_SOURCE_TRAJECTORY',
        'dimension': 3, 'viscosity': '1/20',
        'field': 'C48_PHASE_SIGNED', 'cutoff_squared': 4,
        'time_horizon': '1/10', 'time_samples': 9,
        'high_frequency_radius': '1/2', 'low_mediator_radius': '1/2',
        'closure_comparison': True, 'residual_axis_audit': True,
    })
    comparison = receipt['closure_comparison']
    audit = comparison['c74_residual_axis_audit']
    critical = audit['critical_stability']
    assert audit['residual_partition_parseval_residual'] < 1e-16
    assert critical['critical_weighted_parseval_residual'] < 1e-16
    assert critical['critical_error_X_knots'][0] < 1e-25
    assert critical['Hminus_half_residual_L2_squared_gauss8_per_interval'] > 0
    assert critical['W_L1_gauss8_per_interval'] > 0
    for rate, w in zip(critical['signed_linear_rates_sampled'],critical['W_knots']):
        if rate is not None:
            assert rate <= 3*w + 1e-8
    assert critical['quadrature_interval_certified'] is False
    assert critical['bootstrap_condition_certified'] is False
    assert critical['uniform_N_regularization_proved'] is False
    stokes = comparison['stokes_critical_exact_time_reference']
    nu = .05
    T = .1
    def f(rate):
        return -math.expm1(-rate*T)/rate
    # C48 supports six signed radius-1 and two signed radius-sqrt(2) coefficients,
    # each with complex Fourier amplitude 1/2.
    exact_w = 3*math.sqrt(2)*f(nu) + math.sqrt(2)*math.sqrt(1+math.sqrt(2))*f(2*nu)
    assert abs(stokes['integrated_W_finite_sum']-exact_w) < 1e-12
    assert stokes['integrated_R_Hminus_half_squared_finite_sum'] > 0
    from fractions import Fraction
    assert Fraction(stokes['Hminus_half_integral_certified_rational_upper']) == Fraction(19,144)
    assert stokes['integrated_R_Hminus_half_squared_finite_sum'] < float(Fraction(19,144))
    assert stokes['integrated_W_finite_sum'] < float(Fraction(stokes['W_integral_certified_rational_upper']))
    assert stokes['enclosures_with_outward_rounding_verified'] is False
    # Exact rational enclosure is for the explicitly Leray-reconstructed
    # continuous Picard forcing; raw binary ODE knots remain numerical data.
    from fractions import Fraction as _Fraction
    enclosure=audit['continuous_energy_reconciled_rational_certificate']
    assert enclosure['status']=='RIGOROUS_RATIONAL_UPPER_FOR_DEFINED_CONTINUOUS_P70_PATH'
    assert enclosure['rational_solenoidality_and_reality_exact'] is True
    assert enclosure['signed_energy_cancellation_applied'] is True
    assert enclosure['source_derived_from_verified_picard2'] is False
    assert _Fraction(enclosure['R_Hminus_half_L2_squared_rational_upper']) < _Fraction(1,20000)
    assert _Fraction(enclosure['l2_error_P76_rational_upper']) < _Fraction(1,200)
    assert _Fraction(enclosure['critical_bootstrap_M_rational_upper']) > 0
    assert enclosure['critical_bootstrap_P83_proved'] is False
    assert max(row['signed_reconstruction_defect'] for row in
               critical['signed_critical_residual_work_by_channel_knots']) < 1e-18


def test_galerkin_c77_wiener_local_intervals_reuse_exact_c76_path():
    """No new solver: exact C76 rational path, certified cutoff-free convolution bound."""
    from fractions import Fraction as Q
    from source.lawspace.api import LawSpaceAPI
    api = LawSpaceAPI(ROOT)
    for field, cutoff in [('C48_PHASE_SIGNED', 4), ('SINGLE_SPHERE_MIXED_HELICITY', 4)]:
        receipt = api.analyze_phi_functional_estimate({
            'kind': 'REAL_GALERKIN_SIGNED_SOURCE_TRAJECTORY',
            'dimension': 3, 'viscosity': '1/20', 'field': field,
            'cutoff_squared': cutoff, 'time_horizon': '1/10', 'time_samples': 9,
            'high_frequency_radius': '1/2', 'low_mediator_radius': '1/2',
            'closure_comparison': True, 'residual_axis_audit': True,
        })
        audit = receipt['closure_comparison']['c74_residual_axis_audit']
        certificate = audit['continuous_energy_reconciled_rational_certificate']
        assert certificate['status'] == 'RIGOROUS_RATIONAL_UPPER_FOR_DEFINED_CONTINUOUS_P70_PATH'
        assert certificate['modewise_continuous_taylor_rational']
        assert certificate['signed_energy_cancellation_applied']
        assert certificate['rational_solenoidality_and_reality_exact']
        assert certificate['source_derived_from_verified_picard2'] is False
        assert certificate['cutoff_free_inequality_does_not_imply_uniform_trajectory']
        assert certificate['D_cellwise_selected_uses_wiener'] == [True] * 8
        old = certificate['D_cellwise_legacy_rational_upper']
        new = certificate['D_cellwise_wiener_rational_upper']
        active = certificate['D_cellwise_l2_upper']
        assert all(Q(a) < Q(b) and Q(c) == Q(a)
                   for a, b, c in zip(new, old, active))
        for d, components in zip(new, certificate['wiener_cellwise_decomposition']):
            assert Q(d) == sum(Q(components[k]) for k in (
                'endpoint','affine_bilinear_interpolation','displacement_convolution'))
        assert Q(certificate['R_Hminus_half_L2_squared_rational_upper']) < Q(1,10**5)
        assert audit['critical_stability']['uniform_N_regularization_proved'] is False

def test_c85_fixed_initial_data_tail_budget_and_high_high_sublattice():
    """Existing Galerkin owner: high signed source is not replaced by a positive surrogate."""
    from source.lawspace.api import LawSpaceAPI
    from source.organs.mathematics.mathematical_invention import FunctionalEstimateCalculus
    api=LawSpaceAPI(ROOT)
    kw={'kind':'REAL_GALERKIN_SIGNED_SOURCE_TRAJECTORY',
        'dimension':3,'viscosity':'1/1000','cutoff_squared':8,
        'high_frequency_radius':'3/2','low_mediator_radius':'3/2',
        'time_horizon':'1/20','time_samples':9}
    field=FunctionalEstimateCalculus._frozen_dual_geometry_fourier_fields()['C48_PHASE_SIGNED']
    modes=[{'k':[2*x for x in k], 'cos':list(c), 'sin':list(s)}
            for k,c,s in field]
    a=api.analyze_phi_functional_estimate({**kw,'modes':modes})
    o=a['observed_axes'];ch=a['checks']
    assert len(o['Q_high'])==9 and len(o['Y_high'])==9
    assert max(abs(x-y) for x,y in zip(o['Q_high'],o['Q']))<1e-11
    assert max(abs(x-y) for x,y in zip(o['restricted_I'],o['Q']))<1e-11
    assert max(abs(x-y) for x,y in zip(o['X_high'],o['X']))<1e-11
    assert max(abs(x-y) for x,y in zip(o['Y_high'],o['Y']))<1e-11
    assert ch['high_internal_positive_defect_trapezoid']>0
    assert abs(ch['high_critical_ledger_trapezoid_residual'])<5e-6
    assert ch['positive_defect_quadrature_certified'] is False
    assert a['claim_boundary']['uniform_in_N_source_bound'] is False


def test_c85_same_C48_initial_data_different_cutoffs_preserve_PDE_ledgers():
    """Regression: more modes expose birth, not a claimed uniform PDE theorem."""
    from source.lawspace.api import LawSpaceAPI
    api=LawSpaceAPI(ROOT)
    kw={'kind':'REAL_GALERKIN_SIGNED_SOURCE_TRAJECTORY',
        'dimension':3,'viscosity':'1/20','field':'C48_PHASE_SIGNED',
        'high_frequency_radius':'1','low_mediator_radius':'1',
        'time_horizon':'1/10','time_samples':9}
    a=api.analyze_phi_functional_estimate({**kw,'cutoff_squared':4})
    b=api.analyze_phi_functional_estimate({**kw,'cutoff_squared':8})
    assert abs(a['observed_axes']['E'][0]-b['observed_axes']['E'][0])<1e-14
    assert abs(a['observed_axes']['X'][0]-b['observed_axes']['X'][0])<1e-14
    assert len(a['axis_space']['born_fourier_axes'])<len(b['axis_space']['born_fourier_axes'])
    assert b['checks']['critical_defect_positive_trapezoid'] > a['checks']['critical_defect_positive_trapezoid']
    for result in (a,b):
        assert abs(result['checks']['high_critical_ledger_trapezoid_residual'])<1e-5
        assert result['checks']['positive_defect_quadrature_certified'] is False


def test_signed_temporal_certificates_reuse_existing_real_galerkin_operator():
    """C86: strict rational certificates are NOT sampled quadratures."""
    from fractions import Fraction
    from source.lawspace.mathematical_invention import FunctionalEstimateCalculus
    from source.lawspace.api import LawSpaceAPI
    from pathlib import Path
    owner=FunctionalEstimateCalculus
    controls=owner._frozen_dual_geometry_fourier_fields()['C48_PHASE_SIGNED']
    doubled=[{'k':[2*i for i in k], 'cos':list(c), 'sin':list(s)}
             for k,c,s in controls]
    root=Path(__file__).resolve().parents[1]
    api=LawSpaceAPI(root)
    base={'kind':'REAL_GALERKIN_SIGNED_SOURCE_TRAJECTORY',
          'viscosity':'1/1000','modes':doubled,'time_horizon':'1/20',
          'high_frequency_radius':'3/2','low_mediator_radius':'3/2',
          'time_samples':5}
    first=api.analyze_phi_functional_estimate({**base,'cutoff_squared':8})
    second=api.analyze_phi_functional_estimate({**base,'cutoff_squared':12})
    a=first['rigorous_temporal_budget'];b=second['rigorous_temporal_budget']
    assert a['status']=='CERTIFIED_EXACT_FINITE_GALERKIN_BOUNDS_AND_LOCAL_N_UNIFORM'
    assert a['initial_energy_exact']=='2' and a['initial_Hdot3_squared_exact']=='352'
    assert a['N_independent_local_time_horizon_rational']==b['N_independent_local_time_horizon_rational']
    assert a['N_independent_local_positive_defect_upper_rational']==b['N_independent_local_positive_defect_upper_rational']
    assert Fraction(a['N_independent_local_time_horizon_rational'])>0
    assert Fraction(a['N_independent_local_time_horizon_rational']) < Fraction(1,20)
    assert Fraction(a['lower_certificates_Q_minus_theta_nuY']['2']['integrated_positive_lower_rational'])>0
    assert Fraction(a['positive_defect_full_horizon_finite_N_upper_rational'])>=Fraction(0)
    assert float(a['positive_defect_full_horizon_finite_N_upper_decimal']) > first['checks']['critical_defect_positive_trapezoid']
    assert not a['all_horizon_N_independent_bound_proved']


def test_signed_temporal_certificate_fails_closed_on_nonexact_float_solenoidality():
    """Native numerical API survives a float-only divergence-free input."""
    from source.lawspace.mathematical_invention import FunctionalEstimateCalculus
    calc=FunctionalEstimateCalculus()
    result=calc.derive_signed_source_galerkin_trajectory(
        viscosity='1/20',cutoff_squared=3,time_horizon='1/100',time_samples=3,
        modes=[{'k':[1,1,1],'cos':['1/10','1/3','-13/30'],'sin':[0,0,0]}])
    assert result['checks']['integrator_success']
    assert result['rigorous_temporal_budget']['status']=='NOT_CERTIFIED_BINARY64_NOT_EXACTLY_SOLENOIDAL'
    assert not result['rigorous_temporal_budget']['global_NSE_regularity_proved']


def test_c87_exact_polygonal_certificate_reuses_native_real_galerkin():
    """A rational proof enclosure, not an ODE solver or quadrature certificate."""
    from source.lawspace.mathematical_invention import FunctionalEstimateCalculus
    calc=FunctionalEstimateCalculus()
    modes=[{'k':[2,0,0],'cos':[0,1,0],'sin':[0,0,0]},
           {'k':[0,2,0],'cos':[0,0,1],'sin':[0,0,0]},
           {'k':[0,0,2],'cos':[1,0,0],'sin':[0,0,0]},
           {'k':[2,2,0],'cos':[0,0,0],'sin':[0,0,1]}]
    result=calc.derive_signed_source_galerkin_trajectory(
        viscosity='1/1000', cutoff_squared=8,time_horizon='1/20',time_samples=9,
        modes=modes, high_frequency_radius='3/2',low_mediator_radius='3/2',
        continuous_signed_variation_certificate=True)
    cert=result['continuous_signed_variation_certificate']
    assert cert['status'].startswith('RIGOROUS_CONTINUOUS_TIME_FINITE_N')
    assert cert['exact_rational_nonlinearity_at_every_knot']
    assert cert['exact_real_solenoidal_projection']
    assert cert['initial_state_matches_exactly']
    from fractions import Fraction
    for theta,kind in [('1','critical_defect_positive_trapezoid'),
                       ('2','trapezoid_positive_flux_variation')]:
        obs=result['checks'][kind]
        lower=Fraction(cert['signed_gate_budgets'][theta]['lower_rational'])
        upper=Fraction(cert['signed_gate_budgets'][theta]['upper_rational'])
        assert 0<=lower<=upper
        # Diagnostic consistency only, NOT a proof from the ODE integrator.
        assert float(lower)-1e-12<=obs<=float(upper)+1e-12
    assert not cert['independent_of_N'] and not cert['global_regularity_proved']


def test_c87_shear_no_false_positive_variation_and_rejects_changed_initial():
    from source.lawspace.mathematical_invention import FunctionalEstimateCalculus
    calc=FunctionalEstimateCalculus()
    result=calc.derive_signed_source_galerkin_trajectory(
        viscosity='1/20',cutoff_squared=4,time_horizon='1/20',time_samples=9,
        modes=[{'k':[1,0,0],'cos':[0,1,0],'sin':[0,0,0]}],
        continuous_signed_variation_certificate=True)
    cert=result['continuous_signed_variation_certificate']
    assert cert['status'].startswith('RIGOROUS_CONTINUOUS_TIME_FINITE_N')
    assert cert['signed_gate_budgets']['2']['lower_rational']=='0'
    assert abs(result['checks']['trapezoid_positive_flux_variation'])<1e-13
    corrupted=calc.derive_signed_source_galerkin_trajectory(
        viscosity='1/20',cutoff_squared=3,time_horizon='1/100',time_samples=3,
        modes=[{'k':[1,1,1],'cos':['1/10','1/3','-13/30'],'sin':[0,0,0]}],
        continuous_signed_variation_certificate=True)
    assert corrupted['continuous_signed_variation_certificate']['status'].startswith('NOT_CERTIFIED')


def test_c88_signed_bernstein_and_skew_transfer_improve_native_interval_certificate():
    """Full Galerkin operator, exact rational signs and continuous time.

    This regression checks the C87 machine contract and proves that the new
    signed Bernstein+energy-skew enclosure cannot weaken its old certificate.
    """
    from source.lawspace.mathematical_invention import FunctionalEstimateCalculus
    from fractions import Fraction
    calc=FunctionalEstimateCalculus()
    raw=calc._frozen_dual_geometry_fourier_fields()['C48_PHASE_SIGNED']
    modes=[{'k':[2*x for x in k], 'cos':list(c), 'sin':list(d)}
           for k,c,d in raw]
    result=calc.derive_signed_source_galerkin_trajectory(
        viscosity='1/1000',cutoff_squared=8,time_horizon='1/20',time_samples=9,
        modes=modes,high_frequency_radius='3/2',low_mediator_radius='3/2',
        continuous_signed_variation_certificate=True)
    cert=result['continuous_signed_variation_certificate']
    assert cert['schema']=='atlas-c88-native-signed-bernstein-interval-variation/v2'
    assert cert['exact_signed_polynomial_bernstein']
    for theta in ('1','2'):
        z=cert['signed_gate_budgets'][theta]
        p=cert['signed_bernstein_refinement'][theta]
        assert Fraction(p['bernstein_polygonal_upper_rational']) < Fraction(p['old_lipschitz_polygonal_upper_rational'])
        assert Fraction(z['signed_variation_L2_perturbation_allowance_rational']) < Fraction(z['old_global_L2_perturbation_allowance_rational'])
        assert Fraction(z['lower_rational']) <= Fraction(z['upper_rational'])
    assert not cert['independent_of_N']
    assert not cert['P19_S9_proved']
    assert not cert['global_regularity_proved']


def test_c132_open_nse_critical_energy_only_no_go_exact_deep_parameter_space(tmp_path, monkeypatch):
    """C132: constructively falsify energy-only closure, not NSE regularity."""
    import sympy as sp
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.foundation.schema import digest_payload
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path / 'external-state'))
    api=LawSpaceAPI(ROOT)
    for spatial, base in [('7/2', 2), ('4', 3), ('5', 5), ('6', 7)]:
        rec=api.analyze_phi_functional_estimate({
            'kind':'ENERGY_TO_MIXED_NORM','dimension':3,
            'spatial_exponent':spatial,'constructive_no_go':True,
            'spatial_scale_base':base,'shell_depths':[1,2,5,13,34,89]})
        c=rec['c132_constructive_no_go']
        p=sp.Rational(spatial)
        q=sp.Rational(c['critical_time_exponent'])
        assert q == 2/(1-3/p)
        assert all(c['symbolic_certificates'].values())
        assert c['status']=='PROVED_SCALAR_ENERGY_CLASS_NONIMPLICATION_PDE_OPEN'
        assert c['claim_boundary']['smooth_test_fields_are_Navier_Stokes_solutions'] is False
        assert c['claim_boundary']['NS_CI_001_resolved'] is False
        assert rec['theorem_verified'] is False  # no Lean/PDE theorem seal
        assert rec['digest'] == digest_payload({k:v for k,v in rec.items() if k!='digest'})
        for row in c['sampled_deep_shells']:
            N=row['shell_count']
            assert sp.Rational(row['integrated_gradient_energy_multiplier']) == sum(
                sp.Rational(base)**(-j) for j in range(1,N+1))
            assert sp.Rational(row['total_time_window_length']) == sum(
                sp.Rational(base)**(-2*j) for j in range(1,N+1))
            assert sp.Integer(row['integrated_critical_norm_multiplier']) == N
        serrin=api.analyze_phi_functional_estimate({
            'kind':'CONDITIONAL_3D_SERRIN_EXPONENT_CERTIFICATE',
            'dimension':3,'spatial_exponent':spatial})
        assert serrin['temporal_exponent_p']==str(q)
        assert serrin['unconditional_serrin_integrability_proved'] is False
    # Legacy calculations stay byte-equivalent when the new branch is absent.
    legacy=api.analyze_phi_functional_estimate({'kind':'ENERGY_TO_MIXED_NORM',
        'dimension':3,'spatial_exponent':6})
    assert legacy['time_exponent']=='2'
    assert 'c132_constructive_no_go' not in legacy
    for spec in ({'spatial_exponent':3}, {'spatial_exponent':7},
                 {'spatial_exponent':6,'spatial_scale_base':1},
                 {'spatial_exponent':6,'shell_depths':[1,1]}):
        failed=api.analyze_phi_functional_estimate({
            'kind':'ENERGY_TO_MIXED_NORM','dimension':3,
            'constructive_no_go':True,**spec})
        assert failed['status']=='BLOCKED_INVALID_FUNCTIONAL_PREMISES'


def test_open_unknown_law_recursive_axis_continuation(tmp_path, monkeypatch):
    import pytest
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    api=LawSpaceAPI(ROOT)
    inp=_c11_typed_transition_input()
    names=['x','y']+[f'z{i}' for i in range(9)]
    inp['coordinates']=names
    inp['evolution']={**{n:names[i+1] for i,n in enumerate(names[:-1])},names[-1]:'0'}
    # Existing chart is preserved; explicit 130-outcome chart also exceeds the old cap.
    chart={f'out{i}':{'u':'P' if i%2 else 'N','v':'P' if i%4<2 else 'N'} for i in range(132)}
    inp['outcome_chart']=chart
    inp['reference_distribution']=dict.fromkeys(chart,'1/132')
    inp['known_protocols']=[{'protocol_id':k+'-P','observable_id':k,'category':'P',
        'event_outcomes':[n for n,row in chart.items() if row[k]=='P'],'probability':'1/2'} for k in ('u','v')]
    first=api.run_phi_unknown_law_transition(**inp,axis_birth_budget=3)
    assert len(first['axis_frontier']['births'])==3 and first['axis_frontier']['can_continue']
    second=api.run_phi_unknown_law_transition(**inp,axis_birth_budget=6,prior_receipt=first,persist=True)
    assert second['proof_obligations']['augmented_polynomial_closure_proved']
    assert len(second['axis_frontier']['births'])==9 and not second['axis_frontier']['can_continue']
    direct=api.run_phi_unknown_law_transition(**inp,axis_birth_budget=9)
    assert second['digest']==direct['digest']
    with pytest.raises(ValueError,match='prior axis tranche'):
        api.run_phi_unknown_law_transition(**{**inp,'evolution':{**inp['evolution'],'z8':'1'}},axis_birth_budget=6,prior_receipt=first)


def test_open_exact_jet_identifiability_above_old_basis_budget(tmp_path,monkeypatch):
    import math
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    api=LawSpaceAPI(ROOT)
    # A sparse exact observation cannot be silently elevated into a law merely
    # because its typed candidate family is now larger than the historical cap.
    names=[f'x{i}' for i in range(5)]
    args={'coordinates':names,'jet_observations':[{'state':dict.fromkeys(names,'0'),'velocity':dict.fromkeys(names,'0')}],
        'observables':{'u':'x0','v':'x1','w':'x2'},'polynomial_degree':4,
        'source_contract':{'provenance_id':'SYNTHETIC-OPEN-JET-BASIS','data_status':'SYNTHETIC'}}
    out=api.run_phi_observation_inferred_generator_transition(**args)
    assert out['design_columns']==math.comb(9,4)==126
    assert out['status']=='OPEN_GENERATOR_NOT_IDENTIFIABLE' and out['inferred_evolution'] is None


def test_shared_definition_context_is_append_only_and_not_a_proof():
    from source.organs.mathematics.mathematical_invention import (
        AutonomousMathematicalCandidateBirthEngine, SemanticProofObligationCompiler,
        SemanticBindingInventionEngine)
    from source.organs.foundation.schema import digest_payload
    import pytest
    question = "Prove a bounded norm of f(x) on R**3 for every x."
    engine = AutonomousMathematicalCandidateBirthEngine()
    base = engine.search(question=question, epoch_budget=1, axis_birth_budget_per_epoch=4,
                         candidate_budget_per_epoch=5)
    obj = {"symbol":"f", "aliases":["f"], "definition":"given scalar field",
           "domain":"R**3", "codomain":"R", "binding_roles":[
               "NORM_OR_ENERGY_FUNCTIONAL_BINDING", "FUNCTION_SIGNATURE_AND_CODOMAIN_BINDING"],
           "epistemic_status":"EXTERNAL_INPUT_DEFINITION_NOT_PROOF", "source_receipt_digests":["fixture"]}
    obj["digest"] = digest_payload(obj)
    next_search = engine.search(question=question, continuation=base["continuation"],
        epoch_budget=1, axis_birth_budget_per_epoch=4, candidate_budget_per_epoch=5,
        semantic_definition_context=[obj])
    assert next_search["search_epoch_start"] == 1
    assert set(base["continuation"]["axis_address_pool"]) <= set(next_search["continuation"]["axis_address_pool"])
    assert len(next_search["provided_definition_axis_ids"]) == 1
    assert any(set(c["representation_signature"]["research_local_axis_ids"]) & set(next_search["provided_definition_axis_ids"])
               for c in next_search["candidates"])
    candidate = next_search["candidates"][0]
    obligation = {"obligation_id":"O", "semantic_claim":question}
    compiler = SemanticProofObligationCompiler(); inventor = SemanticBindingInventionEngine()
    compiled = compiler.compile(obligation=obligation, candidate=candidate)
    bindings = inventor.synthesize(semantic_compilation=compiled, obligation=obligation, candidate=candidate)
    assert compiled["typed_schema"]["provided_definition_inputs"] == [obj]
    assert not compiled["executable_verification"]
    assert bindings["remaining_unvalidated_bindings"]
    assert any(x["content"].get("provided_definition_inputs") for x in bindings["generated_binding_objects"])
    assert not bindings["claim_boundary"]["generated_binding_is_discharged"]
    changed = dict(obj, definition="unbound alteration")
    with pytest.raises(ValueError, match="integrity mismatch"):
        engine.search(question=question, semantic_definition_context=[changed])


def test_executable_definition_operator_frontier_is_exact_resumable_and_scoped(tmp_path):
    from source.organs.mathematics.mathematical_invention import (
        MathematicalInventionKernel, AutonomousMathematicalCandidateBirthEngine,
        FormalMathematicalVerificationOwner)
    from source.organs.foundation.schema import digest_payload
    import copy
    import pytest
    kernel=MathematicalInventionKernel(tmp_path)
    engine=kernel.proof_discharge
    # Generic control: two exact endomorphisms, not a supplied commutator.
    obj={'symbol':'X_and_Y','exact_operator_model':{
        'representation':'rational_matrix','coordinates':['a','b'],
        'generators':{'X':[[0,1],[0,0]],'Y':[[0,0],[1,0]]},'include_identity':True}}
    obj['digest']=digest_payload(obj)
    first=engine.advance_definition_operator_frontier(definitions=[obj],action_budget=6)
    assert {r['model']['closure'] for r in first['lanes']}=={'lie','associative','jordan'}
    assert all(r['verification']['verified'] for r in first['lanes'])
    second=engine.advance_definition_operator_frontier(definitions=[],previous=first,action_budget=12)
    for a,b in zip(first['lanes'],second['lanes']):
        assert a['lane_id']==b['lane_id']
        c,d=a['certificate'],b['certificate']
        assert c['relations']==d['relations'][:len(c['relations'])]
        assert c['basis']==d['basis'][:len(c['basis'])]
        assert b['verification']['verified']
    assert not second['claim_boundary']['parent_goal_discharged']
    bad=copy.deepcopy(second['lanes'][0]['certificate']);bad['relations'][0]['coordinates'][0]='999'
    bad['digest']=digest_payload({k:v for k,v in bad.items() if k!='digest'})
    assert not FormalMathematicalVerificationOwner.verify_operator_algebra(model=second['lanes'][0]['model'],certificate=bad)['verified']
    tampered=copy.deepcopy(first);tampered['next_index']=999
    with pytest.raises(ValueError,match='integrity mismatch'):
        engine.advance_definition_operator_frontier(definitions=[],previous=tampered,action_budget=1)
    birth=AutonomousMathematicalCandidateBirthEngine();q='Investigate exact composition of endomorphisms.'
    s=birth.search(question=q,epoch_budget=1,axis_birth_budget_per_epoch=4,candidate_budget_per_epoch=5)
    cur=dict(s['continuation']);cur['exact_definition_operator_frontier']=second;cur['digest']=digest_payload({k:v for k,v in cur.items() if k!='digest'})
    resumed=birth.search(question=q,continuation=cur,epoch_budget=1,axis_birth_budget_per_epoch=4,candidate_budget_per_epoch=5)
    assert resumed['continuation']['exact_definition_operator_frontier']==second
    assert resumed['continuation']['next_epoch']==2
    assert not engine.advance_definition_operator_frontier(definitions=[],action_budget=1)


def test_portfolio_streamed_canonical_bytes_and_replay_cache_preserve_integrity(tmp_path):
    """Same journal wire format; reused projection values cannot hide tampering."""
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner as P
    from source.organs.foundation.schema import canonical_json, digest_payload, ScientificResearchEvent
    import copy
    import pytest
    genesis = P._fresh()
    genesis['entries'] = {'α': {'candidate_id':'α','nested':{'value':[None,False,1,-0.0,'мера']}}}
    states = [genesis]
    for i in range(3):
        old = states[-1]
        new = dict(old, epoch=i+1, entries=dict(old['entries']))
        new['entries']['β'] = {'candidate_id':'β','n':i,'tuple':[True,1]}
        states.append(new)
    journal={'schema':P.JOURNAL_SCHEMA,'genesis':genesis,'events':[],'head':None}
    for i,(old,new) in enumerate(zip(states, states[1:]),1):
        event=ScientificResearchEvent(sequence=i,previous_event_digest=journal['head'],
            event_type='RESEARCH_EPOCH_PLANNED',idempotency_key=str(i),request_digest=digest_payload(str(i)),
            delta=P._delta(old,new),result_projection_digest=digest_payload(new)).seal()
        journal['events'].append(event);journal['head']=event['digest']
    full=dict(states[-1],scientific_event_journal=journal)
    assert b''.join(P._canonical_chunks(full))==canonical_json(full).encode('utf-8')
    assert P._stream_digest(full)==digest_payload(full)
    from source.organs.foundation.schema import (load_json_bounded, stream_digest_payload, normalize_canonical_wire)
    from fractions import Fraction
    import json
    typed = {'journal':full,'exact':(Fraction(1,7), 2**200, 'мера😀', -0.0, 1e-120)}
    wire = canonical_json(typed)
    assert stream_digest_payload(typed) == digest_payload(typed)
    assert canonical_json(normalize_canonical_wire(typed)) == wire
    path=tmp_path/'wire.json'
    path.write_text(wire+'\n',encoding='utf-8')
    for chunk in (1, 7, 97, 1024):
        assert load_json_bounded(path,chunk_chars=chunk)==json.loads(wire)
    for invalid in ('[1,]', '{"x":1,}', '1e', '"abc" false'):
        path.write_text(invalid,encoding='utf-8')
        with pytest.raises(json.JSONDecodeError):
            load_json_bounded(path,chunk_chars=2)
    assert P._replay(journal)==states[-1]
    from types import SimpleNamespace
    owner=P(SimpleNamespace(external_state_path=lambda *a:path))
    sealed=dict(full,digest=digest_payload(full))
    path.write_text(canonical_json(sealed),encoding='utf-8')
    shared=owner._load_verified_shared_journal()
    assert canonical_json(shared)==canonical_json(sealed)
    assert shared['entries']['α'] is shared['scientific_event_journal']['genesis']['entries']['α']
    assert shared['entries']['β'] is shared['scientific_event_journal']['events'][-1]['delta']['entries']['updates']['β']
    assert owner.verify_replay()['replay_verified']
    # Python equality is not sufficient for wire equivalence.
    a={'v':[1,-0.0,True]}; b={'v':[True,0.0,1]}
    assert canonical_json(P._share_equal_wire_subtrees(a,b))==canonical_json(a)
    # Public load must NOT alias projection and mutable historical entries.
    public=owner.load()
    assert public['entries']['α'] is not public['scientific_event_journal']['genesis']['entries']['α']
    broken=copy.deepcopy(journal)
    broken['events'][-1]['delta']['entries']['updates']['β']['n']=999
    broken['events'][-1]['digest']=digest_payload({k:v for k,v in broken['events'][-1].items() if k!='digest'})
    broken['head']=broken['events'][-1]['digest']
    with pytest.raises(ValueError,match='transition replay mismatch'):
        P._replay(broken)


def test_closed_autonomous_definition_catalog_bridge_is_exact_and_scope_safe(tmp_path):
    from types import SimpleNamespace
    from source.organs.research.research_cycle import ScientificResearchCycleOwner
    from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel, FormalMathematicalVerificationOwner as V, TypedObservableEvolutionCalculus as T
    from source.organs.foundation.schema import digest_payload
    import copy
    import pytest
    engine=MathematicalInventionKernel(tmp_path).proof_discharge
    obj={'symbol':'X_and_Y','exact_operator_model':{'representation':'rational_matrix','coordinates':['a','b'],
        'generators':{'X':[[0,1],[0,0]],'Y':[[0,0],[1,0]]},'include_identity':True}}
    obj['digest']=digest_payload(obj)
    owner=SimpleNamespace(runtime=SimpleNamespace(root=tmp_path))
    publish=lambda f: ScientificResearchCycleOwner._closed_definition_operator_candidates(owner,question='Uniform physical scope not proved',frontier=f)
    prefix=engine.advance_definition_operator_frontier(definitions=[obj],action_budget=1)
    assert publish(prefix)==[]
    closed=engine.advance_definition_operator_frontier(definitions=[],previous=prefix,action_budget=100)
    sources=publish(closed); assert len(sources)==3 and sources==publish(closed)
    for src in sources:
        assert src['formal_verification']['verified'] and not src['claim_boundary']['parent_goal_discharged']
        assert src['proof_obligations'][0]['status']=='UNRESOLVED'
        assert V.verify_operator_algebra(model=src['operator_model'],certificate=src['exact_operator_algebra'])['verified']
        assert T.operator_structure_carrier(src['exact_operator_algebra'])['generators']
    bad=copy.deepcopy(closed); bad['lanes'][0]['certificate']['relations'][0]['coordinates'][0]='999'
    bad['lanes'][0]['certificate']['digest']=digest_payload({k:v for k,v in bad['lanes'][0]['certificate'].items() if k!='digest'})
    bad['digest']=digest_payload({k:v for k,v in bad.items() if k!='digest'})
    with pytest.raises(ArithmeticError,match='proof replay failed'): publish(bad)


def test_published_autonomous_closure_replays_through_existing_catalog(tmp_path, monkeypatch):
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import ScientificResearchCycleOwner, PersistentResearchPortfolioOwner
    from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel, TypedObservableEvolutionCalculus as T
    from source.organs.foundation.schema import digest_payload
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    root=Path(__file__).resolve().parents[1];api=LawSpaceAPI(root);owner=ScientificResearchCycleOwner(api.runtime)
    obj={'symbol':'X_and_Y','exact_operator_model':{'representation':'rational_matrix','coordinates':['a','b'],
        'generators':{'X':[[0,1],[0,0]],'Y':[[0,0],[1,0]]},'include_identity':True}};obj['digest']=digest_payload(obj)
    f=MathematicalInventionKernel(root).proof_discharge.advance_definition_operator_frontier(definitions=[obj],action_budget=100)
    q='Autonomous closure transport control';sources=owner._closed_definition_operator_candidates(question=q,frontier=f)
    assert len(sources)==3
    port=PersistentResearchPortfolioOwner(api.runtime);port.import_mathematical_candidate_objects(candidates=sources,persist=True)
    src=next(x for x in sources if x['operator_model']['closure']=='lie')
    replay=api.run_universal_dynamics_research(question=q,specification={'kind':'exact_operator_algebra','operator_model':src['operator_model']},research_budget=1,persist=False)
    assert replay['status']=='EXACT_OPERATOR_ALGEBRA_ALREADY_CLOSED' and replay['generated_candidate']==src
    assert replay['persistent_external_memory']['status']=='READ_ONLY_VERIFIED_AUTONOMOUS_CLOSURE_REPLAY'
    model={'representation':'rational_matrix','coordinates':['structure_axis_'+str(i) for i in range(len(src['exact_operator_algebra']['basis']))],
           'closure':'lie','generators':{}}
    refs=[{'candidate_id':src['candidate_id'],'kind':'operator_structure_action','index':i,'generator_name':'structure_'+str(i)} for i in range(len(src['exact_operator_algebra']['basis']))]
    rec=api.run_universal_dynamics_research(question=q,specification={'kind':'exact_operator_algebra','operator_model':model,'operator_sources':refs},research_budget=64,persist=False)
    assert rec['generated_candidate']['formal_verification']['verified']
    assert rec['generated_candidate']['operator_model']['generators']==T.operator_structure_carrier(src['exact_operator_algebra'])['generators']
    assert port.verify_replay()['replay_verified']


def test_unified_definition_projection_preserves_distinct_carriers_and_open_transfer():
    from source.organs.research.candidates import CandidateGenerationPipeline as P
    from source.organs.mathematics.mathematical_invention import AutonomousMathematicalCandidateBirthEngine as E
    from source.organs.foundation.schema import digest_payload
    import pytest
    def obj(domain, n):
        row={'symbol':'A','aliases':['A'],'definition':'supplied operator on '+domain,
             'domain':domain,'codomain':domain,'binding_roles':['OPERATOR_SYMBOL_SEMANTICS_BINDING'],
             'epistemic_status':'EXTERNAL_INPUT_DEFINITION_NOT_PROOF','source_receipt_digests':[domain],
             'exact_operator_model':{'representation':'rational_matrix','coordinates':['x'+str(i) for i in range(n)],
                'generators':{'A':[[int(i==j) for j in range(n)] for i in range(n)]}}}
        row['digest']=digest_payload(row); return row
    q='Investigate an unknown relation between typed carriers A.'; qd=digest_payload(q)
    a,b=obj('domain-a',2),obj('domain-b',3)
    local,foreign=P.shared_definition_projection([(qd,a),('other',b)],question_digest=qd,include_shared=True)
    assert local==(a,) and foreign==(b,)
    assert P.shared_definition_projection([(qd,a),('other',b)],question_digest=qd)==((a,),())
    with pytest.raises(ValueError,match='digest mismatch'):
        P.shared_definition_projection([(qd,dict(a,domain='tampered'))],question_digest=qd)
    engine=E(); old=engine.search(question=q,epoch_budget=1,axis_birth_budget_per_epoch=8,candidate_budget_per_epoch=5)
    result=engine.search(question=q,continuation=old['continuation'],epoch_budget=1,
        axis_birth_budget_per_epoch=8,candidate_budget_per_epoch=5,semantic_definition_context=local+foreign,
        semantic_binding_definition_digests=[a['digest']])
    assert result['continuation']['next_epoch']==2
    assert set(old['continuation']['axis_address_pool'])<=set(result['continuation']['axis_address_pool'])
    assert result['provided_definition_input_count']==2
    for c in result['candidates']:
        assert c['semantic_context']['provided_definition_context']==[a]
    obligations=[o for c in result['candidates'] for o in c['proof_obligations']
        if o['kind']=='DERIVE_OR_REFUTE_TYPED_INTERSPACE_CONNECTOR']
    assert obligations and all(o['status']=='UNRESOLVED' for o in obligations)
    assert any({x['definition_digest'] for x in o['participating_definitions']}=={a['digest'],b['digest']} for o in obligations)
    assert not result['claim_boundary']['generated_candidate_is_proof']


def test_typed_interspace_connector_exact_execution_residue_and_negative_control(tmp_path):
    from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel
    from source.organs.foundation.schema import digest_payload
    import pytest
    k=MathematicalInventionKernel(tmp_path)
    def obj(symbol, matrix):
        a={'symbol':symbol,'definition':'declared exact carrier','domain':'Q^2','codomain':'Q^2',
           'binding_roles':['TEST'], 'exact_operator_model':{'representation':'rational_matrix',
            'coordinates':['a','b'],'generators':{'X':matrix},'closure':'lie'}}
        return {**a,'digest':digest_payload(a)}
    a,b,c=obj('a',[[1,0],[0,2]]),obj('b',[[2,0],[0,1]]),obj('c',[[3,0],[0,4]])
    def task(left,right):
        registry={x['symbol']:{'definition_input':x} for x in (left,right)}
        refs=[{'axis_id':x['symbol'],'definition_digest':x['digest'],'model_digest':digest_payload(x['exact_operator_model']),
               'domain':x['domain'],'codomain':x['codomain']} for x in (left,right)]
        ob={'obligation_id':'OB','status':'UNRESOLVED','kind':'DERIVE_OR_REFUTE_TYPED_INTERSPACE_CONNECTOR','participating_definitions':refs}
        return registry,ob
    for other,rank in ((b,2),(c,0)):
        reg,ob=task(a,other)
        d=k.proof_discharge.discharge(candidates=[{'candidate_id':'TEST','proof_obligations':[ob]}],definition_registry=reg,execution_budget=1)
        r=d['results'][0];assert r['receipt']['kernel_dimension']==rank
        assert r['formal_verification']['verified'] and not r['discharged'] and not r['branch_refuted']
        seed=d['unresolved_obligation_seeds'][0]
        assert seed['participating_definitions']==ob['participating_definitions'] and seed['attempt_count']==1
        next_d=k.proof_discharge.discharge(candidates=[{'candidate_id':'TEST','proof_obligations':[seed]}],definition_registry=reg,execution_budget=1)
        assert next_d['results'][0]['receipt']['trial_index']==1
        bad={**r['receipt'],'kernel_dimension':99}
        assert not k.formal.verify_typed_operator_connector_trial(definitions=[a,other],certificate=bad)['verified']
        broken={**ob,'participating_definitions':[dict(ob['participating_definitions'][0],domain='forged'),ob['participating_definitions'][1]]}
        with pytest.raises(ValueError,match='reference mismatch'):
            k.proof_discharge.discharge(candidates=[{'candidate_id':'TEST','proof_obligations':[broken]}],definition_registry=reg,execution_budget=1)


def test_open_connector_arity_domains_and_exact_differential_pullback():
    """One qualification of the new classes, not a catalogue of fitted maps."""
    from source.organs.mathematics.mathematical_invention import MorphismDiscoveryOwner as M, FormalMathematicalVerificationOwner as V
    from source.organs.foundation.schema import digest_payload
    owner=M()
    def matrix(name,value,prime=None):
        return {'exact_operator_model':{'representation':'finite_field_matrix' if prime else 'rational_matrix',
            'coordinates':[name],'generators':{'D':[[value]]},'closure':'lie',
            **({'coefficient_domain':{'kind':'prime_field','modulus':prime}} if prime else {})}}
    def deriv(name,value):
        return {'exact_operator_model':{'representation':'polynomial_derivation','coordinates':[name],
            'generators':{'D':{name:value}},'closure':'lie'}}
    def diff(name,order):
        return {'exact_operator_model':{'representation':'polynomial_differential_operator','coordinates':[name],
            'generators':{'D':[{'derivative':[order],'coefficient':'1'}]},'closure':'lie'}}
    for prime in (None,5):
        definitions=[matrix('x',1,prime),matrix('y',2,prime)]
        models={digest_payload(d['exact_operator_model']):d['exact_operator_model'] for d in definitions}
        # The diagonal reaches higher arity even when lower arities have
        # many tuples. Test both nonzero and zero spaces with exact replay.
        seen=set(); nonzero_bilinear=False
        for i in range(150):
            slots,target,degree,shell=owner._connector_trial_address(models,i)
            if len(slots) not in seen or (len(slots)==2 and not nonzero_bilinear):
                c=owner.research_tensor_operator_connector(definitions=definitions,trial_index=i)
                assert V.verify_typed_operator_connector_trial(definitions=definitions,certificate=c)['verified']
                seen.add(c['arity']); nonzero_bilinear|=c['arity']==2 and bool(c['kernel_dimension'])
            if max(seen)>=6 and nonzero_bilinear: break
        assert max(seen)>=6 and nonzero_bilinear
    # Mixed coefficient domains are not silently identified.
    mixed=owner.research_tensor_operator_connector(definitions=[matrix('x',1),matrix('y',2,5)])
    assert mixed['status']=='OPEN_COEFFICIENT_DOMAIN_ADAPTER_REQUIRED'
    # Nonlinear first-order actions: exact formal-series obstruction and
    # exact rational witness enumeration, with no invariant truncation.
    ds=[deriv('x','x'),deriv('y','y**2')]
    results=[owner.research_polynomial_connector(definitions=ds,trial_index=i,address_index=i,origin_preserving=True) for i in range(4)]
    assert any(c['status']=='EXACT_POINTED_FORMAL_SERIES_OBSTRUCTION' and V.verify_typed_operator_connector_trial(definitions=ds,certificate=c)['verified'] for c in results)
    ds=[deriv('x','x**2'),deriv('y','y**2')]
    c=owner.research_polynomial_connector(definitions=ds,trial_index=2,address_index=2,origin_preserving=True)
    assert c['status']=='EXACT_POLYNOMIAL_CONNECTOR_WITNESS' and c['witness_map']==['s0']
    assert V.verify_typed_operator_connector_trial(definitions=ds,certificate=c)['verified']
    assert owner.connector_block_operator_model(c)['representation']=='polynomial_derivation'
    # Linear target: coefficient solution detects x^2, not a supplied ansatz.
    ds=[deriv('x','x'),deriv('y','2*y')]
    found=False
    for i in range(45):
        c=owner.research_polynomial_connector(definitions=ds,trial_index=i,address_index=i,origin_preserving=True)
        if c['status']=='EXACT_POLYNOMIAL_CONNECTOR_FAMILY' and c['witness_map']==['s0**2']:
            assert V.verify_typed_operator_connector_trial(definitions=ds,certificate=c)['verified'];found=True;break
    assert found
    # Arbitrary finite differential order: verify complete finite jet test.
    ds=[diff('x',3),diff('y',3)]
    c=owner.research_polynomial_connector(definitions=ds,trial_index=2,address_index=2,origin_preserving=True)
    assert c['status']=='EXACT_DIFFERENTIAL_POLYNOMIAL_CONNECTOR_WITNESS' and c['jet_count']==4
    assert V.verify_typed_operator_connector_trial(definitions=ds,certificate=c)['verified']
    ds=[diff('x',2),deriv('y','y')]
    assert any((c:=owner.research_polynomial_connector(definitions=ds,trial_index=i,address_index=i,origin_preserving=True))['status']=='EXACT_DEFINITE_PRINCIPAL_SYMBOL_OBSTRUCTION' and V.verify_typed_operator_connector_trial(definitions=ds,certificate=c)['verified'] for i in range(4))


def test_connector_resource_resume_and_publication_to_existing_catalog(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel as K
    from source.organs.research.research_cycle import ScientificResearchCycleOwner as R, PersistentResearchPortfolioOwner as P
    from source.organs.foundation.schema import digest_payload
    k=K(tmp_path)
    def obj(name,values):
        body={'symbol':name,'definition':'declared exact action','domain':'Q^2','codomain':'Q^2','binding_roles':['TEST'],
            'exact_operator_model':{'representation':'rational_matrix','coordinates':['x','y'],'generators':{'D':values},'closure':'lie'}}
        return {**body,'digest':digest_payload(body)}
    a,b=obj('a',[[1,0],[0,2]]),obj('b',[[2,0],[0,1]])
    registry={d['symbol']:{'definition_input':d} for d in (a,b)}
    refs=[{'axis_id':d['symbol'],'definition_digest':d['digest'],'model_digest':digest_payload(d['exact_operator_model']),
           'domain':d['domain'],'codomain':d['codomain']} for d in (a,b)]
    ob={'obligation_id':'OB','status':'UNRESOLVED','kind':'DERIVE_OR_REFUTE_TYPED_INTERSPACE_CONNECTOR','participating_definitions':refs}
    def run(o):return k.proof_discharge.discharge(candidates=[{'candidate_id':'TEST','proof_obligations':[o]}],definition_registry=registry,execution_budget=1)
    monkeypatch.setenv('ATLAS_CONNECTOR_COEFFICIENT_ALLOCATION','1')
    first=run(ob); seed=first['unresolved_obligation_seeds'][0]
    assert first['results'][0]['status']=='OPEN_RESOURCE_TRANCHE_REQUIRED'
    assert seed['connector_pending_trials'][0]['trial_index']==0 and seed['connector_next_trial_index']==1
    assert seed['participating_definitions']==refs
    monkeypatch.delenv('ATLAS_CONNECTOR_COEFFICIENT_ALLOCATION')
    second=run(seed); resumed=second['unresolved_obligation_seeds'][0]
    assert second['results'][0]['receipt']['trial_index']==0 and second['results'][0]['formal_verification']['verified']
    assert resumed['connector_pending_trials']==[] and resumed['connector_next_trial_index']==1
    assert not second['results'][0]['discharged'] and not second['results'][0]['branch_refuted']
    third=run(resumed); assert third['results'][0]['receipt']['arity']==2
    # Publication uses the existing immutable native candidate transaction
    # shape, and the existing catalogue replays the result before adapting.
    published=R._verified_connector_candidates(None,question='exact test',discharge=second)
    assert len(published)==1 and published[0]['operator_model'] is not None
    candidate=published[0]; cid=candidate['candidate_id']
    assert R._verified_connector_candidates(None,question='exact test',discharge=second,known_result_keys=[candidate['connector_result_key']])==[]
    portfolio=P(SimpleNamespace(root=tmp_path,external_state_path=lambda *a,**k:tmp_path/'portfolio.json'))
    monkeypatch.setattr(portfolio,'_preserved_archive',lambda:{'candidates':{}})
    monkeypatch.setattr(portfolio,'load',lambda:{'entries':{cid:{'native_mathematical_candidate':candidate}}})
    addresses,definitions=portfolio.native_mathematical_research_catalog()
    assert len(addresses)==1 and len(definitions)==1
    assert definitions[0]['exact_operator_model']==candidate['operator_model']
    # End-to-end: native connector -> same portfolio -> exact catalog ->
    # existing algebra owner -> retained proof -> cold replay.
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.mathematics.mathematical_invention import FormalMathematicalVerificationOwner as V
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'catalog_state'))
    api=LawSpaceAPI(ROOT)
    resident=P(api.runtime)
    resident._import_executed_mathematical_candidate_objects(candidates=[candidate])
    req={'question':'Continue the exact native connector carrier',
         'dynamics_specification':{'kind':'exact_operator_algebra','operator_catalog':{'scope':'connectors','closure':'lie'},'compact_frontier':True},
         'research_budget':64,'commit_resident_state':True}
    result=api.run_autonomous_research(req)['executed_research']
    born=result['generated_candidate']; certificate=born['exact_operator_algebra']
    assert result['operator_catalog']['typed_carrier_groups']==1
    assert certificate['status']=='EXACT_GENERATED_SPAN_CLOSED'
    assert all(r['source_reference']['kind']=='connector_model_generator' and r['source_candidate_digest']==candidate['digest']
               and r['source_verification']['verified'] and r['transport_verification']['verified'] for r in born['source_operator_bindings'])
    assert V.verify_operator_algebra(model=born['operator_model'],certificate=certificate)['verified']
    assert P(LawSpaceAPI(ROOT).runtime).verify_replay()['replay_verified']
    assert api.run_autonomous_research(req)['executed_research']['status']=='OPEN_NO_UNPROCESSED_TYPED_CARRIER'
    # Tampering even with a recomputed outer digest cannot become a proof.
    c=second['results'][0]['receipt']; forged={**c,'kernel_dimension':99}; forged['digest']=digest_payload({a:b for a,b in forged.items() if a!='digest'})
    assert not k.formal.verify_typed_operator_connector_trial(definitions=[a,b],certificate=forged)['verified']
    # No loss of already-published proof keys when regenerating the cursor.
    from source.organs.mathematics.mathematical_invention import AutonomousMathematicalCandidateBirthEngine as E
    q='exact test'; qd=digest_payload(q); prior={'question_digest':qd,'published_connector_result_keys':[candidate['connector_result_key']]}
    prior['digest']=digest_payload(prior)
    assert E._validate_continuation(qd,prior)['published_connector_result_keys']==prior['published_connector_result_keys']


def test_native_catalog_closed_zero_algebra_retains_source(tmp_path, monkeypatch):
    """A proved zero span is a valid result, not a missing operator table."""
    from types import SimpleNamespace
    import pytest
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as V
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner as P
    from source.organs.foundation.schema import digest_payload
    candidates={}
    for closure in ('lie','associative','jordan'):
        for values in ([[0,0],[0,0]],[[1,0],[0,1]]):
            model={'representation':'rational_matrix','coordinates':['a','b'],'generators':{'D':values},'closure':closure,'include_identity':False}
            cert=T.close_exact_operator_algebra(model=model,action_budget=4)
            proof=V.verify_operator_algebra(model=model,certificate=cert)
            assert proof['verified'] and cert['status']=='EXACT_GENERATED_SPAN_CLOSED'
            cid='C'+closure+str(values[0][0]); body={'candidate_id':cid,'operator_model':model,'exact_operator_algebra':cert,'formal_verification':proof}
            candidates[cid]={**body,'digest':digest_payload(body)}
    p=P(SimpleNamespace(root=tmp_path,external_state_path=lambda *a,**k:tmp_path/'portfolio.json'))
    monkeypatch.setattr(p,'_preserved_archive',lambda:{'candidates':{}})
    monkeypatch.setattr(p,'load',lambda:{'entries':{k:{'native_mathematical_candidate':v} for k,v in candidates.items()}})
    addresses,definitions=p.native_mathematical_research_catalog()
    assert len(addresses)==6
    assert all(any(d['exact_operator_model']==c['operator_model'] for d in definitions) for c in candidates.values())
    assert all(d['exact_operator_model']['coordinates'] for d in definitions)
    for cid,c in candidates.items():
        if cid.endswith('0'):
            assert c['exact_operator_algebra']['basis']==[]
            assert not any(d['definition']=='STRUCTURAL_ACTION of '+cid for d in definitions)
            with pytest.raises(ValueError,match='nonempty closed operator table'):
                T.operator_structure_carrier(c['exact_operator_algebra'])
    # The fix must not convert a corrupted empty certificate into a valid source.
    c=candidates['Clie0']; bad=dict(c['exact_operator_algebra']); bad['seed_relations']=[]
    bad['digest']=digest_payload({k:v for k,v in bad.items() if k!='digest'})
    body={**c,'exact_operator_algebra':bad}; body['digest']=digest_payload({k:v for k,v in body.items() if k!='digest'})
    candidates['Clie0']=body
    with pytest.raises(ValueError,match='native carrier replay mismatch'):
        p.native_mathematical_research_catalog()


def test_exact_weighted_matrix_power_certificate_binds_finite_claim(tmp_path):
    from source.organs.mathematics.mathematical_invention import FormalMathematicalVerificationOwner as V
    v=V(tmp_path)
    # Signed entries cancel before taking their modulus. Weighted self-adjoint
    # non-symmetric example is diagonally similar to a rational projection.
    spec={'method':'EXACT_WEIGHTED_MATRIX_POWER_BOUND','matrix':[['3/4','-1/2'],['-1/8','3/4']],
          'metric_weights':['1','4'],'weights':['2','1'],'power':3,'bound':'1'}
    r=v._verify_weighted_matrix_power_bound(spec)
    assert r['verified'] and r['claim_boundary']['uniform_family_bound_proved'] is False
    spec['expected_conclusion']=r['conclusion']
    proof={'theorem_id':'weighted-finite','statement':r['conclusion'],'assumptions':[],
           'lemmas':[{'id':'norm','statement':r['conclusion'],'depends_on':[],'verification':spec}],
           'conclusion_id':'norm'}
    assert v.verify(proof)['verified']
    bad={**spec,'bound':'1/2'}
    rejected=v._verify_weighted_matrix_power_bound(bad)
    assert not rejected['verified'] and rejected['theorem_refuted'] is False
    assert not v._verify_weighted_matrix_power_bound({**spec,'metric_weights':['1','1']})['verified']
    assert not v._verify_weighted_matrix_power_bound({**spec,'matrix':[[0.75,'-1/2'],['-1/8','3/4']]})['verified']
    assert not v._verify_weighted_matrix_power_bound({**spec,'power':0})['verified']
    assert not v.verify({**proof,'statement':'A uniform bound for all dense fluids'})['verified']
    assert not v.verify({**proof,'lemmas':[{'id':'norm','statement':'unrelated','verification':spec}]})['verified']


def test_authenticated_portfolio_projection_preserves_full_digest_and_rejects_hidden_tampering(tmp_path):
    import json, copy, pytest
    from types import SimpleNamespace
    from source.organs.foundation.schema import canonical_json, digest_payload, load_json_bounded
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner as P
    path = tmp_path/'portfolio.json'
    owner = P(SimpleNamespace(external_state_path=lambda *a: path))
    body = P._fresh()
    body['entries'] = {'a': {'native_mathematical_candidate': {'x': [1, -0.0, 'мера']}, 'private': {'x': 9}}, 'b': {'private': 2}}
    body['question_cursors'] = {'q': {'research_continuation': {'next_epoch': 22}}, 'other': {'nested': [3,4]}}
    body['scientific_event_journal'] = {'schema': P.JOURNAL_SCHEMA, 'head':'head', 'events':[{'digest':'head','delta':{'hidden':[1,2]}}], 'genesis':{'hidden':8}}
    full = dict(body, digest=digest_payload(body))
    path.write_text(canonical_json(full)+'\n',encoding='utf-8')
    projected=owner._read_projection(entry_fields=('native_mathematical_candidate',),question_digest='q')
    assert projected['digest']==owner.load()['digest']
    assert projected['entries']=={'a': {'native_mathematical_candidate':body['entries']['a']['native_mathematical_candidate']},'b':{}}
    assert projected['question_cursors']=={'q':body['question_cursors']['q']}
    assert projected['scientific_event_journal']['events']==[{'digest':'head'}]
    assert owner._load_for_update()=={k:v for k,v in owner.load().items() if k!='scientific_event_journal'}
    for depth in (1,2,3,4):
        for chunk in (1,7,97):
            restored,digest=load_json_bounded(path,split_depth=depth,chunk_chars=chunk,projection=lambda p,v:v)
            assert restored==full and digest==full['digest']
    for section in ('entries','question_cursors','scientific_event_journal'):
        bad=copy.deepcopy(full)
        if section=='entries':bad[section]['a']['private']['x']=999
        elif section=='question_cursors':bad[section]['other']['nested'][0]=999
        else:bad[section]['events'][0]['delta']['hidden'][0]=999
        path.write_text(canonical_json(bad),encoding='utf-8')
        with pytest.raises(RuntimeError,match='digest mismatch'):owner._read_projection(question_digest='q')
        with pytest.raises(RuntimeError,match='digest mismatch'):owner._load_verified_shared_journal()
    # Noncanonical ordering must fall back to the old, complete decoder.
    path.write_text(json.dumps(full,ensure_ascii=False),encoding='utf-8')
    assert owner._read_projection(question_digest='q')==owner.load()
    bad=copy.deepcopy(body);bad['scientific_event_journal']['head']='wrong';bad['digest']=digest_payload(bad)
    path.write_text(canonical_json(bad),encoding='utf-8')
    with pytest.raises(RuntimeError,match='journal head mismatch'):owner._read_projection(question_digest='q')
    path.write_text(canonical_json(full)[:-1]+',}',encoding='utf-8')
    with pytest.raises(json.JSONDecodeError):owner._read_projection(question_digest='q')


def test_portfolio_wire_transition_and_gateway_projection(tmp_path):
    import json
    import pytest
    from types import SimpleNamespace
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner as P
    from source.organs.foundation.schema import canonical_json, digest_payload
    path = tmp_path / 'portfolio.json'
    owner = P(SimpleNamespace(external_state_path=lambda *a: path))
    initial = P._fresh()
    initial['entries'] = {'x': {'payload': [True, -0.0, 1]}}
    owner.commit(initial, expected_digest=None, idempotency_key='initial', request_digest='r1')
    original = owner.load()
    updated = P._projection(original)
    updated['entries'] = {'x': {'payload': [1, 0.0, 1.0], 'added': None}}
    updated['new_null'] = None
    owner.commit(updated, expected_digest=original['digest'], idempotency_key='changed', request_digest='r2')
    final = owner.load()
    assert canonical_json(P._projection(final)) == canonical_json(updated)
    snapshot, proof = owner.gateway_snapshot(verify_replay=True)
    assert proof['replay_verified'] and proof['state_digest'] == snapshot['digest']
    compact, no_proof = owner.gateway_snapshot()
    assert compact == snapshot and no_proof is None
    assert compact['entries'] == {'x': None}
    assert compact['scientific_event_journal']['events'][-1]['request_digest'] == 'r2'
    assert 'delta' not in compact['scientific_event_journal']['events'][-1]
    # Authenticated full document with an inconsistent final projection:
    # resealing the outer digest alone must not pass historical replay.
    final['entries']['x']['payload'][0] = True
    final['digest'] = digest_payload({k: v for k, v in final.items() if k != 'digest'})
    path.write_text(canonical_json(final), encoding='utf-8')
    assert owner.gateway_snapshot()[0]['digest'] == final['digest']
    with pytest.raises(ValueError, match='does not match committed projection'):
        owner.verify_replay()
    with pytest.raises(ValueError, match='must match state before appending'):
        owner.commit(P._projection(final), expected_digest=final['digest'])
    assert not P._wire_equal([True], [1])
    assert not P._wire_equal([0.0], [-0.0])
    assert not P._wire_equal([1], [1.0])


def test_runtime_output_cleanup_and_staged_replay_are_isolated(tmp_path, monkeypatch):
    """Regenerable outputs cannot delete signed science or touch live state."""
    import os
    import pytest
    from evaluation import full_replay_qualification as replay
    from evaluation.release_files import clean_runtime_artifacts
    from evaluation import change_authority
    from source.ai.reflexive_architecture import RuntimeExecutionSelfRepairOwner

    root = tmp_path / 'atlas'
    (root / 'reports/runtime/full_replay_batches').mkdir(parents=True)
    (root / 'source/__pycache__').mkdir(parents=True)
    (root / 'reports/BLIND_REAL_PHYSICS_EXPERIMENT_CURRENT.json').write_text('scientific')
    protected = root / 'reports/FULL_HEAVY_REPLAY_CURRENT.json'
    protected.write_text('signed')
    log = root / 'reports/runtime/run.log'; log.write_text('temporary')
    cache = root / 'source/__pycache__/test.pyc'; cache.write_bytes(b'cache')
    plan = root / 'reports/runtime/FULL_REPLAY_PLAN_CURRENT.json'; plan.write_text('{}')
    batch = root / 'reports/runtime/full_replay_batches/batch_000.json'; batch.write_text('{}')
    (root / 'DISTRIBUTION_MANIFEST.json').write_text(json.dumps({'payload_files':[{'path':str(protected.relative_to(root))}]}))
    # The cleanup tests its manifest boundary independently of cryptography;
    # production signature verification is exercised by make verify-release.
    monkeypatch.setattr(change_authority, 'verify_release', lambda *_a, **_kw: {'status':'PASS_SIGNED_RELEASE'})
    result = clean_runtime_artifacts(root)
    assert result['removed_count'] == 4
    assert protected.read_text() == 'signed'
    assert (root / 'reports/BLIND_REAL_PHYSICS_EXPERIMENT_CURRENT.json').read_text() == 'scientific'
    assert not any(p.exists() for p in (log, cache, plan, batch))

    state = tmp_path / 'research_state'; state.mkdir(); (state/'sentinel').write_text('science')
    monkeypatch.setenv('PHI_STATE_DIR', str(state))
    with pytest.raises(ValueError):
        replay._external_workspace(root, root / 'reports/runtime')
    with pytest.raises(ValueError):
        replay._external_workspace(root, state / 'logs')
    work = tmp_path / 'receipts'; work.mkdir(); (work/'other').write_text('keep')
    with pytest.raises(FileExistsError):
        replay.prepare(root, workspace=work)
    assert (work/'other').read_text() == 'keep'
    # A real child writes only in a disposable copy/state; stdout is captured
    # without creating a named log. The deliberately written file is detected.
    import sys
    (root / 'tests').mkdir(); (root/'tests/test_isolation.py').write_text(
        'import os\nfrom pathlib import Path\n'
        'def test_isolated():\n'
        '    assert not (Path(os.environ["PHI_STATE_DIR"])/"sentinel").exists()\n'
        '    (Path(os.environ["PHI_STATE_DIR"])/"child").write_text("scratch")\n')
    plan_dir = tmp_path/'stage'
    plan_result = replay.prepare(root, workspace=plan_dir)
    assert plan_result['node_count']==1
    receipt = replay.run_batch(0, root, workspace=plan_dir)
    assert receipt['status']=='PASS'
    assert replay.aggregate(root, workspace=plan_dir)['status']=='PASS_FULL_CURRENT_1_OF_1'
    assert sorted(p.name for p in state.iterdir())==['sentinel']
    # A successful policy proposal must not override a signed policy.
    (root/'CHANGE_AUTHORITY.json').write_text('{}')
    tx=RuntimeExecutionSelfRepairOwner(root)._atomic_commit({'schema':'test'})
    assert tx['status']=='BLOCKED_SIGNED_POLICY_REQUIRES_AUTHORIZATION'
    assert not (root/'data/runtime/EXECUTION_POLICY_CURRENT.json').exists()


def test_stage63_native_derivation_replays_from_premises_and_refuses_forgery():
    import copy
    import pytest
    api = LawSpaceAPI(ROOT)
    premises = {'equations':['h-x','y-h*h'], 'hidden_variables':['h'],
                'observable_variables':['x','y']}
    first = api.derive_exact_symbolic_laws(premises)
    assert first['derived_relations'] and first['native_derivation_trace']['premises'] == premises
    assert first['native_derivation_trace']['independent_discovery_established'] is False
    assert api.derive_exact_symbolic_laws(premises) == first
    assert api.verify_exact_symbolic_laws(first)['native_derivation_trace_reproduced'] is True
    bad = copy.deepcopy(first)
    bad['derived_relations'][0]['relation_zero'] = 'x-y'
    bad['digest'] = digest_payload({k:v for k,v in bad.items() if k != 'digest'})
    with pytest.raises(ValueError,match='REPLAY_MISMATCH'):
        api.verify_exact_symbolic_laws(bad)
    other = dict(premises,equations=['h-x','y-2*h*h'])
    assert api.derive_exact_symbolic_laws(other)['derived_relations'] != first['derived_relations']
    with pytest.raises(PermissionError,match='EXTERNAL_SOLUTION_FORBIDDEN'):
        api.derive_exact_symbolic_laws(dict(premises,target_formula='x**2-y'))
    # Absence of an observable relation is itself scoped, not a global no-go.
    absent = api.derive_exact_symbolic_laws(dict(premises,equations=['h-x']))
    assert absent['status']=='NO_OBSERVABLE_LAW_FOLLOWS_FROM_PREMISES'
    assert absent['native_derivation_trace']['claims'][0]['result_path']==['status']


def test_stage63_external_admission_fails_closed_even_with_valid_digests(tmp_path, monkeypatch):
    import pytest
    from types import SimpleNamespace
    from source.organs.foundation.execution_policy import validate_execution_policy
    from source.organs.research.research_cycle import (ProvenanceClaimFirewallOwner,
        PersistentResearchPortfolioOwner as P, ScientificResearchCycleOwner,
        ADAPTIVE_RESEARCH_KERNEL_OWNER)
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'science'))
    api = LawSpaceAPI(ROOT)
    firewall = ProvenanceClaimFirewallOwner()
    r={'owner':ADAPTIVE_RESEARCH_KERNEL_OWNER,'schema':'fixture', 'input_digest':'i',
       'axis_registry_digest':'a','hypothesis_space_digest':'h','code_digest':'c',
       'result':{'relation':'invented'}}
    r['result_digest']=digest_payload(r['result']);r['digest']=digest_payload(r)
    assert firewall.seal_atlas_claim(statement='forged',execution_receipt=r)['atlas_native'] is False
    for payload in ({'external_solution':'invented'}, {'dynamics_specification':{'target_law':'invented'}},
                    {'domain_candidate_records':[{'formula':'invented'}]},
                    {'proof_obligation_evidence_rows':[{'proof':'invented'}]}):
        with pytest.raises(PermissionError,match='EXTERNAL_SOLUTION_FORBIDDEN'):
            api.run_autonomous_research({'question':'admission control',**payload})
    with pytest.raises(PermissionError,match='mandatory native provenance'):
        validate_execution_policy({'external_mathematical_derivation_allowed':True})
    source={'schema':'test-external-result/v1','status':'PROVED','formula':'invented'}
    source['digest']=digest_payload(source)
    owner=ScientificResearchCycleOwner(api.runtime)
    with pytest.raises(PermissionError,match='EXTERNAL_DERIVATION_ADMISSION_FORBIDDEN'):
        owner.retain_specialized_research_result(source_method='derive_exact_symbolic_laws',receipt=source,organ_scope='test')
    path=tmp_path/'portfolio.json'; p=P(SimpleNamespace(external_state_path=lambda *a:path))
    body=p._fresh();body['entries']={'forged':{'native_mathematical_candidate':source}}
    with pytest.raises(PermissionError,match='EXTERNAL_NATIVE_CANDIDATE_ADMISSION_FORBIDDEN'):
        p.commit(body)
    assert not path.exists()


def test_stage66_exact_nonnegative_optimization_and_replay(tmp_path, monkeypatch):
    import copy
    import pytest
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path/'science'))
    api=LawSpaceAPI(ROOT)
    models=[
        ({'kind':'rational_linear_program','variables':['x','y'],'objective':[1,2],
          'equalities':[[1,1]],'rhs':[1]},'EXACT_OPTIMUM','1'),
        ({'kind':'rational_linear_program','variables':['x'],'objective':[-1],
          'equalities':[],'rhs':[],'inequalities':[[1]],'upper_rhs':['3/2']},'EXACT_OPTIMUM','-3/2'),
        ({'kind':'rational_linear_program','variables':['x'],'objective':[1],
          'equalities':[[1]],'rhs':[-1]},'EXACT_INFEASIBLE',None),
        ({'kind':'rational_linear_program','variables':['x'],'objective':[-1],
          'equalities':[],'rhs':[]},'EXACT_UNBOUNDED_BELOW',None),
        ({'kind':'finite_measure_coupling','source_mass':['1/2','1/2'],
          'target_mass':['1/4','3/4'],'cost':[[0,1],[1,0]]},'EXACT_OPTIMUM','1/4'),
    ]
    for spec,status,value in models:
        out=api.derive_exact_nonnegative_optimization(spec)
        assert out['status']==status and out['verification']['verified']
        assert out['native_result']['certificate'].get('value')==value
        assert api.verify_exact_nonnegative_optimization(out)['verified']
    out=api.derive_exact_nonnegative_optimization(models[0][0]); bad=copy.deepcopy(out)
    bad['native_result']['certificate']['value']='2'
    native=bad['native_result'];native['digest']=digest_payload({k:v for k,v in native.items() if k!='digest'})
    bad['digest']=digest_payload({k:v for k,v in bad.items() if k!='digest'})
    assert not T.verify_exact_nonnegative_optimization(native)['verified']
    with pytest.raises(ValueError,match='REPLAY_MISMATCH'): api.verify_exact_nonnegative_optimization(bad)
    with pytest.raises(PermissionError,match='EXTERNAL_SOLUTION_FORBIDDEN'):
        api.derive_exact_nonnegative_optimization(dict(models[0][0],expected_solution=[1,0]))
    for invalid in [True, 1.0, 'nan']:
        with pytest.raises(ValueError):
            api.derive_exact_nonnegative_optimization(dict(models[0][0],objective=[invalid,2]))


def test_stage66_native_coupling_routes_and_retains(tmp_path, monkeypatch):
    import copy
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path/'science'))
    api=LawSpaceAPI(ROOT)
    spec={'kind':'finite_exclusion_coupling','vertices':['a','b','c'],
          'edges':[['a','b'],['b','c'],['a','c']], 'weights':['2','3','4'],'mask':['a']}
    req={'question':'Exact conditional coupling under a physical exclusion mask',
         'dynamics_specification':{'kind':'exact_nonnegative_optimization','optimization_model':spec},
         'commit_resident_state':False}
    out=api.run_autonomous_research(req)
    assert out['status']=='SELECTED_EXISTING_METHOD_EXECUTED'
    proof=out['executed_research'];assert proof['status']=='EXACT_OPTIMUM' and proof['exact_replay']['verified']
    native=proof['exact_derivation']['native_result'];assert native['joint_measure']
    bad=copy.deepcopy(native);bad['joint_measure'][0][2]='1';bad['digest']=digest_payload({k:v for k,v in bad.items() if k!='digest'})
    assert not T.verify_exact_nonnegative_optimization(bad)['verified']
    retained=api.run_autonomous_research(dict(req,commit_resident_state=True))['executed_research']
    assert retained['knowledge_commit']['status']=='RESEARCH_ORGAN_EXPERIENCE_COMMITTED'
    again=api.run_autonomous_research(dict(req,commit_resident_state=True))['executed_research']
    assert again['knowledge_commit']['status']=='RESEARCH_ORGAN_EXPERIENCE_ALREADY_RECORDED'
    assert retained['scientific_laws_promoted']==0


def test_stage66_all_four_vertex_exclusion_graphs():
    from itertools import combinations
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    edges=list(combinations(range(4),2))
    for mask in range(64):
        spec=dict(kind='finite_exclusion_coupling',vertices=list(map(str,range(4))),
                  edges=[[str(a),str(b)] for i,(a,b) in enumerate(edges) if mask>>i&1],
                  weights=['1','2','3','4'],mask=['0'])
        r=T.derive_exact_nonnegative_optimization(spec)
        assert r['status']=='EXACT_OPTIMUM' and T.verify_exact_nonnegative_optimization(r)['verified']


def test_stage67_parametric_exclusion_transport_and_provenance(tmp_path, monkeypatch):
    import copy
    from fractions import Fraction as Q
    from itertools import product
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path/'science'))
    api=LawSpaceAPI(ROOT)
    spec={'kind':'parametric_exclusion_coupling','vertices':['a','b','c'],
          'edges':[['a','b'],['b','c'],['a','c']],
          'weights':[{'parameter':'u'},{'parameter':'v'},{'parameter':'u'}], 'mask':['a'],
          'parameters':{'u':['0','3'],'v':['0','2']},'partitions':{'u':2,'v':1}}
    out=api.derive_exact_nonnegative_optimization(spec)
    r=out['native_result']; assert r['status']=='EXACT_PARAMETRIC_UPPER_BOUND'
    assert api.verify_exact_nonnegative_optimization(out)['verified']
    assert out['native_derivation_trace']['scope']=='FINITE_GRAPH_UNIFORM_PARAMETER_BOX'
    assert len(r['coefficient_rows'])==30
    for u,v in product(['0','1/2','3'],['0','3/5','2']):
        point={k:spec[k] for k in ('vertices','edges','mask')}
        point.update(kind='finite_exclusion_coupling',weights=[u,v,u])
        exact=T.derive_exact_nonnegative_optimization(point)
        assert Q(exact['certificate']['value'])<=Q(r['upper_bound'])
    for variant in ('missing','forged','bound'):
        bad=copy.deepcopy(r)
        if variant=='missing': bad['coefficient_rows'].pop()
        elif variant=='forged':bad['coefficient_rows'][0]['certificate']['dual'][0]='123456'
        else:bad['upper_bound']='0'
        bad['digest']=digest_payload({k:v for k,v in bad.items() if k!='digest'})
        assert not T.verify_exact_nonnegative_optimization(bad)['verified']
    req={'question':'Uniform conditional transport on a finite exclusion graph',
         'dynamics_specification':{'kind':'exact_nonnegative_optimization','optimization_model':spec},
         'commit_resident_state':True}
    proof=api.run_autonomous_research(req)['executed_research']
    assert proof['research_receipt']['exact_replay']['verified'] and proof['knowledge_commit']['status']=='RESEARCH_ORGAN_EXPERIENCE_COMMITTED'
    again=api.run_autonomous_research(req)['executed_research']
    assert again['knowledge_commit']['status']=='RESEARCH_ORGAN_EXPERIENCE_ALREADY_RECORDED'


def test_stage68_structural_exclusion_family_and_replay(tmp_path, monkeypatch):
    import copy
    import pytest
    from fractions import Fraction as Q
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path/'science'))
    api=LawSpaceAPI(ROOT)
    spec={'kind':'structural_exclusion_family','maximum_degree':3,'maximum_mask_degree':3,
          'maximum_weight':'4293/2000','maximum_mask_size':1,'partitions':32}
    out=api.derive_exact_nonnegative_optimization(spec); r=out['native_result']
    assert r['status']=='EXACT_STRUCTURAL_UNIFORM_BOUND' and out['verification']['verified']
    assert Q(r['affine_supersolutions'][0]['slope'])>1 and Q(r['affine_supersolutions'][1]['slope'])<1
    assert api.verify_exact_nonnegative_optimization(out)['verified']
    for variant in ('row','slope','bound','scope'):
        bad=copy.deepcopy(r)
        if variant=='row': bad['local_interval_certificates']['2'].pop()
        elif variant=='slope': bad['affine_supersolutions'][1]['slope']='0'
        elif variant=='scope': bad['scope']='CONTINUOUS_3D'
        else: bad['upper_bound']='0'
        bad['digest']=digest_payload({k:v for k,v in bad.items() if k!='digest'})
        assert not T.verify_exact_nonnegative_optimization(bad)['verified']
    failed=api.derive_exact_nonnegative_optimization(dict(spec,maximum_degree=4,maximum_mask_degree=4))
    assert failed['status']=='OPEN_STRUCTURAL_CONTRACTION' and not failed['verification']['verified']
    assert not api.verify_exact_nonnegative_optimization(failed)['verified']
    with pytest.raises(PermissionError,match='EXTERNAL_SOLUTION_FORBIDDEN'):
        api.derive_exact_nonnegative_optimization(dict(spec,expected_solution='1'))
    for bad_weight in (True,1.0,'-1'):
        with pytest.raises(ValueError): api.derive_exact_nonnegative_optimization(dict(spec,maximum_weight=bad_weight))
    request={'question':'Uniform transport under deletion of a finite mask in a bounded-degree exclusion family',
         'dynamics_specification':{'kind':'exact_nonnegative_optimization','optimization_model':spec},'commit_resident_state':True}
    proof=api.run_autonomous_research(request)['executed_research']
    assert proof['research_receipt']['exact_replay']['verified']
    assert proof['research_receipt']['next_obligation']=='CERTIFY_GEOMETRIC_INTERACTION_CLASS_AND_CONTINUUM_TRANSFER'
    assert proof['knowledge_commit']['status']=='RESEARCH_ORGAN_EXPERIENCE_COMMITTED'
    assert api.run_autonomous_research(request)['executed_research']['knowledge_commit']['status']=='RESEARCH_ORGAN_EXPERIENCE_ALREADY_RECORDED'


def test_stage68_structural_bounds_all_four_vertex_graphs():
    from itertools import combinations
    from fractions import Fraction as Q
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    pairs=list(combinations(range(4),2)); names=list(map(str,range(4)))
    for mask_edges in range(64):
        edges=[[str(a),str(b)] for i,(a,b) in enumerate(pairs) if mask_edges>>i&1]
        deg={v:sum(v in e for e in edges) for v in names}
        for mask in (['0'],['0','2']):
            spec=dict(kind='structural_exclusion_family',maximum_degree=max(deg.values()),
                      maximum_mask_degree=max(deg[v] for v in mask),maximum_mask_size=len(mask),
                      maximum_weight='4293/2000',partitions=32)
            r=T.derive_exact_nonnegative_optimization(spec)
            assert T.verify_exact_nonnegative_optimization(r)['verified']
            point=T.derive_exact_nonnegative_optimization(dict(kind='finite_exclusion_coupling',vertices=names,
                   edges=edges,weights=['4293/2000','2','1/3','3/2'],mask=mask))
            assert point['status']=='EXACT_OPTIMUM' and T.verify_exact_nonnegative_optimization(point)['verified']
            assert Q(point['certificate']['value'])<=Q(r['upper_bound'])
    # Degenerate families must not acquire artificial singularities.
    for w,m,r in (('0',3,2),('100',0,3),('100',2,0)):
        s=dict(kind='structural_exclusion_family',maximum_degree=5,maximum_mask_degree=r,
               maximum_mask_size=m,maximum_weight=w,partitions=3)
        out=T.derive_exact_nonnegative_optimization(s)
        assert T.verify_exact_nonnegative_optimization(out)['verified']
        assert Q(out['upper_bound'])==(Q(m)*Q(w)/(1+Q(w)) if r==0 else Q(0))


def test_stage69_typed_resource_exclusion_native_routes(tmp_path, monkeypatch):
    import copy
    import pytest
    from fractions import Fraction as Q
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path/'science'))
    api=LawSpaceAPI(ROOT)
    spec=dict(kind='typed_resource_exclusion_family',site_weight_bounds={'A':'4293/100'},
              edge_types=[['A','A']],maximum_edge_weight='4293/2000',mask_kind='sites',maximum_mask_size=1)
    out=api.derive_exact_nonnegative_optimization(spec);r=out['native_result']
    assert r['status']=='EXACT_STRUCTURAL_UNIFORM_BOUND' and Q(r['upper_bound'])==Q('4293/100')
    assert api.verify_exact_nonnegative_optimization(out)['verified']
    for key,value in [('upper_bound','0'),('scope','CONTINUOUS_3D'),('induction_rows',[])]:
        bad=copy.deepcopy(r);bad[key]=value
        bad['digest']=digest_payload({k:v for k,v in bad.items() if k!='digest'})
        assert not T.verify_exact_nonnegative_optimization(bad)['verified']
    open_result=api.derive_exact_nonnegative_optimization(dict(spec,edge_types=[['A','A','A']]))
    assert open_result['status']=='OPEN_STRUCTURAL_CONTRACTION' and not open_result['verification']['verified']
    assert open_result['verification']['local_lp_certificate_verified']
    multi=dict(spec,site_weight_bounds={'A':'4293/100','B':'1/5'},edge_types=[['A','B','B']])
    result=api.derive_exact_nonnegative_optimization(multi)
    assert result['verification']['verified'] and api.verify_exact_nonnegative_optimization(result)['verified']
    assert set(result['native_result']['site_bounds'])=={'A','B'}
    with pytest.raises(PermissionError,match='EXTERNAL_SOLUTION_FORBIDDEN'):
        api.derive_exact_nonnegative_optimization(dict(spec,expected_solution='1'))
    for value in (True,1.0,'-1'):
        with pytest.raises(ValueError):api.derive_exact_nonnegative_optimization(dict(spec,site_weight_bounds={'A':value}))
    req={'question':'Uniform transport in typed resource exclusion families',
         'dynamics_specification':{'kind':'exact_nonnegative_optimization','optimization_model':multi},'commit_resident_state':True}
    proof=api.run_autonomous_research(req)['executed_research']
    assert proof['research_receipt']['exact_replay']['verified']
    assert proof['knowledge_commit']['status']=='RESEARCH_ORGAN_EXPERIENCE_COMMITTED'
    assert api.run_autonomous_research(req)['executed_research']['knowledge_commit']['status']=='RESEARCH_ORGAN_EXPERIENCE_ALREADY_RECORDED'


def test_stage69_typed_resource_and_geometry_against_finite_optima():
    from itertools import combinations
    from fractions import Fraction as Q
    import copy
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    # Every nonempty family of nonempty subsets of three resources, including
    # high-degree cliques and genuine hyperedges. The finite solver is independent
    # of the induction LP; it is used only after the structural bound is found.
    objects=[{j for j in range(3) if i>>j&1} for i in range(1,8)]
    for bits in range(1,128):
        supp=[o for i,o in enumerate(objects) if bits>>i&1]
        weights=[Q(1,17)+Q(i,100) for i in range(len(supp))];names=list(map(str,range(len(supp))))
        caps={str(j):str(sum(w for s,w in zip(supp,weights) if j in s)) for j in range(3)}
        profiles=[list(map(str,sorted(s))) for s in supp]
        edges=[[names[i],names[j]] for i,j in combinations(range(len(supp)),2) if supp[i]&supp[j]]
        for kind,mask in [('sites',[names[i] for i,s in enumerate(supp) if 0 in s]),('objects',[names[0]])]:
            spec=dict(kind='typed_resource_exclusion_family',site_weight_bounds=caps,edge_types=profiles,
                      maximum_edge_weight=str(max(weights)),mask_kind=kind,maximum_mask_size=1)
            r=T.derive_exact_nonnegative_optimization(spec)
            assert T.verify_exact_nonnegative_optimization(r)['verified']
            point=T.derive_exact_nonnegative_optimization(dict(kind='finite_exclusion_coupling',vertices=names,edges=edges,weights=list(map(str,weights)),mask=mask))
            assert T.verify_exact_nonnegative_optimization(point)['verified'] and Q(point['certificate']['value'])<=Q(r['upper_bound'])
    def box(c,h):return {'lo':[str(Q(x)-h) for x in c],'hi':[str(Q(x)+h) for x in c]}
    cases=[([(Q(3,5)*i,0,0) for i in range(5)],[-Q(3,5),0,0],Q(1,20)),
           ([(0,0,0),(Q(3,4),0,0),(-Q(3,4),0,0),(0,Q(3,4),0)],[0,-Q(3,4),0],Q(1,100)),
           ([(Q(i,10),0,0) for i in range(6)],[0,0,0],Q(1,25))]
    for centers,center,h in cases:
        spec=dict(kind='rational_box_resource_template',boxes=[box(c,h) for c in centers],diameter='1',activity_cap='38',insertion_center=list(map(str,center)))
        r=T.derive_exact_nonnegative_optimization(spec);g=r['geometry'];assert T.verify_exact_nonnegative_optimization(r)['verified']
        for scale in (Q(0),Q(1,2),Q(1)):
            point=T.derive_exact_nonnegative_optimization(dict(kind='finite_exclusion_coupling',vertices=list(map(str,range(len(centers)))),edges=[list(map(str,e)) for e in g['edges']],weights=[str(scale*Q(w)) for w in g['weight_caps']],mask=list(map(str,g['mask']))))
            assert T.verify_exact_nonnegative_optimization(point)['verified'] and Q(point['certificate']['value'])<=Q(r['upper_bound'])
        bad=copy.deepcopy(r);bad['geometry']['mask']=[];bad['digest']=digest_payload({k:v for k,v in bad.items() if k!='digest'})
        assert not T.verify_exact_nonnegative_optimization(bad)['verified']
    spec=dict(kind='rational_box_resource_template',boxes=[box((0,0,0),Q(1,20)),box((1,0,0),Q(1,20))],diameter='1',activity_cap='38',insertion_center=['-3/4','0','0'])
    result=T.derive_exact_nonnegative_optimization(spec)
    assert result['status']=='OPEN_GEOMETRIC_CELL_AMBIGUITY' and not T.verify_exact_nonnegative_optimization(result)['verified']


def test_stage70_refined_geometry_native_and_tamper(tmp_path, monkeypatch):
    import copy
    import pytest
    from fractions import Fraction as Q
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'science'))
    base=dict(kind='refined_rational_box_transport',boxes=[{'lo':['-1/20']*3,'hi':['1/20']*3},
              {'lo':['19/20','-1/20','-1/20'],'hi':['21/20','1/20','1/20']}],diameter='1',activity_cap='38',
              insertion_center=['-3/4','0','0'],refinement_depth=1,resource_vertex_budget=4,parameter_vertex_budget=4)
    api=LawSpaceAPI(ROOT)
    out=api.derive_exact_nonnegative_optimization(base); r=out['native_result']
    assert api.verify_exact_nonnegative_optimization(out)['verified']
    assert r['levels'][0]['ambiguous_active_pairs']==[[0,1]]
    assert Q(r['levels'][1]['transport_error'])<Q(r['levels'][0]['transport_error'])
    assert Q(r['upper_bound'])<Q(r['levels'][0]['upper_bound'])
    for key,value in [('upper_bound','0'),('scope','ALL_CONTINUOUS_3D')]:
        bad=copy.deepcopy(r);bad[key]=value
        bad['digest']=digest_payload({k:v for k,v in bad.items() if k!='digest'})
        assert not T.verify_exact_nonnegative_optimization(bad)['verified']
    bad=copy.deepcopy(r);bad['levels'][0]['original_event_error']='0';bad['digest']=digest_payload({k:v for k,v in bad.items() if k!='digest'})
    assert not T.verify_exact_nonnegative_optimization(bad)['verified']
    with pytest.raises(PermissionError,match='EXTERNAL_SOLUTION_FORBIDDEN'):
        api.derive_exact_nonnegative_optimization(dict(base,expected_solution='0'))
    request={'question':'Transport in finite rational box unions with partial interactions',
        'dynamics_specification':{'kind':'exact_nonnegative_optimization','optimization_model':base},'commit_resident_state':True}
    res=api.run_autonomous_research(request)['executed_research']
    assert res['research_receipt']['exact_replay']['verified']
    assert res['knowledge_commit']['status']=='RESEARCH_ORGAN_EXPERIENCE_COMMITTED'
    assert api.run_autonomous_research(request)['executed_research']['knowledge_commit']['status']=='RESEARCH_ORGAN_EXPERIENCE_ALREADY_RECORDED'


def test_stage70_refinement_factorization_and_finite_point_controls():
    from itertools import product, combinations
    from fractions import Fraction as Q
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    def box(a,b):return {'lo':[str(a)],'hi':[str(b)]}
    base=dict(kind='refined_rational_box_transport',boxes=[box(Q(0),Q(1,5)),box(Q(1),Q(6,5))],
              diameter='1',activity_cap='1',insertion_center=['-4/5'],refinement_depth=2,resource_vertex_budget=4,parameter_vertex_budget=4)
    r=T.derive_exact_nonnegative_optimization(base)
    assert T.verify_exact_nonnegative_optimization(r)['verified']
    extra=[box(4+3*i,Q(4+3*i)+Q(1,5)) for i in range(5)]
    r2=T.derive_exact_nonnegative_optimization(dict(base,boxes=base['boxes']+extra))
    assert r2['upper_bound']==r['upper_bound']
    assert [v['active_cells'] for v in r2['levels']]==[v['active_cells'] for v in r['levels']]
    pts=[Q(1,20),Q(3,20),Q(21,20),Q(23,20)];names=list(map(str,range(4)))
    edges=[[names[i],names[j]] for i,j in combinations(range(4),2) if abs(pts[i]-pts[j])<1]
    for x in (Q(-9,10),Q(-4,5),Q(-7,10)):
        spec=dict(base,insertion_center=[str(x)])
        bound=T.derive_exact_nonnegative_optimization(spec)
        for weights in product((Q(0),Q(1,10)),repeat=4):
            model=dict(kind='finite_exclusion_coupling',vertices=names,edges=edges,weights=list(map(str,weights)),mask=[v for v,p in zip(names,pts) if abs(p-x)<1])
            opt=T.derive_exact_nonnegative_optimization(model)
            assert T.verify_exact_nonnegative_optimization(opt)['verified']
            assert Q(opt['certificate']['value'])<=Q(bound['levels'][1]['upper_bound'])
    no=T.derive_exact_nonnegative_optimization(dict(base,insertion_center=['-10']))
    assert no['upper_bound']=='0'
    zero=T.derive_exact_nonnegative_optimization(dict(base,activity_cap='0'))
    assert zero['upper_bound']=='0'
    wide=T.derive_exact_nonnegative_optimization(dict(base,boxes=[box(0,2)],refinement_depth=0,resource_vertex_budget=0,parameter_vertex_budget=0))
    assert len(wide['coarse_partition'])==4 and wide['levels'][0]['coarse_packing_cap']<=4


def test_stage71_local_continuum_and_signed_response(tmp_path, monkeypatch):
    import copy
    import pytest
    from fractions import Fraction as Q
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'science'))
    api=LawSpaceAPI(ROOT)
    models=[dict(kind='local_continuum_lattice_influence',diameter='1',activity_cap='1/25',cell_sides=['1/2']*3),
            dict(kind='local_continuum_box_influence',boxes=[{'lo':['-1/20']*3,'hi':['1/20']*3},
                 {'lo':['19/20','-1/20','-1/20'],'hi':['21/20','1/20','1/20']}],diameter='1',activity_cap='38',insertion_center=['-3/4','0','0']),
            dict(kind='signed_exclusion_perturbation',vertices=list('abc'),weights=['1','2','3'],edges=[['a','b']],comparison_edges=[['a','b'],['b','c']],mask=['a'])]
    for spec in models:
        out=api.derive_exact_nonnegative_optimization(spec); r=out['native_result']
        assert api.verify_exact_nonnegative_optimization(out)['verified']
        bad=copy.deepcopy(r);bad['upper_bound']='0';bad['digest']=digest_payload({k:v for k,v in bad.items() if k!='digest'})
        assert not T.verify_exact_nonnegative_optimization(bad)['verified']
        with pytest.raises(PermissionError,match='EXTERNAL_SOLUTION_FORBIDDEN'):
            api.derive_exact_nonnegative_optimization(dict(spec,expected_solution='0'))
    low=T.derive_exact_nonnegative_optimization(models[0]); assert len(low['neighbor_stencil'])==124 and Q(low['column_sum_bound'])<1
    high=T.derive_exact_nonnegative_optimization(dict(models[0],activity_cap='38'))
    assert high['status']=='OPEN_LOCAL_CONTINUUM_CONTRACTION' and high['upper_bound'] is None
    local=T.derive_exact_nonnegative_optimization(models[1]);
    assert T.derive_exact_nonnegative_optimization(dict(models[1],boxes=models[1]['boxes']+[{'lo':['4','0','0'],'hi':['41/10','1/10','1/10']}]))['upper_bound']==local['upper_bound']
    assert T.derive_exact_nonnegative_optimization(dict(models[1],insertion_center=['-10']*3))['upper_bound']=='0'
    signed=T.derive_exact_nonnegative_optimization(models[2]); assert Q(signed['upper_bound'])<Q(signed['merged_error'])<Q(signed['separate_error'])
    same=T.derive_exact_nonnegative_optimization(dict(models[2],comparison_edges=models[2]['edges'])); assert same['upper_bound']=='0'
    req={'question':'Study local continuum comparison with exact conditional laws', 'dynamics_specification':{'kind':'exact_nonnegative_optimization','optimization_model':models[0]},'commit_resident_state':True}
    res=api.run_autonomous_research(req)['executed_research'];assert res['research_receipt']['exact_replay']['verified']
    assert res['knowledge_commit']['status']=='RESEARCH_ORGAN_EXPERIENCE_COMMITTED'
    assert api.run_autonomous_research(req)['executed_research']['knowledge_commit']['status']=='RESEARCH_ORGAN_EXPERIENCE_ALREADY_RECORDED'


def test_stage71_signed_geometry_and_local_point_controls():
    from itertools import combinations, product
    from fractions import Fraction as Q
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    names=list('abc'); edges=list(map(list,combinations(names,2)))
    for bits in product((0,1),repeat=3):
        e=[x for x,b in zip(edges,bits) if b]; other=[x for x,b in zip(edges,bits) if not b]
        for mask in ([],['a'],['a','b']):
            s=dict(kind='signed_exclusion_perturbation',vertices=names,weights=['1/2','1','2'],edges=e,comparison_edges=other,mask=mask)
            r=T.derive_exact_nonnegative_optimization(s); assert T.verify_exact_nonnegative_optimization(r)['verified']
            assert Q(r['upper_bound'])<=Q(r['merged_error'])<=Q(r['separate_error'])
            for k,ed in [('original_response',e),('comparison_response',other)]:
                point=T.derive_exact_nonnegative_optimization(dict(kind='finite_exclusion_coupling',vertices=names,weights=s['weights'],edges=ed,mask=mask))
                assert point['certificate']['value']==r[k]['value']
    def box(a,b):return {'lo':[str(a)],'hi':[str(b)]}
    base=dict(kind='local_continuum_box_influence',boxes=[box(0,Q(1,5)),box(1,Q(6,5)),box(2,Q(11,5))],diameter='1',activity_cap='1',insertion_center=['-4/5'])
    bound=T.derive_exact_nonnegative_optimization(base); assert T.verify_exact_nonnegative_optimization(bound)['verified']
    for positions in product(*[(Q(j)+Q(1,20),Q(j)+Q(3,20)) for j in range(3)]):
        e=[[names[i],names[j]] for i,j in combinations(range(3),2) if abs(positions[i]-positions[j])<1]
        mask=[v for v,x in zip(names,positions) if abs(x+Q(4,5))<1]
        for w in product(('0','1/5'),repeat=3):
            point=T.derive_exact_nonnegative_optimization(dict(kind='finite_exclusion_coupling',vertices=names,weights=list(w),edges=e,mask=mask))
            assert Q(point['certificate']['value'])<=Q(bound['upper_bound'])


def test_stage72_translated_block_native_comparison(tmp_path, monkeypatch):
    import copy
    import pytest
    from fractions import Fraction as Q
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'science'))
    api=LawSpaceAPI(ROOT)
    base=dict(kind='translated_block_exclusion_family',geometry='lattice_graph',block_shape=[3],activity_cap='4293/2000',parameter_vertex_budget=3,partition_count=1,neighbor_offsets=[[-1],[1]])
    low=api.derive_exact_nonnegative_optimization(base); r=low['native_result']
    assert r['status']=='EXACT_TRANSLATED_BLOCK_UNIFORM_BOUND' and Q(r['contraction_margin'])>0
    assert api.verify_exact_nonnegative_optimization(low)['verified']
    assert sum(row['exterior_count'] for row in r['local_responses'])==2
    bad=copy.deepcopy(r);bad['upper_bound']='0';bad['digest']=digest_payload({k:v for k,v in bad.items() if k!='digest'})
    assert not T.verify_exact_nonnegative_optimization(bad)['verified']
    with pytest.raises(PermissionError,match='EXTERNAL_SOLUTION_FORBIDDEN'):
        api.derive_exact_nonnegative_optimization(dict(base,expected_solution='0'))
    one=T.derive_exact_nonnegative_optimization(dict(base,block_shape=[1])); assert one['status']=='OPEN_TRANSLATED_BLOCK_CONTRACTION' and one['upper_bound'] is None
    assert not T.verify_exact_nonnegative_optimization(one)['verified']
    assert T.derive_exact_nonnegative_optimization(dict(base,activity_cap='0'))['upper_bound']=='0'
    req={'question':'Research collective block responses in translation invariant interaction geometry with arbitrary inhomogeneous activities', 'dynamics_specification':{'kind':'exact_nonnegative_optimization','optimization_model':base},'commit_resident_state':True}
    res=api.run_autonomous_research(req)['executed_research'];assert res['research_receipt']['exact_replay']['verified']
    assert res['knowledge_commit']['status']=='RESEARCH_ORGAN_EXPERIENCE_COMMITTED'
    assert api.run_autonomous_research(req)['executed_research']['knowledge_commit']['status']=='RESEARCH_ORGAN_EXPERIENCE_ALREADY_RECORDED'


def test_stage72_block_finite_controls():
    from itertools import product,combinations
    from fractions import Fraction as Q
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    base=dict(kind='translated_block_exclusion_family',geometry='lattice_graph',block_shape=[3],activity_cap='4293/2000',parameter_vertex_budget=3,partition_count=1,neighbor_offsets=[[-1],[1]])
    r=T.derive_exact_nonnegative_optimization(base); bound=Q(r['upper_bound'])
    # Global point controls include deleted domain vertices (zero weight),
    # arbitrary nonuniform activities and every physical closed-neighborhood mask.
    names=list('abcde'); edges=[[names[i],names[i+1]] for i in range(4)]
    for w in product(('0','4293/2000'),repeat=5):
        for i in range(5):
            spec=dict(kind='finite_exclusion_coupling',vertices=names,edges=edges,weights=list(w),mask=[names[j] for j in range(5) if abs(j-i)<=1])
            result=T.derive_exact_nonnegative_optimization(spec)
            assert Q(result['certificate']['value'])<=bound
    continuum=dict(kind='translated_block_exclusion_family',geometry='continuum_boxes',block_shape=[2,1,1],activity_cap='3/20',parameter_vertex_budget=2,partition_count=1,cell_sides=['1/10']*3,diameter='1')
    c=T.derive_exact_nonnegative_optimization(continuum)
    assert c['packing_cap']==1 and c['status']=='EXACT_TRANSLATED_BLOCK_UNIFORM_BOUND'
    assert T.verify_exact_nonnegative_optimization(c)['verified']
    assert c['single_insertion_source_sum']!=c['exterior_influence_sum']
    high=T.derive_exact_nonnegative_optimization(dict(continuum,activity_cap='38',cell_sides=['1/4']*3))
    assert high['status']=='OPEN_TRANSLATED_BLOCK_CONTRACTION'

    multi=T.derive_exact_nonnegative_optimization(dict(continuum,block_shape=[3,1,1],cell_sides=['1/2']*3,activity_cap='1/1000',parameter_vertex_budget=3))
    assert multi['packing_cap']==3 and multi['status']=='EXACT_TRANSLATED_BLOCK_UNIFORM_BOUND'
    assert T.verify_exact_nonnegative_optimization(multi)['verified']


def test_stage73_joint_block_research_and_provenance(tmp_path, monkeypatch):
    import copy
    import pytest
    from fractions import Fraction as Q
    from itertools import product
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'science'))
    api=LawSpaceAPI(ROOT)
    spec=dict(kind='joint_translated_block_exclusion_family',block_shapes=[[2]],neighbor_offsets=[[-1],[1]],activity_levels=['0','4293/2000'],continuous_cover=False,window_vertex_budget=8,context_budget=1000)
    receipt=api.derive_exact_nonnegative_optimization(spec); r=receipt['native_result']
    assert r['status']=='EXACT_JOINT_BLOCK_UNIFORM_BOUND' and Q(r['contraction_margin'])>0
    assert api.verify_exact_nonnegative_optimization(receipt)['verified']
    assert r['context_count']==len(r['context_rows'])
    # Independently check every flow and the sign-composition identities. The
    # pooled dual witnesses prove additivity when no strict improvement occurs.
    states=r['states']; arcs=r['arcs']; idx={v:i for i,v in enumerate(states)}; certs=r['flow_certificates']
    for c in certs.values():
        b=list(map(Q,c['balance']));f=list(map(Q,c['primal']));y=list(map(Q,c['dual']));d=[Q(0)]*len(states)
        for (u,v),x in zip(arcs,f):d[idx[u]]+=x;d[idx[v]]-=x
        assert d==b and min(f)>=0 and all(y[idx[u]]-y[idx[v]]<=1 for u,v in arcs)
        assert sum(f)==sum(x*z for x,z in zip(b,y))==Q(c['value'])
    for row in r['context_rows']:
        joint=certs[row['pooled_certificate']]; separate=[certs[x] for x in row['block_certificates']]
        assert list(map(Q,joint['balance']))==[sum(Q(x['balance'][i]) for x in separate) for i in range(len(states))]
        assert Q(joint['value'])<=sum(Q(x['value']) for x in separate)
    bad=copy.deepcopy(r);bad['contraction_margin']='1';bad['digest']=digest_payload({k:v for k,v in bad.items() if k!='digest'})
    assert not T.verify_exact_nonnegative_optimization(bad)['verified']
    with pytest.raises(PermissionError,match='EXTERNAL_SOLUTION_FORBIDDEN'):
        api.derive_exact_nonnegative_optimization(dict(spec,expected_solution='0'))
    for key in ('window_vertex_budget','context_budget'):
        q=T.derive_exact_nonnegative_optimization(dict(spec,**{key:1}));assert q['status'].startswith('OPEN') and q['upper_bound'] is None
    req={'question':'Research collective signed flows of overlapping translated heat bath blocks', 'dynamics_specification':{'kind':'exact_nonnegative_optimization','optimization_model':spec},'commit_resident_state':True}
    res=api.run_autonomous_research(req)['executed_research'];assert res['research_receipt']['exact_replay']['verified']
    assert res['knowledge_commit']['status']=='RESEARCH_ORGAN_EXPERIENCE_COMMITTED'
    assert api.run_autonomous_research(req)['executed_research']['knowledge_commit']['status']=='RESEARCH_ORGAN_EXPERIENCE_ALREADY_RECORDED'
    # Controls against the existing point optimizer, including missing domain
    # vertices and mask support. No finite control is used to infer uniformity.
    names=list('abcd'); edges=[list(x) for x in ('ab','bc','cd')]
    for w in product(spec['activity_levels'],repeat=4):
        for j in range(4):
            c=T.derive_exact_nonnegative_optimization(dict(kind='finite_exclusion_coupling',vertices=names,edges=edges,weights=list(w),mask=[names[i] for i in range(4) if abs(i-j)<=1]))
            assert Q(c['certificate']['value'])<=Q(r['upper_bound'])
    interval=dict(spec,activity_levels=['0','1/20','1/10'],continuous_cover=True)
    g=T.derive_exact_nonnegative_optimization(interval);assert g['status']=='EXACT_JOINT_BLOCK_UNIFORM_BOUND' and Q(g['grid_remainder'])>0
    for w in product(('1/40','3/40'),repeat=4):
        c=T.derive_exact_nonnegative_optimization(dict(kind='finite_exclusion_coupling',vertices=names,edges=edges,weights=list(w),mask=['b','c','d']))
        assert Q(c['certificate']['value'])<=Q(g['upper_bound'])


def test_stage73_powered_block_kernel_contract():
    from fractions import Fraction as Q
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as F
    b=dict(kind='finite_block_kernel_power',vertices=list('abcde'),edges=[list(s) for s in ('ab','bc','cd','de','ea')],weights=['4293/2000']*5,mask=['a','b','e'],blocks=[[s] for s in 'abcde'],steps=8)
    r=T.derive_exact_nonnegative_optimization(b);assert r['status']=='EXACT_FINITE_POWER_CONTRACTION'
    assert all(Q(row['contraction_coefficient'])>=1 for row in r['power_rows'][:-1]) and Q(r['power_rows'][-1]['contraction_coefficient'])<1
    assert T.verify_exact_nonnegative_optimization(r)['verified']
    p=list(map(Q,r['stationary_measures'][0]));P=[list(map(Q,row)) for row in r['kernel']];n=len(p);g=Q(r['spectral_gap_lower_bound'])
    # Verify the claimed finite Poincare bound with an independent exact PSD
    # check, not the transport solver that produced the contraction estimate.
    matrix=[[p[i]*((1-g)*int(i==j)-P[i][j])+g*p[i]*p[j] for j in range(n)] for i in range(n)]
    den=__import__('math').lcm(*(v.denominator for row in matrix for v in row)); G=[[str(v*den) for v in row] for row in matrix]
    assert F._verify_rational_quadratic_form_psd({'matrix':G})['verified']
    o=T.derive_exact_nonnegative_optimization(dict(b,steps=1));assert o['status']=='OPEN_FINITE_POWER_CONTRACTION' and not T.verify_exact_nonnegative_optimization(o)['verified']


def test_stage74_deep_word_address_and_resume():
    from source.organs.mathematics.mathematical_invention import AutonomousMathematicalCandidateBirthEngine as E
    from itertools import product
    import json
    # Every finite nonempty word/support pair has a unique address.
    for n in range(1,5):
        for word in product(range(3),repeat=n):
            code=int('1'+'1'.join('0'*i for i in word),2)
            for mask in range(8):
                shell=code-1+mask; rank=shell*(shell+1)//2+mask
                assert E._composition_address(rank)==(word,mask)
    engine=E(); q='Research arbitrary exact operator compositions and their proof obligations.'
    opts=dict(axis_birth_budget_per_epoch=4,candidate_budget_per_epoch=5)
    first=engine.search(question=q,epoch_budget=12,**opts)
    resumed=E().search(question=q,continuation=json.loads(json.dumps(first['continuation'])),epoch_budget=4,**opts)
    def addresses(r): return [c['representation_signature']['composition_address'] for c in r['candidates'] if 'composition_address' in c['representation_signature']]
    assert addresses(first)==list(range(12)) and addresses(resumed)==list(range(12,16))
    assert max(r['representation_depth'] for r in resumed['epoch_receipts'])==17
    assert resumed['continuation']['fixed_representation_depth_ceiling'] is None
    assert not resumed['claim_boundary']['generated_candidate_is_proof']
    # High finite address does not require enumeration of all smaller ranks.
    word=(0,)*80; code=int('1'+'1'.join('0'*i for i in word),2); shell=code-1
    assert E._composition_address(shell*(shell+1)//2)==(word,0)


def test_stage74_original_obligation_fifo_and_policy(tmp_path):
    from types import SimpleNamespace
    from source.organs.research.research_cycle import ScientificResearchCycleOwner as O
    from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel, AutonomousMathematicalCandidateBirthEngine as E
    from source.organs.foundation.execution_policy import validate_execution_policy,load_execution_policy
    import pytest
    policy=load_execution_policy(ROOT)
    for key,value in [('deep_mathematical_search_required',False),('fair_original_obligation_revisit_required',False),('scientific_search_ceiling',10)]:
        with pytest.raises(PermissionError): validate_execution_policy(dict(policy,**{key:value}))
    # Original native generator outputs are used without supplying a new target law.
    kernel=MathematicalInventionKernel(tmp_path); engine=E()
    q='Investigate exact structures and their global applicability.'
    opts=dict(epoch_budget=1,axis_birth_budget_per_epoch=4,candidate_budget_per_epoch=5)
    s=engine.search(question=q,**opts)
    owner=SimpleNamespace(adaptive=SimpleNamespace(invention=kernel),_deep_search_candidates={})
    first=O._discharge_mathematical_frontier(owner,s,execution_budget=2)
    old={c['candidate_id'] for c in s['candidates']}
    cursor=first['continuation']; checked=[]; completed=[]
    for _ in range(5):
        born=engine.search(question=q,continuation=cursor,**opts)
        r=O._discharge_mathematical_frontier(owner,born,execution_budget=2);cursor=r['continuation']
        att=r['deep_search_attention'];checked+=att['selected_original_obligations'];completed+=att['executed_original_obligations']
    assert len(checked)==5 and len({tuple(x) for x in checked})==5
    assert all(x[0] in old for x in checked)
    assert completed and all(x[0] in old for x in completed)
    assert not set(map(tuple,cursor['discharged_obligation_keys'])) & {(x['candidate_id'],x['obligation_id']) for x in cursor['unresolved_obligation_seeds']}
    assert first['proof_obligation_discharge']['claim_boundary']['theorem_closed'] is False


def test_stage74_executable_ordered_block_words(tmp_path,monkeypatch):
    from fractions import Fraction as Q
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    from itertools import product
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'science'))
    api=LawSpaceAPI(ROOT)
    b=dict(kind='finite_block_kernel_power',vertices=list('abc'),edges=[list(s) for s in ('ab','bc')],weights=['4293/2000']*3,mask=['a'],blocks=[['a','b'],['b','c']],steps=1,composition_start=0,composition_budget=14)
    req={'question':'Research ordered finite compositions of overlapping conditional operators', 'dynamics_specification':{'kind':'exact_nonnegative_optimization','optimization_model':b},'commit_resident_state':False}
    result=api.run_autonomous_research(req)['executed_research'];assert result['exact_replay']['verified']
    r=result['exact_derivation']['native_result']; c=r['composition_search']; assert c['status']=='EXACT_FINITE_WORD_CONTRACTION'
    assert [row['block_indices'] for row in c['rows']]==[list(w) for k in range(1,4) for w in product(range(2),repeat=k)]
    assert c['next_address']==14 and not c['search_complete'] and c['fixed_depth_ceiling'] is None
    assert all(Q(x['contraction_coefficient'])>=1 for x in c['rows'][:2]) and any(Q(x['contraction_coefficient'])<1 for x in c['rows'][2:])
    next_spec=dict(c['continuation_premises'],composition_budget=2); nxt=T.derive_exact_nonnegative_optimization(next_spec)['composition_search']
    assert [x['address'] for x in nxt['rows']]==[14,15] and all(x['composition_depth']==4 for x in nxt['rows'])
    # Real executable composition at a higher address, not just a program label.
    deep=T.derive_exact_nonnegative_optimization(dict(b,composition_start=2**8-2,composition_budget=1))
    assert deep['composition_search']['rows'][0]['composition_depth']==8
    assert T.verify_exact_nonnegative_optimization(deep)['verified']
    # Elementary independent flow verification for all generated certificates.
    states=r['states'];idx={v:i for i,v in enumerate(states)};arcs=r['arcs']
    for f in r['flow_certificates'].values():
        mass=list(map(Q,f['balance']));primal=list(map(Q,f['primal']));dual=list(map(Q,f['dual']));div=[Q(0)]*len(states)
        for (u,v),x in zip(arcs,primal): div[idx[u]]+=x;div[idx[v]]-=x
        assert div==mass and min(primal)>=0 and all(dual[idx[u]]-dual[idx[v]]<=1 for u,v in arcs)
        assert sum(primal)==sum(x*y for x,y in zip(mass,dual))==Q(f['value'])
    # A word certificate can succeed even when the mixture has no certificate.
    # This address is a regression control, not a purported autonomous discovery.
    singleton=dict(b,blocks=[['a'],['b'],['c']],composition_start=503,composition_budget=1)
    sr=T.derive_exact_nonnegative_optimization(singleton)
    assert Q(sr['power_rows'][0]['contraction_coefficient'])>=1
    assert sr['status']=='EXACT_FINITE_WORD_CONTRACTION' and sr['spectral_gap_lower_bound']=='0'
    assert sr['composition_search']['rows'][0]['block_indices']==[0,1,2,0,1,2]
    assert T.verify_exact_nonnegative_optimization(sr)['verified']


def test_stage77_joint_block_rate_minimax_replay(tmp_path, monkeypatch):
    """The rate coordinates are searched, not supplied as a target optimizer."""
    from fractions import Fraction as Q
    from copy import deepcopy
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path/'science'))
    api=LawSpaceAPI(ROOT)
    spec=dict(kind='joint_translated_block_exclusion_family',block_shapes=[[1],[2]],neighbor_offsets=[[-1],[1]],activity_levels=['0','4293/2000'],continuous_cover=False,window_vertex_budget=8,context_budget=1000)
    old=T.derive_exact_nonnegative_optimization(spec)
    r=api.derive_exact_nonnegative_optimization(dict(spec,rate_search_budget=4)); n=r['native_result']; rate=n['rate_search']
    assert Q(n['upper_bound'])<Q(old['upper_bound']) and api.verify_exact_nonnegative_optimization(r)['verified']
    assert rate['optimal_certified_objective'] and rate['alpha_lower_for_certified_objective']==rate['alpha_upper_for_certified_objective']
    assert not old.get('rate_search') and T.derive_exact_nonnegative_optimization(dict(spec,rate_search_budget=0))['upper_bound']==old['upper_bound']
    assert all(T.verify_exact_nonnegative_optimization(t['minimax_relaxation'])['verified'] for t in rate['trials'])
    counts=rate['template_affected_counts'];groups=[[i for i,b in enumerate(n['affected_blocks']) if b['template']==j] for j in range(len(counts))]
    cert=n['flow_certificates']; states=n['states']; ix={s:i for i,s in enumerate(states)}; arcs=n['arcs']
    for t in rate['trials']:
        lam=list(map(Q,t['affected_rate_fractions'])); assert min(lam)>=0 and sum(lam)==1
        assert list(map(Q,t['per_translation_rates']))==[v/c for v,c in zip(lam,counts)]
        costs=[]
        for row,d in zip(n['context_rows'],t['context_flow_certificates']):
            c=cert[d];b=list(map(Q,c['balance']));f=list(map(Q,c['primal']));y=list(map(Q,c['dual']));div=[Q(0)]*len(states)
            for (u,v),x in zip(arcs,f):div[ix[u]]+=x;div[ix[v]]-=x
            assert div==b and min(f)>=0 and all(y[ix[u]]-y[ix[v]]<=1 for u,v in arcs)
            assert sum(f)==sum(x*v for x,v in zip(b,y))==Q(c['value'])
            assert b==[sum(lam[j]*sum(Q(cert[row['block_certificates'][i]]['balance'][p]) for i in g)/len(g) for j,g in enumerate(groups)) for p in range(len(states))]
            costs.append(Q(c['value']))
        assert Q(t['alpha_upper'])==max(costs)+Q(t['normalized_grid_remainder'])
        if t['upper_bound'] is not None:assert Q(t['upper_bound'])*(1-Q(t['alpha_upper']))==Q(t['normalized_mask_source_bound'])
    bad=deepcopy(n); bad['rate_search']['alpha_upper_for_certified_objective']='0';bad['digest']=digest_payload({k:v for k,v in bad.items() if k!='digest'})
    assert not T.verify_exact_nonnegative_optimization(bad)['verified']


def test_stage78_configuration_metric_native_birth_and_replay(tmp_path, monkeypatch):
    """Positive metric discovery changes the transport cost, not the physical goal."""
    from fractions import Fraction as Q
    from copy import deepcopy
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path/'science'))
    api=LawSpaceAPI(ROOT)
    spec=dict(kind='finite_block_kernel_power',vertices=list('abcde'),edges=list(map(list,('ab','bc','cd','de','ea'))),weights=['4293/2000']*5,mask=['a'],blocks=[[s] for s in 'abcde'],steps=1)
    old=T.derive_exact_nonnegative_optimization(spec);assert old['status']=='OPEN_FINITE_POWER_CONTRACTION'
    r=api.derive_exact_nonnegative_optimization(dict(spec,metric_search_budget=2));n=r['native_result'];m=n['metric_search']
    assert n['status']=='EXACT_FINITE_METRIC_CONTRACTION' and api.verify_exact_nonnegative_optimization(r)['verified']
    assert m['unit_metric_upper_bound'] is None and not m['uniform_metric_distortion_proved']
    states=n['states'];ix={s:i for i,s in enumerate(states)};edges=list(map(tuple,m['edges']));ei={e:i for i,e in enumerate(edges)};arcs=n['arcs']
    for c in m['flow_certificates'].values():
        ell=list(map(Q,c['edge_lengths']));cost=[ell[ei[tuple(sorted(e))]] for e in arcs];f=list(map(Q,c['primal']));y=list(map(Q,c['dual']));b=list(map(Q,c['balance']));div=[Q(0)]*len(states)
        for (u,v),x in zip(arcs,f):div[ix[u]]+=x;div[ix[v]]-=x
        assert min(ell)>=1 and min(f)>=0 and div==b and all(y[ix[u]]-y[ix[v]]<=k for (u,v),k in zip(arcs,cost))
        assert sum(x*k for x,k in zip(f,cost))==sum(x*k for x,k in zip(b,y))==Q(c['value'])
    for t in m['rows']:
        l=list(map(Q,t['edge_lengths']));a=max(Q(m['flow_certificates'][h]['value'])/k for h,k in zip(t['adjacent_flow_certificates'],l));b=max(Q(m['flow_certificates'][h]['value']) for _,h in t['source_flow_certificates'])
        assert a==Q(t['contraction_coefficient']) and b==Q(t['source_norm'])
        if a<1:assert Q(t['physical_upper_bound'])*(1-a)*min(l)==b
    bad=deepcopy(n);bad['metric_search']['physical_upper_bound']='0';bad['digest']=digest_payload({k:v for k,v in bad.items() if k!='digest'})
    assert not T.verify_exact_nonnegative_optimization(bad)['verified']
    chain=dict(spec,vertices=list('abc'),edges=[['a','b'],['b','c']],weights=['4293/2000']*3,blocks=[['a','b'],['b','c']],metric_search_budget=1,metric_rate_denominator=3)
    assert T.derive_exact_nonnegative_optimization(chain)['metric_search']['rates_examined']==5


def test_stage78_local_metric_uniform_contexts_and_physical_bounds():
    """Finite-volume restriction and zero activities cannot be shortcut vertices."""
    from fractions import Fraction as Q
    from itertools import product
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    spec=dict(kind='joint_translated_block_exclusion_family',block_shapes=[[2]],neighbor_offsets=[[-1],[1]],activity_levels=['0','4293/2000'],continuous_cover=False,window_vertex_budget=10,context_budget=2000,metric_offsets=[[-2]],metric_search_budget=1,metric_uses_site_activity=True)
    r=T.derive_exact_nonnegative_optimization(spec);assert r['status']=='EXACT_JOINT_BLOCK_UNIFORM_BOUND' and T.verify_exact_nonnegative_optimization(r)['verified']
    states=r['states'];ix={s:i for i,s in enumerate(states)};arcs=r['arcs'];types=r['metric_types'];window=list(map(tuple,r['window']));halo=list(map(tuple,r['metric_halo']));patterns=2;levels=list(map(Q,spec['activity_levels']))
    for t in r['metric_trials']:
        ell=list(map(Q,t['metric_lengths']));rate=list(map(Q,t['rates']));err=Q(t['normalized_grid_error_per_unit_maximum']);max_a=Q(0)
        for row,h in zip(r['contexts'],t['context_flow_certificates']):
            c=r['flow_certificates'][h];b=list(map(Q,c['balance']));f=list(map(Q,c['primal']));y=list(map(Q,c['dual']));div=[Q(0)]*len(states);cost=[]
            assert c['arc_indices']==row['arc_indices'] and c['halo_state']==row['halo_state'] and c['edge_type_lengths']==t['metric_lengths']
            assert b==[sum(w*Q(v[i]) for w,v in zip(rate,row['type_balances'])) for i in range(len(states))]
            for i,j,x in zip(c['arc_indices'],c['arc_metric_types'],f):
                u,v=arcs[i];assert (u|v)&~row['flow_support']==0
                site=(u^v).bit_length()-1;coord=(window[site][0]-2,);p=(u>>window.index(coord)&1) if coord in window else (row['halo_state']>>halo.index(coord)&1)
                assert j==p+patterns*levels.index(Q(row['weights'][site]));cost.append(ell[j]);div[ix[u]]+=x;div[ix[v]]-=x;assert y[ix[u]]-y[ix[v]]<=ell[j]
            assert div==b and min(f,default=Q(0))>=0 and sum(x*y for x,y in zip(f,cost))==sum(x*y for x,y in zip(b,y))==Q(c['value'])
            max_a=max(max_a,(Q(c['value'])+err*max(ell))/ell[row['source_metric_type']])
        assert max_a==Q(t['contraction_coefficient'])
        if max_a<1:assert Q(t['physical_upper_bound'])*(1-max_a)*min(ell)==Q(t['normalized_mask_source_per_unit_maximum'])*max(ell)
    # All four-site inhomogeneous alphabet configurations, including holes.
    for weights in product(spec['activity_levels'],repeat=4):
        for j in range(4):
            model=dict(kind='finite_exclusion_coupling',vertices=list('abcd'),edges=[list(v) for v in ('ab','bc','cd')],weights=list(weights),mask=[v for i,v in enumerate('abcd') if abs(i-j)<=1])
            cert=T.derive_exact_nonnegative_optimization(model);assert cert['status']=='EXACT_OPTIMUM' and Q(cert['certificate']['value'])<=Q(r['upper_bound'])
    assert T.derive_exact_nonnegative_optimization(dict(spec,window_vertex_budget=1))['status']=='OPEN_JOINT_BLOCK_CONTRACTION'


def test_indexed_scientific_memory_preserves_owner_contracts(tmp_path):
    """Both existing owners operate on the same physical store; no shadow ledger."""
    import hashlib, sqlite3, json
    import pytest
    from types import SimpleNamespace
    from source.organs.foundation.schema import (canonical_json, digest_payload,
        load_json_bounded, migrate_scientific_documents, publish_indexed_state)
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner as P
    from source.ai.knowledge_evolution import _empty_state, _load_state, _append_state
    p=tmp_path/'scientific-continuity-v1/persistent_research_portfolio.json'
    k=tmp_path/'ATLAS_UNIFIED_MATHEMATICAL_SCIENCE/universal_knowledge_state.json'
    for path in (p,k): path.parent.mkdir()
    initial=P._fresh(); initial['entries']={'a':{'candidate_id':'a'}}
    initial['digest']=digest_payload(initial)
    p.write_text(canonical_json(initial)+'\n',encoding='utf-8')
    ks=_empty_state(); k.write_text(json.dumps(ks,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    original={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in (p,k)}
    result=migrate_scientific_documents((p,k))
    assert {name.split('/')[-1]:r['sha256'] for name,r in result.items()}==original
    assert load_json_bounded(p)==initial and _load_state(k)==ks
    owner=P(SimpleNamespace(external_state_path=lambda *a:p))
    working=owner._load_for_update(); working['entries']['b']={'candidate_id':'b'}
    owner.commit(working,expected_digest=initial['digest'])
    current=owner.load(); assert set(current['entries'])=={'a','b'}
    assert owner.verify_replay()['event_count']==1
    with pytest.raises(ValueError,match='STALE_SCIENTIFIC_STATE_EXPECTED_DIGEST'):
        owner.commit(working,expected_digest=initial['digest'])
    _append_state(k,'research_axis_proposals',{'qualification_fixture':True})
    assert _load_state(k)['research_axis_proposals']==[{'qualification_fixture':True}]
    assert owner.load()==current
    def aborted():
        yield b'x'*(1<<20)
        raise RuntimeError('injected failure')
    with pytest.raises(RuntimeError,match='injected failure'):
        publish_indexed_state(p,aborted())
    assert owner.load()==current
    marker=p.read_bytes(); p.unlink()
    with pytest.raises(ValueError,match='missing scientific state marker'):
        owner.load()
    p.write_bytes(marker)
    db=tmp_path/'scientific-memory.sqlite3'
    with sqlite3.connect(db) as conn:
        conn.execute("UPDATE blocks SET packed=? WHERE hash=(SELECT hash FROM document_blocks WHERE name LIKE '%persistent_research_portfolio.json' LIMIT 1)",(b'bad',))
    with pytest.raises(ValueError,match='damaged scientific block|scientific block integrity mismatch'):
        owner.load()


def test_compact_operator_frontier_exact_legacy_continuation():
    import copy
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as V
    from source.organs.foundation.schema import digest_payload
    model={'representation':'rational_matrix','coordinates':['x','y'],'generators':{'a':[['0','1'],['0','0']],'b':[['0','0'],['1','0']]},'closure':'associative'}
    old=T.close_exact_operator_algebra(model=model,action_budget=2)
    compact=T.close_exact_operator_algebra(model=model,action_budget=2,compact_frontier=True)
    assert old['basis']==compact['basis'] and old['origins']==compact['origins']
    assert old['free_algebra']==compact['free_algebra']
    assert T.operator_pending_count(compact)==len(old['pending_pairs'])
    assert V.verify_operator_algebra(model=model,certificate=compact)['verified']
    migrated=T.close_exact_operator_algebra(model=model,action_budget=1,previous=old,compact_frontier=True)
    direct=T.close_exact_operator_algebra(model=model,action_budget=3,compact_frontier=True)
    assert migrated==direct
    for key in ('pending_pairs','relations'):
        bad=copy.deepcopy(direct)
        if key=='pending_pairs': bad[key]['start']+=1
        else: bad[key][0]['coordinates']['dimension']+=1
        bad['digest']=digest_payload({k:v for k,v in bad.items() if k!='digest'})
        assert not V.verify_operator_algebra(model=model,certificate=bad)['verified']
    final=T.close_exact_operator_algebra(model=model,action_budget=64,previous=direct)
    legacy=T.close_exact_operator_algebra(model=model,action_budget=64)
    assert final['status']=='EXACT_GENERATED_SPAN_CLOSED' and not final['pending_pairs']
    assert V.verify_operator_algebra(model=model,certificate=final)['verified']
    assert final['basis']==legacy['basis'] and final['free_algebra']==legacy['free_algebra']
    assert T.operator_structure_carrier(final)==T.operator_structure_carrier(legacy)
    poly=[{'word':['a','b','a'],'coefficient':'1'}]
    result=T.reduce_operator_polynomial(model=model,certificate=final,polynomial=poly)
    assert V.verify_operator_polynomial(model=model,certificate=final,receipt=result)['verified']


def test_generation_native_research_handoff_read_only(monkeypatch, tmp_path):
    import pytest
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.foundation.schema import digest_payload
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    api=LawSpaceAPI(ROOT)
    old=api.search_phi_next_generation_ai()
    plan=api.search_phi_next_generation_ai(native_research_budget=3,research_question='Discover exact transformations of mathematical representations')
    assert plan['selected_candidate']==old['selected_candidate']
    h=plan['native_research_handoff']; r=h['request']
    assert h['request_digest']==digest_payload(r)
    assert h['execution_method']=='run_autonomous_research'
    assert r['commit_resident_state'] is False and r['include_shared_mathematical_context'] is True
    assert r['proof_obligation_execution_budget']==3 and r['required_domains']==[]
    from source.organs.mathematics.mathematical_invention import AutonomousMathematicalCandidateBirthEngine as E
    for q in ('Preserve verified knowledge and identify operators', 'Сохранить точное знание'):
        assert 'DEPENDENCY_OR_IMPLICATION' not in [row['role'] for row in E._problem_structure(q)['roles']]
    for q in ('If x then y', 'Если x, то y'):
        assert 'DEPENDENCY_OR_IMPLICATION' in [row['role'] for row in E._problem_structure(q)['roles']]
    assert not h['scientific_law_established'] and not h['architecture_established']
    assert not list((tmp_path/'state').rglob('*.json'))
    with pytest.raises(ValueError):
        api.search_phi_next_generation_ai(native_research_budget=True)


def test_joint_connector_carrier_from_exact_interfaces(tmp_path, monkeypatch):
    import pytest
    from source.organs.mathematics.mathematical_invention import MorphismDiscoveryOwner as M, FormalMathematicalVerificationOwner as V, TypedObservableEvolutionCalculus as T, MathematicalInventionKernel as K
    from source.organs.research.research_cycle import ScientificResearchCycleOwner as R, PersistentResearchPortfolioOwner as P
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.foundation.schema import digest_payload
    import sympy as sp
    def obj(name,values):
        body={'symbol':name,'definition':'declared exact action','domain':'Q^2','codomain':'Q^2','binding_roles':['TEST'],
              'exact_operator_model':{'representation':'rational_matrix','coordinates':['x','y'],'generators':{'D':values},'closure':'lie'}}
        return {**body,'digest':digest_payload(body)}
    a,b,c=obj('a',[[1,0],[0,2]]),obj('b',[[2,0],[0,1]]),obj('c',[[1,1],[0,2]])
    k=K(tmp_path); published=[]
    for i,ds in enumerate(((a,b),(b,c))):
        registry={d['symbol']:{'definition_input':d} for d in ds}
        refs=[{'axis_id':d['symbol'],'definition_digest':d['digest'],'model_digest':digest_payload(d['exact_operator_model']),'domain':d['domain'],'codomain':d['codomain']} for d in ds]
        ob={'obligation_id':'OB','status':'UNRESOLVED','kind':'DERIVE_OR_REFUTE_TYPED_INTERSPACE_CONNECTOR','participating_definitions':refs}
        out=k.proof_discharge.discharge(candidates=[{'candidate_id':'TEST','proof_obligations':[ob]}],definition_registry=registry,execution_budget=1)
        published+=R._verified_connector_candidates(None,question='joint test '+str(i),discharge=out)
    assert len(published)==2
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    api=LawSpaceAPI(ROOT); p=P(api.runtime)
    p._import_executed_mathematical_candidate_objects(candidates=published)
    monkeypatch.setenv('ATLAS_CONNECTOR_COEFFICIENT_ALLOCATION','1')
    deferred=api.run_universal_dynamics_research(question='joint test',specification={'kind':'exact_operator_algebra','operator_catalog':{'scope':'joint_connectors','closure':'lie'},'compact_frontier':True},research_budget=128,persist=False)
    assert deferred['status']=='OPEN_RESOURCE_TRANCHE_REQUIRED' and deferred['operator_catalog']['resource_deferred_joint_carriers']
    monkeypatch.delenv('ATLAS_CONNECTOR_COEFFICIENT_ALLOCATION')
    result=api.run_universal_dynamics_research(question='joint test',specification={'kind':'exact_operator_algebra','operator_catalog':{'scope':'joint_connectors','closure':'lie'},'compact_frontier':True},research_budget=128,persist=True)
    c=result['generated_candidate']; model=c['operator_model']; cert=c['exact_operator_algebra']
    assert len(model['coordinates'])==6 and len(c['source_operator_bindings'])==6
    assert V.verify_operator_algebra(model=model,certificate=cert)['verified']
    assert any(sp.Matrix(A)*sp.Matrix(B)!=sp.Matrix(B)*sp.Matrix(A) for A in model['generators'].values() for B in model['generators'].values())
    assert P(LawSpaceAPI(ROOT).runtime).verify_replay()['replay_verified']
    bad=list(model['coordinates']); bad[bad.index(M.connector_joint_interfaces(published[0]['exact_connector_trial'])[0][0])]='unrelated_axis'
    with pytest.raises(ValueError,match='exact typed interface'):
        M.connector_joint_generator(published[0]['exact_connector_trial'],generator='H',coordinates=bad)


def test_exact_sparse_operator_carrier_and_proof_spaces():
    import copy
    import sympy as sp
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as V, MorphismDiscoveryOwner as M
    from source.organs.foundation.schema import digest_payload
    dense={'representation':'rational_matrix','coordinates':['x','y','z'],'closure':'lie','generators':{'a':[[0,1,0],[0,0,0],[0,0,0]],'b':[[0,0,0],[1,0,0],[0,0,0]]}}
    sparse={**dense,'matrix_encoding':'sparse','generators':{k:T._exact_sparse_matrix_record(sp.SparseMatrix(v)) for k,v in dense['generators'].items()}}
    d=T.close_exact_operator_algebra(model=dense,action_budget=100,compact_frontier=True)
    a=T.close_exact_operator_algebra(model=sparse,action_budget=2,compact_frontier=True)
    b=T.close_exact_operator_algebra(model=sparse,action_budget=100,previous=a)
    assert b['status']=='EXACT_GENERATED_SPAN_CLOSED' and b['relations']==d['relations'] and b['origins']==d['origins']
    assert V.verify_operator_algebra(model=sparse,certificate=b)['verified']
    _,_,_,_,decode,_,_,_=T._operator_algebra_model(sparse)
    assert [decode(v).tolist() for v in b['basis']]==[sp.Matrix(v).tolist() for v in d['basis']]
    for key in ('basis','matrix_spaces'):
        bad=copy.deepcopy(b)
        if key=='basis': bad[key][0]['entries'][0][2]='7'
        else: bad[key][0]['kernel']['entries'][0][2]='0'
        bad['digest']=digest_payload({k:v for k,v in bad.items() if k!='digest'})
        assert not V.verify_operator_algebra(model=sparse,certificate=bad)['verified']
    structural=T.operator_structure_carrier(b)
    assert structural['matrix_encoding']=='sparse'
    sm={**structural,'representation':'rational_matrix','closure':'lie'}
    c=T.close_exact_operator_algebra(model=sm,action_budget=100,compact_frontier=True)
    assert V.verify_operator_algebra(model=sm,certificate=c)['verified']
    args={'source_model':sparse,'operator':sparse['generators']['a'],'target_representation':'rational_matrix','target_coordinates':['z','x','y'],'coordinate_identification':None,'target_matrix_encoding':'sparse'}
    mapped=M.transport_exact_operator(**args)
    assert V.verify_exact_operator_transport(**args,transported=mapped)['verified']
    field={**sparse,'representation':'finite_field_matrix','coefficient_domain':{'kind':'prime_field','modulus':5}}
    f=T.close_exact_operator_algebra(model=field,action_budget=100,compact_frontier=True)
    assert V.verify_operator_algebra(model=field,certificate=f)['verified']
