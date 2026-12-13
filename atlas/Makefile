.PHONY: diagnose collect research-triage targeted pde-noisy-representation first-experiment real-experiment navier-stokes-experiment navier-stokes-primitive-field navier-stokes-operator-language hidden-term-discovery turbulence-dns-closure turbulence-dns-fetch-real turbulence-dns-closure-real turbulence-dns-scale-invariant frontier-scan science-atlas self-repair replay-prepare replay-batches replay-aggregate full qualify release-controls seal-audit audit-read-only math-only c105-blind-transfer c106-signed-flux c116-higher-order-heat-hierarchy c119-full-3d-hierarchy cubic-first-integral clean

PYENV = PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1

collect:
	$(PYENV) pytest --collect-only -q -p no:cacheprovider

research-triage:
	$(PYENV) python -m evaluation.research_triage_qualification
	$(PYENV) pytest -q -p no:cacheprovider tests/test_research_triage.py

targeted:
	$(PYENV) pytest -q -p no:cacheprovider tests/test_science_atlas_core.py tests/test_domain_plugin_architecture.py tests/test_adaptive_axis_discovery.py tests/test_electronic_state_space_current.py

first-experiment:
	$(PYENV) python -m evaluation.first_atlas_native_experiment

real-experiment:
	$(PYENV) python -m evaluation.axis_modeling_realdata_qualification --blind-current

navier-stokes-experiment:
	$(PYENV) python -m evaluation.navier_stokes_blind_experiment --mode masked-terms --output reports/NAVIER_STOKES_BLIND_EXPERIMENT_CURRENT.json --summary

navier-stokes-primitive-field:
	$(PYENV) python -m evaluation.navier_stokes_blind_experiment --mode primitive-fields --output reports/NAVIER_STOKES_PRIMITIVE_FIELD_CURRENT.json --summary

navier-stokes-operator-language:
	$(PYENV) python -m evaluation.navier_stokes_blind_experiment --mode invented-language --output reports/NAVIER_STOKES_OPERATOR_LANGUAGE_INVENTION_CURRENT.json --summary

hidden-term-discovery:
	$(PYENV) python -m evaluation.navier_stokes_blind_experiment --mode hidden-term --output reports/HIDDEN_TERM_RESIDUAL_DISCOVERY_CURRENT.json --summary

# Usage: make turbulence-dns-closure DNS_MANIFEST=/absolute/or/relative/manifest.json
turbulence-dns-closure:
	@test -n "$(DNS_MANIFEST)" || (echo "DNS_MANIFEST is required" && exit 2)
	$(PYENV) python -m evaluation.turbulence_dns_closure_experiment --manifest "$(DNS_MANIFEST)" --components "$${DNS_COMPONENTS:-x,y,z}" --output reports/TURBULENCE_DNS_CLOSURE_CURRENT.json --summary

# Download the frozen real JHTDB cross-Re dataset into examples/dns_snapshots.
# Optional: export JHTDB_TOKEN=<registered token>; otherwise the public testing token is used sequentially.
turbulence-dns-fetch-real:
	$(PYENV) python -m evaluation.fetch_jhtdb_real_snapshots

# Ready-to-run real experiment. Downloads data only if the frozen real manifest is absent.
turbulence-dns-closure-real:
	@if [ ! -f examples/turbulence_dns_closure_manifest.real.json ]; then \
		$(PYENV) python -m evaluation.fetch_jhtdb_real_snapshots; \
	fi
	$(PYENV) python -m evaluation.turbulence_dns_closure_experiment --manifest examples/turbulence_dns_closure_manifest.real.json --components "$${DNS_COMPONENTS:-x,y,z}" --output reports/TURBULENCE_DNS_CLOSURE_CURRENT.json --summary

# Representation-level continuation after the attested raw-chart gap.
# Reusing the old sealed files is development evidence only; a fresh manifest is
# required before any new cross-regime transfer claim may be promoted.
turbulence-dns-scale-invariant:
	@test -f reports/TURBULENCE_DNS_CLOSURE_CURRENT.json || (echo "Run make turbulence-dns-closure-real first" && exit 2)
	$(PYENV) python -m evaluation.turbulence_dns_closure_experiment --manifest examples/turbulence_dns_closure_manifest.real.json --components "$${DNS_COMPONENTS:-x,y,z}" --representation-mode scale-invariant-after-gap --prior-report reports/TURBULENCE_DNS_CLOSURE_CURRENT.json --output reports/TURBULENCE_DNS_SCALE_INVARIANT_CURRENT.json --summary

# Noise-aware hidden-coordinate and cross-domain replay via EXISTING Pi/Lie owners.
# Produces an unpromoted, digest-bound scientific receipt in the shared frontier.
c105-blind-transfer:
	$(PYENV) python -m evaluation.law_space_blind_recovery_experiment --c105-partial-observation-transfer

c106-signed-flux:
	$(PYENV) python -m evaluation.law_space_blind_recovery_experiment --c106-signed-flux-observability

# C107: exact graph compensation of ORIGINAL C103 signed shell triads.
c107-signed-cycle:
	$(PYENV) python -m evaluation.law_space_blind_recovery_experiment --c107-signed-cycle-compensation

c108-signed-heat-cycle:
	$(PYENV) python -m evaluation.law_space_blind_recovery_experiment --c108-signed-heat-cycle-memory

# C109: exact causal adjoint for the existing P.19 internal high-high defect.
c109-p19-dual:
	$(PYENV) python -m evaluation.law_space_blind_recovery_experiment --c109-signed-P19-dual

# Exact P19 source parity/homogeneity via original C103 API.
c110-quintic-parity:
	$(PYENV) python -m evaluation.law_space_blind_recovery_experiment --c110-signed-quintic-parity

# C111: existing exact C58/C69 and native C103 prove quintic hidden-state nonclosure.
c111-quintic-nonclosure:
	$(PYENV) python -m evaluation.law_space_blind_recovery_experiment --c111-exact-quintic-nonclosure

# C112: existing C69 exact two-rate quartet normal form and signed T5.
c112-two-rate-signed-quintic:
	$(PYENV) python -m evaluation.law_space_blind_recovery_experiment --c112-two-rate-signed-quintic

# C113: original C69 mediator split + genuine C103 Galerkin energy budget.
# No parallel NSE integrator; tests both successful time summation and a precise no-go.
c113-composite-mediator-summability:
	$(PYENV) python -m evaluation.law_space_blind_recovery_experiment --c113-composite-mediator-summability

# Complete sealed F22/NSE portfolio through EXISTING mathematical/measurement owners.
# Missing operators remain explicit; no scientific status is promoted by routing.
c115-unified-frontier-routing:
	$(PYENV) python -m evaluation.law_space_blind_recovery_experiment --c115-unified-frontier-routing

frontier-scan:
	$(PYENV) python -c 'import json; from evaluation.lawspace_qualification import refresh_frontier_measurement_depth_report; print(json.dumps(refresh_frontier_measurement_depth_report(".", persist=False), ensure_ascii=False, indent=2, sort_keys=True))' 

science-atlas:
	$(PYENV) python -m evaluation.science_atlas_core_qualification

self-repair:
	$(PYENV) python -c 'import json; from source.lawspace.api import LawSpaceAPI; print(json.dumps(LawSpaceAPI(".").run_phi_runtime_self_repair_cycle(), ensure_ascii=False, indent=2, sort_keys=True))'

# Staged replay is available only in an explicitly chosen external workspace.
replay-prepare:
	@test -n "$(REPLAY_DIR)" || (echo "REPLAY_DIR must name an empty external directory" && exit 2)
	$(PYENV) python -m evaluation.full_replay_qualification --workspace "$(REPLAY_DIR)" --prepare

replay-batches: replay-prepare
	@count=$$($(PYENV) python -m evaluation.full_replay_qualification --workspace "$(REPLAY_DIR)" --print-batch-count | python -c 'import json,sys; print(json.load(sys.stdin)["batch_count"])'); \
	i=0; while [ $$i -lt $$count ]; do \
		echo "full replay batch $$i/$$((count-1))"; \
		$(PYENV) python -m evaluation.full_replay_qualification --workspace "$(REPLAY_DIR)" --batch $$i || test $$? -eq 2 || exit $$?; \
		i=$$((i+1)); \
	done

replay-aggregate:
	@test -n "$(REPLAY_DIR)" || (echo "REPLAY_DIR is required" && exit 2)
	$(PYENV) python -m evaluation.full_replay_qualification --workspace "$(REPLAY_DIR)" --aggregate

# One disposable clone, anonymous captures, report on stdout, no persistent files.
full:
	$(PYENV) python -m evaluation.full_replay_qualification

diagnose:
	$(PYENV) python -m evaluation.unified_release_qualification

qualify: diagnose

release-controls:
	$(PYENV) python -m evaluation.build_release_controls

verify-release:
	$(PYENV) python -m evaluation.change_authority verify

seal-audit:
	$(PYENV) python -m evaluation.seal_audit

# Atlas Next: single qualified mathematical profile, not retired AI FULL tests.
c116-higher-order-heat-hierarchy:
	$(PYENV) python -m evaluation.law_space_blind_recovery_experiment --c116-higher-order-heat-hierarchy

c117-unbounded-stokes-hierarchy:
	$(PYENV) python -m evaluation.law_space_blind_recovery_experiment --c117-unbounded-stokes-hierarchy

c118-expanded-3d-hierarchy:
	$(PYENV) python -m evaluation.law_space_blind_recovery_experiment --c118-expanded-3d-hierarchy

# C124: native C103 signed/phase/Lie derived-axis birth; uniform P L1 only.
c124-phase-axis-birth:
	$(PYENV) python -m evaluation.law_space_blind_recovery_experiment --c124-phase-axis-birth

# C122: actual C103 trajectories plus uniform sublinear full-defect budget.
c122-defect-concentration:
	$(PYENV) python -m evaluation.law_space_blind_recovery_experiment --c122-defect-concentration

# C121: existing H1/C60 early-to-late bridge and generic energy-conserving no-go.
c121-two-sided-window:
	$(PYENV) python -m evaluation.law_space_blind_recovery_experiment --c121-two-sided-window

# C120: existing C60 signed critical gate, optimized cutoff-uniform eventual shutdown.
c120-critical-relaxation:
	$(PYENV) python -m evaluation.law_space_blind_recovery_experiment --c120-critical-relaxation

# Any specified finite degree; 6 gives the complete full-3D T7 polynomial.
c119-full-3d-hierarchy:
	$(PYENV) python -m evaluation.law_space_blind_recovery_experiment --c119-full-3d-hierarchy --c119-max-order 6

# Native Math-Only exact Lie-kernel theorem (degree-4 jerk / parameter ideal).
cubic-first-integral:
	$(PYENV) pytest -q -p no:cacheprovider tests/test_cubic_jerk_exact_integrals.py

math-only:
	$(PYENV) pytest -q -p no:cacheprovider tests/test_universal_scientific_portfolio.py tests/test_turbulence_dns_closure_experiment.py -k "math_only_mcp or math_only_read_only_audit or math_only_grounded_external_world_action or math_only_active_observational_classes or atlas_next or atlas_experimental_outbox or atlas_scientific_world_report or multiaxis_genesis or pipeline_null_replays_full_pi or world_signer_rejects_rehashed or math_only_sealed_discoveries_live or math_only_inverse_known_polynomial or math_only_mcp_nse_public_budget or c105_blind_partial_observation_birth_and_cross_domain_freeze or math_only_complete_sealed_frontier_epoch_archive_coverage_and_cold_replay or c106_native_signed_flux_holdout_and_frozen_transfer or c107_native_signed_graph_compensation_and_viscous_cycle_reveal or c108_native_signed_heat_cycle_memory_and_negative_quartic or c109_native_P19_causal_dual_research_without_new_solver or c110_native_parity_quintic_source_without_new_solver or c111_native_exact_quintic_nonclosure_without_new_solver or c112_native_two_rate_signed_quintic_without_new_solver or c113_native_composite_mediator_summability_without_new_solver or c114_sealed_obligation_executes_existing_c69_organ_and_preserves_memory or c114_math_only_release_builder_import_and_closed_world or c115_all_f22_junctions_route_to_existing_typed_projection_owner or c115_one_junction_commits_only_unpromoted_external_research_experience or c116_real_C69_higher_order_formal_chain_and_no_go or c117_all_order_exact_lie_stokes_native_3d_invariant_sector_and_generic or c118_cross_domain_3d_nse_exact_prefix_and_generic_tail_boundary or c119_full_36d_leray_unbounded_order_signed_sextic_and_septic or c120_cutoff_uniform_eventual_phase_gate_is_native_c60_and_G17_remains_open or c121_two_sided_critical_budget_and_energy_conserving_no_go or c122_full_defect_concentration_native_c103_audit or c123_signed_active_excursions_preserve_full_Q_and_order_unbounded or c124_native_phase_enstrophy_axis_birth_and_conditional_budget or c125_signed_viscous_resonance_actual_nse_sharpness_and_weighted_budget"
	$(PYENV) pytest -q -p no:cacheprovider tests/test_turbulence_dns_closure_experiment.py -k "c98"
	$(PYENV) pytest -q -p no:cacheprovider tests/test_turbulence_dns_closure_experiment.py -k "c99"
	$(PYENV) pytest -q -p no:cacheprovider tests/test_turbulence_dns_closure_experiment.py -k "c100 or c101 or c102 or c103"
	$(PYENV) pytest -q -p no:cacheprovider tests/test_function_language_birth.py -k "universal_observation_cycle_is_typed_frozen_and_revisable_without_future_target or universal_event_relations_compute_outside_neural_weights_and_transfer or f21_revised_failure_executes_train_only_representation_birth_and_cold_math or continual_research_preserves_full_incumbent_after_success"
	$(PYENV) pytest -q -p no:cacheprovider tests/test_source_capability_observational_archive.py -k "resident_observational_gap_reuses_existing_blind_archive_protocol or observation_only_gap_autoroutes_through_existing_adaptive_research or explicit_observational_archive_forbids_arbitrary_intervention or resident_gap_forward_probe_requires_intervention_capability"
	$(PYENV) python -m evaluation.seal_audit

# Strict audit: no bytecode, reports or mutable state may be created in the sealed tree.
audit-read-only:
	PYTHONDONTWRITEBYTECODE=1 $(PYENV) python -m evaluation.read_only_audit

clean:
	$(PYENV) python -m evaluation.release_files


pde-noisy-representation:
	PYTHONPATH=. python evaluation/pde_operator_noisy_observations_experiment.py --root . --output reports/PDE_OPERATOR_NOISY_OBSERVATIONS_CURRENT.json
