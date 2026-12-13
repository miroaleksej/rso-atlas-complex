"""Atlas scientific organism: organ layout and unified public import paths.

The public ``source.lawspace.*`` and root bridge modules resolve to their canonical organs.
No algorithms are duplicated by this adapter; imports resolve to one module object.
"""
from __future__ import annotations
import importlib
import importlib.abc
import importlib.util
import sys
from pathlib import Path

_LEGACY_TO_ORGAN = {'source.lawspace.adaptive_axis': 'source.organs.mathematics.adaptive_axis',
 'source.lawspace.aeronautics': 'source.organs.adapters.aeronautics',
 'source.lawspace.algebraic_experiment': 'source.organs.mathematics.algebraic_experiment',
 'source.lawspace.api': 'source.organs.orchestration.api',
 'source.lawspace.atomic_dirac_evaluator': 'source.organs.adapters.atomic_dirac_evaluator',
 'source.lawspace.atomic_frontier': 'source.organs.adapters.atomic_frontier',
 'source.lawspace.atomic_scf_evaluator': 'source.organs.adapters.atomic_scf_evaluator',
 'source.lawspace.axis_modeling': 'source.organs.mathematics.axis_modeling',
 'source.lawspace.black_hole': 'source.organs.adapters.black_hole',
 'source.lawspace.candidates': 'source.organs.research.candidates',
 'source.lawspace.canonical_law_transaction': 'source.organs.mathematics.canonical_law_transaction',
 'source.lawspace.catalog': 'source.organs.foundation.catalog',
 'source.lawspace.closed_loop_research': 'source.organs.research.closed_loop_research',
 'source.lawspace.cognitive_core': 'source.ai.cognitive_core',
 'source.lawspace.cognitive_genesis': 'source.ai.cognitive_genesis',
 'source.lawspace.collective_coordination': 'source.ai.collective_coordination',
 'source.lawspace.constraint_atlas': 'source.organs.foundation.constraint_atlas',
 'source.lawspace.dayabay_full_likelihood': 'source.organs.adapters.dayabay_full_likelihood',
 'source.lawspace.developmental_open_endedness': 'source.ai.developmental_open_endedness',
 'source.lawspace.dimensional_law_birth': 'source.organs.mathematics.dimensional_law_birth',
 'source.lawspace.discriminating_experiment': 'source.organs.observations.discriminating_experiment',
 'source.lawspace.discriminating_experiment_autopilot': 'source.organs.observations.discriminating_experiment_autopilot',
 'source.lawspace.domain_plugins': 'source.organs.foundation.domain_plugins',
 'source.lawspace.domains': 'source.organs.foundation.domains',
 'source.lawspace.eda_chip_design': 'source.organs.adapters.eda_chip_design',
 'source.lawspace.einstein_dynamics': 'source.organs.adapters.einstein_dynamics',
 'source.lawspace.engineering_model_acceptance': 'source.organs.verification.engineering_model_acceptance',
 'source.lawspace.execution_policy': 'source.organs.foundation.execution_policy',
 'source.lawspace.experiment_execution': 'source.organs.observations.experiment_execution',
 'source.lawspace.experiment_portfolio': 'source.organs.research.experiment_portfolio',
 'source.lawspace.formal_contracts': 'source.organs.foundation.formal_contracts',
 'source.lawspace.generation_transition': 'source.ai.generation_transition',
 'source.lawspace.katrin_spectral_likelihood': 'source.organs.adapters.katrin_spectral_likelihood',
 'source.lawspace.knowledge_evolution': 'source.ai.knowledge_evolution',
 'source.lawspace.law_discovery': 'source.organs.research.law_discovery',
 'source.lawspace.long_horizon_scientific_cycle': 'source.organs.research.long_horizon_scientific_cycle',
 'source.lawspace.mathematical_invention': 'source.organs.mathematics.mathematical_invention',
 'source.lawspace.measurement_adapters': 'source.organs.observations.measurement_adapters',
 'source.lawspace.model_selection': 'source.organs.research.model_selection',
 'source.lawspace.neutrino': 'source.organs.adapters.neutrino',
 'source.lawspace.neutrino_external_constraints': 'source.organs.adapters.neutrino_external_constraints',
 'source.lawspace.neutrino_global_combination': 'source.organs.adapters.neutrino_global_combination',
 'source.lawspace.neutrino_real_data': 'source.organs.adapters.neutrino_real_data',
 'source.lawspace.particle_candidate_dossiers': 'source.organs.adapters.particle_candidate_dossiers',
 'source.lawspace.particle_collider': 'source.organs.adapters.particle_collider',
 'source.lawspace.particle_space': 'source.organs.adapters.particle_space',
 'source.lawspace.periodic_reconstruction': 'source.organs.mathematics.periodic_reconstruction',
 'source.lawspace.pharmaceutical': 'source.organs.adapters.pharmaceutical',
 'source.lawspace.pharmaceutical_problem_atlas': 'source.organs.adapters.pharmaceutical_problem_atlas',
 'source.lawspace.pi_genesis_bridge': 'source.organs.mathematics.pi_genesis_bridge',
 'source.lawspace.promotion_confirmation': 'source.organs.verification.promotion_confirmation',
 'source.lawspace.prospective_external_validation': 'source.organs.observations.prospective_external_validation',
 'source.lawspace.quantum_vacuum': 'source.organs.adapters.quantum_vacuum',
 'source.lawspace.query_research': 'source.organs.research.query_research',
 'source.lawspace.reflexive_architecture': 'source.ai.reflexive_architecture',
 'source.lawspace.research_cycle': 'source.organs.research.research_cycle',
 'source.lawspace.research_progression_gates': 'source.organs.research.research_progression_gates',
 'source.lawspace.research_triage': 'source.organs.research.research_triage',
 'source.lawspace.resident_cognitive': 'source.ai.resident_cognitive',
 'source.lawspace.resource_theory': 'source.organs.foundation.resource_theory',
 'source.lawspace.runtime': 'source.organs.foundation.runtime',
 'source.lawspace.schema': 'source.organs.foundation.schema',
 'source.lawspace.science_atlas_core': 'source.organs.foundation.science_atlas_core',
 'source.lawspace.scientific_axis_space': 'source.organs.mathematics.scientific_axis_space',
 'source.lawspace.scientific_data_ingestion': 'source.organs.observations.scientific_data_ingestion',
 'source.lawspace.scientific_exploitation': 'source.organs.research.scientific_exploitation',
 'source.lawspace.scientific_promotion': 'source.organs.verification.scientific_promotion',
 'source.lawspace.scientific_rules': 'source.organs.foundation.scientific_rules',
 'source.lawspace.scientific_verification': 'source.organs.verification.scientific_verification',
 'source.lawspace.source_capabilities': 'source.organs.observations.source_capabilities',
 'source.lawspace.superk_atmospheric_likelihood': 'source.organs.adapters.superk_atmospheric_likelihood',
 'source.lawspace.superk_solar_likelihood': 'source.organs.adapters.superk_solar_likelihood',
 'source.lawspace.t2k_published_likelihood': 'source.organs.adapters.t2k_published_likelihood',
 'source.lawspace.tensor_geometry': 'source.organs.foundation.tensor_geometry',
 'source.lawspace.theory_compiler': 'source.organs.foundation.theory_compiler',
 'source.lawspace.u5_attempt_scheduler': 'source.organs.research.u5_attempt_scheduler',
 'source.multidomain_qg_bridge': 'source.organs.orchestration.multidomain_qg_bridge',
 'source.phi_compiler_owner': 'source.organs.orchestration.phi_compiler_owner',
 'source.qpdtr_bridge': 'source.organs.orchestration.qpdtr_bridge'}

class _AtlasLegacyLoader(importlib.abc.Loader):
    def __init__(self, destination: str):
        self.destination = destination

    def create_module(self, spec):
        module = importlib.import_module(self.destination)
        sys.modules[spec.name] = module
        return module

    def exec_module(self, module):
        return None

class _AtlasLegacyFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        canonical = _LEGACY_TO_ORGAN.get(fullname)
        if canonical is None:
            return None
        return importlib.util.spec_from_loader(fullname, _AtlasLegacyLoader(canonical))

if not any(isinstance(x, _AtlasLegacyFinder) for x in sys.meta_path):
    sys.meta_path.insert(0, _AtlasLegacyFinder())

def canonical_source_module(name: str) -> str:
    """Return the unique physical organ for an historical import path."""
    return _LEGACY_TO_ORGAN.get(name, name)

def canonical_source_file(name: str) -> Path:
    """Locate the authoritative implementation, including legacy modules."""
    canonical = canonical_source_module(name)
    return Path(__file__).resolve().parent.parent / (canonical.replace('.', '/') + '.py')
