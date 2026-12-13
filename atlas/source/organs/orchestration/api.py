"""Strict AI-facing API over the deterministic law-space runtime."""
from __future__ import annotations

import dataclasses
import importlib
import json
from pathlib import Path
from typing import Any, Dict, Mapping, Sequence

from source.organs.foundation.runtime import LawSpaceRuntime
from source.organs.foundation.schema import digest_payload


class LawSpaceAPI:
    READ_TOOLS = (
        "search_entities", "get_passport", "resolve_symbol", "resolve_constant", "resolve_candidate_quantities", "get_deep_formula_candidates", "find_by_dimensions",
        "find_home_cell", "find_composition_path", "compare_models", "search_candidates", "get_candidate", "search_computational_methods", "search_quantum_method_routes", "get_quantum_method_route", "propose_candidate", "request_next_measurement", "get_neutrino_owner_contract", "get_neutrino_intersection_law_contract", "search_neutrino_source_laws", "get_neutrino_source_law", "search_neutrino_intersection_laws", "get_neutrino_intersection_law", "get_aeronautics_intersection_law_contract", "search_aeronautics_source_laws", "get_aeronautics_source_law", "search_aeronautics_intersection_laws", "get_aeronautics_intersection_law", "compile_aeronautics_intersection_spec", "get_quantum_vacuum_gravity_contract", "search_quantum_vacuum_source_laws", "get_quantum_vacuum_source_law", "search_quantum_vacuum_intersection_laws", "get_quantum_vacuum_intersection_law", "compile_quantum_vacuum_gravity_spec", "get_constraint_atlas_contract", "get_constraint_atlas_qualification", "derive_constraint_atlas_circuit", "scan_constraint_atlas_unknown_frontier", "scan_constraint_atlas_operator_unknown_frontier", "build_constraint_atlas_aeroelastic_projection_bridge", "discover_constraint_atlas_temporal_kernel", "discover_constraint_atlas_spatial_nonlocal_kernel", "get_constraint_atlas_real_gust_aero_lag_discovery", "get_constraint_atlas_real_gust_full_research_cycle", "analyze_constraint_atlas_probe_wing_modal_discriminator", "get_constraint_atlas_probe_wing_modal_discriminator_qualification", "get_constraint_atlas_low_frequency_gust_anomaly_analysis", "get_neutrino_blind_discovery_contract", "get_neutrino_postfreeze_novelty_contract", "compute_neutrino_probability", "get_neutrino_algebraic_contract", "get_neutrino_real_data_contract", "evaluate_neutrino_real_data_candidate", "get_dayabay_likelihood_contract", "get_katrin_likelihood_contract", "get_t2k_likelihood_contract", "get_superk_atmospheric_likelihood_contract", "get_superk_solar_likelihood_contract", "get_neutrino_external_constraints_contract", "get_neutrino_global_contract", "get_scientific_data_ingestion_contract", "get_scientific_research_cycle_contract", "interpret_research_question", "run_scientific_research_cycle", "close_deep_candidate_gamma", "assess_dynamic_axis", "assess_post_derivation_novelty", "rank_experiments_by_information_gain", "get_scientific_promotion_contract", "evaluate_scientific_promotion", "get_scientific_inference_status", "run_scientific_promotion_qualification", "get_axis_modeling_contract", "run_axis_modeling", "explain_axis_regime_failure", "run_axis_modeling_realdata_qualification", "get_dynamic_axis_promotion_contract", "get_dynamic_axis_registry_state", "get_common_scientific_rules_contract", "get_domain_plugin_registry_contract", "list_domain_plugins", "get_domain_plugin_contract", "get_black_hole_lab_contract", "evaluate_black_hole_lab", "run_black_hole_lab_qualification", "get_black_hole_dynamic_contract", "run_black_hole_vaidya_benchmark", "assess_black_hole_dynamic_closure", "get_einstein_dynamics_contract", "analyze_einstein_adaptive_axes", "derive_spherical_einstein_equations", "solve_einstein_exact_sector", "derive_einstein_massless_scalar_system", "run_einstein_massless_scalar_pre_horizon_benchmark", "derive_einstein_massless_scalar_horizon_penetrating_system", "run_einstein_massless_scalar_horizon_formation_benchmark", "run_blind_covariant_operator_search", "derive_frozen_blind_operator_black_hole_solution", "continue_blind_covariant_operator_search_after_prior_art_kill", "get_blind_covariant_operator_postfreeze_assessment", "run_blind_representation_branch_search", "derive_frozen_auxiliary_branch_black_hole_solution", "get_blind_representation_postfreeze_assessment", "continue_auxiliary_branch_after_prior_art_kill", "get_auxiliary_cubic_postfreeze_assessment", "continue_blind_representation_search_after_auxiliary_kill", "run_causal_nonlocal_memory_discriminant", "run_blind_causal_nonlocal_metric_closure_search", "run_frozen_causal_nonlocal_metric_closure_experiment", "get_causal_nonlocal_metric_closure_postfreeze_assessment", "run_causal_nonlocal_metric_closure_qualification", "get_curvature_memory_covariant_closure", "run_curvature_memory_order_reduced_black_hole_experiment", "run_curvature_memory_closure_qualification", "rank_blind_representation_frontier", "run_blind_representation_qualification", "assess_general_4d_einstein_problem", "run_einstein_dynamics_qualification", "get_particle_space_contract", "enumerate_particle_space", "search_particle_space_cells", "get_particle_space_cell", "get_particle_space_postfreeze_summary", "get_particle_space_global_form_summary", "run_particle_space_whole_representation_blind", "run_particle_space_blind_discovery", "close_particle_space_coordinate", "run_particle_space_census_qualification", "get_particle_space_collider_qualification_contract", "evaluate_particle_space_d7_reference", "get_particle_space_recast_technical_gate", "run_particle_space_collider_qualification", "get_particle_candidate_dossier_contract", "list_particle_candidate_dossiers", "get_particle_candidate_dossier", "get_particle_candidate_dossier_postfreeze", "run_particle_candidate_dossier_qualification", "get_scientific_verification_contract", "verify_scientific_evidence_bundle", "resolve_external_scientific_source", "get_post_gate_experiment_portfolio_contract", "rank_post_gate_experiment_portfolio", "post_gate_experiment_quadrants", "get_pharmaceutical_domain_contract", "assess_pharmaceutical_research_record", "get_pharmaceutical_axis_subset", "assess_pharmaceutical_hypothesis", "derive_pharmaceutical_selectivity", "get_pharmaceutical_problem_atlas_contract", "get_pharmaceutical_research_operator_contract", "load_pharmaceutical_problem_atlas", "get_pharmaceutical_problem", "prepare_pharmaceutical_world_cycle", "get_phi_cognitive_core_contract", "get_phi_cognitive_state", "get_phi_communication_contract", "analyze_phi_communication", "synthesize_phi_communication_code", "get_phi_resident_cognitive_contract", "get_phi_resident_state", "scan_phi_open_world", "select_phi_open_world_action", "select_phi_resource_aware_action", "run_phi_missing_representation_blind_world", "select_phi_learned_world_action", "select_phi_contextual_world_action", "prepare_phi_typed_world_action", "run_phi_blind_process_isolation_exam", "run_phi_resident_qualification", "get_phi_knowledge_evolution_contract", "get_phi_knowledge_evolution_state", "birth_phi_discriminating_observable_contract", "assess_phi_candidate_world_binding", "assess_phi_candidate_response_projection", "build_phi_world_attestation", "assess_phi_domain_birth", "assess_phi_axis_lifecycle", "resolve_phi_axis_lifecycle", "discover_phi_cross_domain_bridges", "assess_phi_domain_split", "assess_phi_domain_merge", "run_phi_knowledge_evolution_qualification", "get_phi_mathematical_invention_contract", "discover_phi_unknown_unknown_representation", "synthesize_phi_primitive", "discover_phi_morphism", "assess_phi_controlled_limit", "run_phi_mathematical_invention_qualification", "get_phi_theory_compiler_contract", "synthesize_phi_executable_representation", "compile_phi_theory", "execute_phi_compiled_theory", "run_phi_theory_compiler_qualification", "get_phi_resource_theory_contract", "discover_phi_resource_theory", "run_phi_resource_theory_qualification", "get_phi_discriminating_experiment_contract", "design_phi_discriminating_experiment", "run_phi_discriminating_experiment_qualification", "get_phi_long_horizon_scientific_cycle_contract", "freeze_phi_long_horizon_round", "freeze_phi_observational_theory_round", "revise_phi_observational_theory", "revise_phi_observational_theory_sequential", "run_phi_long_horizon_scientific_cycle_qualification", "run_phi_representation_novelty_benchmark", "get_phi_prospective_external_validation_contract", "run_phi_prospective_external_validation", "run_phi_prospective_external_validation_qualification", "get_phi_generation_transition_contract", "search_phi_next_generation_ai", "run_phi_generation_transition_qualification", "get_phi_reflexive_architecture_contract", "get_phi_architecture_state", "run_phi_reflexive_architecture_qualification", "get_phi_runtime_self_repair_contract", "get_phi_runtime_execution_policy", "get_phi_developmental_open_endedness_contract", "search_phi_developmental_open_endedness", "run_phi_developmental_open_endedness_qualification",
    )
    READ_TOOLS = READ_TOOLS + ("get_persistent_formal_mathematical_frontier", "get_persistent_formal_mathematical_candidate")
    READ_TOOLS = READ_TOOLS + ("get_autonomous_exact_law_progress", "get_autonomous_open_frontier_progress")
    MUTATION_TOOLS = ("run_autonomous_exact_law_cycle", "run_autonomous_open_frontier_cycle")
    READ_TOOLS = READ_TOOLS + ("continue_attested_mathematical_frontier", "derive_typed_coordinate_evolution", "derive_exact_linear_lumping_axes")
    READ_TOOLS = READ_TOOLS + ("derive_exact_symbolic_laws", "verify_exact_symbolic_laws", "derive_exact_nonnegative_optimization", "verify_exact_nonnegative_optimization")
    READ_TOOLS = READ_TOOLS + ("investigate_exact_resonance_lattice",)
    READ_TOOLS = READ_TOOLS + ("derive_exact_variational_dynamics", "verify_exact_variational_dynamics")
    READ_TOOLS = READ_TOOLS + ("collective_coordination", "get_phi_collective_coordination_contract", "search_phi_collective_coordination_architecture", "run_phi_collective_coordination_qualification", "focus_research_question", "search_observations_for_law_candidates", "search_observations_for_function_forms", "discover_residual_function_composition", "predict_residual_function_composition", "get_eda_chip_design_contract", "get_eda_chip_backend_status", "run_eda_chip_design_pilot", "get_scalar_law_birth_current", "get_quantity", "compile_neutrino_multidomain_candidate", "get_adaptive_research_kernel_contract", "advance_adaptive_research", "get_claim_provenance_firewall_contract", "run_energy_space_temperature_axis_control", "run_temperature_energy_adaptive_control", "run_adaptive_research_kernel_qualification", "run_open_void_directed_exploration", "get_science_atlas_core_qualification", "get_universal_law_discovery_contract", "run_universal_law_discovery_qualification", "audit_cross_domain_law_grammar", "run_empirical_multidomain_law_search", "get_tensor_geometry_contract", "run_tensor_geometry_axisymmetric_qualification", "run_axisymmetric_lawvoid_tensor_screen", "get_axisymmetric_lawvoid_postfreeze_assessment", "run_rotating_cubic_euler_solution", "get_rotating_cubic_euler_postfreeze_assessment", "run_tensor_geometry_spin2_odd_qualification", "run_tensor_geometry_horizon_aligned_closure_qualification", "run_tensor_geometry_full_parity_odd_euler_multipole_qualification", "run_spin2_odd_gauge_patch_screen", "get_spin2_odd_postfreeze_assessment", "get_electronic_state_space_search_contract", "search_atomic_electronic_state_space", "run_electronic_many_body_coordinate_blind_experiment", "run_open_ended_periodic_frontier", "run_post118_configuration_identifiability_experiment_design", "run_open_ended_nuclear_binding_decay_world", "get_scientific_axis_space_contract", "search_scientific_axis_space", "get_atlas_law_space_search_contract", "search_atlas_law_space", "qualify_frontier_promotion_path", "get_atlas_dovetail_traversal_state", "get_research_triage_contract", "assess_research_data_quality", "rank_exploration_sandbox", "build_hypothesis_passport", "propose_sandbox_what_if_experiments", "get_hypothesis_council_state", "recommend_hypothesis_council_weights")
    READ_TOOLS = READ_TOOLS + ("plan_interdisciplinary_research_course", "plan_unmeasured_interdisciplinary_frontier", "assess_research_application", "invent_research_computation_method", "audit_law_corpus_executability", "freeze_blind_law_junction", "reveal_blind_law_junction")
    READ_TOOLS = READ_TOOLS + ("map_observational_lawspace_landscape", "get_shared_research_organ_experiences")
    READ_TOOLS = READ_TOOLS + ("design_identifiability_discrimination", "assess_identifiability_discrimination", "execute_archival_identifiability_discrimination")
    REGRESSION_TOOLS = (
        "run_element_compactness_frontier_probe", "run_blind_per_element_reconstruction",
        "run_phi_space_atomic_interior_hole_qualification", "run_autonomous_atomic_frontier",
        "get_frontier_world_attestation", "get_frontier_higher_order_expansion",
    )
    MUTATION_TOOLS = ("run_autonomous_research", "commit_phi_candidate_world_binding", "commit_phi_candidate_response_projection", "execute_phi_candidate_measurement", "commit_phi_domain_birth", "commit_phi_axis_lifecycle", "commit_phi_domain_split", "commit_phi_domain_merge", "promote_dynamic_axis", "run_axis_modeling_with_dynamic_expansion", "run_phi_cognitive_cycle", "run_phi_generated_axis_cycle", "run_phi_resident_heartbeat", "record_phi_world_action_experience", "learn_phi_world_action_model", "learn_phi_contextual_world_action_model", "online_update_phi_world_action_model", "bind_phi_typed_world_action_result", "evolve_phi_resident_ontology", "evolve_phi_higher_order_operator", "run_phi_resident_long_horizon", "run_phi_reflexive_architecture_cycle", "run_phi_runtime_self_repair_cycle", "run_phi_developmental_open_endedness_cycle", "advance_atlas_dovetail_traversal", "record_hypothesis_council_action", "apply_hypothesis_council_weight_recommendation")
    MUTATION_TOOLS = MUTATION_TOOLS + ("run_closed_loop_research", "commit_phi_discriminating_observable_contract", "commit_phi_typed_measurement_projection_contracts", "commit_phi_research_local_unknown_variables", "commit_phi_prediction_freeze_obligations", "commit_phi_prediction_bridge_invention_attempts", "commit_phi_candidate_epistemic_passports", "commit_phi_theory_junction_residuals", "advance_phi_theory_junction_frontier", "acquire_phi_candidate_native_prediction_evidence")
    READ_TOOLS = READ_TOOLS + ("freeze_blind_scientific_trial", "adjudicate_blind_scientific_trial")
    READ_TOOLS = READ_TOOLS + ("freeze_experiment_execution",)
    MUTATION_TOOLS = MUTATION_TOOLS + ("execute_frozen_experiment",)
    READ_TOOLS = READ_TOOLS + (
        "get_phi_compiler_contract", "recover_phi_observation",
        "get_physical_model_selection_contract", "select_physical_model",
        "get_experiment_execution_adapter_contract",
        "get_pi_genesis_bridge_contract", "diagnose_pi_monomial_grammar", "diagnose_pi_pade_phi", "diagnose_multiaxis_operator_genesis",
        "get_multidomain_qg_bridge_status", "get_atlas_organism_state",
        "get_source_provider_capability_registry", "match_source_provider",
        "get_world_trust_registry", "plan_world_evidence_campaign",
        "run_world_closed_loop_campaign", "audit_existing_closed_loop_integration",
        "run_existing_closed_loop_glue", "run_existing_lowering_projection_preflight",
        "compile_required_evidence_routes", "compile_universal_required_evidence_loop",
        "derive_semantic_evidence_needs", "execute_universal_obligation_step",
        "run_universal_obligation_execution_loop", "run_epistemic_metabolism_cycle",
        "evaluate_research_local_theory_lifecycle", "derive_research_local_unknown_variable",
        "get_research_local_unknown_variable_portfolio",
        "prove_phi_typed_measurement_projection", "get_phi_typed_measurement_projection_portfolio",
        "search_ideal_ai_formula_candidates",
        "get_provider_realized_prediction_freeze_worklist", "get_prediction_bridge_invention_portfolio",
        "get_theory_junction_frontier", "get_candidate_epistemic_passport_portfolio",
        "get_open_epistemic_frontier_snapshot",
    )
    MUTATION_TOOLS = MUTATION_TOOLS + ("run_universal_dynamics_research",)
    MUTATION_TOOLS = MUTATION_TOOLS + ("discover_and_retain_phi_morphism",)
    MUTATION_TOOLS = MUTATION_TOOLS + ("run_phi_unknown_law_transition", "run_phi_observation_inferred_generator_transition", "run_phi_typed_open_law_reverse_cycle",)
    MUTATION_TOOLS = MUTATION_TOOLS + ("design_and_enqueue_archival_discrimination", "enqueue_archival_discrimination", "advance_archival_discrimination",)
    READ_TOOLS = READ_TOOLS + ("derive_phi_operational_extension_fiber",)
    READ_TOOLS = READ_TOOLS + ("get_internal_research_method_inventory", "choose_internal_research_methods")
    READ_TOOLS = READ_TOOLS + ("audit_verified_frontier_execution",)
    MUTATION_TOOLS = MUTATION_TOOLS + ("run_verified_frontier_research",)
    READ_TOOLS = READ_TOOLS + ("assess_phi_theory_junction_prediction_readiness",)
    READ_TOOLS = READ_TOOLS + ("synthesize_phi_matrix_polynomial_increment", "synthesize_phi_sparse_causal_query_increments")
    MUTATION_TOOLS = MUTATION_TOOLS + ('run_real_ferroelectric_photocurrent_study', 'run_integrated_ferroelectric_research', 'run_universal_observational_cycle',)
    READ_TOOLS = READ_TOOLS + (
        "get_phi_formal_mathematical_verification_contract", "derive_phi_archive_auxiliary_analytic_lemmas", "compile_phi_semantic_proof_obligation", "synthesize_phi_semantic_bindings",
        "diagnose_phi_representation_class_failure", "birth_phi_representation_language", "birth_phi_meta_language_ontology",
        "decompose_phi_proof", "verify_phi_proof", "analyze_phi_functional_estimate",
        "search_phi_counterexample_regions", "prepare_phi_formal_kernel_handoff", "run_phi_lean_kernel", "verify_phi_external_formal_attestation",
        "get_phi_universal_proof_mechanisms",
    )
    MUTATION_TOOLS = MUTATION_TOOLS + ("commit_phi_universal_proof_mechanism",)
    # ATLAS_RESEARCH_RUNTIME_FINAL_PATCH_004
    READ_TOOLS = READ_TOOLS + (
        "get_research_acceleration_policy", "rank_exploration_sandbox_profiled",
        "run_u5_attempt_one", "run_u5_attempt_batch", "qualify_promotion_candidate",
        "qualify_dynamic_axis_promotion", "accept_engineering_model_for_regime",
        "run_research_acceleration_qualification",
        "get_discriminating_experiment_autopilot_contract",
        "design_discriminating_experiment_autopilot",
        "get_discriminating_measurement_request_queue",
        "get_engineering_model_ledger_state",
        "get_canonical_law_transaction_contract",
        "qualify_scientific_law_transaction",
    )
    MUTATION_TOOLS = MUTATION_TOOLS + (
        "confirm_promotion_authorization", "confirm_dynamic_axis_promotion_authorization",
        "queue_discriminating_experiment_measurement_request",
        "record_engineering_model_acceptance", "revoke_engineering_model_acceptance",
        "commit_scientific_law_promotion",
    )

    READ_TOOLS = READ_TOOLS + (
        "get_autonomous_measurement_adapter_catalog", "plan_autonomous_measurement_request",
        "design_autonomous_experiment_plan", "run_autonomous_experimental_learning_qualification",
        "get_measurement_bus_contract", "freeze_measurement_bus_request", "get_measurement_bus_state",
        "get_scientific_trust_provisioning_contract", "get_scientific_trust_state",
        "validate_scientific_trust_store_document", "get_research_ecosystem_status",
        "get_nasa_exoplanet_archive_tap_contract", "build_nasa_exoplanet_archive_tap_query",
        "get_external_world_attestation_client_contract", "prepare_external_scientific_attestation",
        "finalize_external_scientific_attestation", "run_research_ecosystem_qualification",
        "run_external_evidence_path_qualification",
    )
    MUTATION_TOOLS = MUTATION_TOOLS + (
        "execute_autonomous_measurement_plan", "revise_representation_from_world_measurement",
        "execute_autonomous_world_learning_cycle", "execute_measurement_bus_request",
        "bind_measurement_world_attestation", "request_external_measurement_world_attestation",
    )

    READ_TOOLS = READ_TOOLS + ("assess_frozen_physical_transfer", "get_phi_runtime_startup_diagnostic")

    # Authoritative API capability partition. All methods exposing a persistent
    # research transaction belong to MUTATION_TOOLS even when persist=False is
    # available for an individual read-only preview. Pure mathematical programs
    # and diagnostics remain READ_TOOLS.
    READ_TOOLS = READ_TOOLS + (
        "execute_phi_incremental_integer_program",
        "discover_phi_matched_axis_response",
        "assess_phi_operational_law_geometry",
        "diagnose_phi_gaussian_noise",
    )
    MUTATION_TOOLS = MUTATION_TOOLS + (
        "run_directed_navier_stokes_research",
        "run_autonomous_exact_law_cycle",
        "run_autonomous_open_frontier_cycle",
    )

    FORBIDDEN_AI_ASSIGNMENTS = ("ATLAS_NATIVE", "ESTABLISHED_LAW", "CONFIRMED_CONSTANT", "EXPERIMENT_PASS")
    ALLOWED_AI_STATES = ("PENDING_PROPOSAL", "PENDING_BRIDGE", "PENDING_NORMALIZATION", "PENDING_CELL_ASSIGNMENT")

    def __init__(self, root: str | Path) -> None:
        self.runtime = LawSpaceRuntime(root)

    @staticmethod
    def _require_regression_mode(regression_mode: bool, tool_name: str) -> None:
        if regression_mode is not True:
            raise PermissionError(
                f"{tool_name} is a quarantined regression/post-freeze surface; "
                "pass regression_mode=True explicitly. Blind/default research must use the "
                "adaptive kernel and may not read answer-bearing atomic receipts."
            )

    def _call_optional_evaluation(self, module_name: str, function_name: str, *args: Any, **kwargs: Any) -> Mapping[str, Any]:
        """Invoke release qualification when its evaluation asset is installed.

        Source-only distributions must remain inspectable.  Missing evaluation
        modules therefore produce a typed fail-closed receipt instead of leaking
        ModuleNotFoundError through the organism boundary.
        """
        try:
            module = importlib.import_module(module_name)
            function = getattr(module, function_name)
        except (ModuleNotFoundError, AttributeError) as exc:
            payload = {
                "schema": "phi-optional-qualification-boundary/v1",
                "status": "BLOCKED_MISSING_QUALIFICATION_ASSET",
                "module": module_name,
                "function": function_name,
                "missing_dependency": getattr(exc, "name", None),
                "release_root": str(self.runtime.root),
                "scientific_promotion_allowed": False,
                "claim_boundary": {
                    "missing_qualification_is_scientific_failure": False,
                    "missing_qualification_may_be_treated_as_pass": False,
                },
            }
            return {**payload, "digest": digest_payload(payload)}
        return function(*args, **kwargs)

    def _atlas_dovetail_revisit_digest(self) -> str:
        """Digest current evidence/representation state without making it a truth gate."""
        dynamic_axis_path = self.runtime.root / "data" / "axes" / "canonical_dynamic_axes.json"
        knowledge_path = self.runtime.root / "data" / "knowledge" / "knowledge_evolution_state.json"
        payload = {
            "evidence": {key: dataclasses.asdict(value) for key, value in sorted(self.runtime.evidence.items())},
            "computational_methods": {key: value.digest for key, value in sorted(self.runtime.computational_methods.items())},
            "quantum_method_routes": [row.get("digest", digest_payload(row)) for row in self.runtime.quantum_method_routes],
            "dynamic_axis_state": json.loads(dynamic_axis_path.read_text(encoding="utf-8")) if dynamic_axis_path.is_file() else None,
            "knowledge_evolution_state": json.loads(knowledge_path.read_text(encoding="utf-8")) if knowledge_path.is_file() else None,
        }
        return digest_payload(payload)

    def _atlas_dovetail_state_path(self, *, mutable: bool) -> Path:
        if mutable:
            return self.runtime.external_state_path("atlas_dovetail_traversal")
        from source.organs.research.candidates import DOVETAIL_STATE_RELATIVE_PATH
        return self.runtime.root / DOVETAIL_STATE_RELATIVE_PATH

    def get_atlas_dovetail_traversal_state(self) -> Mapping[str, Any]:
        from source.organs.research.candidates import load_dovetail_state_file, dovetail_state_status
        external = self._atlas_dovetail_state_path(mutable=True)
        sealed = self._atlas_dovetail_state_path(mutable=False)
        if external.is_file():
            state = load_dovetail_state_file(external); source = "EXTERNAL_MUTABLE_RUNTIME_STATE"; path = external
        elif sealed.is_file():
            state = load_dovetail_state_file(sealed); source = "SEALED_RELEASE_SNAPSHOT"; path = sealed
        else:
            state = None; source = "STATE_NOT_YET_MATERIALIZED"; path = sealed
        status = dovetail_state_status(state)
        payload = {
            "schema": "phi-atlas-dovetail-state-view/v1",
            "owner": "CandidateGenerationPipeline/6.28.0",
            "source": source,
            "path": str(path),
            "state_status": status,
            "state_digest": state.get("digest") if state else None,
            "environment_digest_current": self._atlas_dovetail_revisit_digest(),
            "mutable_state_inside_sealed_tree": False,
            "scientific_truth_assigned_by_traversal": False,
        }
        payload["digest"] = digest_payload(payload)
        return payload

    def run_open_void_directed_exploration(
        self, *, frontier_limit: int = 19, use_mutable_dovetail_state: bool = False
    ) -> Mapping[str, Any]:
        from source.organs.research.candidates import CandidateGenerationPipeline, load_dovetail_state_file
        pipeline = CandidateGenerationPipeline(self.runtime.catalog, self.runtime.bridges)
        state_path = self._atlas_dovetail_state_path(mutable=bool(use_mutable_dovetail_state))
        state = load_dovetail_state_file(state_path) if state_path.is_file() else None
        result = dict(pipeline.run_open_void_directed_exploration(
            frontier_limit=frontier_limit, traversal_state=state,
            revisit_digest=self._atlas_dovetail_revisit_digest(), dovetail_steps=0,
        ))
        result["dovetail_state_source"] = "EXTERNAL_MUTABLE_RUNTIME_STATE" if use_mutable_dovetail_state and state else ("SEALED_RELEASE_SNAPSHOT" if state else "INITIALIZED_IN_MEMORY")
        result["baseline_candidate_registry_count"] = len(self.runtime.candidates)
        result["baseline_candidate_registry_used_as_solution_source"] = False
        result["digest"] = digest_payload({k: v for k, v in result.items() if k != "digest"})
        return result

    def advance_atlas_dovetail_traversal(self, *, step_budget: int = 32, include_native_subspaces: bool = False) -> Mapping[str, Any]:
        """Advance one finite tranche of the same fair open-ended traversal.

        ``step_budget`` bounds only this call.  It is deliberately not a scientific
        search ceiling; repeated calls resume from the content-addressed external
        state and preserve every older node/cursor.
        """
        from source.organs.research.candidates import CandidateGenerationPipeline, load_dovetail_state_file, write_dovetail_state_file, dovetail_state_status
        steps = int(step_budget)
        if steps < 1:
            raise ValueError("step_budget must be positive")
        external = self._atlas_dovetail_state_path(mutable=True)
        sealed = self._atlas_dovetail_state_path(mutable=False)
        if external.is_file():
            state = load_dovetail_state_file(external); source = "EXTERNAL_MUTABLE_RUNTIME_STATE"
        elif sealed.is_file():
            state = load_dovetail_state_file(sealed); source = "SEALED_RELEASE_SNAPSHOT"
        else:
            state = None; source = "INITIAL_STATE"
        pipeline = CandidateGenerationPipeline(self.runtime.catalog, self.runtime.bridges)
        result = dict(pipeline.run_open_void_directed_exploration(
            frontier_limit=19, traversal_state=state, revisit_digest=self._atlas_dovetail_revisit_digest(),
            dovetail_steps=steps,
        ))
        adaptive = dict(result.get("adaptive_multidimensional_subspace_exploration", {}))
        new_state = adaptive.get("dovetail_state")
        if dovetail_state_status(new_state).get("valid") is not True:
            raise RuntimeError("dovetail advance did not produce a valid persistent state")
        write_dovetail_state_file(external, new_state)
        payload = {
            "schema": "phi-atlas-dovetail-advance/v1",
            "owner": "CandidateGenerationPipeline/6.28.0",
            "status": "DOVETAIL_TRANCHE_COMMITTED",
            "state_source_before": source,
            "external_state_path": str(external),
            "step_budget_this_call": steps,
            "fixed_global_step_ceiling": None,
            "state_digest": new_state.get("digest"),
            "last_advance": new_state.get("last_advance", {}),
            "node_count": len(dict(new_state.get("nodes", {}))),
            "materialized_candidate_count_in_view": adaptive.get("candidate_count"),
            "local_search_shell_max": max((int(row.get("local_search_shell", 0)) for row in new_state.get("nodes", {}).values()), default=0),
            "old_nodes_deleted": False,
            "scientific_truth_assigned": False,
        }
        if include_native_subspaces:
            payload["native_subspaces"] = adaptive.get("candidates", ())
        payload["digest"] = digest_payload(payload)
        return payload

    def run_element_compactness_frontier_probe(self, *, regression_mode: bool = False) -> Mapping[str, Any]:
        self._require_regression_mode(regression_mode, "run_element_compactness_frontier_probe")
        from source.organs.research.candidates import CandidateGenerationPipeline
        pipeline = CandidateGenerationPipeline(self.runtime.catalog, self.runtime.bridges)
        result = dict(pipeline.run_element_compactness_frontier_probe(self.runtime.root, regression_mode=True))
        result["baseline_candidate_registry_count"] = len(self.runtime.candidates)
        result["baseline_candidate_registry_used_as_solution_source"] = False
        result["digest"] = digest_payload({k: v for k, v in result.items() if k != "digest"})
        return result

    def run_blind_per_element_reconstruction(self, *, regression_mode: bool = False) -> Mapping[str, Any]:
        self._require_regression_mode(regression_mode, "run_blind_per_element_reconstruction")
        from source.organs.research.candidates import CandidateGenerationPipeline
        pipeline = CandidateGenerationPipeline(self.runtime.catalog, self.runtime.bridges)
        return pipeline.run_blind_per_element_reconstruction(self.runtime.root, regression_mode=True)

    def run_phi_space_atomic_interior_hole_qualification(self, *, regression_mode: bool = False) -> Mapping[str, Any]:
        self._require_regression_mode(regression_mode, "run_phi_space_atomic_interior_hole_qualification")
        from source.organs.research.candidates import CandidateGenerationPipeline
        pipeline = CandidateGenerationPipeline(self.runtime.catalog, self.runtime.bridges)
        return pipeline.run_phi_space_atomic_interior_hole_qualification(self.runtime.root, regression_mode=True)

    def run_autonomous_atomic_frontier(self, *, regression_mode: bool = False) -> Mapping[str, Any]:
        self._require_regression_mode(regression_mode, "run_autonomous_atomic_frontier")
        from source.organs.adapters.atomic_frontier import AutonomousAtomicFrontierOwner
        return AutonomousAtomicFrontierOwner().run_until_stop()

    def get_frontier_world_attestation(self, *, regression_mode: bool = False) -> Mapping[str, Any]:
        """Return the post-freeze world-attestation ledger with digest verification.

        This is an evidence-binding read surface, not a scientific promotion owner.
        It preserves the pre-freeze frontier/experiment identities and never turns
        prior-art presence or absence into truth/falsity by itself.
        """
        self._require_regression_mode(regression_mode, "get_frontier_world_attestation")
        path = self.runtime.root / "reports" / "FRONTIER_WORLD_ATTESTATION_CURRENT.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        embedded = payload.get("digest")
        body = {k: v for k, v in payload.items() if k != "digest"}
        if embedded != digest_payload(body):
            raise ValueError("frontier world-attestation digest mismatch")
        return payload

    def get_frontier_higher_order_expansion(self, *, regression_mode: bool = False) -> Mapping[str, Any]:
        """Return the digest-bound higher-order post-freeze continuation; never a blind/default source."""
        self._require_regression_mode(regression_mode, "get_frontier_higher_order_expansion")
        from source.organs.research.candidates import frontier_higher_order_expansion
        return frontier_higher_order_expansion(self.runtime.root)

    def get_electronic_state_space_search_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.atomic_frontier import ElectronicStateSpaceSearchOwner
        return ElectronicStateSpaceSearchOwner(self.runtime.root).contract()

    def search_atomic_electronic_state_space(self, z: int, **kwargs: Any) -> Mapping[str, Any]:
        """Authoritative owner-connected electronic state-space search.

        Unlike the quarantined historical frontier replay, this surface does not
        read answer-bearing periodic configurations or element exception tables.
        """
        from source.organs.adapters.atomic_frontier import ElectronicStateSpaceSearchOwner
        return ElectronicStateSpaceSearchOwner(self.runtime.root).search(int(z), **kwargs)

    def run_electronic_many_body_coordinate_blind_experiment(self, **kwargs: Any) -> Mapping[str, Any]:
        """Run the response-frozen many-body coordinate birth and blind structural transfer test."""
        from source.organs.adapters.atomic_frontier import ElectronicStateSpaceSearchOwner
        return ElectronicStateSpaceSearchOwner(self.runtime.root).run_many_body_coordinate_blind_experiment(**kwargs)

    def run_open_ended_periodic_frontier(
        self,
        z_values: Sequence[int] | None = None,
        *,
        materialize_candidate_set: bool = False,
    ) -> Mapping[str, Any]:
        from source.organs.mathematics.periodic_reconstruction import AtomicOpenEndedFrontierOwner
        return AtomicOpenEndedFrontierOwner(self.runtime.root).run(
            z_values=z_values,
            materialize_candidate_set=materialize_candidate_set,
        )

    def run_post118_configuration_identifiability_experiment_design(self) -> Mapping[str, Any]:
        """Compatibility preview only; authoritative logic is open-ended."""
        return self.run_open_ended_periodic_frontier(
            z_values=tuple(range(119, 125)),
            materialize_candidate_set=True,
        )

    def run_open_ended_nuclear_binding_decay_world(
        self,
        *,
        start_z: int = 119,
        attested_nuclides: Sequence[Mapping[str, Any]] | None = None,
        z_values: Sequence[int] | None = None,
    ) -> Mapping[str, Any]:
        from source.organs.mathematics.periodic_reconstruction import OpenEndedNuclearBindingDecayWorldOwner
        return OpenEndedNuclearBindingDecayWorldOwner(self.runtime.root).run(
            start_z=start_z,
            attested_nuclides=attested_nuclides,
            z_values=z_values,
        )


    def focus_research_question(self, *, question: str, named_observables: Sequence[str],
                                expansion_limit: int = 30) -> Mapping[str, Any]:
        """Convert a question plus explicit observables into an auditable focused quantity neighborhood."""
        from source.organs.research.query_research import QueryDrivenResearchOwner
        return QueryDrivenResearchOwner().focus_question(catalog=self.runtime.catalog, question=question,
                                                          named_observables=named_observables,
                                                          quantity_registry=self.runtime.quantities,
                                                          expansion_limit=expansion_limit)

    def search_observations_for_law_candidates(self, *, observations: Mapping[str, Sequence[float]],
                                                   dimensions: Mapping[str, Sequence[int]],
                                                   target_name: str | None = None,
                                                   question: str | None = None,
                                                   return_limit: int = 25,
                                                   min_subset_size: int = 2,
                                                   max_subset_size: int | None = None,
                                                   permutation_count: int = 0,
                                                   permutation_seed: int = 0,
                                                   empirical_diagnostic_mode: bool = False) -> Mapping[str, Any]:
        """Target-bearing queries default to the exact, unranked structural frontier."""
        if target_name is not None and empirical_diagnostic_mode is not True:
            names=[k for k in observations if k!=target_name]
            if target_name not in observations or not names or any(k not in dimensions for k in (*names,target_name)):
                raise ValueError("typed target and predictor dimensions required")
            if any(len(observations[k])!=len(observations[target_name]) for k in names):
                raise ValueError("observation columns must align")
            return self.search_atlas_law_space(variable_names=names,
                values=list(zip(*(observations[k] for k in names))),target_values=observations[target_name],
                target_name=target_name,quantity_specs={k:{"dimension":dimensions[k]} for k in (*names,target_name)},
                hypothesis_budget=return_limit)
        from source.organs.research.query_research import QueryDrivenResearchOwner
        return QueryDrivenResearchOwner().search_observations(
            observations=observations, dimensions=dimensions, target_name=target_name,
            question=question, return_limit=return_limit, min_subset_size=min_subset_size,
            max_subset_size=max_subset_size, permutation_count=permutation_count,
            permutation_seed=permutation_seed,
        )


    def search_observations_for_function_forms(self, *, observations: Mapping[str, Sequence[float]],
                                                dimensions: Mapping[str, Sequence[int]],
                                                target_name: str, axis_names: Sequence[str] | None = None,
                                                question: str | None = None, return_limit: int = 25,
                                                hypothesis_budget: int = 100,
                                                group_ids: Sequence[str] | None = None,
                                                permutation_count: int = 0,
                                                permutation_seed: int = 0,
                                                function_language_birth: bool = True,
                                                language_birth_nrmse: float = 0.08) -> Mapping[str, Any]:
        """Focused p>1 query lane: exact Pi basis -> competing F(Pi-vector) surfaces."""
        from source.organs.research.query_research import QueryDrivenResearchOwner
        return QueryDrivenResearchOwner().search_function_forms(
            observations=observations, dimensions=dimensions, target_name=target_name,
            axis_names=axis_names, question=question, return_limit=return_limit,
            hypothesis_budget=hypothesis_budget, group_ids=group_ids,
            permutation_count=permutation_count, permutation_seed=permutation_seed,
            function_language_birth=function_language_birth, language_birth_nrmse=language_birth_nrmse,
        )


    def discover_residual_function_composition(self, *, coordinates: Sequence[Sequence[float]] = (),
            residuals: Sequence[float] = (), calibration_mask: Sequence[bool] = (),
            dimensionless_axes: Sequence[int] = (), baseline_digest: str = "",
            max_terms: int = 6, shortlist: int = 24,
            empirical_diagnostic_mode: bool = False, exact_specification: Mapping[str,Any] | None = None, persist: bool = False) -> Mapping[str, Any]:
        """Use the installed Mathematical Invention owner; no domain-specific solver."""
        from source.organs.mathematics.mathematical_invention import FunctionLanguageBirthEngine
        result = FunctionLanguageBirthEngine().discover_residual_composition(
            coordinates=coordinates, residuals=residuals, calibration_mask=calibration_mask,
            dimensionless_axes=dimensionless_axes, baseline_digest=baseline_digest,
            max_terms=max_terms, shortlist=shortlist, empirical_diagnostic_mode=empirical_diagnostic_mode, exact_specification=exact_specification)
        if persist:
            from source.organs.research.research_cycle import ScientificResearchCycleOwner
            ScientificResearchCycleOwner(self.runtime)._retain_executed_research_result(
                source_method='discover_residual_function_composition', receipt=result, organ_scope='OPERATOR_RESEARCH')
        return result


    def predict_residual_function_composition(self, *, receipt: Mapping[str, Any],
            coordinates: Sequence[Sequence[float]], baseline_digest: str):
        from source.organs.mathematics.mathematical_invention import FunctionLanguageBirthEngine
        return FunctionLanguageBirthEngine.predict_residual_composition(
            receipt, coordinates, baseline_digest=baseline_digest)

    def get_eda_chip_design_contract(self) -> Mapping[str, Any]:
        """Return the fail-closed Atlas/OpenROAD chip-design research contract."""
        from source.organs.adapters.eda_chip_design import EDAChipDesignResearchOwner
        return EDAChipDesignResearchOwner().contract()

    def get_eda_chip_backend_status(self, *, orfs_flow_root: str | None = None, runner: str = "auto") -> Mapping[str, Any]:
        """Inspect whether a real ORFS/OpenROAD world backend is executable."""
        from source.organs.adapters.eda_chip_design import EDAChipDesignResearchOwner
        return EDAChipDesignResearchOwner().backend_status(orfs_flow_root=orfs_flow_root, runner=runner)

    def run_eda_chip_design_pilot(self, *, orfs_flow_root: str | None = None, runner: str = "auto",
                                  evaluation_budget: int = 18, warm_start_count: int = 12,
                                  candidate_pool_size: int = 256, seed: int = 15260,
                                  timeout_seconds: int = 1800) -> Mapping[str, Any]:
        """Run equal-budget Atlas/random/grid/Bayesian PPA search on real sky130hd/gcd ORFS."""
        from source.organs.adapters.eda_chip_design import EDAChipDesignResearchOwner
        result = EDAChipDesignResearchOwner().run_pilot(
            orfs_flow_root=orfs_flow_root, runner=runner, evaluation_budget=evaluation_budget,
            warm_start_count=warm_start_count, candidate_pool_size=candidate_pool_size,
            seed=seed, timeout_seconds=timeout_seconds,
        )
        from source.organs.research.research_cycle import ScientificResearchCycleOwner
        ScientificResearchCycleOwner(self.runtime)._retain_executed_research_result(
            source_method="run_eda_chip_design_pilot", receipt=result, organ_scope="EDA")
        return result

    def get_shared_research_organ_experiences(self) -> Mapping[str, Any]:
        """Read-only digest-bound evidence index from the ONE knowledge state."""
        from source.ai.knowledge_evolution import _load_state, project_organ_experience_frontier
        state = _load_state(self.runtime.external_state_path(
            "universal_knowledge_state", migrate_neural_state=False))
        rows = project_organ_experience_frontier(state)
        return {"schema":"atlas-research-organ-experience-index/v1",
                "count":len(rows), "knowledge_state_digest":state["digest"],
                "continuation_ready_count":sum(r['continuation_status'].startswith('READY_') for r in rows),
                "experiences":rows}

    def synthesize_phi_matrix_polynomial_increment(
        self, *, matrix: Sequence[Sequence[int]],
        event_left: Sequence[Sequence[int]],
        event_right: Sequence[Sequence[int]], power: int = 2,
        query_pairs: Sequence[Sequence[int]] = (),
        verify_full: bool = False,
    ) -> Mapping[str, Any]:
        """Execute the pre-existing mathematical-invention organ on raw matrix axes."""
        from source.organs.mathematics.mathematical_invention import OperatorLanguageBirthEngine
        return OperatorLanguageBirthEngine.synthesize_matrix_polynomial_increment(
            matrix=matrix, event_left=event_left, event_right=event_right,
            power=power, query_pairs=query_pairs, verify_full=verify_full)

    def synthesize_phi_sparse_causal_query_increments(
        self, *, dimension: int, edges: Sequence[Sequence[int]],
        events: Sequence[Sequence[Sequence[int]]], power: int,
        query_pairs: Sequence[Sequence[int]], verify_full: bool = False,
        sequential: bool = False,
        execution_policy: str = 'C21_COMPATIBLE',
    ) -> Mapping[str, Any]:
        """Reuse the original operator-birth owner for exact CPU causal execution."""
        from source.organs.mathematics.mathematical_invention import OperatorLanguageBirthEngine
        return OperatorLanguageBirthEngine.synthesize_sparse_causal_query_increments(
            dimension=dimension, edges=edges, events=events, power=power,
            query_pairs=query_pairs, verify_full=verify_full, sequential=sequential,
            execution_policy=execution_policy)

    def execute_phi_incremental_integer_program(
        self, *, source: str, inputs: Mapping[str, Any],
        events: Sequence[Mapping[str, int]], verify_reference: bool = True,
        result_mode: str = 'FULL_RECEIPT',
    ) -> Mapping[str, Any]:
        """C23/C25: exact integer-kernel execution through the existing Phi organ."""
        from source.organs.mathematics.mathematical_invention import OperatorLanguageBirthEngine
        return OperatorLanguageBirthEngine.execute_incremental_integer_program(
            source=source, inputs=inputs, events=events,
            verify_reference=verify_reference, result_mode=result_mode)

    def get_atlas_law_space_search_contract(self) -> Mapping[str, Any]:
        from source.organs.mathematics.scientific_axis_space import AtlasLawSpaceSearchOwner
        return AtlasLawSpaceSearchOwner().contract()

    def search_atlas_law_space(
        self, *, variable_names: Sequence[str], values: Sequence[Sequence[float]],
        target_values: Sequence[float], target_name: str, quantity_specs: Mapping[str, Mapping[str, Any]],
        domain_ids: Sequence[str] = ("physics", "metrology"), search_shell: int = 0,
        hypothesis_budget: int = 32, hypothesis_cursor: int | None = None, expression_cursor: int | None = None,
    ) -> Mapping[str, Any]:
        from source.organs.mathematics.scientific_axis_space import AtlasLawSpaceSearchOwner
        return AtlasLawSpaceSearchOwner().discover(
            variable_names=variable_names, values=values, target_values=target_values,
            target_name=target_name, quantity_specs=quantity_specs, domain_ids=tuple(domain_ids), search_shell=int(search_shell),
            hypothesis_budget=hypothesis_budget, hypothesis_cursor=hypothesis_cursor, expression_cursor=expression_cursor,
        )

    def get_scientific_axis_space_contract(self) -> Mapping[str, Any]:
        from source.organs.mathematics.scientific_axis_space import ScientificAxisSpaceOwner
        return ScientificAxisSpaceOwner().contract()

    def search_scientific_axis_space(
        self, *, variable_names: Sequence[str], values: Sequence[Sequence[float]],
        target_values: Sequence[float], target_name: str, quantity_specs: Mapping[str, Mapping[str, Any]],
        domain_ids: Sequence[str] = ("physics", "metrology"), search_shell: int = 0,
        hypothesis_budget: int = 32, hypothesis_cursor: int | None = None, expression_cursor: int | None = None,
    ) -> Mapping[str, Any]:
        from source.organs.mathematics.scientific_axis_space import ScientificAxisSpaceOwner
        return ScientificAxisSpaceOwner().discover(
            variable_names=variable_names, values=values, target_values=target_values,
            target_name=target_name, quantity_specs=quantity_specs, domain_ids=tuple(domain_ids), search_shell=int(search_shell),
            hypothesis_budget=hypothesis_budget, hypothesis_cursor=hypothesis_cursor, expression_cursor=expression_cursor,
        )

    def get_science_atlas_core_qualification(self) -> Mapping[str, Any]:
        from source.organs.foundation.science_atlas_core import ScienceAtlasCoreKernel
        return ScienceAtlasCoreKernel(self.runtime.root).run_qualification()

    def get_tensor_geometry_contract(self) -> Mapping[str, Any]:
        from source.organs.foundation.tensor_geometry import TensorGeometryOwner
        return TensorGeometryOwner().contract()

    def run_tensor_geometry_axisymmetric_qualification(self) -> Mapping[str, Any]:
        from source.organs.foundation.tensor_geometry import TensorGeometryOwner
        return TensorGeometryOwner().run_stationary_axisymmetric_slow_rotation_qualification()

    def run_axisymmetric_lawvoid_tensor_screen(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().run_axisymmetric_lawvoid_tensor_screen()

    def get_axisymmetric_lawvoid_postfreeze_assessment(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().get_axisymmetric_lawvoid_postfreeze_assessment()

    def run_rotating_cubic_euler_solution(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        from source.organs.research.research_cycle import ScientificResearchCycleOwner
        result = EinsteinDynamicsOwner().run_rotating_cubic_euler_solution()
        ScientificResearchCycleOwner(self.runtime)._retain_executed_research_result(
            source_method="run_rotating_cubic_euler_solution", receipt=result,
            organ_scope="PHYSICAL_SIMULATION")
        return result

    def get_rotating_cubic_euler_postfreeze_assessment(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().get_rotating_cubic_euler_postfreeze_assessment()

    def run_tensor_geometry_spin2_odd_qualification(self) -> Mapping[str, Any]:
        from source.organs.foundation.tensor_geometry import TensorGeometryOwner
        return TensorGeometryOwner().run_spin2_even_odd_gauge_qualification()

    def run_tensor_geometry_horizon_aligned_closure_qualification(self) -> Mapping[str, Any]:
        from source.organs.foundation.tensor_geometry import TensorGeometryOwner
        return TensorGeometryOwner().run_horizon_aligned_spin2_odd_closure_qualification()

    def run_tensor_geometry_full_parity_odd_euler_multipole_qualification(self) -> Mapping[str, Any]:
        from source.organs.foundation.tensor_geometry import TensorGeometryOwner
        return TensorGeometryOwner().run_full_parity_odd_euler_multipole_qualification()

    def run_spin2_odd_gauge_patch_screen(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().run_spin2_odd_gauge_patch_screen()

    def get_spin2_odd_postfreeze_assessment(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().get_spin2_odd_postfreeze_assessment()

    def get_universal_law_discovery_contract(self) -> Mapping[str, Any]:
        from source.organs.research.law_discovery import UniversalLawDiscoveryOwner
        return UniversalLawDiscoveryOwner(self.runtime.root).contract()

    def run_universal_law_discovery_qualification(self) -> Mapping[str, Any]:
        from source.organs.research.law_discovery import UniversalLawDiscoveryOwner
        return UniversalLawDiscoveryOwner(self.runtime.root).run_qualification()

    def audit_cross_domain_law_grammar(self) -> Mapping[str, Any]:
        from source.organs.research.law_discovery import UniversalLawDiscoveryOwner
        return UniversalLawDiscoveryOwner(self.runtime.root).cross_domain_blind_benchmark()

    def run_empirical_multidomain_law_search(self) -> Mapping[str, Any]:
        from source.organs.research.law_discovery import UniversalLawDiscoveryOwner
        return UniversalLawDiscoveryOwner(self.runtime.root).empirical_multidomain_audit()

    def search_entities(self, query: str, domain_id: str | None = None, limit: int = 20) -> list[Mapping[str, Any]]:
        return [dataclasses.asdict(p) for p in self.runtime.catalog.search(query, domain_id=domain_id, limit=limit)]

    def get_passport(self, owner_id: str) -> Mapping[str, Any]:
        return dataclasses.asdict(self.runtime.catalog.get_passport(owner_id))

    def resolve_symbol(self, symbol: str) -> list[Mapping[str, Any]]:
        result = []
        for passport in self.runtime.catalog.passports.values():
            for record in passport.symbols:
                if record.display == symbol or record.symbol_id == symbol:
                    result.append({"owner_id": passport.owner_id, **dataclasses.asdict(record)})
        return sorted(result, key=lambda x: (x["owner_id"], x["symbol_id"]))

    def resolve_constant(self, constant_id_or_symbol: str) -> Mapping[str, Any]:
        if constant_id_or_symbol in self.runtime.constants:
            return self.runtime.constants[constant_id_or_symbol]
        for record in self.runtime.constants.values():
            if record.get("symbol") == constant_id_or_symbol:
                return record
        raise KeyError(constant_id_or_symbol)

    def resolve_candidate_quantities(self, candidate_id: str) -> Mapping[str, Any]:
        candidate = self.get_candidate(candidate_id)
        contract = candidate.get("property_inheritance_contract", {})
        partition = contract.get("symbol_partition", {})
        constant_by_symbol = {str(row.get("symbol")): row for row in self.runtime.constants.values()}
        introduced = list(partition.get("introduced_quantity_symbols", []))
        resolved_constants = {symbol: constant_by_symbol[symbol] for symbol in introduced if symbol in constant_by_symbol}
        unresolved = [symbol for symbol in introduced if symbol not in resolved_constants]
        return {
            "candidate_id": candidate_id,
            "scientific_status": candidate.get("scientific_status"),
            "inherited_source_symbols": partition.get("inherited_source_symbols", []),
            "introduced_quantity_symbols": introduced,
            "resolved_registered_constants": resolved_constants,
            "unresolved_quantities": unresolved,
            "resolution_protocol": contract.get("quantity_resolution_protocol", []),
        }

    def find_by_dimensions(self, vector: Sequence[str]) -> list[Mapping[str, Any]]:
        return [dataclasses.asdict(p) for p in self.runtime.catalog.find_by_dimensions(vector)]

    def find_home_cell(self, owner_id: str) -> Mapping[str, Any]:
        return dataclasses.asdict(self.runtime.catalog.find_home_cell(owner_id))

    def find_composition_path(self, source_domains: Sequence[str], target_type: str | None = None) -> list[Mapping[str, Any]]:
        return [dataclasses.asdict(b) for b in self.runtime.find_composition_path(source_domains, target_type)]

    def compare_models(self, owner_ids: Sequence[str]) -> Mapping[str, Any]:
        rows = [self.runtime.catalog.get_passport(owner_id) for owner_id in owner_ids]
        return {
            "owners": [p.owner_id for p in rows],
            "domains": [p.domain_id for p in rows],
            "epistemic_states": [p.epistemic_state for p in rows],
            "formula_digests": [p.formula.digest for p in rows],
            "same_home_cell": len({p.home_cell_id for p in rows}) == 1,
        }


    def search_candidates(
        self, *, domain_id: str | None = None, generator_id: str | None = None,
        category: str | None = None, risk_class: str | None = None,
        source_owner_id: str | None = None, limit: int = 100,
    ) -> list[Mapping[str, Any]]:
        rows = []
        for row in self.runtime.candidates:
            if domain_id and domain_id not in row.get("target_domains", ()): continue
            if generator_id and row.get("generator", {}).get("generator_id") != generator_id: continue
            if category and category not in row.get("classification", {}).get("categories", ()): continue
            if risk_class and row.get("classification", {}).get("risk_class") != risk_class: continue
            if source_owner_id and source_owner_id not in row.get("source_owner_ids", ()): continue
            rows.append(row)
        return rows[:max(0, int(limit))]

    def get_candidate(self, candidate_id: str) -> Mapping[str, Any]:
        for row in self.runtime.candidates:
            if row.get("candidate_id") == candidate_id or row.get("owner_id") == candidate_id:
                return row
        raise KeyError(candidate_id)

    def get_deep_formula_candidates(self, limit: int = 20) -> list[Mapping[str, Any]]:
        """Return materialized deep-search hypotheses; no search logic lives in the API."""
        rows = [
            row for row in self.runtime.candidates
            if row.get("generator", {}).get("search_mode") == "DETERMINISTIC_OWNER_HYPERGRAPH_TARGET_TERMINATED"
        ]
        return rows[:max(0, int(limit))]

    def search_computational_methods(self, capability: str | None = None, role: str | None = None, limit: int = 100) -> list[Mapping[str, Any]]:
        rows = []
        for method in self.runtime.computational_methods.values():
            if capability and capability not in method.capabilities:
                continue
            if role and method.role != role:
                continue
            rows.append(dataclasses.asdict(method))
        return rows[:max(0, int(limit))]

    def search_quantum_method_routes(self, capability: str | None = None, limit: int = 100) -> list[Mapping[str, Any]]:
        rows = []
        for row in self.runtime.quantum_method_routes:
            if capability and capability not in row.get("covered_capabilities", []):
                continue
            rows.append(row)
        return rows[:max(0, int(limit))]

    def get_quantum_method_route(self, route_id: str) -> Mapping[str, Any]:
        for row in self.runtime.quantum_method_routes:
            if row.get("route_id") == route_id:
                return row
        raise KeyError(route_id)



    def get_scalar_law_birth_current(self) -> Mapping[str, Any]:
        """Return the digest-bound current dimensional scalar-law birth census."""
        path=self.runtime.root / "data" / "frontiers" / "ATLAS_SCALAR_LAW_BIRTH_CURRENT.json"
        payload=json.loads(path.read_text(encoding="utf-8"))
        embedded=str(payload.get("digest",""))
        body={k:v for k,v in payload.items() if k!="digest"}
        if embedded != digest_payload(body):
            raise ValueError("scalar law birth current digest mismatch")
        return payload

    def get_quantity(self, quantity_id: str) -> Mapping[str, Any]:
        return self.runtime.quantities[quantity_id]

    def compile_neutrino_multidomain_candidate(self, *, candidate_id: str, geometry: str, microparameters: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.adapters.neutrino import NeutrinoPhenomenologyOwner
        spec = self.runtime.compile_neutrino_multidomain_spec(candidate_id=candidate_id, geometry=geometry, microparameters=microparameters)
        micro, candidate = NeutrinoPhenomenologyOwner().lower_multidomain_lawspace_spec(spec)
        ir = NeutrinoPhenomenologyOwner().micro_to_ir(micro)
        return {
            "derivation": spec,
            "candidate": candidate.to_dict(),
            "microparameters": micro.to_dict(),
            "geometry_ir": ir.geometry_ir.to_dict(),
            "kk_convergence": ir.kk_convergence.to_dict(),
            "takagi_spectrum": ir.takagi_spectrum.to_dict(),
            "claim_boundary": "LAWSPACE_DERIVED_OWNER_EXECUTED_NOT_EMPIRICAL_DISCOVERY",
        }

    def get_neutrino_owner_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.neutrino import NeutrinoPhenomenologyOwner
        return NeutrinoPhenomenologyOwner().contract()

    def get_neutrino_intersection_law_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.neutrino import NeutrinoLawIntersectionClosureOwner
        return NeutrinoLawIntersectionClosureOwner(self.runtime.root).contract()

    def search_neutrino_source_laws(
        self, *, novelty_status_contains: str | None = None, limit: int = 100,
    ) -> list[Mapping[str, Any]]:
        from source.organs.adapters.neutrino import NeutrinoLawIntersectionClosureOwner
        return NeutrinoLawIntersectionClosureOwner(self.runtime.root).search_source_laws(
            novelty_status_contains=novelty_status_contains, limit=limit,
        )

    def get_neutrino_source_law(self, owner_id: str) -> Mapping[str, Any]:
        from source.organs.adapters.neutrino import NeutrinoLawIntersectionClosureOwner
        return NeutrinoLawIntersectionClosureOwner(self.runtime.root).get_source_law(owner_id)

    def search_neutrino_intersection_laws(
        self, *, source_owner_id: str | None = None, classification: str | None = None,
        novelty_status_contains: str | None = None, min_intersection_order: int = 0,
        closure_family_id: str | None = None, limit: int = 1000,
    ) -> list[Mapping[str, Any]]:
        from source.organs.adapters.neutrino import NeutrinoLawIntersectionClosureOwner
        return NeutrinoLawIntersectionClosureOwner(self.runtime.root).search(
            source_owner_id=source_owner_id, classification=classification,
            novelty_status_contains=novelty_status_contains,
            min_intersection_order=min_intersection_order, closure_family_id=closure_family_id, limit=limit,
        )

    def get_neutrino_intersection_law(self, law_id: str) -> Mapping[str, Any]:
        from source.organs.adapters.neutrino import NeutrinoLawIntersectionClosureOwner
        return NeutrinoLawIntersectionClosureOwner(self.runtime.root).get_law(law_id)

    def get_aeronautics_intersection_law_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.aeronautics import AeronauticsLawIntersectionClosureOwner
        return AeronauticsLawIntersectionClosureOwner(self.runtime.root).contract()

    def search_aeronautics_source_laws(self, *, limit: int = 100) -> list[Mapping[str, Any]]:
        from source.organs.adapters.aeronautics import AeronauticsLawIntersectionClosureOwner
        return AeronauticsLawIntersectionClosureOwner(self.runtime.root).search_source_laws(limit=limit)

    def get_aeronautics_source_law(self, owner_id: str) -> Mapping[str, Any]:
        from source.organs.adapters.aeronautics import AeronauticsLawIntersectionClosureOwner
        return AeronauticsLawIntersectionClosureOwner(self.runtime.root).get_source_law(owner_id)

    def search_aeronautics_intersection_laws(
        self, *, source_owner_id: str | None = None, classification: str | None = None,
        novelty_status_contains: str | None = None, min_intersection_order: int | None = None,
        limit: int = 100,
    ) -> list[Mapping[str, Any]]:
        from source.organs.adapters.aeronautics import AeronauticsLawIntersectionClosureOwner
        return AeronauticsLawIntersectionClosureOwner(self.runtime.root).search(
            source_owner_id=source_owner_id, classification=classification,
            novelty_status_contains=novelty_status_contains, min_intersection_order=min_intersection_order or 0,
            limit=limit,
        )

    def get_aeronautics_intersection_law(self, law_id: str) -> Mapping[str, Any]:
        from source.organs.adapters.aeronautics import AeronauticsLawIntersectionClosureOwner
        return AeronauticsLawIntersectionClosureOwner(self.runtime.root).get_law(law_id)

    def compile_aeronautics_intersection_spec(self, *, candidate_id: str) -> Mapping[str, Any]:
        return self.runtime.compile_aeronautics_intersection_spec(candidate_id=candidate_id)

    def get_quantum_vacuum_gravity_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.quantum_vacuum import QuantumVacuumGravityIntersectionOwner
        return QuantumVacuumGravityIntersectionOwner(self.runtime.root).contract()

    def search_quantum_vacuum_source_laws(self, *, owner_id_contains: str | None = None, limit: int = 100) -> list[Mapping[str, Any]]:
        from source.organs.adapters.quantum_vacuum import QuantumVacuumGravityIntersectionOwner
        return QuantumVacuumGravityIntersectionOwner(self.runtime.root).search_source_laws(owner_id_contains=owner_id_contains, limit=limit)

    def get_quantum_vacuum_source_law(self, owner_id: str) -> Mapping[str, Any]:
        from source.organs.adapters.quantum_vacuum import QuantumVacuumGravityIntersectionOwner
        return QuantumVacuumGravityIntersectionOwner(self.runtime.root).get_source_law(owner_id)

    def search_quantum_vacuum_intersection_laws(
        self, *, source_owner_id: str | None = None, classification: str | None = None,
        novelty_status_contains: str | None = None, min_intersection_order: int = 0, limit: int = 200,
    ) -> list[Mapping[str, Any]]:
        from source.organs.adapters.quantum_vacuum import QuantumVacuumGravityIntersectionOwner
        return QuantumVacuumGravityIntersectionOwner(self.runtime.root).search(
            source_owner_id=source_owner_id, classification=classification,
            novelty_status_contains=novelty_status_contains, min_intersection_order=min_intersection_order, limit=limit,
        )

    def get_quantum_vacuum_intersection_law(self, law_id: str) -> Mapping[str, Any]:
        from source.organs.adapters.quantum_vacuum import QuantumVacuumGravityIntersectionOwner
        return QuantumVacuumGravityIntersectionOwner(self.runtime.root).get_law(law_id)

    def compile_quantum_vacuum_gravity_spec(self, *, candidate_id: str) -> Mapping[str, Any]:
        return self.runtime.compile_quantum_vacuum_gravity_spec(candidate_id=candidate_id)

    def get_constraint_atlas_contract(self) -> Mapping[str, Any]:
        from source.organs.foundation.constraint_atlas import ConstraintAtlasOwner
        return ConstraintAtlasOwner(self.runtime.root).contract()

    def get_constraint_atlas_qualification(self) -> Mapping[str, Any]:
        from source.organs.foundation.constraint_atlas import ConstraintAtlasOwner
        return ConstraintAtlasOwner(self.runtime.root).run_qualification()

    def derive_constraint_atlas_circuit(
        self, *, source_owner_ids: Sequence[str], retain_symbols: Sequence[str]
    ) -> Mapping[str, Any]:
        from source.organs.foundation.constraint_atlas import ConstraintAtlasOwner
        return dataclasses.asdict(
            ConstraintAtlasOwner(self.runtime.root).derive_circuit(source_owner_ids, retain_symbols)
        )

    def scan_constraint_atlas_unknown_frontier(
        self, *, execution_budget: Mapping[str, int] | None = None
    ) -> Mapping[str, Any]:
        from source.organs.foundation.constraint_atlas import ConstraintAtlasOwner
        return ConstraintAtlasOwner(self.runtime.root).scan_unknown_frontier(execution_budget=execution_budget)

    def scan_constraint_atlas_operator_unknown_frontier(
        self, *, execution_budget: Mapping[str, int] | None = None
    ) -> Mapping[str, Any]:
        from source.organs.foundation.constraint_atlas import ConstraintAtlasOwner
        return ConstraintAtlasOwner(self.runtime.root).scan_operator_unknown_frontier(execution_budget=execution_budget)

    def build_constraint_atlas_aeroelastic_projection_bridge(
        self, *, mode_count: int = 4, quadrature_points: int = 4001
    ) -> Mapping[str, Any]:
        from source.organs.foundation.constraint_atlas import ConstraintAtlasOwner
        return ConstraintAtlasOwner(self.runtime.root).build_aeroelastic_projection_bridge(
            mode_count=mode_count, quadrature_points=quadrature_points
        )

    def discover_constraint_atlas_temporal_kernel(
        self, *, times: Sequence[float] = (), driving_signal: Sequence[float] = (), response_residual: Sequence[float] = (),
        memory_horizon: float = 0, regularization: float = 1.0, train_fraction: float = 0.65,
            empirical_diagnostic_mode: bool = False, exact_specification: Mapping[str,Any] | None = None, persist: bool = False,
    ) -> Mapping[str, Any]:
        from source.organs.foundation.constraint_atlas import ConstraintAtlasOwner
        result = ConstraintAtlasOwner(self.runtime.root).discover_temporal_convolution_kernel(
            times, driving_signal, response_residual,
            memory_horizon=memory_horizon, regularization=regularization, train_fraction=train_fraction, empirical_diagnostic_mode=empirical_diagnostic_mode, exact_specification=exact_specification,
        )
        if persist:
            from source.organs.research.research_cycle import ScientificResearchCycleOwner
            ScientificResearchCycleOwner(self.runtime)._retain_executed_research_result(
                source_method='discover_constraint_atlas_temporal_kernel', receipt=result, organ_scope='OPERATOR_RESEARCH')
        return result


    def discover_constraint_atlas_spatial_nonlocal_kernel(
        self, *, input_fields: Sequence[Sequence[float]] = (), output_fields: Sequence[Sequence[float]] = (),
        regularization: float = 1e-8, train_sample_count: int | None = None,
            empirical_diagnostic_mode: bool = False, exact_specification: Mapping[str,Any] | None = None, persist: bool = False,
    ) -> Mapping[str, Any]:
        from source.organs.foundation.constraint_atlas import ConstraintAtlasOwner
        result = ConstraintAtlasOwner(self.runtime.root).discover_spatial_nonlocal_kernel(
            input_fields, output_fields, regularization=regularization, train_sample_count=train_sample_count, empirical_diagnostic_mode=empirical_diagnostic_mode, exact_specification=exact_specification,
        )
        if persist:
            from source.organs.research.research_cycle import ScientificResearchCycleOwner
            ScientificResearchCycleOwner(self.runtime)._retain_executed_research_result(
                source_method='discover_constraint_atlas_spatial_nonlocal_kernel', receipt=result, organ_scope='OPERATOR_RESEARCH')
        return result


    def get_constraint_atlas_real_gust_aero_lag_discovery(self) -> Mapping[str, Any]:
        from source.organs.foundation.constraint_atlas import ConstraintAtlasOwner
        return ConstraintAtlasOwner(self.runtime.root).run_real_gust_aero_lag_discovery_qualification()

    def get_constraint_atlas_real_gust_full_research_cycle(self) -> Mapping[str, Any]:
        from source.organs.foundation.constraint_atlas import ConstraintAtlasOwner
        return ConstraintAtlasOwner(self.runtime.root).run_real_gust_mechanism_competition_research_cycle()

    def analyze_constraint_atlas_probe_wing_modal_discriminator(
        self, *, gust_runs: Sequence[Mapping[str, Any]], modal_decay_records: Sequence[Mapping[str, Any]],
        probe_to_wing_distance_m: float, nominal_modal_frequency_hz: float, nominal_damping_ratio: float,
    ) -> Mapping[str, Any]:
        from source.organs.foundation.constraint_atlas import ConstraintAtlasOwner
        return ConstraintAtlasOwner(self.runtime.root).evaluate_probe_to_wing_modal_discriminator(
            gust_runs=gust_runs, modal_decay_records=modal_decay_records,
            probe_to_wing_distance_m=probe_to_wing_distance_m,
            nominal_modal_frequency_hz=nominal_modal_frequency_hz,
            nominal_damping_ratio=nominal_damping_ratio,
        )

    def get_constraint_atlas_probe_wing_modal_discriminator_qualification(self) -> Mapping[str, Any]:
        from source.organs.foundation.constraint_atlas import ConstraintAtlasOwner
        return ConstraintAtlasOwner(self.runtime.root).run_probe_to_wing_modal_discriminator_qualification()

    def get_constraint_atlas_low_frequency_gust_anomaly_analysis(self) -> Mapping[str, Any]:
        from source.organs.foundation.constraint_atlas import ConstraintAtlasOwner
        return ConstraintAtlasOwner(self.runtime.root).analyze_low_frequency_gust_anomaly_public_evidence()

    def get_neutrino_blind_discovery_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.neutrino import BlindNeutrinoDiscoveryOwner
        return BlindNeutrinoDiscoveryOwner().contract()

    def get_neutrino_postfreeze_novelty_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.neutrino_global_combination import NeutrinoPostFreezeNoveltyAuditOwner
        return NeutrinoPostFreezeNoveltyAuditOwner().contract()

    def compute_neutrino_probability(
        self, *, initial_flavour: int, final_flavour: int, baseline_km: float, energy_gev: float,
        matter_density_g_cm3: float | None = None, electron_fraction: float = 0.5, antineutrino: bool = False,
    ) -> Mapping[str, Any]:
        from source.organs.adapters.neutrino import MatterLayer, NeutrinoPhenomenologyOwner
        owner = NeutrinoPhenomenologyOwner()
        if matter_density_g_cm3 is None:
            matrix = owner.vacuum_probability_matrix(baseline_km, energy_gev, antineutrino=antineutrino)
            route = "THREE_NEUTRINO_VACUUM"
        else:
            matrix = owner.matter_probability_matrix(
                energy_gev, (MatterLayer(baseline_km, matter_density_g_cm3, electron_fraction),), antineutrino=antineutrino
            )
            route = "THREE_NEUTRINO_CONSTANT_MATTER"
        if initial_flavour not in (0, 1, 2) or final_flavour not in (0, 1, 2):
            raise ValueError("flavour indices must be 0=e, 1=mu, 2=tau")
        return {
            "owner_id": "NEUTRINO-PHENOMENOLOGY",
            "route": route,
            "initial_flavour": initial_flavour,
            "final_flavour": final_flavour,
            "baseline_km": baseline_km,
            "energy_gev": energy_gev,
            "probability": float(matrix[final_flavour, initial_flavour]),
            "column_normalization_residual": float(abs(matrix[:, initial_flavour].sum() - 1.0)),
            "claim_boundary": "COMPUTED_WITHIN_DECLARED_OSCILLATION_MODEL_NOT_EVIDENCE_FOR_NEW_PHYSICS",
        }


    def get_neutrino_algebraic_contract(self) -> Mapping[str, Any]:
        from source.organs.mathematics.algebraic_experiment import NeutrinoAlgebraicExperimentalOwner
        return NeutrinoAlgebraicExperimentalOwner().contract()

    def get_neutrino_real_data_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.neutrino_real_data import NeutrinoRealDataLikelihoodOwner
        return NeutrinoRealDataLikelihoodOwner(self.runtime.root).contract()

    def evaluate_neutrino_real_data_candidate(self, *, candidate_id: str, family: str, candidate_parameters: Mapping[str, Any] | None = None) -> Mapping[str, Any]:
        from source.organs.adapters.neutrino_real_data import NeutrinoRealDataLikelihoodOwner
        return NeutrinoRealDataLikelihoodOwner(self.runtime.root).evaluate_candidate(candidate_id, family, candidate_parameters)


    def get_dayabay_likelihood_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.dayabay_full_likelihood import DayaBayFullLikelihoodOwner
        return DayaBayFullLikelihoodOwner(self.runtime.root).contract()

    def get_katrin_likelihood_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.katrin_spectral_likelihood import KATRINSpectralLikelihoodOwner
        return KATRINSpectralLikelihoodOwner(self.runtime.root).contract()

    def get_t2k_likelihood_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.t2k_published_likelihood import T2KPublishedLikelihoodOwner
        return T2KPublishedLikelihoodOwner(self.runtime.root).contract()

    def get_superk_atmospheric_likelihood_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.superk_atmospheric_likelihood import SuperKAtmosphericLikelihoodOwner
        return SuperKAtmosphericLikelihoodOwner(self.runtime.root).contract()

    def get_superk_solar_likelihood_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.superk_solar_likelihood import SuperKSolarLikelihoodOwner
        return SuperKSolarLikelihoodOwner(self.runtime.root).contract()

    def get_neutrino_external_constraints_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.neutrino_external_constraints import NeutrinoExternalConstraintsOwner
        return NeutrinoExternalConstraintsOwner().contract()

    def get_neutrino_global_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.neutrino_global_combination import NeutrinoGlobalCombinationOwner
        return NeutrinoGlobalCombinationOwner(self.runtime.root).contract()


    def get_scientific_data_ingestion_contract(self) -> Mapping[str, Any]:
        from source.organs.observations.scientific_data_ingestion import ScientificDataIngestionOwner
        return ScientificDataIngestionOwner(self.runtime.root).contract()

    def run_real_ferroelectric_photocurrent_study(
        self, *, column_bindings: Mapping[str, Any] | None = None,
        allow_artifact_download: bool = False,
    ) -> Mapping[str, Any]:
        """Existing evidence -> Genesis -> Mathematical Invention -> cold recall.

        Mutates only a research receipt. Never promotes a law or creates a
        surrogate dataset when the published measurement bytes are unavailable.
        """
        from source.organs.research.scientific_exploitation import run_real_ferroelectric_photocurrent
        return run_real_ferroelectric_photocurrent(
            root=self.runtime.root, columns=column_bindings,
            try_materialize=allow_artifact_download,
        )

    def assess_frozen_physical_transfer(self, frozen: Mapping[str, Any],
                                        target_contract: Mapping[str, Any]) -> Mapping[str, Any]:
        """Read-only physical-transfer review through existing research owner."""
        from source.organs.research.research_cycle import ScientificResearchCycleOwner
        return ScientificResearchCycleOwner.assess_frozen_physical_transfer(frozen, target_contract)

    def run_universal_observational_cycle(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        """Exact typed observation frontier; explicit empirical diagnostics only."""
        from source.organs.research.research_cycle import ScientificResearchCycleOwner
        return ScientificResearchCycleOwner(self.runtime).run_universal_observational_cycle(request)

    def run_integrated_ferroelectric_research(self, *,
            column_bindings: Mapping[str, Any] | None = None,
            allow_artifact_download: bool = False) -> Mapping[str, Any]:
        """Run existing organism's real-data -> axis -> mind -> mathematics loop.

        All search and provisional birth use at most the first 200 pulses.
        The later 80 pulse continuation is only retrospective development;
        no previously revealed holdout is reclassified as blind WORLD data.
        """
        from source.organs.research.scientific_exploitation import run_reintegrated_ferroelectric_research
        result = run_reintegrated_ferroelectric_research(
            root=self.runtime.root,columns=column_bindings,
            try_materialize=allow_artifact_download)
        from source.organs.research.research_cycle import ScientificResearchCycleOwner
        ScientificResearchCycleOwner(self.runtime)._retain_executed_research_result(
            source_method="run_integrated_ferroelectric_research", receipt=result,
            organ_scope="PHOTONIC_EXPERIMENT")
        return result

    def propose_candidate(self, proposal: Mapping[str, Any]) -> Mapping[str, Any]:
        state = str(proposal.get("epistemic_state", "PENDING_PROPOSAL"))
        if state not in self.ALLOWED_AI_STATES:
            raise PermissionError(f"AI cannot assign active state {state}")
        origin = str(proposal.get("claim_origin", "ASSISTANT_HYPOTHESIS")).upper()
        from source.organs.research.research_cycle import _ALLOWED_CLAIM_ORIGINS
        from source.organs.foundation.execution_policy import reject_external_solution_fields
        reject_external_solution_fields(proposal)
        if origin == "ATLAS_NATIVE" or origin not in _ALLOWED_CLAIM_ORIGINS:
            raise PermissionError("AI proposal API cannot assign native discovery or unsupported origin")
        payload = dict(proposal)
        payload["epistemic_state"] = state
        payload["claim_origin"] = origin
        payload["atlas_native"] = False
        payload["native_discovery"] = False
        payload["independent_discovery_established"] = False
        payload["active_registry_mutation"] = False
        payload["provenance_level"] = "DECLARED"
        payload["promotion_allowed"] = False
        payload["scientific_inference_status"] = "ENGINE_NOT_RUN_SCIENTIFIC_INFERENCE_BLOCKED"
        payload["proposal_digest"] = digest_payload(payload)
        return payload


    def get_scientific_verification_contract(self) -> Mapping[str, Any]:
        from source.organs.verification.scientific_verification import ScientificVerificationCore
        return ScientificVerificationCore().contract()

    def verify_scientific_evidence_bundle(
        self, bundle: Mapping[str, Any], *, required_entity_slots: Sequence[str] = (),
        allowed_entity_states: Mapping[str, Sequence[str]] | None = None,
    ) -> Mapping[str, Any]:
        from source.organs.verification.scientific_verification import ScientificVerificationCore
        return ScientificVerificationCore().verify_bundle(
            dict(bundle), required_entity_slots=tuple(required_entity_slots),
            allowed_entity_states=allowed_entity_states,
        )

    def resolve_external_scientific_source(
        self, *, identifier_type: str, identifier: str, expected_title: str = "", resolver_url: str = "",
    ) -> Mapping[str, Any]:
        from source.organs.verification.scientific_verification import ExternalSourceResolutionOwner
        return ExternalSourceResolutionOwner().resolve(
            identifier_type=identifier_type, identifier=identifier, expected_title=expected_title, resolver_url=resolver_url,
        )


    def get_research_triage_contract(self) -> Mapping[str, Any]:
        from source.organs.research.research_triage import ResearchTriageSandbox
        return ResearchTriageSandbox.contract()

    def assess_research_data_quality(
        self, *, y: Sequence[float] | None = None, sigma: Sequence[float] | None = None,
        n_points: int | None = None, relative_uncertainty: float | None = None, domain: str = "UNSPECIFIED",
    ) -> Mapping[str, Any]:
        from source.organs.research.research_triage import ResearchTriageSandbox
        return ResearchTriageSandbox.assess_data_quality(
            y=y, sigma=sigma, n_points=n_points, relative_uncertainty=relative_uncertainty, domain=domain
        )

    def rank_exploration_sandbox(
        self, *, hypotheses: Sequence[Mapping[str, Any]], weights: Mapping[str, float] | None = None, dpi_threshold: float = 0.70,
    ) -> Mapping[str, Any]:
        from source.organs.research.research_triage import ResearchTriageSandbox
        state = ResearchTriageSandbox.load_council_state(self.runtime.external_state_path("hypothesis_council"))
        effective = weights if weights is not None else state.get("sandbox_weights")
        return ResearchTriageSandbox.rank_hypotheses(hypotheses, weights=effective, dpi_threshold=dpi_threshold)

    def build_hypothesis_passport(
        self, *, hypothesis: Mapping[str, Any], quality: Mapping[str, Any],
        weights: Mapping[str, float] | None = None, axis_summaries: Sequence[Mapping[str, Any]] = (),
    ) -> Mapping[str, Any]:
        from source.organs.research.research_triage import ResearchTriageSandbox
        state = ResearchTriageSandbox.load_council_state(self.runtime.external_state_path("hypothesis_council"))
        effective = weights if weights is not None else state.get("sandbox_weights")
        return ResearchTriageSandbox.build_passport(
            hypothesis=hypothesis, quality=quality, weights=effective, axis_summaries=axis_summaries
        )

    def propose_sandbox_what_if_experiments(
        self, *, axis_summaries: Sequence[Mapping[str, Any]], count: int = 2,
    ) -> Mapping[str, Any]:
        from source.organs.research.research_triage import ResearchTriageSandbox
        return ResearchTriageSandbox.propose_what_if_experiments(axis_summaries=axis_summaries, count=count)

    def get_hypothesis_council_state(self) -> Mapping[str, Any]:
        from source.organs.research.research_triage import ResearchTriageSandbox
        path = self.runtime.external_state_path("hypothesis_council")
        state = dict(ResearchTriageSandbox.load_council_state(path))
        state["state_path"] = str(path)
        state["state_inside_sealed_tree"] = False
        state["strict_u_gates_modified"] = False
        return state

    def record_hypothesis_council_action(
        self, *, candidate_id: str, action: str, reason: str, expert_id: str = "LOCAL_EXPERT",
        linked_candidate_ids: Sequence[str] = (), feature_snapshot: Mapping[str, float] | None = None,
    ) -> Mapping[str, Any]:
        from source.organs.research.research_triage import ResearchTriageSandbox
        path = self.runtime.external_state_path("hypothesis_council")
        state = ResearchTriageSandbox.load_council_state(path)
        out = ResearchTriageSandbox.record_council_action(
            state=state, candidate_id=candidate_id, action=action, reason=reason, expert_id=expert_id,
            linked_candidate_ids=linked_candidate_ids, feature_snapshot=feature_snapshot,
        )
        ResearchTriageSandbox.write_council_state(path, out)
        return {**dict(out), "state_path": str(path), "strict_u_gates_modified": False}

    def recommend_hypothesis_council_weights(self) -> Mapping[str, Any]:
        from source.organs.research.research_triage import ResearchTriageSandbox
        state = ResearchTriageSandbox.load_council_state(self.runtime.external_state_path("hypothesis_council"))
        return ResearchTriageSandbox.recommend_sandbox_weights_from_council(state)

    def apply_hypothesis_council_weight_recommendation(self) -> Mapping[str, Any]:
        from source.organs.research.research_triage import ResearchTriageSandbox
        path = self.runtime.external_state_path("hypothesis_council")
        state = dict(ResearchTriageSandbox.load_council_state(path))
        rec = dict(ResearchTriageSandbox.recommend_sandbox_weights_from_council(state))
        if rec.get("status") != "SANDBOX_WEIGHT_RECOMMENDATION_READY":
            return {**rec, "applied": False, "state_path": str(path)}
        state["sandbox_weights"] = dict(rec["weights_recommended"])
        state["revision"] = int(state.get("revision", 0)) + 1
        ResearchTriageSandbox.write_council_state(path, state)
        return {**rec, "applied": True, "state_path": str(path), "strict_promotion_weights_changed": False}

    def get_research_acceleration_policy(self) -> Mapping[str, Any]:
        from source.organs.foundation.execution_policy import load_execution_policy, validate_execution_policy
        policy = dict(load_execution_policy(self.runtime.root))
        validation = dict(validate_execution_policy(policy))
        return {"policy": policy, "validation": validation}

    def rank_exploration_sandbox_profiled(
        self, *, hypotheses: Sequence[Mapping[str, Any]], profile: str = "RESEARCH",
        weights: Mapping[str, float] | None = None,
    ) -> Mapping[str, Any]:
        from source.organs.foundation.execution_policy import load_execution_policy, require_action
        from source.organs.research.research_triage import ResearchTriageSandbox
        policy = load_execution_policy(self.runtime.root)
        require_action(policy, "RESEARCH_TRIAGE")
        name = str(profile).upper().strip()
        if name not in {str(x).upper() for x in policy.get("sandbox_profiles_allowed", ())}:
            raise PermissionError(f"sandbox profile forbidden by execution policy: {profile}")
        state = ResearchTriageSandbox.load_council_state(self.runtime.external_state_path("hypothesis_council"))
        effective = weights if weights is not None else state.get("sandbox_weights")
        return ResearchTriageSandbox.rank_hypotheses_profiled(hypotheses, profile=name, weights=effective)

    def run_u5_attempt_one(self, candidate: Mapping[str, Any], **cfg_kwargs) -> Mapping[str, Any]:
        from source.organs.research.u5_attempt_scheduler import U5AttemptConfig, U5AttemptScheduler
        cfg = U5AttemptConfig(**cfg_kwargs) if cfg_kwargs else U5AttemptConfig()
        return U5AttemptScheduler(self.runtime.root).attempt_one(candidate, config=cfg)

    def run_u5_attempt_batch(
        self, candidates: Sequence[Mapping[str, Any]], *, max_attempts: int = 50,
        require_ood: bool = True, require_replication: bool = True,
        require_falsification_protocol: bool = True,
    ) -> Mapping[str, Any]:
        from source.organs.research.u5_attempt_scheduler import U5AttemptConfig, U5AttemptScheduler
        cfg = U5AttemptConfig(
            max_attempts=max_attempts, require_ood=require_ood,
            require_replication=require_replication,
            require_falsification_protocol=require_falsification_protocol,
        )
        return U5AttemptScheduler(self.runtime.root).run_batch(candidates, config=cfg)

    def qualify_promotion_candidate(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.verification.promotion_confirmation import HumanGatedPromotionAuthorizationOwner
        trusted = tuple(self.runtime.catalog.passports) + ("SCIENTIFIC-PROMOTION-QUALIFICATION",)
        return HumanGatedPromotionAuthorizationOwner(
            self.runtime.root, trusted_evidence_owners=trusted
        ).qualify(request)

    def confirm_promotion_authorization(
        self, request: Mapping[str, Any], *, qualification_digest: str,
        human_attestation: Mapping[str, Any],
    ) -> Mapping[str, Any]:
        from source.organs.verification.promotion_confirmation import HumanGatedPromotionAuthorizationOwner
        trusted = tuple(self.runtime.catalog.passports) + ("SCIENTIFIC-PROMOTION-QUALIFICATION",)
        return HumanGatedPromotionAuthorizationOwner(
            self.runtime.root, trusted_evidence_owners=trusted
        ).confirm(request, qualification_digest=qualification_digest, human_attestation=human_attestation)

    def qualify_dynamic_axis_promotion(
        self, proposal: Mapping[str, Any], validation: Mapping[str, Any],
    ) -> Mapping[str, Any]:
        from source.organs.research.research_cycle import DynamicAxisPromotionOwner, DynamicAxisProposal
        return DynamicAxisPromotionOwner(self.runtime.root).evaluate_and_promote(
            DynamicAxisProposal(**dict(proposal)), dict(validation), mutate=False
        )

    def confirm_dynamic_axis_promotion_authorization(
        self, proposal: Mapping[str, Any], validation: Mapping[str, Any], *,
        human_attestation: Mapping[str, Any],
    ) -> Mapping[str, Any]:
        from source.organs.foundation.execution_policy import load_execution_policy, require_action
        from source.organs.verification.promotion_confirmation import issue_canonical_mutation_authorization
        require_action(load_execution_policy(self.runtime.root), "HUMAN_GATED_PROMOTION")
        dry = dict(self.qualify_dynamic_axis_promotion(proposal, validation))
        if dry.get("qualified") is not True:
            return {
                "status": "BLOCKED_DYNAMIC_AXIS_NOT_QUALIFIED",
                "authorized": False,
                "qualification": dry,
                "mutation_performed": False,
            }
        evidence_digest = str(dict(dry.get("scientific_verification") or {}).get("verification_digest", ""))
        return issue_canonical_mutation_authorization(
            scope="DYNAMIC_AXIS_CANONICALIZATION",
            qualification_digest=str(dry.get("digest", "")),
            evidence_digest=evidence_digest,
            human_attestation=human_attestation,
        )

    def accept_engineering_model_for_regime(
        self, *, candidate: Mapping[str, Any], regime_spec: Mapping[str, Any],
        evidence: Mapping[str, Any],
    ) -> Mapping[str, Any]:
        from source.organs.verification.engineering_model_acceptance import EngineeringModelAcceptanceOwner
        return EngineeringModelAcceptanceOwner(self.runtime.root).accept(candidate, regime_spec, evidence)

    def design_identifiability_discrimination(
        self, *, question: str, frozen_operator: Mapping[str, Any],
        historical_inputs: Sequence[Sequence[float]],
        unlabeled_measurement_points: Sequence[Sequence[float]],
        source_capability: Mapping[str, Any], cost_budget: float = 1.0,
    ) -> Mapping[str, Any]:
        from source.organs.observations.discriminating_experiment import AutomaticDiscriminatingExperimentKernel
        return AutomaticDiscriminatingExperimentKernel(self.runtime.root).design_identifiability_discrimination(
            question=question, frozen_operator=frozen_operator,
            historical_inputs=historical_inputs,
            unlabeled_measurement_points=unlabeled_measurement_points,
            source_capability=source_capability, cost_budget=cost_budget)

    def assess_identifiability_discrimination(
        self, *, freeze: Mapping[str, Any], observed_value: float,
        evidence: Mapping[str, Any], selected_axis_values: Sequence[float],
    ) -> Mapping[str, Any]:
        from source.organs.observations.discriminating_experiment import AutomaticDiscriminatingExperimentKernel
        return AutomaticDiscriminatingExperimentKernel(self.runtime.root).assess_observational_discrimination(
            freeze=freeze, observed_value=observed_value, evidence=evidence,
            selected_axis_values=selected_axis_values)

    def execute_archival_identifiability_discrimination(
        self, *, freeze: Mapping[str, Any],
    ) -> Mapping[str, Any]:
        """Read a content-addressed archival measurement only after freeze."""
        from source.organs.observations.discriminating_experiment import AutomaticDiscriminatingExperimentKernel
        return AutomaticDiscriminatingExperimentKernel(self.runtime.root).assess_observational_discrimination_from_archive(freeze=freeze)

    def get_discriminating_experiment_autopilot_contract(self) -> Mapping[str, Any]:
        from source.organs.observations.discriminating_experiment_autopilot import DiscriminatingExperimentAutopilotOwner
        return DiscriminatingExperimentAutopilotOwner(self.runtime.root).contract()

    def design_discriminating_experiment_autopilot(
        self, *, question: str, candidate_theory: Mapping[str, Any],
        baseline_theories: Sequence[Mapping[str, Any]], cost_budget: float,
    ) -> Mapping[str, Any]:
        from source.organs.observations.discriminating_experiment_autopilot import DiscriminatingExperimentAutopilotOwner
        return DiscriminatingExperimentAutopilotOwner(self.runtime.root).design(
            question=question, candidate_theory=candidate_theory,
            baseline_theories=baseline_theories, cost_budget=cost_budget,
        )

    def queue_discriminating_experiment_measurement_request(
        self, design_receipt: Mapping[str, Any],
    ) -> Mapping[str, Any]:
        from source.organs.observations.discriminating_experiment_autopilot import DiscriminatingExperimentAutopilotOwner
        return DiscriminatingExperimentAutopilotOwner(self.runtime.root).queue(design_receipt)

    def design_and_enqueue_archival_discrimination(
        self, *, question: str, candidate_operator: Mapping[str, Any],
        competing_operators: Sequence[Mapping[str, Any]],
        unlabeled_measurement_points: Sequence[Sequence[float]],
        source_capability: Mapping[str, Any], cost_budget: float = 1.0,
    ) -> Mapping[str, Any]:
        from source.organs.observations.discriminating_experiment_autopilot import DiscriminatingExperimentAutopilotOwner
        return DiscriminatingExperimentAutopilotOwner(self.runtime.root).design_and_enqueue_archival_discrimination(
            question=question, candidate_operator=candidate_operator,
            competing_operators=competing_operators,
            unlabeled_measurement_points=unlabeled_measurement_points,
            source_capability=source_capability, cost_budget=cost_budget)

    def enqueue_archival_discrimination(
        self, freeze: Mapping[str, Any], *, noise_standard_deviations: Sequence[float] | None = None,
    ) -> Mapping[str, Any]:
        from source.organs.observations.discriminating_experiment_autopilot import DiscriminatingExperimentAutopilotOwner
        return DiscriminatingExperimentAutopilotOwner(self.runtime.root).enqueue_archival_discrimination(
            freeze, noise_standard_deviations=noise_standard_deviations)

    def advance_archival_discrimination(self) -> Mapping[str, Any]:
        from source.organs.observations.discriminating_experiment_autopilot import DiscriminatingExperimentAutopilotOwner
        return DiscriminatingExperimentAutopilotOwner(self.runtime.root).advance_archival_discrimination()

    def get_discriminating_measurement_request_queue(self) -> Mapping[str, Any]:
        from source.organs.observations.discriminating_experiment_autopilot import DiscriminatingExperimentAutopilotOwner
        return DiscriminatingExperimentAutopilotOwner(self.runtime.root).queue_state()

    def record_engineering_model_acceptance(self, acceptance_receipt: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.verification.engineering_model_acceptance import EngineeringModelLedgerOwner
        return EngineeringModelLedgerOwner(self.runtime.root).record_acceptance(acceptance_receipt)

    def revoke_engineering_model_acceptance(
        self, *, acceptance_digest: str, reason: str, actor_id: str,
    ) -> Mapping[str, Any]:
        from source.organs.verification.engineering_model_acceptance import EngineeringModelLedgerOwner
        return EngineeringModelLedgerOwner(self.runtime.root).revoke(
            acceptance_digest=acceptance_digest, reason=reason, actor_id=actor_id
        )

    def get_engineering_model_ledger_state(self) -> Mapping[str, Any]:
        from source.organs.verification.engineering_model_acceptance import EngineeringModelLedgerOwner
        return EngineeringModelLedgerOwner(self.runtime.root).state()

    def get_canonical_law_transaction_contract(self) -> Mapping[str, Any]:
        from source.organs.mathematics.canonical_law_transaction import CanonicalLawRegistryTransactionOwner
        trusted = tuple(self.runtime.catalog.passports) + ("SCIENTIFIC-PROMOTION-QUALIFICATION",)
        return CanonicalLawRegistryTransactionOwner(
            self.runtime.root, trusted_evidence_owners=trusted
        ).contract()

    def qualify_scientific_law_transaction(
        self, *, promotion_request: Mapping[str, Any], authorization: Mapping[str, Any],
        passport: Mapping[str, Any],
    ) -> Mapping[str, Any]:
        from source.organs.mathematics.canonical_law_transaction import CanonicalLawRegistryTransactionOwner
        trusted = tuple(self.runtime.catalog.passports) + ("SCIENTIFIC-PROMOTION-QUALIFICATION",)
        return CanonicalLawRegistryTransactionOwner(
            self.runtime.root, trusted_evidence_owners=trusted
        ).qualify(
            promotion_request=promotion_request, authorization=authorization, passport=passport
        )

    def commit_scientific_law_promotion(
        self, *, promotion_request: Mapping[str, Any], authorization: Mapping[str, Any],
        passport: Mapping[str, Any],
    ) -> Mapping[str, Any]:
        from source.organs.mathematics.canonical_law_transaction import CanonicalLawRegistryTransactionOwner
        trusted = tuple(self.runtime.catalog.passports) + ("SCIENTIFIC-PROMOTION-QUALIFICATION",)
        result = CanonicalLawRegistryTransactionOwner(
            self.runtime.root, trusted_evidence_owners=trusted
        ).commit(
            promotion_request=promotion_request, authorization=authorization, passport=passport
        )
        if result.get("registered") is True and result.get("mutation_performed") is True:
            from source.organs.foundation.runtime import LawSpaceRuntime
            self.runtime = LawSpaceRuntime(self.runtime.root)
        return result

    def run_research_acceleration_qualification(self) -> Mapping[str, Any]:
        return self._call_optional_evaluation("evaluation.research_acceleration_qualification", "run_release_qualification")

    def get_scientific_promotion_contract(self) -> Mapping[str, Any]:
        from source.organs.verification.scientific_promotion import ScientificPromotionCore
        return ScientificPromotionCore().contract()

    def evaluate_scientific_promotion(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.verification.scientific_promotion import ScientificPromotionCore
        trusted = tuple(self.runtime.catalog.passports) + ("SCIENTIFIC-PROMOTION-QUALIFICATION",)
        return ScientificPromotionCore(trusted_evidence_owners=trusted).evaluate(dict(request))

    def qualify_frontier_promotion_path(
        self, record: Mapping[str, Any], *, controls: Mapping[str, Any] | None = None,
    ) -> Mapping[str, Any]:
        """Run the single fail-closed promotion path for a persistent/future frontier record."""
        from source.organs.verification.scientific_promotion import ScientificPromotionCore
        trusted = tuple(self.runtime.catalog.passports) + ("SCIENTIFIC-PROMOTION-QUALIFICATION",)
        return ScientificPromotionCore(trusted_evidence_owners=trusted).qualify_frontier_record(
            dict(record), controls=dict(controls or {}),
        )

    def get_scientific_inference_status(self, receipt: Mapping[str, Any] | None = None) -> Mapping[str, Any]:
        from source.organs.verification.scientific_promotion import ScientificPromotionCore
        return ScientificPromotionCore.inference_status(receipt)

    def run_scientific_promotion_qualification(self) -> Mapping[str, Any]:
        return self._call_optional_evaluation("evaluation.scientific_promotion_benchmark", "run_release_qualification")


    def get_axis_modeling_contract(self) -> Mapping[str, Any]:
        from source.organs.mathematics.axis_modeling import AxisModelingOwner
        return AxisModelingOwner().contract()

    def run_axis_modeling(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.mathematics.axis_modeling import AxisModelingOwner
        return AxisModelingOwner().run_exact_research(dict(request))

    def discover_phi_matched_axis_response(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        """Axis-first matched experimental relation discovery in the existing mathematics organ."""
        from source.organs.mathematics.axis_modeling import AxisModelingOwner
        return AxisModelingOwner().run_exact_research(dict(request))

    def explain_axis_regime_failure(self, modeling_result: Mapping[str, Any],
                                    independent_dataset: Mapping[str, Any]) -> Mapping[str, Any]:
        """Read-only postfreeze applicability and mechanism-hypothesis assessment."""
        from source.organs.mathematics.axis_modeling import AxisModelingOwner
        return AxisModelingOwner().explain_frozen_regime_failure(modeling_result, independent_dataset)

    def run_axis_modeling_realdata_qualification(self) -> Mapping[str, Any]:
        return self._call_optional_evaluation("evaluation.axis_modeling_realdata_qualification", "run_release_qualification", self.runtime.root)

    def get_dynamic_axis_promotion_contract(self) -> Mapping[str, Any]:
        from source.organs.research.research_cycle import DynamicAxisPromotionOwner
        return DynamicAxisPromotionOwner(self.runtime.root).contract()

    def get_dynamic_axis_registry_state(self) -> Mapping[str, Any]:
        from source.organs.foundation.domains import dynamic_axis_registry_state
        return dynamic_axis_registry_state()

    def get_common_scientific_rules_contract(self) -> Mapping[str, Any]:
        from source.organs.foundation.scientific_rules import CommonScientificRulesCore
        return CommonScientificRulesCore().contract()

    def get_domain_plugin_registry_contract(self) -> Mapping[str, Any]:
        from source.organs.foundation.domain_plugins import ScienceDomainPluginRegistry
        return ScienceDomainPluginRegistry().contract()

    def list_domain_plugins(self) -> list[Mapping[str, Any]]:
        from source.organs.foundation.domain_plugins import ScienceDomainPluginRegistry
        return ScienceDomainPluginRegistry().list_plugins()

    def get_domain_plugin_contract(self, domain_id: str) -> Mapping[str, Any]:
        from source.organs.foundation.domain_plugins import ScienceDomainPluginRegistry
        return ScienceDomainPluginRegistry().get_domain_contract(domain_id)

    def get_phi_compiler_contract(self) -> Mapping[str, Any]:
        from source.organs.orchestration.phi_compiler_owner import OWNER_VERSION, SCHEMA, owner_connectivity_contract
        handlers = owner_connectivity_contract()
        payload = {
            "schema": "phi-compiler-api-binding/v1",
            "owner_id": f"PHI-COMPILER/{OWNER_VERSION}",
            "owner_schema": SCHEMA,
            "role": "AUTHORITATIVE_TYPED_RECOVERY_AND_GUARDED_CONTROL_OWNER",
            "handler_count": len(handlers),
            "handlers": handlers,
            "api_route": "LawSpaceAPI.recover_phi_observation",
            "parallel_recovery_owner_created": False,
        }
        return {**payload, "digest": digest_payload(payload)}

    def recover_phi_observation(
        self, *, kind: str, payload: Mapping[str, Any], metadata: Mapping[str, Any] | None = None
    ) -> Mapping[str, Any]:
        from source.organs.orchestration.phi_compiler_owner import recover_mapping
        return recover_mapping(kind, payload, metadata=metadata)

    def get_physical_model_selection_contract(self) -> Mapping[str, Any]:
        from source.organs.research.model_selection import physical_model_selection_contract
        return physical_model_selection_contract()

    def select_physical_model(
        self, *, candidates: Sequence[Mapping[str, Any]], config: Mapping[str, Any] | None = None,
        holdout_accessed: bool = False,
    ) -> Mapping[str, Any]:
        from source.organs.research.model_selection import select_physical_model_from_mappings
        return select_physical_model_from_mappings(
            candidates, config=config, holdout_accessed=holdout_accessed
        )

    def get_experiment_execution_adapter_contract(self) -> Mapping[str, Any]:
        from source.organs.observations.measurement_adapters import built_in_adapter_contract
        return built_in_adapter_contract()

    def get_pi_genesis_bridge_contract(self) -> Mapping[str, Any]:
        from source.organs.mathematics.pi_genesis_bridge import PiGenesisBridgeOwner
        return PiGenesisBridgeOwner().contract()

    def diagnose_pi_monomial_grammar(self, **kwargs: Any) -> Mapping[str, Any]:
        from source.organs.mathematics.pi_genesis_bridge import PiGenesisBridgeOwner
        return PiGenesisBridgeOwner().diagnose_monomial_grammar(**kwargs)

    def diagnose_multiaxis_operator_genesis(self, **kwargs: Any) -> Mapping[str, Any]:
        from source.organs.mathematics.pi_genesis_bridge import PiGenesisBridgeOwner
        return PiGenesisBridgeOwner().diagnose_multiaxis_operator_genesis(**kwargs)

    def diagnose_pi_pade_phi(self, **kwargs: Any) -> Mapping[str, Any]:
        from source.organs.mathematics.pi_genesis_bridge import PiGenesisBridgeOwner
        return PiGenesisBridgeOwner().diagnose_pade_phi(**kwargs)

    def get_multidomain_qg_bridge_status(self) -> Mapping[str, Any]:
        from source.multidomain_qg_bridge import load_multidomain_qg_bridge
        return load_multidomain_qg_bridge(self.runtime.root).to_dict()

    def get_atlas_organism_state(self) -> Mapping[str, Any]:
        """Aggregate existing owners into one non-scientific integration health view."""
        runtime_qualification = self.runtime.qualify()
        closed_loop = self.audit_existing_closed_loop_integration()
        phi = self.get_phi_compiler_contract()
        model_selection = self.get_physical_model_selection_contract()
        adapters = self.get_experiment_execution_adapter_contract()
        pi_bridge = self.get_pi_genesis_bridge_contract()
        qg_bridge = self.get_multidomain_qg_bridge_status()
        declared = set(self.READ_TOOLS) | set(self.MUTATION_TOOLS) | set(self.REGRESSION_TOOLS)
        missing_methods = sorted(name for name in declared if not callable(getattr(type(self), name, None)))
        components = {
            "runtime_qualification": runtime_qualification.get("status"),
            "closed_loop": closed_loop.get("status"),
            "phi_compiler": phi.get("owner_id"),
            "physical_model_selection": model_selection.get("owner_id"),
            "experiment_adapters": adapters.get("schema"),
            "pi_genesis_bridge": pi_bridge.get("owner"),
            "multidomain_qg_bridge": qg_bridge.get("status"),
        }
        missing_release_assets = list(closed_loop.get("missing_release_assets", ()))
        failed_qualification_gates = [
            gate_id for gate_id, gate in (runtime_qualification.get("gates", {}) or {}).items()
            if isinstance(gate, Mapping) and gate.get("status") != "PASS"
        ]
        status = (
            "ATLAS_ORGANISM_BLOCKED_INCOMPLETE_RELEASE_ENVELOPE"
            if missing_release_assets
            else "ATLAS_ORGANISM_INTEGRATION_READY"
            if not missing_methods and runtime_qualification.get("status") == "PASS"
            else "ATLAS_ORGANISM_INTEGRATED_FAIL_CLOSED"
        )
        payload = {
            "schema": "phi-atlas-organism-state/v1",
            "status": status,
            "components": components,
            "api_tool_count": len(declared),
            "api_missing_methods": missing_methods,
            "missing_release_assets": missing_release_assets,
            "failed_runtime_qualification_gates": failed_qualification_gates,
            "closed_loop_primary_bottlenecks": list(closed_loop.get("primary_bottlenecks_in_order", ())),
            "authoritative_execution_path": [
                "LawSpaceAPI/LawSpaceRuntime",
                "CommonScientificRules",
                "adaptive/cognitive/research owners",
                "PhiCompiler typed recovery when observation recovery is requested",
                "typed U4 hypothesis materialization",
                "research-local theory lifecycle + stable unknown-variable symbolization",
                "ScientificExploitation discriminating observable birth",
                "typed measurement projection from source formula to explicitly bound provider primitives",
                "semantic evidence need + SourceProvider capability resolution",
                "KnowledgeEvolution candidate-world binding",
                "KnowledgeEvolution response projection freeze",
                "ScientificExploitation lowering plan + KnowledgeEvolution candidate prediction freeze",
                "FrozenExperimentExecution + explicit adapters",
                "ScientificVerification + WORLD attestation",
                "U5 replay",
                "ScientificPromotion/KnowledgeEvolution revision",
            ],
            "integration_policy": {
                "new_parallel_scientific_owner_created": False,
                "existing_owners_reused": True,
                "source_only_snapshot_may_claim_release_ready": False,
                "unknown_or_missing_evidence_fails_closed": True,
                "candidate_utility_is_not_truth_probability": True,
                "provider_availability_does_not_define_theory_existence": True,
                "unknown_symbolization_never_implies_canonical_axis_birth": True,
                "typed_measurement_projection_precedes_provider_execution": True,
            },
        }
        return {**payload, "digest": digest_payload(payload)}

    def get_source_provider_capability_registry(self) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import load_provider_capability_registry
        return load_provider_capability_registry(self.runtime.root)

    def match_source_provider(self, intent: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import match_source_provider
        return match_source_provider(intent, self.runtime.root)

    def get_world_trust_registry(self) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import load_world_trust_registry
        return load_world_trust_registry(self.runtime.root)

    def plan_world_evidence_campaign(
        self, candidates: Sequence[Mapping[str, Any]], *, max_items: int = 10
    ) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import plan_world_evidence_campaign
        return plan_world_evidence_campaign(candidates, self.runtime.root, max_items=max_items)

    def run_world_closed_loop_campaign(
        self, *, max_frontier_rows: int = 200, max_campaign_items: int = 10
    ) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import run_world_closed_loop_campaign
        return run_world_closed_loop_campaign(
            self.runtime.root,
            max_frontier_rows=max_frontier_rows,
            max_campaign_items=max_campaign_items,
        )

    def audit_existing_closed_loop_integration(
        self, *, max_frontier_rows: int = 500, max_campaign_items: int = 8
    ) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import audit_existing_closed_loop_integration
        return audit_existing_closed_loop_integration(
            self.runtime.root,
            max_frontier_rows=max_frontier_rows,
            max_campaign_items=max_campaign_items,
        )

    def run_existing_closed_loop_glue(
        self, *, max_frontier_rows: int = 500, max_campaign_items: int = 8
    ) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import run_existing_closed_loop_glue
        return run_existing_closed_loop_glue(
            self.runtime.root,
            max_frontier_rows=max_frontier_rows,
            max_campaign_items=max_campaign_items,
        )

    def run_existing_lowering_projection_preflight(
        self, *, max_frontier_rows: int = 500, max_campaign_items: int = 8
    ) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import run_existing_lowering_projection_preflight
        return run_existing_lowering_projection_preflight(
            self.runtime.root,
            max_frontier_rows=max_frontier_rows,
            max_campaign_items=max_campaign_items,
        )

    def compile_required_evidence_routes(
        self, *, max_frontier_rows: int = 500, max_campaign_items: int = 8
    ) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import compile_required_evidence_routes
        return compile_required_evidence_routes(
            self.runtime.root,
            max_frontier_rows=max_frontier_rows,
            max_campaign_items=max_campaign_items,
        )

    def compile_universal_required_evidence_loop(
        self,
        candidate_specs: Sequence[Mapping[str, Any]] | None = None,
        *,
        max_frontier_rows: int = 500,
        max_campaign_items: int = 8,
    ) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import compile_universal_required_evidence_loop
        return compile_universal_required_evidence_loop(
            self.runtime.root,
            candidate_specs=candidate_specs,
            max_frontier_rows=max_frontier_rows,
            max_campaign_items=max_campaign_items,
        )

    def derive_semantic_evidence_needs(self, candidate: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import derive_semantic_evidence_needs
        return derive_semantic_evidence_needs(candidate)

    def evaluate_research_local_theory_lifecycle(self, *, max_frontier_rows: int = 500) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import evaluate_research_local_theory_lifecycle
        return evaluate_research_local_theory_lifecycle(self.runtime.root, max_frontier_rows=max_frontier_rows)

    def derive_research_local_unknown_variable(self, candidate_id: str) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import _frontier_rows, _frontier_row_count, derive_research_local_unknown_variable_contract
        cid = str(candidate_id).strip()
        for row in _frontier_rows(self.runtime.root, limit=max(1, _frontier_row_count(self.runtime.root))):
            if str(row.get("candidate_id", "")) == cid:
                return derive_research_local_unknown_variable_contract(row)
        raise KeyError(f"frontier candidate not found: {cid}")

    def get_research_local_unknown_variable_portfolio(self, *, max_frontier_rows: int = 500) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import derive_research_local_unknown_variable_portfolio
        return derive_research_local_unknown_variable_portfolio(self.runtime.root, max_frontier_rows=max_frontier_rows)


    def get_provider_realized_prediction_freeze_worklist(self) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import derive_provider_realized_prediction_freeze_worklist
        return derive_provider_realized_prediction_freeze_worklist(self.runtime.root)

    def get_prediction_bridge_invention_portfolio(self) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import derive_prediction_bridge_invention_portfolio
        return derive_prediction_bridge_invention_portfolio(self.runtime.root)

    def acquire_phi_candidate_native_prediction_evidence(self, candidate_id: str, *, timeout_seconds: float = 30.0) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import acquire_candidate_native_prediction_evidence
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        receipt = acquire_candidate_native_prediction_evidence(
            candidate_id, self.runtime.root, timeout_seconds=timeout_seconds
        )
        commit = KnowledgeEvolutionKernel(self.runtime.root).commit_candidate_native_evidence_acquisition_attempts([receipt])
        return {
            "status": receipt.get("status"),
            "candidate_id": receipt.get("candidate_id"),
            "acquisition_receipt": receipt,
            "knowledge_commit": commit,
            "candidate_native_evidence_ready": receipt.get("candidate_native_evidence_ready") is True,
            "frozen_prediction_created": False,
            "world_attestation_created": False,
            "scientific_promotion_allowed": False,
        }

    def get_theory_junction_frontier(self, *, pair_rank_start: int = 0, step_budget: int = 64) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import derive_theory_junction_frontier
        return derive_theory_junction_frontier(self.runtime.root, pair_rank_start=pair_rank_start, step_budget=step_budget)

    def assess_phi_theory_junction_prediction_readiness(self, junction_ids: Sequence[str]) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import assess_theory_junction_prediction_readiness
        return assess_theory_junction_prediction_readiness(self.runtime.root, junction_ids=junction_ids)

    def get_candidate_epistemic_passport_portfolio(self, *, max_frontier_rows: int = 5000) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import derive_candidate_epistemic_passport_portfolio
        return derive_candidate_epistemic_passport_portfolio(self.runtime.root, max_frontier_rows=max_frontier_rows)

    def get_open_epistemic_frontier_snapshot(self, *, theory_junction_pair_rank_start: int = 0, theory_junction_step_budget: int = 64) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import derive_open_epistemic_frontier_snapshot
        return derive_open_epistemic_frontier_snapshot(
            self.runtime.root,
            theory_junction_pair_rank_start=theory_junction_pair_rank_start,
            theory_junction_step_budget=theory_junction_step_budget,
        )

    def commit_phi_prediction_freeze_obligations(self, receipts: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        return KnowledgeEvolutionKernel(self.runtime.root).commit_candidate_prediction_freeze_obligations(receipts)

    def commit_phi_prediction_bridge_invention_attempts(self, receipts: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        return KnowledgeEvolutionKernel(self.runtime.root).commit_candidate_prediction_invention_attempts(receipts)

    def commit_phi_candidate_epistemic_passports(self, receipts: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        return KnowledgeEvolutionKernel(self.runtime.root).commit_candidate_epistemic_passports(receipts)

    def commit_phi_theory_junction_residuals(self, receipts: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        return KnowledgeEvolutionKernel(self.runtime.root).commit_theory_junction_residuals(receipts)

    def advance_phi_theory_junction_frontier(self, *, step_budget: int = 64) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        return KnowledgeEvolutionKernel(self.runtime.root).advance_theory_junction_frontier(step_budget=step_budget)

    def prove_phi_typed_measurement_projection(self, candidate_id: str) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import prove_typed_measurement_projection
        return prove_typed_measurement_projection(candidate_id, self.runtime.root)

    def get_phi_typed_measurement_projection_portfolio(self, *, max_contracts: int | None = None) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import prove_typed_measurement_projection_portfolio
        return prove_typed_measurement_projection_portfolio(self.runtime.root, max_contracts=max_contracts)

    def execute_universal_obligation_step(self, obligation_record: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import execute_universal_obligation_step
        return execute_universal_obligation_step(self.runtime.root, obligation_record=obligation_record)

    def run_universal_obligation_execution_loop(
        self,
        candidate_specs: Sequence[Mapping[str, Any]] | None = None,
        *,
        max_frontier_rows: int = 500,
        max_campaign_items: int = 8,
        max_execution_steps: int | None = None,
    ) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import run_universal_obligation_execution_loop
        return run_universal_obligation_execution_loop(
            self.runtime.root,
            candidate_specs=candidate_specs,
            max_frontier_rows=max_frontier_rows,
            max_campaign_items=max_campaign_items,
            max_execution_steps=max_execution_steps,
        )

    def run_epistemic_metabolism_cycle(
        self,
        candidate_specs: Sequence[Mapping[str, Any]] | None = None,
        *,
        max_frontier_rows: int = 500,
        max_campaign_items: int = 8,
        max_execution_steps: int | None = None,
    ) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import run_epistemic_metabolism_cycle
        return run_epistemic_metabolism_cycle(
            self.runtime.root,
            candidate_specs=candidate_specs,
            max_frontier_rows=max_frontier_rows,
            max_campaign_items=max_campaign_items,
            max_execution_steps=max_execution_steps,
        )

    def search_ideal_ai_formula_candidates(
        self,
        candidate_specs: Sequence[Mapping[str, Any]] | None = None,
        *,
        max_frontier_rows: int = 500,
        max_campaign_items: int = 8,
        max_execution_steps: int | None = None,
    ) -> Mapping[str, Any]:
        from source.organs.observations.source_capabilities import search_ideal_ai_formula_candidates
        return search_ideal_ai_formula_candidates(
            self.runtime.root,
            candidate_specs=candidate_specs,
            max_frontier_rows=max_frontier_rows,
            max_campaign_items=max_campaign_items,
            max_execution_steps=max_execution_steps,
        )


    def get_black_hole_lab_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.black_hole import BlackHoleLabOwner
        return BlackHoleLabOwner().contract()

    def evaluate_black_hole_lab(self, candidate_id: str, *, mass_kg: float, radius_m: float, ell_q_m: float = 1.616255e-35, beta: float = 1.0, memory_time_s: float | None = None, entropy_gradient_scale: float | None = None, causal_order_parameter: float | None = None) -> Mapping[str, Any]:
        from source.organs.adapters.black_hole import BlackHoleLabOwner
        return BlackHoleLabOwner().evaluate(candidate_id, mass_kg=mass_kg, radius_m=radius_m, ell_q_m=ell_q_m, beta=beta, memory_time_s=memory_time_s, entropy_gradient_scale=entropy_gradient_scale, causal_order_parameter=causal_order_parameter)

    def run_black_hole_lab_qualification(self) -> Mapping[str, Any]:
        from source.organs.adapters.black_hole import BlackHoleLabOwner
        return BlackHoleLabOwner().qualification()

    def get_black_hole_dynamic_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.black_hole import BlackHoleLabOwner
        return BlackHoleLabOwner().dynamic_contract()

    def run_black_hole_vaidya_benchmark(self, *, mass0_kg: float = 1.98847e30, duration_s: float = 1.0, mass_fraction_change: float = 1.0e-3, orientation: str = "INGOING") -> Mapping[str, Any]:
        from source.organs.adapters.black_hole import BlackHoleLabOwner
        return BlackHoleLabOwner().run_vaidya_benchmark(mass0_kg=mass0_kg, duration_s=duration_s, mass_fraction_change=mass_fraction_change, orientation=orientation)

    def assess_black_hole_dynamic_closure(self, candidate_id: str) -> Mapping[str, Any]:
        from source.organs.adapters.black_hole import BlackHoleLabOwner
        return BlackHoleLabOwner().assess_dynamic_closure(candidate_id)

    def get_einstein_dynamics_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().contract()

    def analyze_einstein_adaptive_axes(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().adaptive_axis_analysis()

    def derive_spherical_einstein_equations(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().derive_spherical_equations()

    def solve_einstein_exact_sector(self, sector_id: str) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().solve_exact_sector(sector_id)

    def derive_einstein_massless_scalar_system(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().derive_massless_scalar_cauchy_system()

    def run_einstein_massless_scalar_pre_horizon_benchmark(self, *, amplitude: float = 1.0e-3, r_max: float = 20.0, t_final: float = 0.5, center: float = 7.0, width: float = 1.5) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().run_massless_scalar_pre_horizon_benchmark(amplitude=amplitude, r_max=r_max, t_final=t_final, center=center, width=width)

    def derive_einstein_massless_scalar_horizon_penetrating_system(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().derive_massless_scalar_horizon_penetrating_system()

    def run_einstein_massless_scalar_horizon_formation_benchmark(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().run_massless_scalar_horizon_formation_benchmark()

    def run_blind_covariant_operator_search(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().run_blind_covariant_operator_search()

    def derive_frozen_blind_operator_black_hole_solution(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().derive_frozen_blind_operator_black_hole_solution()

    def continue_blind_covariant_operator_search_after_prior_art_kill(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().continue_blind_covariant_operator_search_after_prior_art_kill()

    def get_blind_covariant_operator_postfreeze_assessment(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().get_blind_covariant_operator_postfreeze_assessment()

    def run_blind_representation_branch_search(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().run_blind_representation_branch_search()

    def derive_frozen_auxiliary_branch_black_hole_solution(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().derive_frozen_auxiliary_branch_black_hole_solution()

    def get_blind_representation_postfreeze_assessment(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().get_blind_representation_postfreeze_assessment()

    def continue_blind_representation_search_after_auxiliary_kill(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().continue_blind_representation_search_after_auxiliary_kill()

    def continue_auxiliary_branch_after_prior_art_kill(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().continue_auxiliary_branch_after_prior_art_kill()

    def get_auxiliary_cubic_postfreeze_assessment(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().get_auxiliary_cubic_postfreeze_assessment()

    def run_causal_nonlocal_memory_discriminant(self, *, tau: float = 1.0, radius: float = 6.0, bump_amplitude: float = 0.25) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().run_causal_nonlocal_memory_discriminant(tau=tau, radius=radius, bump_amplitude=bump_amplitude)

    def run_blind_causal_nonlocal_metric_closure_search(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().run_blind_causal_nonlocal_metric_closure_search()

    def run_frozen_causal_nonlocal_metric_closure_experiment(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().run_frozen_causal_nonlocal_metric_closure_experiment()

    def get_causal_nonlocal_metric_closure_postfreeze_assessment(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().get_causal_nonlocal_metric_closure_postfreeze_assessment()

    def run_causal_nonlocal_metric_closure_qualification(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().run_causal_nonlocal_metric_closure_qualification()

    def get_curvature_memory_covariant_closure(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner()._curvature_memory_exact_covariant_closure()

    def run_curvature_memory_order_reduced_black_hole_experiment(self, *, beta: float = 0.05) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().run_curvature_memory_order_reduced_black_hole_experiment(beta=beta)

    def run_curvature_memory_closure_qualification(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().run_curvature_memory_closure_qualification()

    def rank_blind_representation_frontier(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().rank_blind_representation_frontier()

    def run_blind_representation_qualification(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().run_blind_representation_qualification()

    def assess_general_4d_einstein_problem(self, *, coordinate_condition: str = "UNDECLARED", pde_formulation_class: str = "UNDECLARED", matter_closure_relation: str = "UNDECLARED", initial_data_construction_method: str = "UNDECLARED", numerical_boundary_condition_class: str = "UNDECLARED", constraint_control_scheme: str = "UNDECLARED") -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().assess_general_4d_problem(
            coordinate_condition=coordinate_condition,
            pde_formulation_class=pde_formulation_class,
            matter_closure_relation=matter_closure_relation,
            initial_data_construction_method=initial_data_construction_method,
            numerical_boundary_condition_class=numerical_boundary_condition_class,
            constraint_control_scheme=constraint_control_scheme,
        )

    def run_einstein_dynamics_qualification(self) -> Mapping[str, Any]:
        from source.organs.adapters.einstein_dynamics import EinsteinDynamicsOwner
        return EinsteinDynamicsOwner().qualification()

    def promote_dynamic_axis(
        self, proposal: Mapping[str, Any], validation: Mapping[str, Any], *,
        mutate: bool = True, authorization: Mapping[str, Any] | None = None,
    ) -> Mapping[str, Any]:
        from source.organs.verification.promotion_confirmation import validate_canonical_mutation_authorization
        from source.organs.research.research_cycle import DynamicAxisPromotionOwner, DynamicAxisProposal
        owner = DynamicAxisPromotionOwner(self.runtime.root)
        parsed = DynamicAxisProposal(**dict(proposal))
        dry = dict(owner.evaluate_and_promote(parsed, dict(validation), mutate=False))
        if not bool(mutate) or dry.get("qualified") is not True:
            return dry
        evidence_digest = str(dict(dry.get("scientific_verification") or {}).get("verification_digest", ""))
        ok = validate_canonical_mutation_authorization(
            authorization, scope="DYNAMIC_AXIS_CANONICALIZATION",
            qualification_digest=str(dry.get("digest", "")),
            evidence_digest=evidence_digest,
        )
        if not ok:
            blocked = dict(dry)
            blocked["status"] = "BLOCKED_MISSING_HUMAN_MUTATION_AUTHORIZATION"
            blocked["mutation_requested"] = True
            blocked["persistence"] = {"status": "NOT_MUTATED"}
            blocked["claim_boundary"] = {
                **dict(dry.get("claim_boundary") or {}),
                "canonical_axis_registered": False,
                "human_authorization_required": True,
            }
            blocked["digest"] = digest_payload({k: v for k, v in blocked.items() if k != "digest"})
            return blocked
        return owner.evaluate_and_promote(parsed, dict(validation), mutate=True)

    def run_axis_modeling_with_dynamic_expansion(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.mathematics.axis_modeling import AxisModelingOwner
        from source.organs.research.research_cycle import DynamicAxisPromotionOwner, DynamicAxisProposal
        payload = dict(request)
        promotion_cfg = dict(payload.pop("canonical_promotion", {}) or {})
        modeling = AxisModelingOwner().run_exact_research(payload)
        admission = modeling.get("semantic_axis_admission")
        if not admission or admission.get("status") != "ADMITTED_PROVISIONAL_RESEARCH_AXIS":
            return {
                "modeling": modeling,
                "promotion": {"status": "NO_PROMOTABLE_AXIS_BIRTH"},
                "canonical_registry_mutated": False,
            }
        if not promotion_cfg:
            return {
                "modeling": modeling,
                "promotion": {"status": "VALIDATION_REQUIRED_BEFORE_CANONICAL_MUTATION"},
                "canonical_registry_mutated": False,
            }
        best = dict(modeling.get("best_axis_birth") or {})
        validation = dict(promotion_cfg.get("validation", {}))
        validation.setdefault("measurement_uncertainty_declared", bool(modeling.get("dataset", {}).get("measurement_uncertainty_declared")))
        validation.setdefault("identifiability_pass", bool(best.get("derived_feature_identifiability_pass")))
        validation.setdefault("ood_pass", best.get("status") == "AXIS_BIRTH_OOD_VALIDATED")
        validation.setdefault("ood_fractional_improvement", float(best.get("ood_rmse_fractional_improvement", 0.0)))
        validation.setdefault("complexity_penalized_delta_log_likelihood", float(best.get("axis_score", 0.0)))
        validation.setdefault("derivation", str(best.get("generated_coordinate", "")))
        proposal = DynamicAxisProposal(**dict(admission["proposal"]))
        receipt = self.promote_dynamic_axis(
            admission["proposal"], validation,
            mutate=bool(promotion_cfg.get("mutate", True)),
            authorization=promotion_cfg.get("authorization"),
        )
        return {
            "modeling": modeling,
            "promotion": receipt,
            "canonical_registry_mutated": bool(receipt.get("claim_boundary", {}).get("canonical_axis_registered")),
        }


    def get_pharmaceutical_domain_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.pharmaceutical import PharmaceuticalDomainOwner
        return PharmaceuticalDomainOwner().contract()

    def assess_pharmaceutical_research_record(self, record: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.adapters.pharmaceutical import PharmaceuticalDomainOwner
        return PharmaceuticalDomainOwner().assess_research_record(dict(record))

    def get_pharmaceutical_axis_subset(self, axis_ids: Sequence[str]) -> Mapping[str, Any]:
        from source.organs.adapters.pharmaceutical import PharmaceuticalDomainOwner
        return PharmaceuticalDomainOwner().axis_subset(axis_ids)

    def derive_pharmaceutical_selectivity(self, selectivity_profile: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.adapters.pharmaceutical import PharmaceuticalDomainOwner
        return PharmaceuticalDomainOwner().derive_selectivity_from_profile(dict(selectivity_profile))

    def assess_pharmaceutical_hypothesis(
        self, coordinate: Mapping[str, Any], evidence: Mapping[str, Any] | None = None,
        verification_bundle: Mapping[str, Any] | None = None,
    ) -> Mapping[str, Any]:
        from source.organs.adapters.pharmaceutical import PharmaceuticalDomainOwner
        return PharmaceuticalDomainOwner().assess_hypothesis(
            dict(coordinate), dict(evidence or {}), dict(verification_bundle or {}),
        )


    def get_pharmaceutical_problem_atlas_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.pharmaceutical_problem_atlas import PharmaceuticalProblemAtlasOwner
        return PharmaceuticalProblemAtlasOwner().contract()

    def get_pharmaceutical_research_operator_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.pharmaceutical_problem_atlas import PharmaceuticalResearchOperatorOwner
        return PharmaceuticalResearchOperatorOwner().contract()

    def load_pharmaceutical_problem_atlas(self, atlas_path: str | Path | None = None) -> Mapping[str, Any]:
        from source.organs.adapters.pharmaceutical_problem_atlas import PharmaceuticalProblemAtlasOwner
        path = Path(atlas_path) if atlas_path is not None else self.runtime.root / "data" / "pharmaceutical" / "pharmaceutical_problem_atlas_v8_3.json"
        return PharmaceuticalProblemAtlasOwner().load_atlas(path)

    def get_pharmaceutical_problem(self, problem_id: str, atlas_path: str | Path | None = None) -> Mapping[str, Any]:
        atlas = self.load_pharmaceutical_problem_atlas(atlas_path)
        for row in atlas.get("rows", ()):
            if str(row.get("problem_id")) == str(problem_id):
                return row
        raise KeyError(problem_id)

    def prepare_pharmaceutical_world_cycle(
        self, problem_id: str, atlas_path: str | Path | None = None,
        verification_bundle: Mapping[str, Any] | None = None,
        predictive_model_receipt: Mapping[str, Any] | None = None,
        predictive_verification_bundle: Mapping[str, Any] | None = None,
    ) -> Mapping[str, Any]:
        from source.organs.adapters.pharmaceutical_problem_atlas import PharmaceuticalProblemAtlasOwner
        problem = self.get_pharmaceutical_problem(problem_id, atlas_path)
        return PharmaceuticalProblemAtlasOwner().prepare_world_cycle(
            problem, verification_bundle=verification_bundle,
            predictive_model_receipt=predictive_model_receipt,
            predictive_verification_bundle=predictive_verification_bundle,
        )

    def get_particle_space_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.particle_space import ParticleSpaceOwner
        return ParticleSpaceOwner().contract()

    def enumerate_particle_space(self, bounds: Mapping[str, Any] | None = None) -> Mapping[str, Any]:
        from source.organs.adapters.particle_space import ParticleSpaceBounds, ParticleSpaceOwner
        b = ParticleSpaceBounds(**dict(bounds or {}))
        owner = ParticleSpaceOwner()
        cells = owner.enumerate_cells(b)
        return {
            "contract": owner.contract(),
            "summary": owner.census_summary(b),
            "cells": cells,
        }

    def search_particle_space_cells(
        self, *, status: str | None = None, spin: str | None = None,
        sector_tag: str | None = None, su3_label: str | None = None,
        su2_dimension: int | None = None, global_form: str | None = None,
        global_form_compatible: bool | None = None, limit: int = 100, postfreeze: bool = True,
    ) -> list[Mapping[str, Any]]:
        import json
        path = self.runtime.root / "data" / "particles" / (
            "particle_space_census_postfreeze_v7_3.jsonl" if postfreeze
            else "particle_space_census_v7_3.jsonl"
        )
        if not path.exists():
            raise FileNotFoundError(path)
        rows = []
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                row = json.loads(line)
                c = row.get("coordinate", {})
                if status and row.get("status") != status: continue
                if spin and c.get("spin") != spin: continue
                if sector_tag and sector_tag not in row.get("sector_tags", ()): continue
                if su3_label and c.get("su3_label") != su3_label: continue
                if su2_dimension is not None and int(c.get("su2_dimension", -1)) != int(su2_dimension): continue
                if global_form is not None:
                    branch = row.get("global_form_axis", {}).get("branches", {}).get(global_form)
                    if branch is None: continue
                    if global_form_compatible is not None and branch.get("compatible") is not global_form_compatible: continue
                rows.append(row)
                if len(rows) >= max(0, int(limit)): break
        return rows

    def get_particle_space_cell(self, particle_id: str, *, postfreeze: bool = True) -> Mapping[str, Any]:
        rows = self.search_particle_space_cells(limit=1000000, postfreeze=postfreeze)
        for row in rows:
            if row.get("particle_id") == particle_id:
                return row
        raise KeyError(particle_id)

    def get_particle_space_postfreeze_summary(self) -> Mapping[str, Any]:
        import json
        path = self.runtime.root / "reports" / "PARTICLE_SPACE_POSTFREEZE_CENSUS_CURRENT.json"
        if not path.exists():
            raise FileNotFoundError(path)
        return json.loads(path.read_text(encoding="utf-8"))


    def get_particle_space_global_form_summary(self) -> Mapping[str, Any]:
        post = self.get_particle_space_postfreeze_summary()
        return post["summary"]["global_form_axis"]

    def run_particle_space_whole_representation_blind(self) -> Mapping[str, Any]:
        from source.organs.adapters.particle_space import ParticleSpaceBounds, ParticleSpaceOwner
        return ParticleSpaceOwner().whole_representation_blind_benchmark(ParticleSpaceBounds(spins=("1/2",)))

    def run_particle_space_blind_discovery(self) -> Mapping[str, Any]:
        from source.organs.adapters.particle_space import ParticleSpaceBounds, ParticleSpaceOwner
        return ParticleSpaceOwner().blind_discovery_freeze(ParticleSpaceBounds(), neighbour_count=12, shortlist_count=32)

    def close_particle_space_coordinate(
        self, *, spin: str, su3_dynkin: Sequence[int], su2_dimension: int, hypercharge: Any,
        copy: int = 1, field_realization: str, selected_global_form: str | None = None,
        selection_provenance: Mapping[str, Any] | None = None,
    ) -> Mapping[str, Any]:
        from source.organs.adapters.particle_space import ParticleSpaceOwner
        return ParticleSpaceOwner().close_coordinate(
            spin=spin, su3_dynkin=su3_dynkin, su2_dimension=su2_dimension,
            hypercharge=hypercharge, copy=copy, field_realization=field_realization,
            selected_global_form=selected_global_form, selection_provenance=selection_provenance,
        )

    def run_particle_space_census_qualification(self) -> Mapping[str, Any]:
        return self._call_optional_evaluation("evaluation.particle_space_census_qualification", "run_release_qualification")

    def get_particle_space_collider_qualification_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.particle_collider import ParticleColliderQualification
        return ParticleColliderQualification().contract()

    def evaluate_particle_space_d7_reference(self, mass_tev: float, lambda_eff_tev: float) -> Mapping[str, Any]:
        from source.organs.adapters.particle_collider import ParticleColliderQualification
        return ParticleColliderQualification.d7_reference_point(mass_tev, lambda_eff_tev)

    def get_particle_space_recast_technical_gate(self) -> Mapping[str, Any]:
        import json
        path = self.runtime.root / "reports" / "particle_space_recast_technical_gate_status_current.json"
        if not path.exists():
            raise FileNotFoundError(path)
        return json.loads(path.read_text(encoding="utf-8"))

    def run_particle_space_collider_qualification(self) -> Mapping[str, Any]:
        return self._call_optional_evaluation("evaluation.particle_space_collider_qualification", "run_release_qualification", self.runtime.root)

    def get_particle_candidate_dossier_contract(self) -> Mapping[str, Any]:
        from source.organs.adapters.particle_candidate_dossiers import ParticleCandidateDossierOwner
        return ParticleCandidateDossierOwner().contract()

    def list_particle_candidate_dossiers(self) -> list[Mapping[str, Any]]:
        from source.organs.adapters.particle_candidate_dossiers import ParticleCandidateDossierOwner
        return ParticleCandidateDossierOwner().build_internal_dossiers()

    def get_particle_candidate_dossier(self, candidate_id: str) -> Mapping[str, Any]:
        from source.organs.adapters.particle_candidate_dossiers import ParticleCandidateDossierOwner
        return ParticleCandidateDossierOwner().get(candidate_id)

    def get_particle_candidate_dossier_postfreeze(self, candidate_id: str) -> Mapping[str, Any]:
        import json
        path = self.runtime.root / "reports" / "PARTICLE_CANDIDATE_DOSSIERS_POSTFREEZE_CURRENT.json"
        if not path.exists():
            raise FileNotFoundError(path)
        receipt = json.loads(path.read_text(encoding="utf-8"))
        for row in receipt.get("dossiers", []):
            if row.get("candidate_id") == candidate_id:
                return row
        raise KeyError(candidate_id)

    def run_particle_candidate_dossier_qualification(self) -> Mapping[str, Any]:
        return self._call_optional_evaluation("evaluation.particle_candidate_dossier_qualification", "run_release_qualification", self.runtime.root)

    def get_phi_cognitive_core_contract(self) -> Mapping[str, Any]:
        from source.ai.cognitive_core import PhiCognitiveCore
        return PhiCognitiveCore(self.runtime).contract()

    def get_phi_cognitive_state(self) -> Mapping[str, Any]:
        from source.ai.cognitive_core import PhiCognitiveCore
        return PhiCognitiveCore(self.runtime).memory.load()

    def run_phi_cognitive_cycle(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.cognitive_core import PhiCognitiveCore
        return PhiCognitiveCore(self.runtime).run(request, commit=True)

    def run_phi_generated_axis_cycle(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.cognitive_core import PhiCognitiveCore
        return PhiCognitiveCore(self.runtime).run_generated_axis_cycle(request, commit=True)




























    def get_phi_communication_contract(self) -> Mapping[str, Any]:
        from source.ai.cognitive_core import PhiCommunicationOwner
        return PhiCommunicationOwner().contract()

    def analyze_phi_communication(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.cognitive_core import PhiCognitiveCore
        return PhiCognitiveCore(self.runtime).communication.analyze(request)

    def synthesize_phi_communication_code(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.cognitive_core import PhiCognitiveCore
        return PhiCognitiveCore(self.runtime).communication.synthesize_code(request)

    def get_phi_resident_cognitive_contract(self) -> Mapping[str, Any]:
        from source.ai.resident_cognitive import ResidentCognitiveOrganism
        return ResidentCognitiveOrganism(self.runtime).contract()

    def get_phi_resident_state(self) -> Mapping[str, Any]:
        from source.ai.resident_cognitive import ResidentCognitiveOrganism
        return ResidentCognitiveOrganism(self.runtime).state.load()

    def scan_phi_open_world(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.resident_cognitive import ResidentCognitiveOrganism
        return ResidentCognitiveOrganism(self.runtime).scan_open_world(request)

    def select_phi_open_world_action(self, freeze: Mapping[str, Any], request: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.resident_cognitive import ResidentCognitiveOrganism
        return ResidentCognitiveOrganism(self.runtime).select_open_world_action(freeze, request)

    def run_phi_resident_heartbeat(self, event: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.resident_cognitive import ResidentCognitiveOrganism
        return ResidentCognitiveOrganism(self.runtime).heartbeat(event, commit=True)

    def record_phi_world_action_experience(self, experience: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.resident_cognitive import ResidentCognitiveOrganism
        return ResidentCognitiveOrganism(self.runtime).record_world_action_experience(experience, commit=True)

    def learn_phi_world_action_model(self, min_pair_support: int = 3) -> Mapping[str, Any]:
        from source.ai.resident_cognitive import ResidentCognitiveOrganism
        return ResidentCognitiveOrganism(self.runtime).learn_world_action_model(commit=True, min_pair_support=min_pair_support)

    def learn_phi_contextual_world_action_model(self, min_pair_support: int = 3) -> Mapping[str, Any]:
        from source.ai.resident_cognitive import ResidentCognitiveOrganism
        return ResidentCognitiveOrganism(self.runtime).learn_contextual_nonstationary_world_action_model(commit=True, min_pair_support=min_pair_support)

    def select_phi_learned_world_action(self, freeze: Mapping[str, Any], request: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.resident_cognitive import ResidentCognitiveOrganism
        return ResidentCognitiveOrganism(self.runtime).select_action_from_learned_world_model(freeze, request)

    def select_phi_contextual_world_action(self, freeze: Mapping[str, Any], request: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.resident_cognitive import ResidentCognitiveOrganism
        return ResidentCognitiveOrganism(self.runtime).select_action_from_contextual_world_model(freeze, request)

    def online_update_phi_world_action_model(self, min_pair_support: int = 3) -> Mapping[str, Any]:
        from source.ai.resident_cognitive import ResidentCognitiveOrganism
        return ResidentCognitiveOrganism(self.runtime).online_update_world_action_model(commit=True, min_pair_support=min_pair_support)

    def prepare_phi_typed_world_action(self, envelope: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.resident_cognitive import ResidentCognitiveOrganism
        return ResidentCognitiveOrganism(self.runtime).prepare_typed_world_action(envelope, commit=True)

    def bind_phi_typed_world_action_result(self, prepared: Mapping[str, Any], result: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.resident_cognitive import ResidentCognitiveOrganism
        return ResidentCognitiveOrganism(self.runtime).bind_typed_world_action_result(prepared, result)

    def run_phi_blind_process_isolation_exam(self) -> Mapping[str, Any]:
        from source.ai.resident_cognitive import ResidentCognitiveOrganism
        return ResidentCognitiveOrganism(self.runtime).run_blind_process_isolation_exam()

    def select_phi_resource_aware_action(self, freeze: Mapping[str, Any], request: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.resident_cognitive import ResidentCognitiveOrganism
        return ResidentCognitiveOrganism(self.runtime).select_resource_aware_action(freeze, request)

    def run_phi_missing_representation_blind_world(self, request: Mapping[str, Any] | None = None) -> Mapping[str, Any]:
        from source.ai.resident_cognitive import ResidentCognitiveOrganism
        return ResidentCognitiveOrganism(self.runtime).run_missing_representation_blind_world(request)

    def evolve_phi_resident_ontology(self, concepts: Sequence[Mapping[str, Any]], evidence: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.resident_cognitive import ResidentCognitiveOrganism
        return ResidentCognitiveOrganism(self.runtime).ontology.evolve(concepts, evidence)

    def evolve_phi_higher_order_operator(self, operators: Sequence[Mapping[str, Any]], stress_receipts: Sequence[Mapping[str, Any]], composition_receipt: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.resident_cognitive import ResidentCognitiveOrganism
        return ResidentCognitiveOrganism(self.runtime).higher_operators.evolve(operators, stress_receipts, composition_receipt)

    def run_phi_resident_long_horizon(self, events: Sequence[Mapping[str, Any]], budget: Mapping[str, float], consolidation_interval: int = 16) -> Mapping[str, Any]:
        from source.ai.resident_cognitive import ResidentCognitiveOrganism
        return ResidentCognitiveOrganism(self.runtime).run_long_horizon(events, budget=budget, consolidation_interval=consolidation_interval, commit=True)

    def run_phi_resident_qualification(self) -> Mapping[str, Any]:
        from source.ai.resident_cognitive import ResidentCognitiveOrganism
        return ResidentCognitiveOrganism.run_qualification(self.runtime.root)


    def get_phi_knowledge_evolution_contract(self) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        return KnowledgeEvolutionKernel(self.runtime.root).contract()

    def get_phi_knowledge_evolution_state(self) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        return KnowledgeEvolutionKernel(self.runtime.root).state()

    def birth_phi_discriminating_observable_contract(self, candidate_id: str) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        return KnowledgeEvolutionKernel(self.runtime.root).derive_candidate_discriminating_observable_contract(candidate_id=candidate_id)

    def commit_phi_discriminating_observable_contract(self, receipt: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        return KnowledgeEvolutionKernel(self.runtime.root).commit_candidate_discriminating_observable_contract(receipt)

    def commit_phi_typed_measurement_projection_contracts(self, receipts: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        return KnowledgeEvolutionKernel(self.runtime.root).commit_candidate_measurement_projection_contracts(receipts)

    def commit_phi_research_local_unknown_variables(self, receipts: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        return KnowledgeEvolutionKernel(self.runtime.root).commit_research_local_unknown_variables(receipts)

    def assess_phi_candidate_world_binding(self, candidate_id: str, dataset_id: str) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        return KnowledgeEvolutionKernel(self.runtime.root).assess_candidate_world_binding(candidate_id=candidate_id, dataset_id=dataset_id)

    def commit_phi_candidate_world_binding(self, receipt: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        return KnowledgeEvolutionKernel(self.runtime.root).commit_candidate_world_binding(receipt)

    def assess_phi_candidate_response_projection(self, candidate_id: str, dataset_id: str, response_projection_id: str) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        return KnowledgeEvolutionKernel(self.runtime.root).assess_candidate_response_projection(
            candidate_id=candidate_id, dataset_id=dataset_id, response_projection_id=response_projection_id,
        )

    def commit_phi_candidate_response_projection(self, receipt: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        return KnowledgeEvolutionKernel(self.runtime.root).commit_candidate_response_projection(receipt)

    def execute_phi_candidate_measurement(self, candidate_id: str, dataset_id: str, response_projection_id: str) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        return KnowledgeEvolutionKernel(self.runtime.root).execute_candidate_measurement(
            candidate_id=candidate_id, dataset_id=dataset_id, response_projection_id=response_projection_id,
        )

    def build_phi_world_attestation(self, verification_bundles: Sequence[Mapping[str, Any]], measurements: Sequence[Mapping[str, Any]] = (), qualification_mode: bool = False) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        kernel = KnowledgeEvolutionKernel(self.runtime.root)
        return kernel.world.attest(verification_bundles=verification_bundles, measurements=measurements, qualification_mode=qualification_mode, persist_path=kernel.state_path)

    def assess_phi_domain_birth(self, *, scan_receipt: Mapping[str, Any], attestation: Mapping[str, Any], domain_id: str, description_ru: str, axes: Sequence[Mapping[str, Any]], evidence_rows: Sequence[Mapping[str, Any]], domain_role: str = "natural_science") -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        return KnowledgeEvolutionKernel(self.runtime.root).domain_ontogenesis.assess_birth(scan_receipt=scan_receipt, attestation=attestation, domain_id=domain_id, description_ru=description_ru, axes=axes, evidence_rows=evidence_rows, domain_role=domain_role, qualification_mode=False)

    def commit_phi_domain_birth(self, receipt: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        if receipt.get("attestation_tier") != "WORLD":
            raise ValueError("production API refuses non-WORLD domain birth")
        kernel = KnowledgeEvolutionKernel(self.runtime.root)
        return kernel.domain_ontogenesis.commit_birth(receipt, manifest_dir=self.runtime.root / "data" / "domains", state_path=kernel.state_path)

    def assess_phi_axis_lifecycle(self, *, domain_id: str, axis_id: str, to_status: str, evidence: Mapping[str, Any], replacement_axis_id: str | None = None) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        kernel = KnowledgeEvolutionKernel(self.runtime.root)
        return kernel.axis_lifecycle.propose_transition(domain_id=domain_id, axis_id=axis_id, to_status=to_status, evidence=evidence, replacement_axis_id=replacement_axis_id, state_path=kernel.state_path, qualification_mode=False)

    def commit_phi_axis_lifecycle(self, receipt: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        kernel = KnowledgeEvolutionKernel(self.runtime.root)
        return kernel.axis_lifecycle.commit_transition(receipt, state_path=kernel.state_path)

    def resolve_phi_axis_lifecycle(self, axis_id: str) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        kernel = KnowledgeEvolutionKernel(self.runtime.root)
        return kernel.axis_lifecycle.resolve_axis(axis_id, state_path=kernel.state_path)

    def discover_phi_cross_domain_bridges(self, signatures: Sequence[Mapping[str, Any]], minimum_score: float = 0.92) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        kernel = KnowledgeEvolutionKernel(self.runtime.root)
        return kernel.bridge.discover(signatures, minimum_score=minimum_score, persist_path=kernel.state_path)

    def assess_phi_domain_split(self, *, parent_domain_id: str, partition_a: Sequence[str], partition_b: Sequence[str], affinity_rows: Sequence[Mapping[str, Any]], attestation: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        return KnowledgeEvolutionKernel(self.runtime.root).domain_ontogenesis.assess_split(parent_domain_id=parent_domain_id, partition_a=partition_a, partition_b=partition_b, affinity_rows=affinity_rows, attestation=attestation, qualification_mode=False)

    def commit_phi_domain_split(self, receipt: Mapping[str, Any], child_domain_ids: Sequence[str] | None = None) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        if receipt.get("attestation_tier") != "WORLD":
            raise ValueError("production API refuses non-WORLD domain split")
        kernel = KnowledgeEvolutionKernel(self.runtime.root)
        return kernel.domain_ontogenesis.commit_split(receipt, manifest_dir=self.runtime.root / "data" / "domains", state_path=kernel.state_path, child_domain_ids=child_domain_ids)

    def assess_phi_domain_merge(self, *, domain_a: str, domain_b: str, bridge_coverage: float, prediction_rows: Sequence[Mapping[str, Any]], attestation: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        return KnowledgeEvolutionKernel(self.runtime.root).domain_ontogenesis.assess_merge(domain_a=domain_a, domain_b=domain_b, bridge_coverage=bridge_coverage, prediction_rows=prediction_rows, attestation=attestation, qualification_mode=False)

    def commit_phi_domain_merge(self, receipt: Mapping[str, Any], merged_domain_id: str) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        if receipt.get("attestation_tier") != "WORLD":
            raise ValueError("production API refuses non-WORLD domain merge")
        kernel = KnowledgeEvolutionKernel(self.runtime.root)
        return kernel.domain_ontogenesis.commit_merge(receipt, merged_domain_id=merged_domain_id, manifest_dir=self.runtime.root / "data" / "domains", state_path=kernel.state_path)

    def run_phi_knowledge_evolution_qualification(self) -> Mapping[str, Any]:
        return self._call_optional_evaluation("evaluation.knowledge_evolution_qualification", "run_release_qualification", self.runtime.root)

    def get_persistent_formal_mathematical_frontier(
        self, *, question: str | None = None, offset: int = 0, limit: int = 30,
    ) -> Mapping[str, Any]:
        """Expose formally typed archived proof-programs via production read API."""
        from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
        if offset < 0 or not (0 <= limit <= 100):
            raise ValueError("invalid formal frontier page")
        owner = PersistentResearchPortfolioOwner(self.runtime)
        objects = owner.formal_mathematical_objects()
        qdigest = digest_payload(question.strip()) if question is not None else None
        keys = sorted(cid for cid, obj in objects.items() if qdigest is None or obj["frozen_problem_digest"] == qdigest)
        result = {"summary": owner.formal_frontier_summary(), "filtered_count": len(keys),
                  "offset": offset, "limit": limit,
                  "objects": [objects[cid] for cid in keys[offset:offset + limit]]}
        result["digest"] = digest_payload(result)
        return result

    def get_persistent_formal_mathematical_candidate(self, *, candidate_id: str) -> Mapping[str, Any]:
        """Read the complete native candidate without altering its proof status."""
        from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
        owner = PersistentResearchPortfolioOwner(self.runtime)
        archive = owner._preserved_archive()["candidates"]
        state = owner.load()
        if candidate_id in archive:
            shadow = state.get("entries", {}).get(candidate_id, {}).get("native_mathematical_candidate")
            if isinstance(shadow, Mapping) and shadow.get("digest") != archive[candidate_id]["digest"]:
                raise ValueError("external mathematical candidate ID collision")
            return dict(archive[candidate_id])
        entry = state.get("entries", {}).get(candidate_id, {})
        candidate = entry.get("native_mathematical_candidate")
        if not isinstance(candidate, Mapping):
            raise KeyError(candidate_id)
        if candidate.get("digest") != digest_payload({k:v for k,v in candidate.items() if k != "digest"}):
            raise ValueError("external candidate digest mismatch")
        return dict(candidate)

    def get_phi_mathematical_invention_contract(self) -> Mapping[str, Any]:
        from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel
        return MathematicalInventionKernel(self.runtime.root).contract()

    def discover_phi_unknown_unknown_representation(self, *, question: str, evidence_rows: Sequence[Mapping[str, Any]], seed_owner_ids: Sequence[str] = ("FND-01", "FND-11", "FND-12", "STRUCTURAL-IDENTIFIABILITY-EQUIVALENCE")) -> Mapping[str, Any]:
        from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel
        return MathematicalInventionKernel(self.runtime.root).unknown_unknown.discover(question=question, evidence_rows=evidence_rows, seed_owner_ids=seed_owner_ids)

    def synthesize_phi_primitive(self, *, transition_rows: Sequence[Mapping[str, Any]], freeze_digest: str) -> Mapping[str, Any]:
        from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel
        return MathematicalInventionKernel(self.runtime.root).primitive.synthesize(transition_rows=transition_rows, freeze_digest=freeze_digest)

    def discover_phi_morphism(self, *, source: Mapping[str, Any], target: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel
        return MathematicalInventionKernel(self.runtime.root).morphism.discover(source=source, target=target)

    def discover_and_retain_phi_morphism(self, *, source: Mapping[str, Any],
            target: Mapping[str, Any]) -> Mapping[str, Any]:
        """Find a typed finite or continuous morphism; retain exact research evidence.

        The read-only discovery API remains unchanged. This mutation route stores
        both successful and negative findings as unpromoted research evidence,
        never as a new physical law or an externally confirmed theorem.
        """
        from source.organs.research.research_cycle import ScientificResearchCycleOwner
        # Existing finite-mode signature audit is retained verbatim. For
        # continuous models, source and target are separately validated by the
        # mathematical owner before any evidence can be committed.
        cores = [item.get("primitive", item) for item in (source, target)]
        continuous = any("continuous" in core for core in cores)
        if not continuous:
            # The existing read-only morphism owner searches the INTERSECTION of
            # action names. A persistent full-signature claim must never silently
            # pass because one of the declared actions was missing in the target.
            cores = [item.get("primitive", item) for item in (source, target)]
            signatures = []
            for core in cores:
                carrier = set(core["carrier"])
                ops = core["operations"]
                actions = set(ops["update"])
                if not carrier or set(ops["observe"]) != carrier or not actions:
                    raise ValueError("morphism persistence requires total typed observations and actions")
                for transition in ops["update"].values():
                    if set(transition) != carrier or not set(transition.values()) <= carrier:
                        raise ValueError("morphism persistence requires total endomorphism tables")
                signatures.append(actions)
            if signatures[0] != signatures[1]:
                raise ValueError("morphism persistence requires identical action signatures")
        discovery = self.discover_phi_morphism(source=source, target=target)
        # Preserve both opaque transition tables alongside the answer so that
        # future runs can independently replay a positive OR negative finding.
        evidence = {
            "schema":"atlas-morphism-discovery-evidence/v1",
            "status":discovery["status"],
            "source":dict(source), "target":dict(target),
            "source_input_digest":digest_payload(source),
            "target_input_digest":digest_payload(target),
            "exact_discovery":discovery,
            "claim_boundary":{
                "training_tables_complete_on_common_signature":not continuous,
                "continuous_polynomial_identity_verified":continuous and discovery["status"] in ("EXACT_CONTINUOUS_POLYNOMIAL_MORPHISM_DISCOVERED","EXACT_UNPAIRED_CONTINUOUS_MORPHISM_DISCOVERED"),
                "world_attested":False,
                "finite_computation_is_world_novelty":False,
            },
        }
        evidence["digest"] = digest_payload(evidence)
        commit = ScientificResearchCycleOwner(self.runtime)._retain_executed_research_result(
            source_method="discover_and_retain_phi_morphism", receipt=evidence,
            organ_scope="MATHEMATICAL_INVENTION")
        response = {
            "schema":"atlas-morphism-discovery-transaction/v1",
            "status":discovery["status"],
            "discovery":discovery,
            "frozen_evidence_digest":evidence["digest"],
            "knowledge_commit":commit,
            "claim_boundary":{
                "discovery_receipt_preserved_exactly":True,
                "input_tables_retained_for_independent_replay":not continuous,
                "input_vector_fields_retained_for_independent_replay":continuous,
                "shared_memory_reused":True,
                "physical_law_established":False,
                "general_infinite_morphism_solver":False,
            },
        }
        return {**response,"digest":digest_payload(response)}

    def assess_phi_controlled_limit(self, *, parameter_rows: Sequence[Mapping[str, Any]], parameter_name: str = "lambda") -> Mapping[str, Any]:
        from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel
        return MathematicalInventionKernel(self.runtime.root).limit.assess(parameter_rows=parameter_rows, parameter_name=parameter_name)

    def run_phi_mathematical_invention_qualification(self) -> Mapping[str, Any]:
        return self._call_optional_evaluation("evaluation.mathematical_invention_qualification", "run_release_qualification", self.runtime.root)

    def get_phi_formal_mathematical_verification_contract(self) -> Mapping[str, Any]:
        from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel
        return MathematicalInventionKernel(self.runtime.root).formal.contract()

    def compile_phi_semantic_proof_obligation(self, *, obligation: Mapping[str, Any], candidate: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel
        return MathematicalInventionKernel(self.runtime.root).semantic_obligation_compiler.compile(obligation=obligation, candidate=candidate)

    def synthesize_phi_semantic_bindings(self, *, obligation: Mapping[str, Any], candidate: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel
        kernel = MathematicalInventionKernel(self.runtime.root)
        compilation = kernel.semantic_obligation_compiler.compile(obligation=obligation, candidate=candidate)
        return kernel.semantic_binding_invention.synthesize(semantic_compilation=compilation, obligation=obligation, candidate=candidate)

    def diagnose_phi_representation_class_failure(self, *, frozen_problem: str, revision_history: Sequence[Mapping[str, Any]], residual_rows: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
        from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel
        return MathematicalInventionKernel(self.runtime.root).representation_failure_detector.detect(
            frozen_problem=frozen_problem,
            revision_history=revision_history,
            residual_rows=residual_rows,
        )

    def birth_phi_representation_language(self, *, failure_receipt: Mapping[str, Any], frozen_problem: str, evidence_rows: Sequence[Mapping[str, Any]], target_field: str, group_field: str | None = None) -> Mapping[str, Any]:
        from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel
        kernel = MathematicalInventionKernel(self.runtime.root)
        birth = kernel.representation_language_birth.synthesize(
            failure_receipt=failure_receipt,
            frozen_problem=frozen_problem,
            evidence_rows=evidence_rows,
            target_field=target_field,
            group_field=group_field,
        )
        validation = (
            kernel.representation_language_birth.validate(birth_receipt=birth, evidence_rows=evidence_rows)
            if birth.get("status") == "GENERATED_REPRESENTATION_CLASS_PROPOSED"
            else None
        )
        return {"birth": birth, "validation": validation}

    def birth_phi_meta_language_ontology(self, *, failure_receipt: Mapping[str, Any], prior_language_validation: Mapping[str, Any] | None, frozen_problem: str, evidence_rows: Sequence[Mapping[str, Any]], target_field: str, group_field: str | None = None, prior_max_constructor_arity: int = 2) -> Mapping[str, Any]:
        from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel
        kernel = MathematicalInventionKernel(self.runtime.root)
        birth = kernel.meta_language_ontology_birth.synthesize(
            failure_receipt=failure_receipt,
            prior_language_validation=prior_language_validation,
            frozen_problem=frozen_problem,
            evidence_rows=evidence_rows,
            target_field=target_field,
            group_field=group_field,
        )
        validation = (
            kernel.meta_language_ontology_birth.validate(
                birth_receipt=birth,
                evidence_rows=evidence_rows,
                prior_max_constructor_arity=prior_max_constructor_arity,
            )
            if birth.get("status") == "META_LANGUAGE_CONSTRUCTOR_PORTFOLIO_BORN"
            else None
        )
        return {"birth": birth, "validation": validation}

    def derive_phi_archive_auxiliary_analytic_lemmas(self, *, candidate_ids: Sequence[str] = (), maximum_candidates: int = 6) -> Mapping[str, Any]:
        """Read-only, formally checked auxiliary results linked to open archives."""
        from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel
        return MathematicalInventionKernel(self.runtime.root).derive_archive_auxiliary_analytic_lemmas(
            candidate_ids=candidate_ids, maximum_candidates=maximum_candidates)

    def continue_attested_mathematical_frontier(self, *, question: str, epoch_budget: int = 1,
                                                 axis_budget: int = 12, candidate_budget: int = 5) -> Mapping[str, Any]:
        """Existing portfolio → native mathematical engine, strictly read-only."""
        from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
        return PersistentResearchPortfolioOwner(self.runtime).continue_attested_mathematical_frontier(
            question=question, epoch_budget=epoch_budget,
            axis_budget=axis_budget, candidate_budget=candidate_budget)

    def run_universal_dynamics_research(
        self, *, question: str, specification: Mapping[str, Any],
        research_budget: int = 64, persist: bool = False,
        axis_modeling_request: Mapping[str, Any] | None = None,
    ) -> Mapping[str, Any]:
        """Domain-neutral exact dynamics and open-obligation research."""
        from source.organs.research.research_cycle import ScientificResearchCycleOwner
        return ScientificResearchCycleOwner(self.runtime).research_universal_dynamics_cycle(
            question=question,specification=specification,
            research_budget=research_budget,persist=persist,
            axis_modeling_request=axis_modeling_request)

    def run_directed_navier_stokes_research(
        self, *, question: str, viscosity: str = "1", research_budget: int = 64,
        persist: bool = False, frontier_candidate_id: str | None = None,
    ) -> Mapping[str, Any]:
        from source.organs.research.research_cycle import ScientificResearchCycleOwner
        return ScientificResearchCycleOwner(self.runtime).research_directed_navier_stokes_cycle(
            question=question, viscosity=viscosity, research_budget=research_budget,
            persist=persist, frontier_candidate_id=frontier_candidate_id)

    def derive_typed_coordinate_evolution(self, specification: Mapping[str, Any]) -> Mapping[str, Any]:
        """Exact conditional operator semantics; never promotes a physical claim."""
        from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus
        return TypedObservableEvolutionCalculus.derive(**dict(specification))

    def derive_exact_symbolic_laws(self, specification: Mapping[str, Any]) -> Mapping[str, Any]:
        """Read-only exact law synthesis from premises; no observational fitting."""
        from source.organs.research.research_cycle import ProvenanceClaimFirewallOwner
        return ProvenanceClaimFirewallOwner.derive_exact_with_provenance(self.runtime.root, specification)

    def verify_exact_symbolic_laws(self, receipt: Mapping[str, Any], *,
                                   observation_boxes: list[Mapping[str, Any]] | None = None,
                                   rederive_historical: bool = False) -> Mapping[str, Any]:
        """Strict replay by default; explicit historical rederivation is a new execution."""
        from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus
        from source.organs.research.research_cycle import ProvenanceClaimFirewallOwner
        if rederive_historical:
            fresh = ProvenanceClaimFirewallOwner.rederive_historical_provenance(self.runtime.root, receipt)
            result = self.verify_exact_symbolic_laws(fresh, observation_boxes=observation_boxes)
            out = {k:v for k,v in result.items() if k != 'digest'}
            out.update(native_derivation_trace_reproduced=False, current_native_derivation_trace_reproduced=True,
                       historical_source_attested=False, historical_mathematical_content_reproduced=True,
                       source_public_receipt_digest=receipt['digest'], current_receipt_digest=fresh['digest'])
            return {**out, 'digest':digest_payload(out)}
        base = ProvenanceClaimFirewallOwner.replay_exact_provenance(self.runtime.root, receipt)
        if observation_boxes is not None:
            result = TypedObservableEvolutionCalculus.check_exact_algebraic_law_observation_boxes(base, observation_boxes)
        else:
            result = TypedObservableEvolutionCalculus.verify_exact_algebraic_laws(base)
        if "native_derivation_trace" not in receipt:
            return result
        out = {k:v for k,v in result.items() if k != "digest"}
        out["native_derivation_trace_reproduced"] = True
        out["source_public_receipt_digest"] = receipt["digest"]
        out["independent_discovery_established"] = False
        out["digest"] = digest_payload(out)
        return out

    def derive_exact_nonnegative_optimization(self, specification: Mapping[str, Any]) -> Mapping[str, Any]:
        """Native exact finite optimization, conditional on typed premises."""
        from source.organs.research.research_cycle import ProvenanceClaimFirewallOwner
        return ProvenanceClaimFirewallOwner.derive_optimization_with_provenance(self.runtime.root,specification)

    def verify_exact_nonnegative_optimization(self, receipt: Mapping[str, Any], *, rederive_historical: bool = False) -> Mapping[str, Any]:
        from source.organs.research.research_cycle import ProvenanceClaimFirewallOwner
        if rederive_historical:
            fresh = ProvenanceClaimFirewallOwner.rederive_historical_provenance(self.runtime.root, receipt, optimization=True)
            result = self.verify_exact_nonnegative_optimization(fresh)
            out = dict(result, native_derivation_trace_reproduced=False, current_native_derivation_trace_reproduced=True,
                       historical_source_attested=False, historical_mathematical_content_reproduced=True,
                       source_public_receipt_digest=receipt['digest'], current_receipt_digest=fresh['digest'])
            return {**out, 'digest':digest_payload(out)}
        return ProvenanceClaimFirewallOwner.replay_optimization_provenance(self.runtime.root,receipt)

    def derive_exact_variational_dynamics(self, specification: Mapping[str, Any]) -> Mapping[str, Any]:
        """Derive exact motion and Noether identities from an action, not a target law."""
        from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus
        return TypedObservableEvolutionCalculus.derive_exact_variational_dynamics(**dict(specification))

    def verify_exact_variational_dynamics(self, receipt: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus
        return TypedObservableEvolutionCalculus.verify_exact_variational_dynamics(receipt)

    def derive_exact_linear_lumping_axes(self, specification: Mapping[str, Any]) -> Mapping[str, Any]:
        """Use the existing mathematical owner for exact, research-local axis birth.

        Only a sealed algebraic identity is returned. Candidate promotion and
        external scientific memory remain separate evidence transactions.
        """
        from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus
        return TypedObservableEvolutionCalculus.discover_exact_linear_lumping(**dict(specification))

    def analyze_phi_functional_estimate(self, specification: Mapping[str, Any]) -> Mapping[str, Any]:
        """Read-only analytic calculus: exact exponents, unresolved analytic premises."""
        from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel
        return MathematicalInventionKernel(self.runtime.root).formal.analyze_functional_estimate(specification)

    def decompose_phi_proof(self, proof_artifact: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel
        return MathematicalInventionKernel(self.runtime.root).formal.decompose(proof_artifact)

    def verify_phi_proof(self, proof_artifact: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel
        from source.organs.research.research_cycle import ScientificResearchCycleOwner
        result = MathematicalInventionKernel(self.runtime.root).formal.verify(proof_artifact)
        ScientificResearchCycleOwner(self.runtime)._retain_executed_research_result(
            source_method="verify_phi_proof", receipt=result, organ_scope="FORMAL_MATHEMATICS")
        return result

    def search_phi_counterexample_regions(self, search_spec: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel
        return MathematicalInventionKernel(self.runtime.root).formal.search_counterexample_regions(search_spec)

    def prepare_phi_formal_kernel_handoff(self, proof_artifact: Mapping[str, Any], *, target_kernel: str = "LEAN") -> Mapping[str, Any]:
        from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel
        return MathematicalInventionKernel(self.runtime.root).formal.prepare_formal_kernel_handoff(proof_artifact, target_kernel=target_kernel)

    def run_phi_lean_kernel(self, *, handoff: Mapping[str, Any], source_path: str, project_dir: str | None = None, timeout_seconds: int = 120) -> Mapping[str, Any]:
        from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel
        return MathematicalInventionKernel(self.runtime.root).formal.run_lean_kernel(handoff=handoff, source_path=source_path, project_dir=project_dir, timeout_seconds=timeout_seconds)

    def verify_phi_external_formal_attestation(self, attestation: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.mathematics.mathematical_invention import MathematicalInventionKernel
        return MathematicalInventionKernel(self.runtime.root).formal.verify_external_formal_attestation(attestation)

    def get_phi_universal_proof_mechanisms(self) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        return KnowledgeEvolutionKernel(self.runtime.root).get_universal_proof_mechanisms()

    def commit_phi_universal_proof_mechanism(self, receipt: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
        return KnowledgeEvolutionKernel(self.runtime.root).commit_universal_proof_mechanism(receipt)

    def get_phi_theory_compiler_contract(self) -> Mapping[str, Any]:
        from source.organs.foundation.theory_compiler import TheoryCompilerKernel
        return TheoryCompilerKernel(self.runtime.root).contract()

    def synthesize_phi_executable_representation(
        self, *, probe_rows: Sequence[Mapping[str, Any]] = (), freeze_digest: str = "",
        fit_tolerance_nrmse: float = 1e-5, max_terms_per_output: int | None = None,
            empirical_diagnostic_mode: bool = False, exact_specification: Mapping[str,Any] | None = None, persist: bool = False,
    ) -> Mapping[str, Any]:
        from source.organs.foundation.theory_compiler import TheoryCompilerKernel
        result = TheoryCompilerKernel(self.runtime.root).synthesis.synthesize(
            probe_rows=probe_rows, freeze_digest=freeze_digest,
            fit_tolerance_nrmse=fit_tolerance_nrmse, max_terms_per_output=max_terms_per_output, empirical_diagnostic_mode=empirical_diagnostic_mode, exact_specification=exact_specification,
        )
        if persist:
            from source.organs.research.research_cycle import ScientificResearchCycleOwner
            ScientificResearchCycleOwner(self.runtime)._retain_executed_research_result(
                source_method='synthesize_phi_executable_representation', receipt=result, organ_scope='OPERATOR_RESEARCH')
        return result


    def compile_phi_theory(self, *, theory_artifact: Mapping[str, Any], theory_freeze_digest: str, controlled_limit_receipt: Mapping[str, Any] | None = None) -> Mapping[str, Any]:
        from source.organs.foundation.theory_compiler import TheoryCompilerKernel
        return TheoryCompilerKernel(self.runtime.root).compiler.compile(theory_artifact=theory_artifact, theory_freeze_digest=theory_freeze_digest, controlled_limit_receipt=controlled_limit_receipt)

    def execute_phi_compiled_theory(
        self, *, compiled: Mapping[str, Any], initial_state: str | None = None,
        actions: Sequence[str] = (), runtime_request: Mapping[str, Any] | None = None,
    ) -> Mapping[str, Any]:
        from source.organs.foundation.theory_compiler import TheoryCompilerKernel
        return TheoryCompilerKernel(self.runtime.root).runtime.execute(
            compiled=compiled, initial_state=initial_state, actions=actions, runtime_request=runtime_request
        )

    def run_phi_theory_compiler_qualification(self) -> Mapping[str, Any]:
        return self._call_optional_evaluation("evaluation.theory_compiler_qualification", "run_release_qualification", self.runtime.root)

    def get_phi_resource_theory_contract(self) -> Mapping[str, Any]:
        from source.organs.foundation.resource_theory import ResourceTheoryDiscoveryKernel
        return ResourceTheoryDiscoveryKernel(self.runtime.root).contract()

    def discover_phi_resource_theory(
        self, *, question: str, workload_rows: Sequence[Mapping[str, Any]],
        training_workload_ids: Sequence[str], prospective_workload_ids: Sequence[str],
    ) -> Mapping[str, Any]:
        from source.organs.foundation.resource_theory import ResourceTheoryDiscoveryKernel
        return ResourceTheoryDiscoveryKernel(self.runtime.root).discover_and_validate(
            question=question, workload_rows=workload_rows,
            training_workload_ids=training_workload_ids, prospective_workload_ids=prospective_workload_ids,
        )

    def run_phi_resource_theory_qualification(self) -> Mapping[str, Any]:
        return self._call_optional_evaluation("evaluation.resource_theory_qualification", "run_release_qualification", self.runtime.root)

    def get_phi_discriminating_experiment_contract(self) -> Mapping[str, Any]:
        from source.organs.observations.discriminating_experiment import AutomaticDiscriminatingExperimentKernel
        return AutomaticDiscriminatingExperimentKernel(self.runtime.root).contract()

    def design_phi_discriminating_experiment(
        self, *, question: str, candidate_theory: Mapping[str, Any],
        baseline_theories: Sequence[Mapping[str, Any]], cost_budget: float,
    ) -> Mapping[str, Any]:
        from source.organs.observations.discriminating_experiment import AutomaticDiscriminatingExperimentKernel
        return AutomaticDiscriminatingExperimentKernel(self.runtime.root).design(
            question=question, candidate_theory=candidate_theory,
            baseline_theories=baseline_theories, cost_budget=cost_budget,
        )

    def run_phi_discriminating_experiment_qualification(self) -> Mapping[str, Any]:
        return self._call_optional_evaluation("evaluation.discriminating_experiment_qualification", "run_release_qualification", self.runtime.root)

    def get_phi_long_horizon_scientific_cycle_contract(self) -> Mapping[str, Any]:
        from source.organs.research.long_horizon_scientific_cycle import LongHorizonBlindScientificCycleKernel
        return LongHorizonBlindScientificCycleKernel(self.runtime.root, state_path=self.runtime.external_state_path("phi_long_horizon_session")).contract()

    def freeze_phi_long_horizon_round(self, *, question: str, active_theories: Sequence[Mapping[str, Any]], cost_budget: float) -> Mapping[str, Any]:
        from source.organs.research.long_horizon_scientific_cycle import LongHorizonBlindScientificCycleKernel
        return LongHorizonBlindScientificCycleKernel(self.runtime.root, state_path=self.runtime.external_state_path("phi_long_horizon_session")).freeze_round(question=question, active_theories=active_theories, cost_budget=cost_budget)

    def run_phi_long_horizon_scientific_cycle_qualification(self) -> Mapping[str, Any]:
        return self._call_optional_evaluation("evaluation.long_horizon_blind_cycle_qualification", "run_release_qualification", self.runtime.root)

    def freeze_phi_observational_theory_round(self, *, theory: Mapping[str, Any], cost_budget: float) -> Mapping[str, Any]:
        from source.organs.research.long_horizon_scientific_cycle import LongHorizonBlindScientificCycleKernel
        return LongHorizonBlindScientificCycleKernel(self.runtime.root, state_path=self.runtime.external_state_path("phi_long_horizon_session")).freeze_observational_round(theory=theory, cost_budget=cost_budget)

    def freeze_experiment_execution(self, contract, *, source_adapter, measurement_adapter):
        from source.organs.research.long_horizon_scientific_cycle import HierarchicalObservationalExperimentOwner
        return HierarchicalObservationalExperimentOwner().freeze_execution_protocol(
            contract, source_adapter=source_adapter, measurement_adapter=measurement_adapter)

    def execute_frozen_experiment(self, frozen, *, source_adapter, measurement_adapter, state_dir):
        from source.organs.research.long_horizon_scientific_cycle import LongHorizonBlindScientificCycleKernel
        return LongHorizonBlindScientificCycleKernel(self.runtime.root, state_path=self.runtime.external_state_path("phi_long_horizon_session")).execute_frozen_experiment(
            frozen, source_adapter=source_adapter, measurement_adapter=measurement_adapter, state_dir=state_dir)

    def revise_phi_observational_theory(self, *, frozen_experiment: Mapping[str, Any], measurement: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.research.long_horizon_scientific_cycle import LongHorizonBlindScientificCycleKernel
        return LongHorizonBlindScientificCycleKernel(self.runtime.root, state_path=self.runtime.external_state_path("phi_long_horizon_session")).absorb_observational_measurement(frozen_experiment=frozen_experiment, measurement=measurement)

    def run_phi_observation_inferred_generator_transition(
        self, *, coordinates: Sequence[str], jet_observations: Sequence[Mapping[str, Any]],
        observables: Mapping[str, str], polynomial_degree: int,
        source_contract: Mapping[str, str],
        validation_jets: Sequence[Mapping[str, Any]] = (), persist: bool = False,
    ) -> Mapping[str, Any]:
        """C12: infer an exact generator from observed jets, then execute C9/SC1."""
        from source.organs.research.research_cycle import ScientificResearchCycleOwner
        return ScientificResearchCycleOwner(self.runtime).research_observation_inferred_generator_cycle(
            coordinates=coordinates, jet_observations=jet_observations,
            observables=observables, polynomial_degree=polynomial_degree,
            source_contract=source_contract, validation_jets=validation_jets,
            persist=persist)

    def run_phi_unknown_law_transition(
        self, *, coordinates: Sequence[str], evolution: Mapping[str, str],
        observables: Mapping[str, str], outcome_chart: Mapping[str, Mapping[str, str]],
        known_protocols: Sequence[Mapping[str, Any]],
        reference_distribution: Mapping[str, str],
        candidate_probes: Sequence[Mapping[str, Any]] = (),
        source_contract: Mapping[str, str], persist: bool = False,
        axis_birth_budget: int = 1, prior_receipt: Mapping[str, Any] | None = None,
    ) -> Mapping[str, Any]:
        """One authoritative cycle: C9 fiber -> SC1 defect -> Lie axis -> proof -> memory."""
        from source.organs.research.research_cycle import ScientificResearchCycleOwner
        return ScientificResearchCycleOwner(self.runtime).research_unknown_law_extension_cycle(
            coordinates=coordinates, evolution=evolution, observables=observables,
            outcome_chart=outcome_chart, known_protocols=known_protocols,
            reference_distribution=reference_distribution, candidate_probes=candidate_probes,
            source_contract=source_contract, persist=persist,
            axis_birth_budget=axis_birth_budget, prior_receipt=prior_receipt)

    def run_phi_typed_open_law_reverse_cycle(
        self, *, axis_definitions: Sequence[Mapping[str, Any]],
        constraints: Sequence[Mapping[str, Any]], source_contract: Mapping[str, str],
        candidate_probes: Sequence[Mapping[str, Any]] = (),
        reference_witness: Mapping[str, str] | None = None,
        prior_receipt: Mapping[str, Any] | None = None,
        revealed_measurement: Mapping[str, Any] | None = None,
        persist: bool = False,
    ) -> Mapping[str, Any]:
        """Universal-axis law *representation*; exact finite inverse slice only."""
        from source.organs.research.research_cycle import ScientificResearchCycleOwner
        return ScientificResearchCycleOwner(self.runtime).research_typed_open_law_reverse_cycle(
            axis_definitions=axis_definitions, constraints=constraints,
            source_contract=source_contract, candidate_probes=candidate_probes,
            reference_witness=reference_witness, prior_receipt=prior_receipt,
            revealed_measurement=revealed_measurement, persist=persist)

    def derive_phi_operational_extension_fiber(
        self, *, outcomes: Sequence[str], known_protocols: Sequence[Mapping[str, Any]],
        reference_distribution: Mapping[str, str],
        candidate_probes: Sequence[Mapping[str, Any]] = (),
    ) -> Mapping[str, Any]:
        """Exact unknown-law extensions of observed protocol constraints."""
        from source.organs.research.long_horizon_scientific_cycle import HierarchicalObservationalTheoryRevisionOwner
        return HierarchicalObservationalTheoryRevisionOwner().derive_operational_extension_fiber(
            outcomes=outcomes, known_protocols=known_protocols,
            reference_distribution=reference_distribution, candidate_probes=candidate_probes)

    def assess_phi_operational_law_geometry(
        self, *, experiments: Sequence[Mapping[str, Any]], hypothesis_ids: Sequence[str],
    ) -> Mapping[str, Any]:
        from source.organs.research.long_horizon_scientific_cycle import HierarchicalObservationalTheoryRevisionOwner
        return HierarchicalObservationalTheoryRevisionOwner().assess_operational_geometry(
            experiments=experiments, hypothesis_ids=hypothesis_ids)

    def diagnose_phi_gaussian_noise(
        self, *, frozen_predictions: Sequence[Mapping[str, float]],
        heldout_observations: Sequence[float], observation_source_digest: str,
    ) -> Mapping[str, Any]:
        from source.organs.research.long_horizon_scientific_cycle import HierarchicalObservationalTheoryRevisionOwner
        return HierarchicalObservationalTheoryRevisionOwner().diagnose_gaussian_noise(
            frozen_predictions=frozen_predictions, heldout_observations=heldout_observations,
            observation_source_digest=observation_source_digest)

    def revise_phi_observational_theory_sequential(
        self, *, frozen_experiment: Mapping[str, Any], measurement: Mapping[str, Any],
        prior_state: Mapping[str, Any] | None = None,
    ) -> Mapping[str, Any]:
        """Accumulate frozen, specified-noise evidence without dropping alternatives."""
        from source.organs.research.long_horizon_scientific_cycle import HierarchicalObservationalTheoryRevisionOwner
        return HierarchicalObservationalTheoryRevisionOwner().revise_sequential(
            frozen_experiment=frozen_experiment, measurement=measurement, prior_state=prior_state)

    def run_phi_representation_novelty_benchmark(self) -> Mapping[str, Any]:
        return self._call_optional_evaluation("evaluation.representation_birth_novelty_benchmark", "run_benchmark", self.runtime.root)



    def get_phi_prospective_external_validation_contract(self) -> Mapping[str, Any]:
        from source.organs.observations.prospective_external_validation import ProspectiveExternalScientificValidationKernel
        return ProspectiveExternalScientificValidationKernel(self.runtime.root).contract()

    def run_phi_prospective_external_validation(self, *, freeze_path: str, external_audit_path: str) -> Mapping[str, Any]:
        from source.organs.observations.prospective_external_validation import ProspectiveExternalScientificValidationKernel
        return ProspectiveExternalScientificValidationKernel(self.runtime.root).validate_files(
            freeze_path=freeze_path, external_audit_path=external_audit_path
        )

    def run_phi_prospective_external_validation_qualification(self) -> Mapping[str, Any]:
        return self._call_optional_evaluation("evaluation.prospective_external_validation_qualification", "run_release_qualification", self.runtime.root)

    def get_phi_collective_coordination_contract(self) -> Mapping[str, Any]:
        from source.ai.collective_coordination import CollectiveCoordinationOwner
        return CollectiveCoordinationOwner().contract()

    def search_phi_collective_coordination_architecture(self) -> Mapping[str, Any]:
        from source.ai.collective_coordination import CollectiveCoordinationOwner
        return CollectiveCoordinationOwner().search_architecture()

    def collective_coordination(self, *, proposals: Sequence[Mapping[str, Any]], budget: float, architecture: Mapping[str, Any] | None = None) -> Mapping[str, Any]:
        from source.ai.collective_coordination import CollectiveCoordinationOwner
        return CollectiveCoordinationOwner().coordinate(proposals=proposals, budget=budget, architecture=architecture)

    def run_phi_collective_coordination_qualification(self) -> Mapping[str, Any]:
        return self._call_optional_evaluation("evaluation.collective_coordination_qualification", "run_release_qualification", self.runtime.root)

    def get_phi_generation_transition_contract(self) -> Mapping[str, Any]:
        from source.ai.generation_transition import GenerationTransitionKernel
        return GenerationTransitionKernel(self.runtime.root).contract()

    def search_phi_next_generation_ai(self, *, native_research_budget: int = 0,
                                      research_question: str | None = None) -> Mapping[str, Any]:
        from source.ai.generation_transition import GenerationTransitionKernel
        return GenerationTransitionKernel(self.runtime.root).search_next_generation(
            native_research_budget=native_research_budget,research_question=research_question)

    def run_phi_generation_transition_qualification(self) -> Mapping[str, Any]:
        return self._call_optional_evaluation("evaluation.generation_transition_qualification", "run_release_qualification", self.runtime.root)

    def get_phi_reflexive_architecture_contract(self) -> Mapping[str, Any]:
        from source.ai.reflexive_architecture import ReflexiveSelfHostedPhiArchitectureKernel
        return ReflexiveSelfHostedPhiArchitectureKernel(self.runtime.root).contract()

    def get_phi_architecture_state(self) -> Mapping[str, Any]:
        from source.ai.reflexive_architecture import ReflexiveSelfHostedPhiArchitectureKernel
        return ReflexiveSelfHostedPhiArchitectureKernel(self.runtime.root).state.snapshot()

    def run_phi_reflexive_architecture_cycle(self) -> Mapping[str, Any]:
        from source.ai.reflexive_architecture import ReflexiveSelfHostedPhiArchitectureKernel
        return ReflexiveSelfHostedPhiArchitectureKernel(self.runtime.root).run_cycle()

    def run_phi_reflexive_architecture_qualification(self) -> Mapping[str, Any]:
        return self._call_optional_evaluation("evaluation.reflexive_architecture_qualification", "run_release_qualification", self.runtime.root)

    def get_phi_runtime_self_repair_contract(self) -> Mapping[str, Any]:
        from source.ai.reflexive_architecture import RuntimeExecutionSelfRepairOwner
        return RuntimeExecutionSelfRepairOwner(self.runtime.root).contract()

    def get_phi_runtime_startup_diagnostic(self) -> Mapping[str, Any]:
        """Read-only startup health; not a replacement for scientific qualification."""
        from source.ai.reflexive_architecture import RuntimeExecutionSelfRepairOwner
        return RuntimeExecutionSelfRepairOwner(self.runtime.root).startup_diagnostic()

    def get_phi_runtime_execution_policy(self) -> Mapping[str, Any]:
        from source.ai.reflexive_architecture import RuntimeExecutionSelfRepairOwner
        return RuntimeExecutionSelfRepairOwner(self.runtime.root).current_policy()

    def run_phi_runtime_self_repair_cycle(self) -> Mapping[str, Any]:
        from source.ai.reflexive_architecture import RuntimeExecutionSelfRepairOwner
        return RuntimeExecutionSelfRepairOwner(self.runtime.root).run_cycle()

    def get_phi_developmental_open_endedness_contract(self) -> Mapping[str, Any]:
        from source.ai.developmental_open_endedness import DevelopmentalOpenEndednessKernel
        return DevelopmentalOpenEndednessKernel(self.runtime.root).contract()

    def search_phi_developmental_open_endedness(self) -> Mapping[str, Any]:
        from source.ai.developmental_open_endedness import DevelopmentalOpenEndednessKernel
        k = DevelopmentalOpenEndednessKernel(self.runtime.root)
        state = k.state.snapshot()
        return k.search_owner.search(state)

    def run_phi_developmental_open_endedness_cycle(self) -> Mapping[str, Any]:
        from source.ai.developmental_open_endedness import DevelopmentalOpenEndednessKernel
        return DevelopmentalOpenEndednessKernel(self.runtime.root).run_cycle()

    def run_phi_developmental_open_endedness_qualification(self) -> Mapping[str, Any]:
        return self._call_optional_evaluation("evaluation.developmental_open_endedness_qualification", "run_release_qualification", self.runtime.root)

    def get_adaptive_research_kernel_contract(self) -> Mapping[str, Any]:
        from source.organs.research.research_cycle import AdaptiveResearchKernelOwner
        return AdaptiveResearchKernelOwner(self.runtime).contract()

    def run_closed_loop_research(self, request: Mapping[str, Any], *, measurement_adapter: Any) -> Mapping[str, Any]:
        """Execute authorized adapter measurements; never promote a scientific law.

        Python-only integration: the adapter is an explicit execution capability,
        not a serializable AI read tool or automatic hardware connection.
        """
        from source.organs.research.closed_loop_research import ClosedLoopResearchOwner
        return ClosedLoopResearchOwner().run(request, measurement_adapter)

    def advance_adaptive_research(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.research.research_cycle import AdaptiveResearchKernelOwner
        return AdaptiveResearchKernelOwner(self.runtime).advance(request)

    def get_claim_provenance_firewall_contract(self) -> Mapping[str, Any]:
        from source.organs.research.research_cycle import ProvenanceClaimFirewallOwner
        return ProvenanceClaimFirewallOwner().contract()

    def run_energy_space_temperature_axis_control(self) -> Mapping[str, Any]:
        from source.organs.research.research_cycle import AdaptiveResearchKernelOwner
        return AdaptiveResearchKernelOwner(self.runtime).energy_space_temperature_axis_control()

    def run_temperature_energy_adaptive_control(self) -> Mapping[str, Any]:
        """Compatibility alias for the current axis-augmentation control."""
        return self.run_energy_space_temperature_axis_control()

    def run_adaptive_research_kernel_qualification(self) -> Mapping[str, Any]:
        from source.organs.research.research_cycle import AdaptiveResearchKernelOwner
        return AdaptiveResearchKernelOwner(self.runtime).run_qualification()

    def get_internal_research_method_inventory(self, *, offset: int = 0,
                                               limit: int = 50) -> Mapping[str, Any]:
        """Read the actual registered research methods without executing them."""
        from source.organs.research.research_cycle import ScientificResearchCycleOwner
        return ScientificResearchCycleOwner(self.runtime).internal_method_inventory(
            offset=offset,limit=limit)

    def choose_internal_research_methods(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        """Inspect the existing organism's typed, evidence-gated route choice."""
        from source.organs.research.research_cycle import ScientificResearchCycleOwner
        return ScientificResearchCycleOwner(self.runtime).choose_internal_research_methods(request)

    def run_verified_frontier_research(self, *, frontier_candidate_id: str,
                                      question: str = 'Verify open research obligation',
                                      viscosity: str = '1', persist: bool = False) -> Mapping[str, Any]:
        """One existing research organism; typed execution or explicit proof gap."""
        from source.organs.research.research_cycle import ScientificResearchCycleOwner
        return ScientificResearchCycleOwner(self.runtime).run_verified_frontier_research(
            frontier_candidate_id=frontier_candidate_id, question=question,
            viscosity=viscosity, persist=persist)

    def audit_verified_frontier_execution(self, *, execute_nse: bool = True) -> Mapping[str, Any]:
        """Read-only full-frontier coverage through original Atlas owners."""
        from source.organs.research.research_cycle import ScientificResearchCycleOwner
        return ScientificResearchCycleOwner(self.runtime).audit_verified_frontier_execution(
            execute_nse=execute_nse)

    def get_scientific_research_cycle_contract(self) -> Mapping[str, Any]:
        from source.organs.research.research_cycle import ScientificResearchCycleOwner
        return ScientificResearchCycleOwner(self.runtime).contract()

    def interpret_research_question(self, question: str) -> Mapping[str, Any]:
        from source.organs.research.research_cycle import ScientificResearchCycleOwner
        return ScientificResearchCycleOwner(self.runtime).interpret_question(question)

    def freeze_blind_scientific_trial(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.verification.scientific_verification import ScientificVerificationCore
        return ScientificVerificationCore().freeze_blind_trial(request)

    def adjudicate_blind_scientific_trial(self, freeze: Mapping[str, Any], reveal: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.verification.scientific_verification import ScientificVerificationCore
        return ScientificVerificationCore().adjudicate_blind_trial(freeze, reveal)

    def plan_unmeasured_interdisciplinary_frontier(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        """Read-only typed research map. Missing joint measurements never imply a law."""
        from source.organs.mathematics.scientific_axis_space import map_unmeasured_interdisciplinary_gaps
        req = dict(request)
        if any(k in req for k in ("future_responses", "holdout_responses", "revealed_answers")):
            raise ValueError("unmeasured frontier cannot inspect withheld answers")
        return map_unmeasured_interdisciplinary_gaps(**req)

    def assess_research_application(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        """Thin application-value membrane over an existing generic math module."""
        from source.organs.mathematics.scientific_axis_space import assess_research_practical_impact
        return assess_research_practical_impact(**dict(request))

    def invent_research_computation_method(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        """Delegate executable program birth to existing Genesis/MathematicalInvention.

        This API invents a research-local computation rule, NOT a globally novel
        algorithm or independently validated physical law. No weights are loaded.
        """
        from source.ai.cognitive_genesis import AtlasGenesisBrain
        import numpy as np
        req = dict(request)
        if any(k in req for k in ("future_responses", "holdout_responses", "revealed_answers", "target_formula")):
            raise ValueError("method birth cannot see withheld answers or target formula")
        X = np.asarray(req.pop('training_inputs'), dtype=float)
        y = np.asarray(req.pop('training_response'), dtype=float)
        if 'validation_style' in req and req['validation_style'] != 'CHRONOLOGICAL':
            raise ValueError('new research episodes require chronological validation')
        req['validation_style'] = 'CHRONOLOGICAL'
        brain = AtlasGenesisBrain(self.runtime.root / 'external-blank-genesis-placeholder.json', memory_enabled=False)
        receipt = brain.invent_observational_computation_rule(X, y, **req)
        return receipt

    def map_observational_lawspace_landscape(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        """Read-only empirical map, or exact hypotheses without fitting.

        include_equations requests the native structural frontier. An empirical
        map can accompany it only when empirical_diagnostic_mode is explicitly true.
        """
        from source.organs.mathematics.scientific_axis_space import map_observational_lawspace_landscape
        from source.organs.foundation.schema import digest_payload
        if any(k in request for k in ('future_responses', 'hidden_targets', 'revealed_answers')):
            raise ValueError('independent future outcomes are never inputs to a research map')
        req = dict(request)
        with_equations = req.pop('include_equations', False)
        equation_dims = req.pop('equation_dimensions', None)
        target_dims = req.pop('equation_target_dimensions', None)
        target_name = req.pop('equation_target_name', 'observed_response')
        equation_budget = req.pop('equation_hypothesis_budget', 40)
        equation_limit = req.pop('equation_return_limit', 20)
        diagnostic = req.pop('empirical_diagnostic_mode', False)
        if not with_equations:
            # Legacy read-only landscape is a diagnostic, never an exact discovery.
            return map_observational_lawspace_landscape(**req)
        native_map = map_observational_lawspace_landscape(**req) if diagnostic is True else None
        if not isinstance(equation_dims, Mapping):
            raise ValueError('equation_dimensions required when requesting fitted equations')
        if target_dims is None or len(target_dims) != 7:
            raise ValueError('equation_target_dimensions must explicitly specify the 7D physical target dimension')
        axes = req['observed_axes']
        if set(equation_dims) != set(axes):
            raise ValueError('equation_dimensions must cover exactly the measured axes')
        obs = {str(k): list(v) for k, v in axes.items()}
        if target_name in obs:
            raise ValueError('equation target conflicts with a measured axis')
        obs[target_name] = list(req['observed_response'])
        from source.organs.mathematics.scientific_axis_space import AtlasLawSpaceSearchOwner
        names=sorted(axes)
        specs={k:{'dimension':d} for k,d in {**dict(equation_dims),target_name:list(target_dims)}.items()}
        native_equations=AtlasLawSpaceSearchOwner().discover(variable_names=names,
            values=list(zip(*(obs[k] for k in names))),target_values=obs[target_name],
            target_name=target_name,quantity_specs=specs,hypothesis_budget=int(equation_budget))
        candidates=native_equations['structural_hypothesis_frontier']['candidates']
        result={'schema':'atlas-observational-landscape-with-exact-structure/v2',
                'status':'EXACT_OBSERVATION_FRONTIER_OPEN','landscape':native_map,
                'equations':[], 'structural_hypotheses':candidates[:int(equation_limit)],
                'native_equation_research':native_equations,
                'claim_boundary':{'equations_are_native_atlas_fits':False,
                    'empirical_landscape_diagnostic_only':native_map is not None,
                    'new_natural_law_established':False,'independent_validation_claimed':False,
                    'no_patient_or_sample_time_lags':True}}
        return {**result,'digest':digest_payload(result)}

    def audit_law_corpus_executability(self) -> Mapping[str, Any]:
        """Read existing corpus without treating structural syntax as executable truth."""
        from source.organs.foundation.constraint_atlas import (audit_native_law_corpus,
                                       reconcile_native_law_corpus_ontology,
                                       ConstraintAtlasOwner)
        passport_path = self.runtime.root / "data" / "passports" / "known_laws.jsonl"
        corpus = audit_native_law_corpus(passport_path)
        owner = ConstraintAtlasOwner(self.runtime.root)
        ontology = owner.compile_quantity_ontology()
        reconciliation = reconcile_native_law_corpus_ontology(corpus, ontology)
        operator_semantics = owner.audit_existing_operator_semantics(passport_path)
        # Exercise the older differential/integral/memory composition backend
        # in a small bounded diagnostic, without promoting derived candidates.
        operator_probe = owner.scan_operator_unknown_frontier({
            "max_operator_compositions": 40, "max_frontier_states": 120,
            "max_formula_characters": 800,
        })
        operator_execution = {
            "existing_backend_receipt_digest": operator_probe["digest"],
            "status": operator_probe["status"],
            "generated_candidate_count": operator_probe["generated_operator_candidate_count"],
            "unmaterialized_candidate_count": operator_probe["forced_unmaterialized_operator_relation_count"],
            "candidate_examples": [
                {"formula": row["formula"], "features": row["operator_features"],
                 "formal_status": row["formal_status"],
                 "dimensional_validation_status": row["dimensional_validation_status"]}
                for row in operator_probe["top_unknown_operator_candidates"][:3]
            ],
            "independent_physical_confirmation": False,
        }
        operator_execution["digest"] = digest_payload(operator_execution)
        result = {**{key:value for key,value in corpus.items() if key != "digest"},
                  "source_corpus_audit_digest":corpus["digest"],
                  "semantic_reconciliation":reconciliation,
                  "existing_operator_semantic_routes":operator_semantics,
                  "existing_operator_execution_probe":operator_execution,
                  "new_law_established":False,
                  "next_action":"VERIFY_OPEN_QUANTITY_SEMANTICS_FROM_SOURCE_BEFORE_CROSS_CHART_LAW_COMPOSITION"}
        return {**result,"digest":digest_payload(result)}

    def freeze_blind_law_junction(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        """Use the existing ConstraintAtlas without exposing any target formula."""
        from source.organs.foundation.constraint_atlas import freeze_blind_law_junction
        forbidden = {"heldout_equation", "target_formula", "future_responses", "revealed_answers"}
        if forbidden & set(request):
            raise ValueError("blind freeze must not receive held-out target")
        return freeze_blind_law_junction(**dict(request))

    def reveal_blind_law_junction(self, frozen: Mapping[str, Any], request: Mapping[str, Any]) -> Mapping[str, Any]:
        """Score a precommitted historical consequence after its frozen search."""
        from source.organs.foundation.constraint_atlas import reveal_blind_law_junction
        return reveal_blind_law_junction(frozen, **dict(request))

    def plan_interdisciplinary_research_course(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        """Research captain over existing numerical modules, no new owner/solver.

        Old measured-axis-only receipts remain unchanged. Optional frontier,
        practical-application and computation-method subroutes are separate
        evidence types; no candidate is silently promoted.
        """
        from source.organs.mathematics.scientific_axis_space import navigate_interdisciplinary_research_space
        req = dict(request)
        if any(k in req for k in ("future_responses", "holdout_responses", "revealed_answers")):
            raise ValueError("research navigation cannot access independent future answers")
        unmeasured = req.pop('unmeasured_frontier', None)
        registered_frontier = req.pop('registered_theory_junction_frontier', None)
        typed_law_network = req.pop('typed_law_network', None)
        corpus_probe = req.pop('audit_native_corpus', False)
        if not isinstance(corpus_probe, bool):
            raise ValueError('audit_native_corpus must be a boolean')
        practical = req.pop('practical_application', None)
        computation = req.pop('computation_method_birth', None)
        method_observations = req.pop('method_observations', None)
        # Default scientific navigation follows the *existing persisted law
        # junction cursor*. Old explicit navigation requests remain untouched.
        if (not req and unmeasured is None and registered_frontier is None
                and typed_law_network is None and practical is None
                and computation is None and method_observations is None):
            from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
            scheduler = KnowledgeEvolutionKernel(self.runtime.root).state().get('theory_junction_scheduler') or {}
            registered_frontier = {'pair_rank_start':int(scheduler.get('steps_executed', 0) or 0),
                                   'step_budget':12}
        course = navigate_interdisciplinary_research_space(**req) if req else None
        # Native corpus typing and unresolved theory junctions are complementary
        # research evidence, not separate scientific engines. Only an explicitly
        # requested probe incurs the cost of rebuilding ontology reconciliation.
        if corpus_probe:
            audit = self.audit_law_corpus_executability()
            typing = audit['semantic_reconciliation']
            corpus_frontier = {
                'source_corpus_digest': audit['source_corpus_audit_digest'],
                'reconciliation_digest': typing['digest'],
                'unknown_dimension_passports': typing['unknown_dimension_passports'],
                'confirmed_canonical_kind_anchors_not_full_law_proofs': typing['candidate_canonical_kind_occurrences'],
                'unvalidated_priorities': typing['priority_queue'][:12],
                'existing_operator_semantic_routes_digest':audit['existing_operator_semantic_routes']['digest'],
                'passports_with_operator_research_routes':audit['existing_operator_semantic_routes']['passports_with_existing_research_routes'],
                'existing_operator_execution_probe':audit['existing_operator_execution_probe'],
                'operator_execution_not_full_corpus_validation':True,
                'next_action': audit['next_action'],
                'physical_law_discovered': False,
            }
        else:
            corpus_frontier = None
        # Exact algebraic consequences are computed by the existing ConstraintAtlas
        # backend. The API/owner only coordinates and records the receipt.
        if typed_law_network is not None:
            from source.organs.foundation.constraint_atlas import derive_typed_law_network_consequences
            law_consequences = derive_typed_law_network_consequences(**dict(typed_law_network))
        else:
            law_consequences = None
        if unmeasured is None and registered_frontier is None and practical is None and computation is None and method_observations is None and typed_law_network is None:
            if course is None:
                raise ValueError('at least one existing research pathway is required')
            return course
        frontier = self.plan_unmeasured_interdisciplinary_frontier(unmeasured) if unmeasured is not None else None
        # Reuse Atlas' native persistent theory-junction scheduler. The finite
        # traversal slice, unlike a global exhaustive pair sweep, is a budgeted
        # compass step over *the actual stored theory frontier*.
        if registered_frontier is not None:
            if not isinstance(registered_frontier, Mapping) or any(k not in ('pair_rank_start','step_budget') for k in registered_frontier):
                raise ValueError('registered theory frontier requires rank start and step budget')
            native_frontier = self.get_theory_junction_frontier(**dict(registered_frontier))
        else:
            native_frontier = None
        impact = self.assess_research_application(practical) if practical is not None else None
        # The mathematical evidence, not a domain label or target formula, decides
        # whether to spend a computation-method birth pulse. The observation
        # envelope remains explicit, and absent evidence is not synthesized.
        birth_requested_by_evidence = bool(course and course.get('nonlinear_operator_birth_required'))
        if computation is None and method_observations is not None and birth_requested_by_evidence:
            computation = method_observations
        method = self.invent_research_computation_method(computation) if computation is not None else None
        if course is None and frontier is None and native_frontier is None and method is None and law_consequences is None:
            next_action = 'ACQUIRE_MEASURED_RESEARCH_OBJECT'
        elif law_consequences is not None and law_consequences['derived_consequences']:
            next_action = law_consequences['next_action']
        elif method is not None and method['status'] == 'FROZEN_EMPIRICAL_SEMANTICS':
            next_action = 'VALIDATE_RESEARCH_LOCAL_COMPUTATION_METHOD_ON_INDEPENDENT_WORLD'
        elif course is not None and course.get('nonlinear_operator_birth_required'):
            next_action = 'REQUEST_EXISTING_OPERATOR_LANGUAGE_BIRTH_IN_LOCAL_REGION'
        elif frontier is not None and frontier['status'] == 'MEASUREMENT_OBLIGATIONS_PROPOSED':
            next_action = 'DESIGN_INDEPENDENT_CROSS_DOMAIN_MEASUREMENT'
        elif native_frontier is not None:
            next_action = 'ADVANCE_ATLAS_NATIVE_UNRESOLVED_THEORY_JUNCTION_FRONTIER'
        else:
            next_action = course.get('next_action', 'REQUEST_MEASURED_RESEARCH_EVIDENCE') if course else 'REQUEST_MEASURED_RESEARCH_EVIDENCE'
        result = {
            'schema': 'atlas-integrated-epistemic-navigation/v1',
            'status': 'RESEARCH_LOCAL_NAVIGATION_NOT_SCIENTIFIC_PROMOTION',
            'measured_navigation': course,
            'unmeasured_frontier': frontier,
            'registered_theory_junction_frontier': native_frontier,
            'typed_law_network': law_consequences,
            'epistemic_corpus_frontier': corpus_frontier,
            'native_frontier_next_rank': native_frontier.get('pair_rank_next') if native_frontier else None,
            'native_cross_domain_junction_count': sum(
                bool('CROSS_DOMAIN' in str(j.get('primary_gap','')) or len(j.get('union_domain_ids',())) > 1)
                for j in native_frontier.get('junctions',())
            ) if native_frontier else 0,
            'practical_application': impact,
            'computation_method_birth': method,
            'computation_birth_triggered_by_nonlinear_evidence': birth_requested_by_evidence and method_observations is not None,
            'unused_method_observations_are_deferred': bool(method_observations is not None and not birth_requested_by_evidence),
            'next_action': next_action,
            'all_older_hypotheses_retained': True,
            'independent_world_evidence_established': False,
            'new_law_established': False,
        }
        return {**result, 'digest': digest_payload(result)}

    def run_autonomous_research(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        """Native orchestration; optional typed observations use the SAME organism.

        The observational freeze is an independent evidence track, not a fake
        addition of 5 domain-diverse hypergraph candidates. Both receipts stay
        intact and are linked without changing their authoritative digests.
        """
        from source.organs.research.research_cycle import ScientificResearchCycleOwner
        req=dict(request)
        from source.organs.foundation.execution_policy import reject_external_solution_fields
        reject_external_solution_fields(req)
        # Source program graphs use the existing synthesis/compiler/runtime organs.
        # Structural birth, compilation and execution retain independent receipts.
        if 'program_graph_research' in req:
            if set(req)-{'program_graph_research','question','runtime_request','commit_resident_state'}:
                raise ValueError('program graph research cannot override other research routes')
            persist=req.get('commit_resident_state',False)
            if type(persist) is not bool: raise ValueError('commit_resident_state must be boolean')
            artifact=self.synthesize_phi_executable_representation(exact_specification={'program_graph':req['program_graph_research']})
            compiled=self.compile_phi_theory(theory_artifact=artifact,theory_freeze_digest=artifact['digest'])
            execution=None
            if compiled.get('status')=='THEORY_EXECUTABLE_COMPILED' and 'runtime_request' in req:
                execution=self.execute_phi_compiled_theory(compiled=compiled,runtime_request=req['runtime_request'])
            result={'schema':'atlas-autonomous-program-graph-research/v1',
                    'status':('NATIVE_PROGRAM_GRAPH_RESEARCH_EXECUTED' if execution.get('status')=='EXACT_RATIONAL_PROGRAM_ENCLOSURE' else 'NATIVE_PROGRAM_GRAPH_ENCLOSURE_OPEN') if execution is not None else 'NATIVE_PROGRAM_GRAPH_FRONTIER_OPEN' if compiled.get('status')!='THEORY_EXECUTABLE_COMPILED' else 'NATIVE_PROGRAM_GRAPH_AWAITING_INPUT_BOXES',
                    'question':str(req.get('question','')),'representation':artifact,'compilation':compiled,'execution':execution,
                    'scientific_law_established':False,'binary64_certified':False}
            result['digest']=digest_payload(result)
            if persist:
                ScientificResearchCycleOwner(self.runtime)._retain_executed_research_result(
                    source_method='run_autonomous_research',receipt=result,organ_scope='OPERATOR_RESEARCH')
            return result
        # Continue a frozen native experience through the existing dynamics owner.
        # The caller selects an address and finite allocation, not replacement premises.
        if 'experience_address' in req:
            if set(req)-{'experience_address','research_budget','commit_resident_state'}:
                raise ValueError('experience continuation cannot override frozen premises')
            budget=req.get('research_budget',1); persist=req.get('commit_resident_state',False)
            if type(budget) is not int or budget<1 or type(persist) is not bool:
                raise ValueError('positive finite continuation allocation required')
            rows=self.get_shared_research_organ_experiences()['experiences']
            row=next((x for x in rows if x['research_address']==req['experience_address']),None)
            if row is None: raise ValueError('unknown scientific experience address')
            if row['continuation_status']!='READY_NATIVE_ORDERED_COMPOSITION':
                raise ValueError('experience has no ready continuation: '+row['continuation_status'])
            spec=dict(row['continuation_specification']); model=dict(spec['optimization_model'])
            model['composition_budget']=budget; spec['optimization_model']=model
            result=self.run_universal_dynamics_research(question=row['continuation_question'],specification=spec,
                research_budget=budget,persist=persist)
            payload={'schema':'atlas-native-experience-continuation/v1','status':'NATIVE_EXPERIENCE_CONTINUATION_EXECUTED',
                'source_address':row['research_address'],'source_receipt_digest':row['source_receipt_digest'],
                'source_next_address':row['next_address'],'executed_research':result,'scientific_law_established':False}
            return {**payload,'digest':digest_payload(payload)}
        # Explicit unified context activates existing mathematical objects
        # without rewriting a frozen question or its idempotency payload.
        shared = req.get('include_shared_mathematical_context', False)
        if type(shared) is not bool:
            raise ValueError('include_shared_mathematical_context must be boolean')
        if req.get('idempotency_key') is not None:
            if not bool(req.get('commit_resident_state', False)):
                raise ValueError('idempotency requires explicit resident research commitment')
            frozen = {k:v for k,v in req.items()
                      if k not in {'expected_portfolio_digest','idempotency_key','request_digest'}}
            if req.get('request_digest') != digest_payload(frozen):
                raise ValueError('idempotent scientific request freeze digest mismatch')
        if req.get('expected_portfolio_digest') is not None:
            from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
            snapshot = PersistentResearchPortfolioOwner(self.runtime)._read_projection()
            token = snapshot.get('digest') or 'ATLAS_EMPTY_PORTFOLIO'
            if req['expected_portfolio_digest'] != token:
                raise ValueError('STALE_SCIENTIFIC_STATE_EXPECTED_DIGEST')
        if 'include_shared_mathematical_context' in req:
            if shared and any(req.get(k) is not None for k in ('dynamics_specification', 'observational_episode', 'structural_axis_spec')):
                raise ValueError('shared mathematical context requires the autonomous question route')
            execution = dict(req.get('candidate_birth_execution') or {})
            execution['include_shared_mathematical_context'] = shared
            req['candidate_birth_execution'] = execution
        dynamics=req.pop('dynamics_specification',None)
        if dynamics is not None:
            if 'observational_episode' in req or 'structural_axis_spec' in req:
                raise ValueError('mixed independent scientific inputs need separate evidence freezes')
            if not isinstance(dynamics, Mapping):
                raise ValueError('dynamics_specification must be a typed mapping')
            from source.organs.research.research_cycle import ScientificResearchCycleOwner
            owner=ScientificResearchCycleOwner(self.runtime)
            selection=owner.choose_internal_research_methods({**req,
                'dynamics_specification':dynamics})
            if selection['primary_route_status']!='READY':
                payload={'schema':'atlas-autonomous-internal-method-routing/v1',
                         'status':'BLOCKED_INCOMPLETE_METHOD_PREREQUISITES',
                         'method_choice':selection,'scientific_law_established':False}
                return {**payload,'digest':digest_payload(payload)}
            evidence=owner.research_universal_dynamics_cycle(
                question=str(req.get('question','')).strip(),specification=dynamics,
                research_budget=int(req.get('research_budget',64)),
                persist=bool(req.get('commit_resident_state',False)),
                axis_modeling_request=req.get('axis_modeling_request'),
                expected_state_digest=req.get('expected_portfolio_digest'),
                idempotency_key=req.get('idempotency_key'),
                request_digest=req.get('request_digest'))
            payload={'schema':'atlas-autonomous-internal-method-routing/v1',
                     'status':'SELECTED_EXISTING_METHOD_EXECUTED',
                     'scientific_computation':evidence.get('scientific_computation'),
                     'method_choice':selection,'executed_method':'run_universal_dynamics_research',
                     'executed_research':evidence,'research_digest':evidence.get('digest'),
                     'scientific_law_established':False,
                     'independent_world_evidence_claimed_by_selection':False}
            return {**payload,'digest':digest_payload(payload)}
        observational=req.pop('observational_episode', None)
        navigation=req.pop('research_navigation', None)
        if isinstance(navigation, Mapping) and (set(navigation) & {
                'training_response','incumbent_axes','available_axes','method_observations','computation_method_birth'}):
            raise PermissionError('measured numerical navigation is diagnostic, not autonomous law discovery')
        structural_axis_spec=req.pop('structural_axis_spec', None)
        if structural_axis_spec is not None and not isinstance(structural_axis_spec, Mapping):
            raise ValueError('typed structural axis specification required')
        if structural_axis_spec is not None and observational is not None:
            raise ValueError("structural axis research must not bypass observational freeze")
        axis_certificate = None
        if structural_axis_spec is not None:
            axis_certificate = self.analyze_phi_functional_estimate(structural_axis_spec)
            if axis_certificate.get("status") not in (
                "EXACT_LOCAL_MISSING_AXIS_IDENTIFIED__GLOBAL_PDE_OPEN",
                "EXACT_GLOBAL_ENSTROPHY_SIGN_NONIDENTIFIABILITY__REGULARITY_OPEN",
                "FINITE_NETWORK_IDENTITIES_EXACT__INFINITE_CRITICAL_CLOSURE_OPEN",
                "EXACT_FINITE_TRIAD_COMMUTATOR__UNIFORM_CRITICAL_BOUND_OPEN",
                "EXACT_INITIAL_FOURIER_FLUX_ACCELERATION__UNIFORM_BOUND_OPEN",
            ):
                raise ValueError("structural/dynamic axis birth rejected before resident state mutation")
            # A validated mathematical certificate is a stronger routing signal
            # than a generic domain overlap. Preserve prior execution budgets,
            # change only the authoritative candidate-birth organ selection.
            birth_execution = dict(req.get("candidate_birth_execution") or {})
            birth_execution["certified_analytic_research_route"] = "MATHEMATICAL_INVENTION"
            birth_execution["analytic_certificate_digest"] = axis_certificate["digest"]
            req["candidate_birth_execution"] = birth_execution
        if observational is not None:
            if not isinstance(observational, Mapping) or str(observational.get('phase','FROZEN')).upper()!='FROZEN':
                raise ValueError('integrated scientific research requires a new FROZEN observational episode')
            if 'measured_responses' in observational or 'future_responses' in observational:
                raise ValueError('pre-reveal research cannot access future measured responses')
        # An observational request in autonomous discovery may not invoke a
        # diagnostic fitter or implicitly select a law from finite observations.
        if observational is not None:
            if observational.get('empirical_diagnostic_mode') is True:
                raise PermissionError('empirical diagnostics cannot enter autonomous law discovery')
            if req.get('idempotency_key') is not None:
                raise ValueError('observation frontier owns its cursor; generic idempotency is unsupported')
            obs = self.run_universal_observational_cycle({**observational,
                'persist':bool(req.get('commit_resident_state',True))})
            payload={'schema':'atlas-autonomous-exact-observational-research/v1',
                     'status':obs['status'],'observational_cycle':obs,
                     'new_law_established':False,'scientific_promotion':False,
                     'next_action':'EXACT_SYMBOLIC_LAW_AND_IDENTITY_CERTIFICATE'}
            return {**payload,'digest':digest_payload(payload)}
        owner = ScientificResearchCycleOwner(self.runtime)
        if int(req.get("campaign_slice_budget", 1) or 1) > 1:
            cycle=owner.run_open_ended_campaign(req)
        else:
            cycle=owner.run_autonomous(req)
        if structural_axis_spec is not None:
            combined = {
                "schema": "atlas-autonomous-research-structural-axis-link/v1",
                "research_cycle": cycle,
                "research_cycle_digest": cycle.get("digest"),
                "structural_axis_certificate": axis_certificate,
                "structural_axis_certificate_digest": axis_certificate["digest"],
                "local_axis_identified": structural_axis_spec.get("kind") not in ("MULTISCALE_FOURIER_TRIAD_NETWORK", "FOURIER_TRIAD_COMMUTATOR_GEOMETRY", "FOURIER_FLUX_TIME_DERIVATIVE"),
                "axis_scope": ("EXACT_INITIAL_FLUX_ACCELERATION_AND_OPEN_INFINITE_TIME_CLOSURE"
                               if structural_axis_spec.get("kind") == "FOURIER_FLUX_TIME_DERIVATIVE"
                               else "FINITE_PAIRWISE_COMMUTATOR_AND_OPEN_INFINITE_CLOSURE"
                               if structural_axis_spec.get("kind") == "FOURIER_TRIAD_COMMUTATOR_GEOMETRY"
                               else "FINITE_MULTISCALE_TRANSFER_AND_OPEN_INFINITE_CLOSURE"
                               if structural_axis_spec.get("kind") == "MULTISCALE_FOURIER_TRIAD_NETWORK"
                               else "GLOBAL_SPATIAL_AVERAGE_INSTANTANEOUS_DYNAMICS"
                               if structural_axis_spec.get("kind") == "TRIADIC_DYNAMIC_MISSING_AXIS_DISCOVERY"
                               else "LOCAL_POINTWISE_GEOMETRY"),
                "candidate_global_PDE_proved": False,
                "permanent_axis_promotion": False,
                "claim_boundary": {"new_global_law_established":False,
                                   "research_local_axis_is_world_confirmed":False,
                                   "historical_candidates_discarded":False},
            }
            if navigation is not None:
                course=self.plan_interdisciplinary_research_course(navigation)
                combined['navigation_plan']=course
                combined['navigation_digest']=course.get('digest')
            combined['digest']=digest_payload(combined)
            return combined
        if navigation is None:
            return cycle
        course=self.plan_interdisciplinary_research_course(navigation)
        integrated={'schema':'atlas-autonomous-research-course/v1',
                    'research_cycle':cycle, 'research_cycle_digest':cycle.get('digest'),
                    'navigation_plan':course, 'navigation_digest':course.get('digest'),
                    'scientific_promotion':False, 'new_law_established':False}
        integrated['digest']=digest_payload(integrated)
        return integrated

    def close_deep_candidate_gamma(self, candidate: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.research.research_cycle import ScientificResearchCycleOwner
        return ScientificResearchCycleOwner(self.runtime).close_deep_candidate_gamma(candidate)

    def investigate_exact_resonance_lattice(self, *, coordinates: Sequence[str], evolution: Mapping[str,str], equilibrium=None) -> Mapping[str, Any]:
        """Exact equilibrium spectrum and independently checked linear directions."""
        from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as V
        birth=T.birth_integrals_from_resonance(coordinates=coordinates,evolution=evolution,equilibrium=equilibrium)
        checked=V(self.runtime.root).verify_equilibrium_resonance_lattice(coordinates=coordinates,evolution=evolution,equilibrium=equilibrium,certificate=birth['equilibrium_certificate'])
        return {'research':birth,'lattice_verification':checked}

    def run_autonomous_exact_law_cycle(self, **request: Any) -> Mapping[str, Any]:
        """Run the existing scientific owner with resident exact-law memory."""
        from source.organs.research.research_cycle import ScientificResearchCycleOwner
        return ScientificResearchCycleOwner(self.runtime).run_autonomous_exact_law_cycle(**request)

    def run_autonomous_open_frontier_cycle(self, *, action_budget: int = 1,
                                          persist: bool = True,
                                          generation_budget: int = 0,
                                          generation_offset: int | None = 0,
                                          generation_domains: Sequence[str] = (),
                                          focus_candidate_id: str | None = None,
                                          candidate_inputs: Mapping[str, Mapping[str, Any]] | None = None,
                                          axis_space_budget: int = 0,
                                          axis_expression_budget: int = 16,
                                          axis_traversal_budget: int = 0,
                                          axis_multi_pi_coverage: bool = False) -> Mapping[str, Any]:
        """Research the unified frontier and optionally ingest resident generator output.

        Finite budgets/offset are call-local and never scientific ceilings. The
        native generator and the ONLY persistent portfolio keep their owners.
        """
        generated = None
        if (type(axis_space_budget) is not int or axis_space_budget < 0 or type(axis_traversal_budget) is not int or axis_traversal_budget < 0
                or (axis_space_budget and (type(axis_expression_budget) is not int or axis_expression_budget<1))
                or (axis_traversal_budget and (not axis_space_budget or not persist))
                or type(axis_multi_pi_coverage) is not bool or (axis_multi_pi_coverage and not axis_space_budget)):
            raise ValueError('axis-space and traversal budgets must be valid finite tranches')
        if type(generation_budget) is not int or generation_budget < 0:
            raise ValueError('generation_budget must be a nonnegative finite tranche')
        if generation_budget:
            if not persist:
                raise ValueError('generation intake requires persist=True for a unified cycle')
            explicit_generation_offset = generation_offset is not None
            if generation_offset is not None and (type(generation_offset) is not int or generation_offset < 0):
                raise ValueError('generation_offset must be a nonnegative integer or None')
            from source.organs.research.candidates import CandidateGenerationPipeline
            from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
            pipeline = CandidateGenerationPipeline(self.runtime.catalog, self.runtime.bridges)
            candidates, summary = pipeline.materialize_base_candidate_frontier(
                required_domains=generation_domains)
            owner = PersistentResearchPortfolioOwner(self.runtime)
            if generation_offset is None:
                # Implicit progress is reconstructed from the SAME committed
                # portfolio, not a new generator cursor or separate memory.
                # Every native candidate remains available for revisits.
                entries = owner.load().get('entries', {})
                generation_offset = next((i for i, row in enumerate(candidates)
                    if row['candidate_id'] not in entries), len(candidates))
            batch = candidates[generation_offset:generation_offset+generation_budget]
            generated = dict(owner._import_executed_generated_candidate_objects(
                candidates=batch, persist=True))
            generated.update({'generator_summary_digest':summary.get('digest'),
                              'available_generated_count':len(candidates),
                              'generation_offset':generation_offset,
                              'generation_offset_auto_resumed_from_shared_memory':True if generation_offset is not None and not explicit_generation_offset else False,
                              'generation_budget':generation_budget,
                              'next_generation_offset':min(len(candidates),generation_offset+generation_budget),
                              'all_generated_objects_exhausted':generation_offset+generation_budget >= len(candidates)})
        from source.organs.research.research_cycle import ScientificResearchCycleOwner
        research = ScientificResearchCycleOwner(self.runtime).run_autonomous_open_frontier_cycle(
            action_budget=action_budget, persist=persist,
            focus_candidate_id=focus_candidate_id, candidate_inputs=candidate_inputs)
        if not axis_space_budget and not axis_traversal_budget and generated is None:
            return research
        combined = {k:v for k,v in research.items() if k != 'digest'}
        if axis_space_budget:
            traversal = self.advance_atlas_dovetail_traversal(step_budget=axis_traversal_budget,include_native_subspaces=True) if axis_traversal_budget else {}
            physical=ScientificResearchCycleOwner(self.runtime).research_global_physical_axis_space(
                subspace_budget=axis_space_budget,expression_budget=axis_expression_budget,
                new_subspaces=traversal.get('native_subspaces',()),persist=persist,
                coverage_multi_pi=axis_multi_pi_coverage)
            combined['global_physical_axis_research']=physical
            if traversal:
                combined['global_axis_traversal']={k:v for k,v in traversal.items() if k not in ('native_subspaces','digest')}

        if generated is not None:
            combined['native_generation_intake'] = generated
        combined['same_portfolio_owner_for_generation_and_research'] = True
        combined['digest'] = digest_payload(combined)
        return combined

    def get_autonomous_open_frontier_progress(self) -> Mapping[str, Any]:
        """Read the universal scientific cursor and replay evidence, no mutation."""
        from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
        owner = PersistentResearchPortfolioOwner(self.runtime)
        state = owner.load()
        key = digest_payload('ATLAS_UNIVERSAL_OPEN_SCIENTIFIC_FRONTIER')
        record = state.get('question_cursors', {}).get(key, {}).get('autonomous_open_frontier')
        if record is not None and record.get('digest') != digest_payload({
                k: v for k, v in record.items() if k != 'digest'}):
            raise ValueError('autonomous scientific frontier cursor integrity mismatch')
        replay = owner.verify_replay() if record is not None else {
            'replay_verified': False, 'event_count': 0,
            'status': 'NO_FRONTIER_RESEARCH_YET'}
        payload = {'schema': 'atlas-autonomous-open-frontier-progress/v1',
                   'exists': record is not None, 'progress': record,
                   'replay_status': replay['status'],
                   'replay_verified': replay['replay_verified'],
                   'journal_event_count': replay.get('event_count', 0),
                   'portfolio_digest': state.get('digest'),
                   'system_tree_unchanged': self.runtime.verify_frozen_system_tree()['status'] == 'PASS_FROZEN_SYSTEM_TREE'}
        return {**payload, 'digest': digest_payload(payload)}

    def get_autonomous_exact_law_progress(self, *, question: str) -> Mapping[str, Any]:
        """Read the live exact-law cursor from the common portfolio."""
        from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
        state = PersistentResearchPortfolioOwner(self.runtime).load()
        progress = state.get('question_cursors', {}).get(digest_payload(question), {}).get(
            'autonomous_exact_law')
        result = {'schema':'atlas-autonomous-exact-law-progress-view/v1',
                  'question_digest':digest_payload(question),
                  'progress':progress,'state_digest':state.get('digest'),
                  'exists':progress is not None}
        return {**result,'digest':digest_payload(result)}

    def run_scientific_research_cycle(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.research.research_cycle import (
            DynamicAxisProposal, ExperimentLikelihoodSpec, LiteratureRecord,
            ScientificResearchCycleOwner,
        )
        payload = dict(request)
        from source.organs.foundation.execution_policy import reject_external_solution_fields
        reject_external_solution_fields(payload)
        axis_proposals = tuple(DynamicAxisProposal(**row) for row in payload.pop("dynamic_axis_proposals", ()))
        experiment_specs = tuple(ExperimentLikelihoodSpec(**row) for row in payload.pop("experiment_specs", ()))
        literature_records = tuple(LiteratureRecord(**row) for row in payload.pop("literature_records", ()))
        return ScientificResearchCycleOwner(self.runtime).run(
            dynamic_axis_proposals=axis_proposals,
            experiment_specs=experiment_specs,
            literature_records=literature_records,
            **payload,
        )

    def assess_dynamic_axis(self, proposal: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.research.research_cycle import DynamicAxisAdmissionOwner, DynamicAxisProposal
        return DynamicAxisAdmissionOwner().assess(DynamicAxisProposal(**dict(proposal)))

    def assess_post_derivation_novelty(
        self, candidate_id: str, candidate_freeze_digest: str, literature_records: Sequence[Mapping[str, Any]],
    ) -> Mapping[str, Any]:
        from source.organs.research.research_cycle import LiteratureRecord, PostDerivationNoveltyOwner
        candidate = self.get_candidate(candidate_id)
        records = tuple(LiteratureRecord(**dict(row)) for row in literature_records)
        return PostDerivationNoveltyOwner().assess(
            candidate=candidate,
            candidate_freeze_digest=candidate_freeze_digest,
            literature_records=records,
        )

    def rank_experiments_by_information_gain(
        self, candidate_ids: Sequence[str], experiment_specs: Sequence[Mapping[str, Any]], priors: Mapping[str, float] | None = None,
    ) -> Mapping[str, Any]:
        from source.organs.research.research_cycle import DomainNeutralInformationGainOwner, ExperimentLikelihoodSpec
        for candidate_id in candidate_ids:
            self.get_candidate(candidate_id)
        specs = tuple(ExperimentLikelihoodSpec(**dict(row)) for row in experiment_specs)
        return DomainNeutralInformationGainOwner().rank(
            candidate_ids=tuple(candidate_ids), experiment_specs=specs, priors=priors,
        )

    def get_post_gate_experiment_portfolio_contract(self) -> Mapping[str, Any]:
        from source.organs.research.experiment_portfolio import PostGateExperimentPortfolioOwner
        return PostGateExperimentPortfolioOwner().contract()

    def rank_post_gate_experiment_portfolio(
        self, research_cycle_receipt: Mapping[str, Any], information_gain_receipt: Mapping[str, Any],
        resource_metrics: Mapping[str, Mapping[str, Any]] | None = None, scenario: Mapping[str, Any] | None = None,
        maximize_axes: Sequence[str] = ("expected_information_gain_bits",),
        minimize_axes: Sequence[str] = ("scenario_cost",),
    ) -> Mapping[str, Any]:
        from source.organs.research.experiment_portfolio import PostGateExperimentPortfolioOwner
        return PostGateExperimentPortfolioOwner().rank_from_research_cycle(
            research_cycle=research_cycle_receipt, information_gain=information_gain_receipt,
            resource_metrics=resource_metrics, scenario=scenario,
            maximize_axes=maximize_axes, minimize_axes=minimize_axes,
        )

    def post_gate_experiment_quadrants(
        self, portfolio_receipt: Mapping[str, Any], eig_threshold_bits: float | None, cost_threshold: float | None,
    ) -> Mapping[str, Any]:
        from source.organs.research.experiment_portfolio import PostGateExperimentPortfolioOwner
        return PostGateExperimentPortfolioOwner().quadrant_view(
            portfolio_receipt=portfolio_receipt, eig_threshold_bits=eig_threshold_bits, cost_threshold=cost_threshold,
        )

    def request_next_measurement(
        self, owner_ids: Sequence[str], objective: str,
        experiment_specs: Sequence[Mapping[str, Any]] = (),
        priors: Mapping[str, float] | None = None,
    ) -> Mapping[str, Any]:
        # Replacement-in-place of the old placeholder proposal.  The method now
        # computes exact domain-neutral EIG when predictive likelihoods are
        # supplied and otherwise fails closed rather than inventing them.
        from source.organs.research.research_cycle import DomainNeutralInformationGainOwner, ExperimentLikelihoodSpec
        known = [self.runtime.catalog.get_passport(x) for x in owner_ids]
        candidate_ids = [p.owner_id for p in known]
        specs = tuple(ExperimentLikelihoodSpec(**dict(row)) for row in experiment_specs)
        eig = DomainNeutralInformationGainOwner().rank(
            candidate_ids=candidate_ids, experiment_specs=specs, priors=priors,
        )
        return {
            "status": eig["status"],
            "objective": objective,
            "owner_ids": candidate_ids,
            "required_owner": "systems_control",
            "truth_access": False,
            "information_gain": eig,
            "selected_experiment_id": eig.get("selected_experiment_id"),
            "rule": "measurement must distinguish models without reading private truth; no EIG is claimed without explicit predictive likelihoods",
        }

    def get_autonomous_measurement_adapter_catalog(self) -> Mapping[str, Any]:
        from source.organs.observations.measurement_adapters import MeasurementBusOwner
        return MeasurementBusOwner(self.runtime.root).adapter_catalog()

    def plan_autonomous_measurement_request(self, measurement_request: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.observations.measurement_adapters import MeasurementBusOwner
        bus = MeasurementBusOwner(self.runtime.root)
        return bus.plan_request(measurement_request, adapters=bus.builtin_adapters())

    def design_autonomous_experiment_plan(
        self, *, question: str, candidate_theory: Mapping[str, Any],
        baseline_theories: Sequence[Mapping[str, Any]], cost_budget: float,
    ) -> Mapping[str, Any]:
        from source.organs.observations.discriminating_experiment_autopilot import DiscriminatingExperimentAutopilotOwner
        from source.organs.observations.measurement_adapters import MeasurementBusOwner
        bus = MeasurementBusOwner(self.runtime.root)
        return DiscriminatingExperimentAutopilotOwner(self.runtime.root).design_and_plan(
            question=question, candidate_theory=candidate_theory, baseline_theories=baseline_theories,
            cost_budget=cost_budget, adapters=bus.builtin_adapters(),
        )

    def execute_autonomous_measurement_plan(self, plan: Mapping[str, Any], *, adapter: Any) -> Mapping[str, Any]:
        from source.organs.observations.measurement_adapters import MeasurementBusOwner
        return MeasurementBusOwner(self.runtime.root).execute_plan(plan, adapter=adapter)

    def revise_representation_from_world_measurement(
        self, autonomous_execution: Mapping[str, Any], artifact_receipt: Mapping[str, Any], *,
        trust_store_path: str | Path | None = None,
    ) -> Mapping[str, Any]:
        from source.organs.research.closed_loop_research import ClosedLoopResearchOwner
        return ClosedLoopResearchOwner(self.runtime.root).revise_from_attested_measurement(
            autonomous_execution, artifact_receipt, trust_store_path=trust_store_path,
        )

    def execute_autonomous_world_learning_cycle(
        self, planning_receipt: Mapping[str, Any], *, adapter: Any, signer_endpoint: str, key_id: str,
        verifier_owner: str, proposer_owner: str, trust_store_path: str | Path | None = None,
        auth_token: str | None = None, allow_loopback_http: bool = False,
    ) -> Mapping[str, Any]:
        from source.organs.observations.discriminating_experiment_autopilot import DiscriminatingExperimentAutopilotOwner
        return DiscriminatingExperimentAutopilotOwner(self.runtime.root).execute_world_learning_cycle(
            planning_receipt, adapter=adapter, signer_endpoint=signer_endpoint, key_id=key_id,
            verifier_owner=verifier_owner, proposer_owner=proposer_owner,
            trust_store_path=trust_store_path, auth_token=auth_token,
            allow_loopback_http=allow_loopback_http,
        )

    def get_measurement_bus_contract(self) -> Mapping[str, Any]:
        from source.organs.observations.measurement_adapters import MeasurementBusOwner
        return MeasurementBusOwner(self.runtime.root).contract()

    def freeze_measurement_bus_request(self, measurement_request: Mapping[str, Any], *, adapter: Any, domain_manifest_dir: str | Path | None = None) -> Mapping[str, Any]:
        from source.organs.observations.measurement_adapters import MeasurementBusOwner
        return MeasurementBusOwner(self.runtime.root).freeze_request(
            measurement_request, adapter=adapter, domain_manifest_dir=domain_manifest_dir
        )

    def execute_measurement_bus_request(self, frozen: Mapping[str, Any], *, adapter: Any) -> Mapping[str, Any]:
        from source.organs.observations.measurement_adapters import MeasurementBusOwner
        return MeasurementBusOwner(self.runtime.root).execute(frozen, adapter=adapter)

    def bind_measurement_world_attestation(
        self, execution_receipt: Mapping[str, Any], artifact_receipt: Mapping[str, Any], *,
        trust_store_path: str | Path | None = None,
    ) -> Mapping[str, Any]:
        from source.organs.observations.measurement_adapters import MeasurementBusOwner
        return MeasurementBusOwner(self.runtime.root).bind_world_attestation(
            execution_receipt, artifact_receipt, trust_store_path=trust_store_path
        )

    def request_external_measurement_world_attestation(
        self, execution_receipt: Mapping[str, Any], *, signer_endpoint: str, key_id: str,
        verifier_owner: str, proposer_owner: str, trust_store_path: str | Path | None = None,
        auth_token: str | None = None, allow_loopback_http: bool = False,
    ) -> Mapping[str, Any]:
        from source.organs.observations.measurement_adapters import MeasurementBusOwner
        return MeasurementBusOwner(self.runtime.root).request_external_world_artifact_attestation(
            execution_receipt, signer_endpoint=signer_endpoint, key_id=key_id,
            verifier_owner=verifier_owner, proposer_owner=proposer_owner,
            trust_store_path=trust_store_path, auth_token=auth_token,
            allow_loopback_http=allow_loopback_http,
        )

    def get_nasa_exoplanet_archive_tap_contract(self) -> Mapping[str, Any]:
        from source.organs.observations.measurement_adapters import NASAExoplanetArchiveTAPAdapter
        return NASAExoplanetArchiveTAPAdapter().contract()

    def build_nasa_exoplanet_archive_tap_query(self, measurement_request: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.observations.measurement_adapters import NASAExoplanetArchiveTAPAdapter
        return NASAExoplanetArchiveTAPAdapter().build_query(measurement_request)

    def get_external_world_attestation_client_contract(self) -> Mapping[str, Any]:
        from source.organs.verification.scientific_verification import ExternalWorldAttestationClient
        return ExternalWorldAttestationClient().contract()

    def get_measurement_bus_state(self) -> Mapping[str, Any]:
        from source.organs.observations.measurement_adapters import MeasurementBusOwner
        return MeasurementBusOwner(self.runtime.root).state()

    def get_scientific_trust_provisioning_contract(self) -> Mapping[str, Any]:
        from source.organs.verification.scientific_verification import ScientificVerifierTrustProvisioningOwner
        return ScientificVerifierTrustProvisioningOwner().contract()

    def get_scientific_trust_state(self, trust_store_path: str | Path | None = None) -> Mapping[str, Any]:
        from source.organs.verification.scientific_verification import ScientificVerifierTrustProvisioningOwner
        return ScientificVerifierTrustProvisioningOwner().state(trust_store_path)

    def validate_scientific_trust_store_document(self, payload: Mapping[str, Any]) -> Mapping[str, Any]:
        from source.organs.verification.scientific_verification import ScientificVerifierTrustProvisioningOwner
        return ScientificVerifierTrustProvisioningOwner().validate_document(payload)

    def prepare_external_scientific_attestation(
        self, receipt: Mapping[str, Any], *, digest_key: str, key_id: str, attestation_owner: str,
        trust_store_path: str | Path | None = None,
    ) -> Mapping[str, Any]:
        from source.organs.verification.scientific_verification import ScientificVerifierTrustProvisioningOwner
        return ScientificVerifierTrustProvisioningOwner().prepare_unsigned_attestation(
            receipt, digest_key=digest_key, key_id=key_id, attestation_owner=attestation_owner,
            trust_store_path=trust_store_path,
        )

    def finalize_external_scientific_attestation(
        self, signing_request: Mapping[str, Any], signature_b64: str, *, trust_store_path: str | Path | None = None,
    ) -> Mapping[str, Any]:
        from source.organs.verification.scientific_verification import ScientificVerifierTrustProvisioningOwner
        return ScientificVerifierTrustProvisioningOwner().finalize_external_attestation(
            signing_request, signature_b64, trust_store_path=trust_store_path
        )

    def run_autonomous_experimental_learning_qualification(self) -> Mapping[str, Any]:
        from evaluation.autonomous_experimental_learning_qualification import run_release_qualification
        return run_release_qualification(self.runtime.root)

    def get_research_ecosystem_status(self) -> Mapping[str, Any]:
        from source.organs.foundation.domain_plugins import ScienceDomainPluginRegistry
        from source.organs.observations.measurement_adapters import MeasurementBusOwner
        from source.organs.verification.scientific_verification import ScientificVerifierTrustProvisioningOwner
        from source.organs.foundation.execution_policy import load_execution_policy, validate_execution_policy
        from source.organs.observations.discriminating_experiment_autopilot import DiscriminatingExperimentAutopilotOwner
        from source.organs.research.closed_loop_research import ClosedLoopResearchOwner

        plugins = ScienceDomainPluginRegistry().contract()
        measurement = MeasurementBusOwner(self.runtime.root).state()
        trust = ScientificVerifierTrustProvisioningOwner().state()
        queue = DiscriminatingExperimentAutopilotOwner(self.runtime.root).queue_state()
        engineering = self.get_engineering_model_ledger_state() if hasattr(self, "get_engineering_model_ledger_state") else {"status":"ENGINEERING_MODEL_LEDGER_NOT_PRESENT_IN_CURRENT_BRANCH","active_models":(),"digest":None}
        autonomous_revisions = ClosedLoopResearchOwner(self.runtime.root).revision_state()
        adapter_catalog = MeasurementBusOwner(self.runtime.root).adapter_catalog()
        policy = dict(load_execution_policy(self.runtime.root))
        validate_execution_policy(policy)
        payload = {
            "schema": "phi-research-ecosystem-status/v1",
            "owner_id": "SCIENTIFIC-RESEARCH-CYCLE/15.3.0",
            "status": "RESEARCH_ECOSYSTEM_RUNTIME_READY",
            "domain_plugins": {"plugin_count": plugins.get("plugin_count"), "contract_digest": plugins.get("digest")},
            "measurement_bus": measurement,
            "world_trust": trust,
            "measurement_request_queue": {
                "request_count": queue.get("request_count", 0), "status": queue.get("status"), "digest": queue.get("digest")
            },
            "autonomous_experimental_learning": {
                "adapter_count": adapter_catalog.get("adapter_count", 0),
                "adapter_catalog_digest": adapter_catalog.get("digest"),
                "representation_revision_state": autonomous_revisions,
            },
            "engineering_ledger": {
                "status": engineering.get("status"),
                "active_count": len(engineering.get("active_models", engineering.get("active", ())) or ()),
                "digest": engineering.get("digest"),
            },
            "metrics": {
                "measurement_requests": int(queue.get("request_count", 0) or 0),
                "measurement_executions": int(measurement.get("measurement_execution_count", 0) or 0),
                "live_external_provider_executions": int(measurement.get("live_external_provider_execution_count", 0) or 0),
                "external_world_attestation_requests": int(measurement.get("external_world_attestation_request_count", 0) or 0),
                "world_attested_measurements": int(measurement.get("world_attested_binding_count", 0) or 0),
                "world_trust_keys": int(trust.get("world_key_count", 0) or 0),
                "registered_autonomous_measurement_adapters": int(adapter_catalog.get("adapter_count", 0) or 0),
                "autonomous_representation_revisions": int(autonomous_revisions.get("research_local_revision_count", 0) or 0),
                "autonomous_canonical_axis_mutations": int(autonomous_revisions.get("canonical_mutation_count", 0) or 0),
                "automatic_law_promotions": 0,
            },
            "policy": {
                "automatic_scientific_law_promotion": policy.get("automatic_scientific_law_promotion"),
                "human_gated_promotion": policy.get("human_gated_promotion"),
                "measurement_adapter_response_is_world_evidence": policy.get("measurement_adapter_response_is_world_evidence"),
                "domain_plugin_may_override_generic_verification": policy.get("domain_plugin_may_override_generic_verification"),
                "world_private_key_storage_inside_release": policy.get("world_private_key_storage_inside_release"),
                "external_provider_fetch": policy.get("external_provider_fetch"),
                "external_provider_fetch_is_world_attestation": policy.get("external_provider_fetch_is_world_attestation"),
                "external_world_attestation_request": policy.get("external_world_attestation_request"),
                "external_world_attestation_requires_https": policy.get("external_world_attestation_requires_https"),
                "automatic_measurement_protocol_synthesis": policy.get("automatic_measurement_protocol_synthesis"),
                "automatic_provider_selection": policy.get("automatic_provider_selection"),
                "autonomous_representation_revision": policy.get("autonomous_representation_revision"),
                "autonomous_representation_revision_may_canonicalize": policy.get("autonomous_representation_revision_may_canonicalize"),
            },
            "claim_boundary": {
                "ecosystem_ready_means_world_trust_provisioned": trust.get("world_key_count", 0) > 0,
                "ecosystem_status_is_scientific_law": False,
                "external_attestors_and_measurement_organizations_remain_outside_atlas": True,
                "external_provider_https_response_is_world_attestation": False,
                "external_signer_signature_is_scientific_law": False,
                "world_attested_artifact_still_requires_scientific_verification_and_promotion": True,
                "autonomous_provider_selection_is_world_truth": False,
                "research_local_representation_revision_is_canonical_axis": False,
                "autonomous_representation_revision_is_scientific_law": False,
            },
        }
        payload["digest"] = digest_payload(payload)
        return payload

    def run_research_ecosystem_qualification(self) -> Mapping[str, Any]:
        from evaluation.research_ecosystem_qualification import run_release_qualification
        return run_release_qualification(self.runtime.root)

    def run_external_evidence_path_qualification(self) -> Mapping[str, Any]:
        from evaluation.external_evidence_path_qualification import run_release_qualification
        return run_release_qualification(self.runtime.root)
