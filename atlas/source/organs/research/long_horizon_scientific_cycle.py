"""Long-horizon blind scientific cycle over the existing Phi owners.

This module does not implement another scientific solver. It orchestrates the
already-authoritative discriminating-experiment, theory-runtime, world-
attestation and ontology/lifecycle owners under a persistent, digest-bound
research session. Hidden-world truth is deliberately absent from the public
solver API. Post-freeze observations may demote frozen theories; observations
outside the frozen prediction set require representation expansion rather than
nearest-theory guessing.
"""
from __future__ import annotations

import json
import math
import os
import fcntl
import tempfile
from pathlib import Path
from typing import Any, Mapping, Sequence

from source.organs.observations.discriminating_experiment import AutomaticDiscriminatingExperimentKernel
from source.ai.knowledge_evolution import KnowledgeEvolutionKernel
from source.organs.foundation.schema import digest_payload, canonical_json
from source.organs.foundation.runtime import LawSpaceRuntime

SCHEMA = "phi-long-horizon-blind-scientific-cycle/v1"
KERNEL_OWNER_ID = "PHI-LONG-HORIZON-BLIND-SCIENTIFIC-CYCLE/1.0.0"
SESSION_OWNER_ID = "LONG-HORIZON-SCIENTIFIC-SESSION-LEDGER/1.0.0"
REVISION_OWNER_ID = "POSTFREEZE-THEORY-REVISION/1.0.0"
RELEASE = "10.7.0"


def _with_digest(payload: dict[str, Any]) -> dict[str, Any]:
    payload["digest"] = digest_payload(payload)
    return payload


def _state_digest(state: Mapping[str, Any]) -> str:
    return digest_payload({k: v for k, v in state.items() if k != "state_digest"})


class LongHorizonSessionLedgerOwner:
    owner_id = SESSION_OWNER_ID

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def empty(self) -> dict[str, Any]:
        state = {
            "schema": "phi-long-horizon-session-state/v1",
            "owner_id": self.owner_id,
            "release": RELEASE,
            "heartbeat_count": 0,
            "epoch_count": 0,
            "completed_epoch_count": 0,
            "representation_expansion_count": 0,
            "theory_demotions": {},
            "identified_theories": [],
            "measurement_receipts": [],
            "candidate_world_receipts": [],
            "transitions": [],
        }
        state["state_digest"] = _state_digest(state)
        return state

    def load(self) -> dict[str, Any]:
        if not self.path.exists():
            return self.empty()
        state = json.loads(self.path.read_text(encoding="utf-8"))
        if state.get("state_digest") != _state_digest(state):
            raise ValueError("long-horizon state digest mismatch")
        for report in state.get("candidate_world_receipts", ()):
            raw = {k: v for k, v in report.items() if k != "digest"}
            if report.get("digest") != digest_payload(raw):
                raise ValueError("long-horizon world report checksum mismatch")
        return state

    def commit(self, state: Mapping[str, Any]) -> Mapping[str, Any]:
        """Atomic append-only producer outbox with optimistic concurrency.

        Reports are durable after this call. Atlas' research portfolio consumes
        them idempotently; the session store never promotes a scientific claim.
        """
        payload = dict(state)
        expected = payload.pop("state_digest", None)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        lock_path = self.path.with_name(self.path.name + ".lock")
        with lock_path.open("a+b") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                previous = self.load()
                if previous["state_digest"] != expected:
                    raise ValueError("STALE_LONG_HORIZON_STATE_EXPECTED_DIGEST")
                for field in ("candidate_world_receipts", "measurement_receipts", "transitions"):
                    before = list(previous.get(field, ()))
                    after = list(payload.get(field, ()))
                    if after[:len(before)] != before:
                        raise ValueError("append-only experimental outbox history cannot be rewritten: " + field)
                for report in payload.get("candidate_world_receipts", ()):
                    raw = {k: v for k, v in report.items() if k != "digest"}
                    if report.get("digest") != digest_payload(raw):
                        raise ValueError("long-horizon world report checksum mismatch")
                payload["state_digest"] = _state_digest(payload)
                fd, filename = tempfile.mkstemp(prefix=self.path.name + ".", suffix=".tmp", dir=self.path.parent)
                try:
                    with os.fdopen(fd, "w", encoding="utf-8") as stream:
                        stream.write(canonical_json(payload) + "\n")
                        stream.flush()
                        os.fsync(stream.fileno())
                    os.replace(filename, self.path)
                    dirfd = os.open(self.path.parent, os.O_RDONLY)
                    try:
                        os.fsync(dirfd)
                    finally:
                        os.close(dirfd)
                finally:
                    if os.path.exists(filename):
                        os.unlink(filename)
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
        return _with_digest({
            "owner_id": self.owner_id,
            "status": "LONG_HORIZON_SESSION_COMMITTED",
            "heartbeat_count": payload["heartbeat_count"],
            "epoch_count": payload["epoch_count"],
            "completed_epoch_count": payload["completed_epoch_count"],
            "state_digest": payload["state_digest"],
            "unconsumed_source_reports_are_world_attestations": False,
        })


class PostfreezeTheoryRevisionOwner:
    owner_id = REVISION_OWNER_ID

    def revise(
        self,
        *,
        epoch_freeze: Mapping[str, Any],
        measurement: Mapping[str, Any],
        active_theory_ids: Sequence[str],
    ) -> Mapping[str, Any]:
        selection = epoch_freeze.get("selection", {})
        selected = selection.get("selected_experiment") if isinstance(selection, Mapping) else None
        if not isinstance(selected, Mapping):
            return _with_digest({
                "schema": SCHEMA, "owner_id": self.owner_id,
                "status": "THEORY_REVISION_BLOCKED_NO_SELECTED_EXPERIMENT",
                "surviving_theory_ids": list(active_theory_ids),
            })
        if measurement.get("experiment_id") != selected.get("experiment_id"):
            return _with_digest({
                "schema": SCHEMA, "owner_id": self.owner_id,
                "status": "THEORY_REVISION_BLOCKED_PROTOCOL_MISMATCH",
                "surviving_theory_ids": list(active_theory_ids),
            })
        freeze_digest = epoch_freeze.get("frontier", {}).get("freeze_digest")
        if measurement.get("frontier_freeze_digest") != freeze_digest:
            return _with_digest({
                "schema": SCHEMA, "owner_id": self.owner_id,
                "status": "THEORY_REVISION_BLOCKED_FREEZE_DIGEST_MISMATCH",
                "surviving_theory_ids": list(active_theory_ids),
            })
        observation = str(measurement.get("observation", ""))
        predictions = [str(selected.get("candidate_final_observation", ""))] + [str(x) for x in selected.get("baseline_final_observations", ())]
        theory_ids = list(active_theory_ids)
        if len(predictions) != len(theory_ids):
            return _with_digest({
                "schema": SCHEMA, "owner_id": self.owner_id,
                "status": "THEORY_REVISION_BLOCKED_THEORY_PREDICTION_CARDINALITY_MISMATCH",
                "surviving_theory_ids": theory_ids,
            })
        survivors = [tid for tid, pred in zip(theory_ids, predictions) if pred == observation]
        demoted = [tid for tid in theory_ids if tid not in survivors]
        if not survivors:
            status = "REPRESENTATION_EXPANSION_REQUIRED"
        elif len(survivors) == 1:
            status = "THEORY_IDENTIFIED_POSTFREEZE"
        else:
            status = "THEORY_SET_REDUCED_POSTFREEZE"
        return _with_digest({
            "schema": SCHEMA,
            "owner_id": self.owner_id,
            "status": status,
            "experiment_id": selected.get("experiment_id"),
            "observation": observation,
            "surviving_theory_ids": survivors,
            "demoted_theory_ids": demoted,
            "representation_expansion_required": status == "REPRESENTATION_EXPANSION_REQUIRED",
            "claim_boundary": {
                "nearest_theory_guessing_allowed": False,
                "single_synthetic_measurement_is_world_confirmation": False,
                "theory_world_novelty_established": False,
            },
        })




class HierarchicalObservationalExperimentOwner:
    """Select a frozen discriminating experiment for a compiled hierarchical theory.

    Experiment models are frozen with the theory and contain explanation-specific
    predicted outcomes.  Selection uses only those predictions, declared costs and
    optional feasibility metadata; post-freeze measurements are never inspected.
    """
    owner_id = "HIERARCHICAL-OBSERVATIONAL-EXPERIMENT/1.0.0"

    def freeze_execution_protocol(self, contract, *, source_adapter, measurement_adapter):
        from source.organs.observations.experiment_execution import freeze_protocol
        return freeze_protocol(contract, source_adapter=source_adapter,
                               measurement_adapter=measurement_adapter, owner_id=self.owner_id)

    @staticmethod
    def _pair_divergence(a: Mapping[str, Any], b: Mapping[str, Any]) -> float:
        ka, kb = str(a.get("kind", "categorical")), str(b.get("kind", "categorical"))
        if ka == kb == "categorical":
            return 0.0 if str(a.get("value")) == str(b.get("value")) else 1.0
        if ka == kb == "interval":
            alo, ahi = float(a["lo"]), float(a["hi"]); blo, bhi = float(b["lo"]), float(b["hi"])
            union = max(ahi, bhi) - min(alo, blo)
            overlap = max(0.0, min(ahi, bhi) - max(alo, blo))
            return 0.0 if union <= 0 else max(0.0, min(1.0, 1.0 - overlap / union))
        if ka == kb == "gaussian":
            ma, sa = float(a["mean"]), max(float(a.get("sigma", 1.0)), 1e-12)
            mb, sb = float(b["mean"]), max(float(b.get("sigma", 1.0)), 1e-12)
            z = abs(ma-mb) / ((sa*sa+sb*sb) ** 0.5)
            return min(1.0, z / 3.0)
        return 0.0

    def contract(self) -> Mapping[str, Any]:
        return {
            "owner_id": self.owner_id,
            "input": "COMPILED_HIERARCHICAL_THEORY_WITH_FROZEN_EXPERIMENTAL_MODELS",
            "selection": "MAXIMIZE_MIN_PAIRWISE_DIVERGENCE_THEN_MEAN_DIVERGENCE_PER_COST",
            "measurement_visible_during_selection": False,
            "heldout_refit_allowed": False,
            "no_experiment_model": "BLOCKED_NEEDS_EXPERIMENTAL_MODELS",
        }

    def freeze(self, *, theory: Mapping[str, Any], cost_budget: float) -> Mapping[str, Any]:
        if theory.get("digest") != digest_payload({k: v for k, v in theory.items() if k != "digest"}):
            raise ValueError("theory digest mismatch")
        if not math.isfinite(float(cost_budget)) or float(cost_budget) <= 0:
            raise ValueError("cost budget must be finite and positive")
        if theory.get("schema") != "phi-hierarchical-observational-theory/v1" or not str(theory.get("status", "")).startswith("HIERARCHICAL_THEORY_"):
            return _with_digest({"schema": SCHEMA, "owner_id": self.owner_id, "status": "OBSERVATIONAL_EXPERIMENT_BLOCKED_UNQUALIFIED_THEORY"})
        explanation_ids = [str(x.get("id")) for x in theory.get("competing_explanations", ()) if str(x.get("id", "")).strip()]
        models = [dict(x) for x in theory.get("experimental_models", ())]
        if len(set(explanation_ids)) != len(explanation_ids):
            raise ValueError("duplicate explanation ids")
        if len(explanation_ids) < 2 or not models:
            return _with_digest({"schema": SCHEMA, "owner_id": self.owner_id, "status": "BLOCKED_NEEDS_EXPERIMENTAL_MODELS", "explanation_ids": explanation_ids})
        rows=[]
        experiment_ids = set()
        for model in models:
            preds=dict(model.get("predictions", {})); cost=float(model.get("cost", 1.0)); feasible=bool(model.get("feasible", True))
            eid = str(model.get("experiment_id", "")).strip()
            if not eid or eid in experiment_ids or not str(model.get("observable", "")).strip():
                raise ValueError("unique experiment id and observable required")
            experiment_ids.add(eid)
            if set(preds) != set(explanation_ids):
                return _with_digest({"schema": SCHEMA, "owner_id": self.owner_id,
                    "status": "BLOCKED_INCOMPLETE_EXPERIMENT_PREDICTIONS",
                    "experiment_id": eid,
                    "missing_explanation_ids": sorted(set(explanation_ids) - set(preds)),
                    "unknown_explanation_ids": sorted(set(preds) - set(explanation_ids)),
                    "selected_experiment": None})
            if not math.isfinite(cost) or cost <= 0:
                raise ValueError("positive finite cost required")
            for pred in preds.values():
                kind = pred.get("kind", "categorical")
                if kind == "categorical":
                    if pred.get("value") is None:
                        raise ValueError("categorical prediction requires value")
                elif kind == "interval":
                    lo, hi = float(pred["lo"]), float(pred["hi"])
                    if not (math.isfinite(lo) and math.isfinite(hi) and lo <= hi):
                        raise ValueError("invalid prediction interval")
                elif kind == "gaussian":
                    if not math.isfinite(float(pred["mean"])) or not math.isfinite(float(pred.get("sigma", 1))) or float(pred.get("sigma", 1)) <= 0:
                        raise ValueError("invalid gaussian prediction")
                else:
                    raise ValueError("unsupported prediction kind")
            pair=[]
            for i,a in enumerate(explanation_ids):
                for b in explanation_ids[i+1:]:
                    if a in preds and b in preds:
                        pair.append(self._pair_divergence(dict(preds[a]), dict(preds[b])))
            min_div=min(pair) if pair else 0.0; mean_div=sum(pair)/len(pair) if pair else 0.0
            core={
                "experiment_id":str(model.get("experiment_id", "")), "observable":str(model.get("observable", "")),
                "cost":cost, "feasible":feasible, "predictions":preds,
                "min_pairwise_divergence":min_div, "mean_pairwise_divergence":mean_div,
                "fully_distinguishes_all_explanations": bool(pair) and min_div>0.0,
                "utility": (min_div + 0.25*mean_div) / max(cost, 1e-12) if feasible and cost<=float(cost_budget) else -1.0,
            }
            rows.append(core)
        admissible=[r for r in rows if r["feasible"] and r["cost"]<=float(cost_budget) and r["mean_pairwise_divergence"]>0]
        selected=sorted(admissible, key=lambda r:(-r["utility"], -r["min_pairwise_divergence"], r["cost"], r["experiment_id"]))[0] if admissible else None
        frozen={
            "theory_id":theory.get("theory_id"), "theory_digest":theory.get("digest"), "evidence_digest":theory.get("evidence_digest"),
            "explanation_ids":explanation_ids, "cost_budget":float(cost_budget), "frontier":rows,
            "selection_rule":"MAX_MIN_DIVERGENCE_THEN_MEAN_DIVERGENCE_PER_COST",
            "measurement_inspected_before_selection":False,
            "selected_experiment_id": selected["experiment_id"] if selected else None,
            "compatibility_floor": 0.01,
        }
        freeze_digest=digest_payload(frozen)
        return _with_digest({
            "schema":SCHEMA,"owner_id":self.owner_id,
            "status":"HIERARCHICAL_OBSERVATIONAL_EXPERIMENT_FROZEN" if selected else "NO_DISCRIMINATING_OBSERVATIONAL_EXPERIMENT_WITHIN_BUDGET",
            "freeze_digest":freeze_digest,"frozen":frozen,"selected_experiment":selected,
            "claim_boundary":{"selection_is_world_evidence":False,"measurement_inspected_before_selection":False,"scientific_promotion_allowed":False},
        })


class HierarchicalObservationalTheoryRevisionOwner:
    owner_id = "HIERARCHICAL-OBSERVATIONAL-THEORY-REVISION/1.0.0"

    def evaluate_frozen_predictions(self, contract, measurements):
        from source.organs.observations.experiment_execution import evaluate_frozen_predictions
        return evaluate_frozen_predictions(contract, measurements, owner_id=self.owner_id)

    @staticmethod
    def _likelihood(pred: Mapping[str, Any], measurement: Mapping[str, Any]) -> float:
        kind=str(pred.get("kind", "categorical")); obs=measurement.get("value")
        if kind == "categorical": return 0.99 if str(obs)==str(pred.get("value")) else 0.01
        try: x=float(obs)
        except Exception: return 0.0
        if kind == "interval": return 0.99 if float(pred["lo"]) <= x <= float(pred["hi"]) else 0.01
        if kind == "gaussian":
            import math
            mu=float(pred["mean"]); sigma=max(float(pred.get("sigma",1.0)),1e-12)
            z=(x-mu)/sigma
            return max(1e-12, math.exp(-0.5*z*z))
        return 0.0

    def derive_typed_open_law_fiber(
        self, *, axis_definitions: Sequence[Mapping[str, Any]],
        constraints: Sequence[Mapping[str, Any]],
        candidate_probes: Sequence[Mapping[str, Any]] = (),
        reference_witness: Mapping[str, str] | None = None,
    ) -> Mapping[str, Any]:
        """C13: finite *affine slice* of the open law space, never a closed law catalog.

        Coordinates denote possible mathematical attributes, not asserted physical
        observables. The linear equality constraints are exact; typed inequality
        domains require an explicit feasible witness for a feasibility certificate.
        This extends, rather than replaces, C9's probability-simplex fiber.
        No enumeration of candidate laws occurs. An unmeasured axis may be carried
        forward without a formula or physical attestation.
        """
        import sympy as sp

        axes = [str(item.get('axis_id', '')).strip() for item in axis_definitions]
        kinds = [str(item.get('kind', 'real')).strip() for item in axis_definitions]
        if (not axes or len(set(axes)) != len(axes) or
                any(not name.isidentifier() for name in axes) or
                any(kind not in ('real', 'nonnegative', 'probability') for kind in kinds)):
            raise ValueError('unique typed formal axes required')
        if any(not str(item.get('meaning', '')).strip() for item in axis_definitions):
            raise ValueError('axis meaning must be explicit (may be unknown)')
        if any(str(item.get('origin', '')) not in ('observed', 'proposed', 'inferred')
               for item in axis_definitions):
            raise ValueError('each axis requires observed/proposed/inferred origin')

        def rational(value: Any) -> Any:
            try:
                result = sp.Rational(str(value))
            except (TypeError, ValueError, ZeroDivisionError, ArithmeticError) as exc:
                raise ValueError('exact rational coefficients required') from exc
            if not result.is_Rational or not result.is_finite:
                raise ValueError('exact finite rationals required')
            return result

        def linear_row(raw: Mapping[str, Any]):
            coeff = dict(raw)
            if not coeff or set(coeff) - set(axes):
                raise ValueError('linear form must reference declared axes')
            parsed = [rational(coeff.get(axis, '0')) for axis in axes]
            if all(x == 0 for x in parsed):
                raise ValueError('zero linear form has no discriminating content')
            return parsed

        checked = []
        seen = set()
        for item in constraints:
            cid = str(item.get('constraint_id', '')).strip()
            if not cid or cid in seen:
                raise ValueError('constraints require unique stable identifiers')
            seen.add(cid)
            row = linear_row(item.get('coefficients', {}))
            value = rational(item.get('value'))
            checked.append({'constraint_id':cid,
                            'coefficients':{a:str(c) for a,c in zip(axes,row) if c},
                            'value':str(value)})
        A = sp.Matrix([[rational(row['coefficients'].get(a, '0')) for a in axes]
                       for row in checked]) if checked else sp.zeros(0,len(axes))
        b = sp.Matrix([rational(row['value']) for row in checked]) if checked else sp.zeros(0,1)
        rank = int(A.rank())
        rank_augmented = int(A.row_join(b).rank())
        normalized_axes = [{'axis_id':a,'kind':kind,'origin':str(raw['origin']),
                            'meaning':str(raw['meaning'])}
                           for a,kind,raw in zip(axes,kinds,axis_definitions)]
        base = {'schema':'atlas-typed-open-law-fiber/v1', 'owner_id':self.owner_id,
                'axis_definitions':normalized_axes, 'constraints':checked,
                'rank':rank, 'augmented_rank':rank_augmented,
                'free_dimension':len(axes)-rank if rank==rank_augmented else None,
                'constraint_digest':digest_payload(checked),
                'claim_boundary':{'all_possible_laws_enumerated':False,
                    'globally_complete_law_language_proven':False,
                    'formal_axis_is_physically_real':False,
                    'finite_affine_slice_only':True,
                    'independent_world_attestation':False,
                    'scientific_promotion':False}}
        if rank != rank_augmented:
            return _with_digest({**base,'status':'INCONSISTENT_CONSTRAINTS',
                'particular_solution':None,'nullspace_basis':[],
                'selected_probe':None, 'proposed_unknown_axes':[],
                'feasibility_certificate':False})
        if checked:
            particular, parameters = A.gauss_jordan_solve(b)
            # Set all free parameters to zero; never claim this is the physical law.
            if parameters.rows:
                particular = particular.subs({x:sp.Integer(0) for x in parameters})
        else:
            particular = sp.zeros(len(axes),1)
        basis = A.nullspace()
        if A*particular != b or any(A*v != sp.zeros(A.rows,1) for v in basis):
            raise ArithmeticError('invalid exact inverse-space certificate')
        if reference_witness is not None:
            if set(reference_witness) != set(axes):
                raise ValueError('reference witness must bind all axes')
            witness = sp.Matrix([rational(reference_witness[a]) for a in axes])
            if A*witness != b:
                raise ValueError('reference witness contradicts constraints')
            for x,kind in zip(witness,kinds):
                if (kind=='nonnegative' and x<0) or (kind=='probability' and not 0<=x<=1):
                    raise ValueError('reference witness violates declared axis domain')
            feasibility = True
            anchor = witness
        else:
            feasibility = not any(k!='real' for k in kinds)
            anchor = particular

        probes = []
        if candidate_probes:
            for item in candidate_probes:
                pid = str(item.get('protocol_id','')).strip()
                if not pid or any(p['protocol_id']==pid for p in probes):
                    raise ValueError('unique protocol_id required')
                vec = linear_row(item.get('coefficients', {}))
                probes.append({'protocol_id':pid,'coefficients':
                    {a:str(c) for a,c in zip(axes,vec) if c},
                    'requires_physical_adapter':True})
        else:
            # Deterministic structural proposals; not a laboratory experiment.
            probes = [{'protocol_id':'coordinate:'+a,'coefficients':{a:'1'},
                       'requires_physical_adapter':True}
                      for a in axes]
        for probe in probes:
            vec = sp.Matrix([[rational(probe['coefficients'].get(a,'0')) for a in axes]])
            probe['distinguishes_compatible_laws'] = any((vec*v)[0] != 0 for v in basis)
            probe['rank_after_measurement'] = int(A.col_join(vec).rank())
            probe['anchor_prediction_not_observation'] = str((vec*anchor)[0])
        selected = next((p for p in probes if p['distinguishes_compatible_laws']),None)
        return _with_digest({**base,
            'status':('OPEN_FEASIBILITY_UNATTESTED' if not feasibility else
                      'OPEN_UNKNOWN_LAW_FAMILY' if basis else 'UNIQUE_AFFINE_POINT_WITHIN_CHART'),
            'particular_solution':{a:str(x) for a,x in zip(axes,particular)},
            'nullspace_basis':[{a:str(v) for a,v in zip(axes,vec) if v!=0} for vec in basis],
            'reference_witness':{a:str(v) for a,v in zip(axes,anchor)} if reference_witness is not None else None,
            'feasibility_certificate':feasibility,
            'proposed_unknown_axes':[a for a,k in zip(axes,kinds)
                                    if normalized_axes[axes.index(a)]['origin']=='proposed'],
            'probe_frontier':probes,'selected_probe':selected,
            'mathematical_claim':'EXACT_AFFINE_FIBER_ONLY',
        })

    def derive_operational_extension_fiber(
        self, *, outcomes: Sequence[str], known_protocols: Sequence[Mapping[str, Any]],
        reference_distribution: Mapping[str, str],
        candidate_probes: Sequence[Mapping[str, Any]] = (),
    ) -> Mapping[str, Any]:
        """Exact transition from known coarse predictions to unresolved law coordinates.

        Given a grounded finite joint outcome alphabet, rational marginals and a
        feasible *reference witness*, derive the affine fiber and an exact
        nonnegative line through that witness. With a one-dimensional nullspace
        these endpoints exhaust the compatible joint laws. In higher dimensions
        this is one certified nontrivial slice, never a claim of global bounds.
        The witness is mathematical feasibility evidence, NOT a measured joint law.
        A new probe is proposed and frozen without reading its outcome.
        """
        import sympy as sp
        names = list(map(str, outcomes))
        if not (len(names)>=2 and len(set(names)) == len(names)):
            raise ValueError("at least two unique joint outcome identifiers required")
        if not known_protocols:
            raise ValueError("at least one grounded coarse protocol required")
        if set(reference_distribution) != set(names):
            raise ValueError("complete reference witness on the joint alphabet required")
        def rational(raw):
            try:
                value = sp.Rational(str(raw))
            except (TypeError, ValueError, ZeroDivisionError) as exc:
                raise ValueError("finite exact rational evidence required") from exc
            if not value.is_Rational or not value.is_finite:
                raise ValueError("finite exact rational evidence required")
            return value
        A = [[sp.Integer(1)] * len(names)]
        b = [sp.Integer(1)]
        protocols = []
        seen = set()
        for item in known_protocols:
            pid = str(item.get("protocol_id", "")).strip()
            labels = list(map(str, item.get("event_outcomes", ())))
            if not pid or pid in seen or not labels or len(set(labels)) != len(labels) or not set(labels) <= set(names):
                raise ValueError("distinct protocols with typed measurable event outcomes required")
            seen.add(pid)
            probability = rational(item["probability"])
            if not 0 <= probability <= 1:
                raise ValueError("event probability must lie in [0,1]")
            A.append([int(n in labels) for n in names]); b.append(probability)
            protocols.append({"protocol_id":pid,"event_outcomes":labels,"probability":str(probability)})
        matrix = sp.Matrix(A)
        target = sp.Matrix(b)
        base = sp.Matrix([rational(reference_distribution[n]) for n in names])
        if any(v < 0 for v in base) or matrix * base != target:
            raise ValueError("reference witness does not satisfy exact measured marginals and normalization")
        nullspace = matrix.nullspace()
        canonical_basis = []
        for vec in nullspace:
            first = next(v for v in vec if v != 0)
            v = sp.simplify(vec / first)
            canonical_basis.append(v)
        output = {
            "schema":"atlas-operational-law-extension-fiber/v1",
            "owner_id":self.owner_id,"joint_outcomes":names,
            "known_protocols":protocols,
            "known_constraint_rank":int(matrix.rank()),
            "unobserved_fiber_dimension":len(nullspace),
            "reference_witness":{n:str(v) for n,v in zip(names,base)},
            "free_directions":[{n:str(v) for n,v in zip(names,vec)} for vec in canonical_basis],
            "claim_boundary":{"physical_law_discovered":False,"joint_measurement_already_observed":False,
                "physical_joint_measurability_is_an_explicit_premise":True,
                "global_identifiability_established":False},
        }
        if not canonical_basis:
            output.update(status="UNIQUE_EXTENSION_IN_SUPPLIED_FINITE_CHART",
                          proposed_discriminating_experiment=None)
            return _with_digest(output)
        # The first feasible direction is selected algebraically, not by scanning
        # a catalogue of candidate laws or using held-out measurements.
        feasible = None
        for v in canonical_basis:
            lower = max((-base[i]/v[i] for i in range(len(names)) if v[i] > 0), default=-sp.oo)
            upper = min((-base[i]/v[i] for i in range(len(names)) if v[i] < 0), default=sp.oo)
            if lower < upper and lower.is_finite and upper.is_finite:
                feasible = (v,lower,upper)
                break
        if feasible is None:
            output.update(status="DEGENERATE_BOUNDARY_FIBER_UNRESOLVED",
                          proposed_discriminating_experiment=None)
            return _with_digest(output)
        v, lower, upper = feasible
        endpoints = [base + v*lower, base + v*upper]
        for endpoint in endpoints:
            if any(q < 0 for q in endpoint) or matrix*endpoint != target:
                raise ArithmeticError("exact extension witness verification failed")
        probes = list(candidate_probes)
        if not probes:
            probes = [{"probe_id":"joint:"+n,"event_outcomes":[n]} for n in names]
        candidates = []
        for probe in probes:
            name=str(probe.get("probe_id", "")).strip()
            labels=list(map(str, probe.get("event_outcomes", ())))
            if not name or not labels or len(set(labels)) != len(labels) or not set(labels) <= set(names):
                raise ValueError("candidate probe requires typed joint event")
            a,bp=[sum(endpoint[names.index(label)] for label in labels) for endpoint in endpoints]
            candidates.append((abs(a-bp),name,labels,a,bp))
        delta,name,labels,pmin,pmax=sorted(candidates, key=lambda item:(-item[0],item[1]))[0]
        output.update(
            status="NONUNIQUE_COMPATIBLE_LAW_EXTENSIONS",
            certified_slice_is_entire_fiber=(len(nullspace)==1),
            exact_parameter_interval=[str(lower),str(upper)],
            distinct_extension_witnesses=[{n:str(q) for n,q in zip(names,point)} for point in endpoints],
            proposed_discriminating_experiment={
                "probe_id":name,"joint_event":labels,
                "endpoint_predictions":[str(pmin),str(pmax)],
                "prediction_gap":str(delta),
                "measurement_status":"NOT_OBSERVED_FROZEN_RESEARCH_PROPOSAL",
            } if delta else None,
        )
        if delta==0: output["status"]="NONUNIQUE_BUT_CANDIDATE_PROBES_DO_NOT_SEPARATE"
        return _with_digest(output)

    def assess_operational_geometry(
        self, *, experiments: Sequence[Mapping[str, Any]],
        hypothesis_ids: Sequence[str],
    ) -> Mapping[str, Any]:
        """Operational Hellinger geometry on a FROZEN finite protocol family.

        Two descriptions are identified only when their observable probability
        distributions agree for every supplied experiment. No unique universal
        law-space geometry is asserted, and no samples are read here.
        """
        import math
        ids = [str(x) for x in hypothesis_ids]
        if len(ids) < 2 or len(set(ids)) != len(ids) or not experiments:
            raise ValueError("unique model ids and nonempty measurement protocol family required")
        distances = {a: {b: 0.0 for b in ids} for a in ids}
        weight_total = 0.0
        for experiment in experiments:
            weight = float(experiment.get("weight", 1.0))
            if not math.isfinite(weight) or weight <= 0:
                raise ValueError("positive finite protocol weight required")
            predictions = dict(experiment.get("predictions") or {})
            if set(predictions) != set(ids):
                raise ValueError("all frozen models must predict every protocol")
            kinds = {str(predictions[x].get("kind")) for x in ids}
            if len(kinds) != 1 or next(iter(kinds)) not in {"categorical", "gaussian"}:
                raise ValueError("compatible categorical or Gaussian distributions required")
            kind = next(iter(kinds))
            pmfs = {}
            if kind == "categorical":
                categories = list(experiment.get("outcomes") or ())
                if len(categories) < 2 or len(categories) != len(set(categories)):
                    raise ValueError("categorical protocol requires a fixed outcome alphabet")
                for hid in ids:
                    pred = predictions[hid]
                    label = pred.get("value"); error = float(pred.get("error_probability", -1))
                    if label not in categories or not math.isfinite(error) or not 0 < error < 1:
                        raise ValueError("invalid categorical noise law")
                    pmfs[hid] = [(1 - error) if c == label else error / (len(categories) - 1) for c in categories]
            else:
                for hid in ids:
                    p = predictions[hid]
                    mu, sigma = float(p["mean"]), float(p["sigma"])
                    if not math.isfinite(mu) or not math.isfinite(sigma) or sigma <= 0:
                        raise ValueError("invalid Gaussian noise law")
            for i, a in enumerate(ids):
                for b in ids[i + 1:]:
                    if kind == "categorical":
                        affinity = sum(math.sqrt(x*y) for x, y in zip(pmfs[a], pmfs[b]))
                    else:
                        pa, pb = predictions[a], predictions[b]
                        ma, mb = float(pa["mean"]), float(pb["mean"])
                        sa, sb = float(pa["sigma"]), float(pb["sigma"])
                        variance_sum = sa*sa + sb*sb
                        affinity = math.sqrt(2*sa*sb / variance_sum) * math.exp(-(ma-mb)**2 / (4*variance_sum))
                    hd = math.sqrt(max(0.0, 1 - min(1.0, affinity)))
                    distances[a][b] += weight * hd
                    distances[b][a] += weight * hd
            weight_total += weight
        for a in ids:
            for b in ids:
                distances[a][b] /= weight_total
        return _with_digest({
            "schema": "phi-operational-law-geometry/v1",
            "status": "FINITE_PROTOCOL_OPERATIONAL_PSEUDOMETRIC_COMPUTED",
            "hypothesis_ids": ids,
            "experiment_count": len(experiments),
            "protocol_family_digest": digest_payload(list(experiments)),
            "distance_matrix": distances,
            "metric_on_operational_equivalence_classes": True,
            "claim_boundary": {
                "physical_outcome_distributions_verified": False,
                "all_physically_possible_protocols_enumerated": False,
                "unique_fundamental_geometry_claimed": False,
                "new_law_proven": False,
            },
        })

    def diagnose_gaussian_noise(
        self, *, frozen_predictions: Sequence[Mapping[str, float]],
        heldout_observations: Sequence[float], observation_source_digest: str,
    ) -> Mapping[str, Any]:
        """Holdout residual diagnostics only; no finite test proves true noise law."""
        import math
        pred = list(frozen_predictions); obs = [float(x) for x in heldout_observations]
        if len(pred) != len(obs) or len(obs) < 5 or not observation_source_digest:
            raise ValueError("matched independent holdout predictions and source provenance required")
        z=[]
        for p, x in zip(pred, obs):
            mu, sigma = float(p["mean"]), float(p["sigma"])
            if not all(math.isfinite(v) for v in (mu, sigma, x)) or sigma <= 0:
                raise ValueError("invalid Gaussian holdout prediction")
            z.append((x-mu)/sigma)
        mean = sum(z)/len(z)
        variance = sum((x-mean)**2 for x in z)/len(z)
        lag = (sum((a-mean)*(b-mean) for a,b in zip(z[:-1],z[1:])) / ((len(z)-1)*variance)) if variance>0 else None
        return _with_digest({
            "schema": "phi-gaussian-noise-heldout-diagnostics/v1",
            "status": "NOISE_ASSUMPTION_DIAGNOSTIC_ONLY",
            "source_digest": str(observation_source_digest),
            "count":len(z), "normalized_bias":mean,
            "normalized_second_moment":sum(x*x for x in z)/len(z),
            "normalized_variance":variance,
            "lag_one_residual_correlation":lag,
            "nominal_95_percent_coverage": sum(abs(x)<=1.95996398454005 for x in z)/len(z),
            "claim_boundary":{"Gaussian_noise_proven":False,
                              "independent_world_validation_established":False,
                              "theory_promotion_allowed":False},
        })

    def revise_sequential(self, *, frozen_experiment: Mapping[str, Any],
                          measurement: Mapping[str, Any],
                          prior_state: Mapping[str, Any] | None = None) -> Mapping[str, Any]:
        """Exact finite-model Bayesian update with frozen, specified observation noise.

        Stateless research operation: the caller supplies an immutable prior receipt.
        This is an *inferential* result, not an attested physical measurement.
        No candidate is deleted or automatically promoted.
        """
        frozen = frozen_experiment.get("frozen")
        if (not isinstance(frozen, Mapping) or
            frozen_experiment.get("digest") != digest_payload({k: v for k, v in frozen_experiment.items() if k != "digest"}) or
            frozen_experiment.get("freeze_digest") != digest_payload(frozen)):
            raise ValueError("frozen experiment digest mismatch")
        selected = frozen_experiment.get("selected_experiment")
        if not isinstance(selected, Mapping) or selected not in frozen.get("frontier", ()) or selected.get("experiment_id") != frozen.get("selected_experiment_id"):
            raise ValueError("selected experiment is not bound to frozen frontier")
        if (measurement.get("experiment_id") != selected.get("experiment_id") or
            measurement.get("freeze_digest") != frozen_experiment.get("freeze_digest")):
            raise ValueError("measurement / frozen experiment binding mismatch")
        observation_id = str(measurement.get("observation_id", "")).strip()
        if not observation_id:
            raise ValueError("stable observation_id required for replay protection")
        ids = list(frozen.get("explanation_ids") or ())
        if not ids or len(set(ids)) != len(ids):
            raise ValueError("nonempty unique hypothesis ids required")
        predictions = dict(selected.get("predictions") or {})
        if set(predictions) != set(ids):
            raise ValueError("frozen predictive distribution incomplete")
        if prior_state is None:
            step = 0
            seen = []
            prior = {h: 1.0 / len(ids) for h in ids}
            prior_scores = {h: -math.log(len(ids)) for h in ids}
        else:
            previous = dict(prior_state)
            if previous.get("digest") != digest_payload({k: v for k, v in previous.items() if k != "digest"}):
                raise ValueError("prior receipt digest mismatch")
            if previous.get("schema") != "phi-sequential-noisy-theory-revision/v1" or list(previous.get("hypothesis_ids", ())) != ids:
                raise ValueError("prior belongs to another hypothesis space")
            seen = list(previous.get("observation_ids", ()))
            if len(set(seen)) != len(seen):
                raise ValueError("prior observation history corrupted")
            step = int(previous.get("observation_count", -1))
            if step != len(seen):
                raise ValueError("prior count / observation ids mismatch")
            prior = dict(previous.get("posterior_weights") or {})
            prior_scores = dict(previous.get("log_joint_scores") or {})
            if (set(prior) != set(ids) or set(prior_scores) != set(ids) or
                any(not math.isfinite(float(x)) or float(x) < 0 for x in prior.values()) or
                any(not math.isfinite(float(x)) for x in prior_scores.values()) or
                abs(sum(float(x) for x in prior.values()) - 1.0) > 1e-8):
                raise ValueError("invalid posterior passed as prior")
        if observation_id in seen:
            raise ValueError("duplicate observation_id: replay forbidden")
        observed = measurement.get("value")
        if observed is None:
            raise ValueError("observation value missing")
        kinds = {str(dict(predictions[h]).get("kind", "categorical")) for h in ids}
        if len(kinds) != 1:
            raise ValueError("incompatible noise likelihood families")
        kind = next(iter(kinds))
        logs = {}
        if kind == "gaussian":
            value = float(observed)
            if not math.isfinite(value):
                raise ValueError("nonfinite measured value")
            for h in ids:
                pred = dict(predictions[h]); mu = float(pred["mean"]); sigma = float(pred["sigma"])
                if not (math.isfinite(mu) and math.isfinite(sigma) and sigma > 0):
                    raise ValueError("specified positive finite Gaussian scale required")
                z = (value - mu) / sigma
                logs[h] = -0.5 * z*z - math.log(sigma) - 0.5*math.log(2*math.pi)
                if not math.isfinite(logs[h]):
                    raise ValueError("nonfinite Gaussian log likelihood")
        elif kind == "categorical":
            labels = {str(dict(predictions[h])["value"]) for h in ids}
            if len(labels) < 2:
                raise ValueError("non-discriminating categorical predictions")
            for h in ids:
                pred = dict(predictions[h])
                error = float(pred.get("error_probability", -1))
                if not (math.isfinite(error) and 0 < error < 1):
                    raise ValueError("frozen categorical error_probability in (0,1) required")
                prob = (1-error) if str(observed)==str(pred["value"]) else error / (len(labels)-1)
                logs[h] = math.log(prob)
        else:
            raise ValueError("specified Gaussian or categorical likelihood required")
        scores = {h: float(prior_scores[h]) + logs[h] for h in ids}
        highest = max(scores.values())
        unnormalized = {h: math.exp(scores[h]-highest) for h in ids}
        normalizer = sum(unnormalized.values())
        posterior = {h: unnormalized[h] / normalizer for h in ids}
        return _with_digest({
            "schema": "phi-sequential-noisy-theory-revision/v1",
            "owner_id": self.owner_id,
            "status": "NOISY_POSTFREEZE_EVIDENCE_ACCUMULATED",
            "hypothesis_ids": ids,
            "observation_count": step+1,
            "observation_ids": [*seen, observation_id],
            "experiment_id": selected["experiment_id"],
            "freeze_digest": frozen_experiment["freeze_digest"],
            "measurement_digest": digest_payload(dict(measurement)),
            "prior_receipt_digest": prior_state.get("digest") if prior_state is not None else None,
            "prior_weights": prior,
            "log_likelihoods": logs,
            "log_joint_scores": scores,
            "posterior_weights": posterior,
            "leading_explanation_id": max(ids, key=lambda h: posterior[h]),
            "likelihood_family": kind,
            "full_hypothesis_support_retained": True,
            "claim_boundary": {
                "noise_assumptions_verified_from_world": False,
                "measurement_externally_attested_by_this_owner": False,
                "posterior_implies_physical_truth": False,
                "model_class_complete": False,
                "canonical_law_promoted": False,
            },
        })

    def revise(self, *, frozen_experiment: Mapping[str, Any], measurement: Mapping[str, Any]) -> Mapping[str, Any]:
        frozen = frozen_experiment.get("frozen", {})
        if (frozen_experiment.get("digest") != digest_payload({k: v for k, v in frozen_experiment.items() if k != "digest"})
                or frozen_experiment.get("freeze_digest") != digest_payload(frozen)):
            raise ValueError("frozen experiment digest mismatch")
        selected=frozen_experiment.get("selected_experiment")
        if not isinstance(selected, Mapping):
            return _with_digest({"schema":SCHEMA,"owner_id":self.owner_id,"status":"OBSERVATIONAL_REVISION_BLOCKED_NO_SELECTED_EXPERIMENT"})
        if measurement.get("experiment_id") != selected.get("experiment_id") or measurement.get("freeze_digest") != frozen_experiment.get("freeze_digest"):
            return _with_digest({"schema":SCHEMA,"owner_id":self.owner_id,"status":"OBSERVATIONAL_REVISION_BLOCKED_PROTOCOL_MISMATCH"})
        if selected.get("experiment_id") != frozen.get("selected_experiment_id") or selected not in frozen.get("frontier", ()):
            raise ValueError("selected experiment is not bound to frozen portfolio")
        if measurement.get("value") is None:
            raise ValueError("measurement value required")
        value = measurement["value"]
        if isinstance(value, (int, float)) and not math.isfinite(float(value)):
            raise ValueError("nonfinite measurement")
        preds=dict(selected.get("predictions", {})); ids=list(frozen_experiment.get("frozen",{}).get("explanation_ids",()))
        raw={i:self._likelihood(dict(preds.get(i,{})),measurement) for i in ids}; total=sum(raw.values())
        post={i:(raw[i]/total if total>0 else 0.0) for i in ids}
        ordered=sorted(post.items(), key=lambda kv:(-kv[1],kv[0])); survivors=[i for i,p in ordered if p>=0.05]
        incompatible = max(raw.values(), default=0.0) <= float(frozen["compatibility_floor"])
        if incompatible:
            survivors = []
            post = {i: 0.0 for i in ids}
        elif not survivors:
            survivors = [i for i in ids if raw[i] > float(frozen["compatibility_floor"])]
        if incompatible or not survivors: status="REPRESENTATION_EXPANSION_REQUIRED"
        elif ordered and ordered[0][1]>=0.95: status="HIERARCHICAL_EXPLANATION_IDENTIFIED_POSTFREEZE"
        elif len(survivors)<len(ids): status="HIERARCHICAL_EXPLANATION_SET_REDUCED_POSTFREEZE"
        else: status="HIERARCHICAL_THEORY_EVIDENCE_UPDATED"
        return _with_digest({
            "schema":SCHEMA,"owner_id":self.owner_id,"status":status,"experiment_id":selected.get("experiment_id"),
            "measurement":dict(measurement),"likelihoods":raw,"posterior_weights":post,"surviving_explanation_ids":survivors,
            "leading_explanation_id":ordered[0][0] if ordered and survivors else None,
            "weights_are_calibrated_bayesian_posteriors":False,
            "representation_expansion_required":status=="REPRESENTATION_EXPANSION_REQUIRED",
            "claim_boundary":{"postfreeze_evidence_reused_for_experiment_selection":False,"posterior_is_world_truth":False,"scientific_promotion_allowed":False},
        })

class LongHorizonBlindScientificCycleKernel:
    def execute_frozen_experiment(self, frozen, *, source_adapter, measurement_adapter, state_dir):
        from source.organs.observations.experiment_execution import execute_protocol
        return execute_protocol(self, frozen, source_adapter=source_adapter,
                                measurement_adapter=measurement_adapter, state_dir=state_dir)

    def __init__(self, root: str | Path, *, state_path: str | Path | None = None) -> None:
        self.root = Path(root)
        self.experiments = AutomaticDiscriminatingExperimentKernel(self.root)
        self.knowledge = KnowledgeEvolutionKernel(self.root)
        self.revision = PostfreezeTheoryRevisionOwner()
        self.observational_experiments = HierarchicalObservationalExperimentOwner()
        self.observational_revision = HierarchicalObservationalTheoryRevisionOwner()
        self.ledger = LongHorizonSessionLedgerOwner(state_path or LawSpaceRuntime(self.root).external_state_path("phi_long_horizon_session"))

    def contract(self) -> Mapping[str, Any]:
        return {
            "owner_id": KERNEL_OWNER_ID,
            "schema": SCHEMA,
            "pipeline": "FREEZE_THEORIES->INTERNAL_PHI_EXPERIMENT_SEARCH->POSTFREEZE_MEASUREMENT->THEORY_REVISION->ATTESTATION->REPEAT",
            "owners_reused": {
                "discriminating_experiment": "PHI-AUTOMATIC-DISCRIMINATING-EXPERIMENT/1.0.0",
                "world_attestation": "WORLD-ATTESTATION/1.0.0",
                "session_ledger": SESSION_OWNER_ID,
                "revision": REVISION_OWNER_ID,
                "hierarchical_observational_experiment": self.observational_experiments.owner_id,
                "hierarchical_observational_revision": self.observational_revision.owner_id,
            },
            "blindness": {
                "hidden_truth_parameter_in_solver_api": False,
                "hidden_truth_may_be_selected_after_freeze": True,
                "internet_prefreeze": "FORBIDDEN",
                "observation_outside_frozen_predictions": "REPRESENTATION_EXPANSION_REQUIRED",
            },
            "hierarchical_observational_cycle": {
                "supported": True,
                "pipeline": "COMPILED_HIERARCHICAL_THEORY->FROZEN_EXPERIMENT_PORTFOLIO->POSTFREEZE_EVIDENCE->EXPLANATION_REVISION",
                "measurement_visible_during_selection": False,
                "heldout_refit_allowed": False,
            },
            "universal_experiment_execution": {
                "supported": True,
                "pipeline": "SOURCE_CAPABILITY->FREEZE_EXPERIMENT->FREEZE_SAMPLES->FREEZE_HYPOTHESES_FORMS->ACQUIRE_EVIDENCE->VERIFY_PROVENANCE->MEASUREMENT_ADAPTER->EVALUATE_FROZEN_PREDICTIONS->ADJUDICATE->THEORY_REVISION",
                "source_classes": ["FORWARD_ORACLE", "OBSERVATIONAL_ARCHIVE"],
                "host_bound_adapters_only": True,
                "checkpointed_acquisition": True,
                "heldout_refit_allowed": False,
                "domain_specific_experiment_loop_required": False,
            },
            "long_horizon": {
                "persistent_state": True,
                "append_only_experimental_outbox": True,
                "wrong_theory_demotion": True,
                "repeated_epochs": True,
            },
            "claim_boundary": {
                "synthetic_blind_cycle_is_world_discovery": False,
                "qualification_measurement_is_world_attestation": False,
                "agi_demonstrated": False,
            },
            "roadmap_dependency": {
                "previous": "PHI-AUTOMATIC-DISCRIMINATING-EXPERIMENT/1.0.0",
                "next": "PROSPECTIVE-EXTERNAL-SCIENTIFIC-VALIDATION",
            },
        }


    def freeze_observational_round(self, *, theory: Mapping[str, Any], cost_budget: float) -> Mapping[str, Any]:
        return self.observational_experiments.freeze(theory=theory, cost_budget=cost_budget)

    def absorb_observational_measurement(self, *, frozen_experiment: Mapping[str, Any], measurement: Mapping[str, Any]) -> Mapping[str, Any]:
        return self.observational_revision.revise(frozen_experiment=frozen_experiment, measurement=measurement)

    def freeze_round(
        self,
        *,
        question: str,
        active_theories: Sequence[Mapping[str, Any]],
        cost_budget: float,
    ) -> Mapping[str, Any]:
        theories = [dict(x) for x in active_theories]
        if len(theories) < 2:
            return _with_digest({"schema": SCHEMA, "owner_id": KERNEL_OWNER_ID, "status": "ROUND_FREEZE_BLOCKED_NEEDS_COMPETING_THEORIES"})
        design = self.experiments.design(
            question=question,
            candidate_theory=theories[0],
            baseline_theories=theories[1:],
            cost_budget=cost_budget,
        )
        theory_ids = [str(x.get("executable_id", "")) for x in theories]
        theory_candidate_bindings = [
            {"theory_id": str(x.get("executable_id", "")), "candidate_id": str(x.get("candidate_id", ""))}
            for x in theories if str(x.get("candidate_id", "")).strip()
        ]
        payload = {
            "schema": SCHEMA,
            "owner_id": KERNEL_OWNER_ID,
            "status": "LONG_HORIZON_ROUND_FROZEN" if design.get("status") == "DISCRIMINATING_EXPERIMENT_SELECTED" else str(design.get("status")),
            "active_theory_ids": theory_ids,
            "theory_candidate_bindings": theory_candidate_bindings,
            "design": design,
            "frontier": design.get("frontier"),
            "selection": design.get("selection"),
            "attestation_bridge": design.get("attestation_bridge"),
            "hidden_truth_accessed": False,
            "internet_used_prefreeze": False,
        }
        return _with_digest(payload)

    def absorb_measurement(
        self,
        *,
        epoch_freeze: Mapping[str, Any],
        measurement: Mapping[str, Any],
        environment_id: str,
        persist: bool = True,
    ) -> Mapping[str, Any]:
        # Exact local integrity and frozen-protocol consistency precede any
        # persistent effect. This is NOT independent WORLD authentication.
        for item, label in ((epoch_freeze, "epoch freeze"), (measurement, "measurement")):
            if item.get("digest") is not None and item["digest"] != digest_payload(
                    {k: v for k, v in item.items() if k != "digest"}):
                raise ValueError(label + " checksum mismatch")
        revision = self.revision.revise(
            epoch_freeze=epoch_freeze,
            measurement=measurement,
            active_theory_ids=epoch_freeze.get("active_theory_ids", ()),
        )
        attestation = self.knowledge.world.attest(
            verification_bundles=(),
            measurements=({
                "measurement_id": str(measurement.get("measurement_id", "")),
                "observable_id": "LONG_HORIZON_FINAL_OBSERVATION",
                "environment_id": str(environment_id),
                "measurement_owner": str(measurement.get("measurement_owner", "QUALIFICATION-HIDDEN-WORLD-EVALUATOR")),
                "protocol_digest": str(measurement.get("protocol_digest", "")),
                "data_digest": str(measurement.get("data_digest", "")),
                "uncertainty": measurement.get("uncertainty", 0.0),
            },),
            qualification_mode=True,
        )
        state = self.ledger.load()
        transition_key = (str(environment_id), epoch_freeze.get("digest"), measurement.get("digest"))
        if any((str(row.get("environment_id")), row.get("epoch_freeze_digest"),
                row.get("measurement_digest")) == transition_key
               for row in state.get("transitions", ())):
            return _with_digest({
                "schema": SCHEMA, "owner_id": KERNEL_OWNER_ID,
                "status": "POSTFREEZE_MEASUREMENT_ALREADY_COMMITTED",
                "state_digest": state["state_digest"],
                "candidate_world_receipts_added": 0,
                "claim_boundary": {"new_independent_world_evidence": False,
                                   "scientific_law_promoted": False},
            })
        state["heartbeat_count"] += 1
        bindings = {
            str(row.get("theory_id", "")): str(row.get("candidate_id", ""))
            for row in epoch_freeze.get("theory_candidate_bindings", ())
            if str(row.get("theory_id", "")) and str(row.get("candidate_id", ""))
        }
        candidate_world_receipts = []
        for theory_id in epoch_freeze.get("active_theory_ids", ()):
            cid = bindings.get(str(theory_id))
            if not cid:
                continue
            if revision.get("status") == "REPRESENTATION_EXPANSION_REQUIRED":
                cstatus = "REPRESENTATION_EXPANSION_REQUIRED"
            elif str(theory_id) in set(str(x) for x in revision.get("surviving_theory_ids", ())):
                cstatus = "CONSISTENT_WITH_PREDICTION"
            else:
                cstatus = "FORM_FALSIFIED"
            receipt = {
                "owner": KERNEL_OWNER_ID,
                "candidate_id": cid,
                "world_id": str(environment_id),
                "world_kind": str(measurement.get("world_kind", "LONG_HORIZON_MEASUREMENT")),
                "status": cstatus,
                "theory_id": str(theory_id),
                "measurement_digest": str(measurement.get("digest", "")),
                "epoch_freeze_digest": str(epoch_freeze.get("digest", "")),
            }
            receipt["digest"] = digest_payload(receipt)
            candidate_world_receipts.append(receipt)
        state.setdefault("candidate_world_receipts", []).extend(candidate_world_receipts)
        transition = {
            "heartbeat": state["heartbeat_count"],
            "environment_id": str(environment_id),
            "epoch_freeze_digest": epoch_freeze.get("digest"),
            "measurement_digest": measurement.get("digest"),
            "revision_digest": revision.get("digest"),
            "revision_status": revision.get("status"),
        }
        state["transitions"].append(transition)
        state["measurement_receipts"].append(dict(measurement))
        demotions = dict(state.get("theory_demotions", {}))
        for tid in revision.get("demoted_theory_ids", ()):
            demotions[tid] = int(demotions.get(tid, 0)) + 1
        state["theory_demotions"] = demotions
        if revision.get("status") == "THEORY_IDENTIFIED_POSTFREEZE":
            state["identified_theories"].append(revision.get("surviving_theory_ids", [None])[0])
        if revision.get("status") == "REPRESENTATION_EXPANSION_REQUIRED":
            state["representation_expansion_count"] += 1
        commit = self.ledger.commit(state) if persist else {"status": "NOT_PERSISTED_QUALIFICATION_ONLY"}
        return _with_digest({
            "schema": SCHEMA,
            "owner_id": KERNEL_OWNER_ID,
            "status": revision.get("status"),
            "revision": revision,
            "attestation": attestation,
            "state_commit": commit,
            "candidate_world_receipts": candidate_world_receipts,
            "claim_boundary": {
                "qualification_measurement_promotes_world_theory": False,
                "attestation_world_ready": attestation.get("world_ready") is True,
            },
        })

    def pulse(self, status: str = "RESIDENT_HEARTBEAT") -> Mapping[str, Any]:
        state = self.ledger.load()
        state["heartbeat_count"] += 1
        state["transitions"].append({"heartbeat": state["heartbeat_count"], "status": str(status)})
        return self.ledger.commit(state)

    def mark_epoch_complete(self) -> Mapping[str, Any]:
        state = self.ledger.load()
        state["heartbeat_count"] += 1
        state["epoch_count"] += 1
        state["completed_epoch_count"] += 1
        state["transitions"].append({"heartbeat": state["heartbeat_count"], "status": "EPOCH_COMPLETED", "epoch": state["epoch_count"]})
        return self.ledger.commit(state)
