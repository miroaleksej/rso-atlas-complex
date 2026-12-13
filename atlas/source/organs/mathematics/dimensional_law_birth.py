"""Dimensional scalar-law birth for Atlas candidate subspaces.

This owner closes the cheapest part of SUBSPACE -> FORMULA.  It never treats
scientific-coordinate axis ids as physical quantities.  Instead it projects a
subspace through its already-qualified source owners to quantity-bearing symbols,
uses their declared 7D SI dimensions, excludes dimensionless quantities from the
Buckingham rank count, and freezes Pi=C only when the exact nullity is one.

Pi=C is a *candidate relation*, not an established law and not evidence that C is
universal.  Distinct candidate ids sharing the same canonical Pi signature belong
to one dimensional prediction-equivalence class at this stage.
"""
from __future__ import annotations

from fractions import Fraction
import math
from typing import Any, Mapping, Sequence

from source.organs.foundation.constraint_atlas import _fraction_nullspace, _fraction_rref, _fraction_json
from source.organs.foundation.schema import digest_payload

OWNER_ID = "DIMENSIONAL-SCALAR-LAW-BIRTH/1.0.0"
BASIS = ("L", "M", "T", "I", "Theta", "N", "J")


def _dim_tuple(symbol: Any) -> tuple[Fraction, ...] | None:
    d = getattr(symbol, "dimension", None)
    if d is None:
        return None
    raw = (d.length, d.mass, d.time, d.current, d.temperature, d.amount, d.luminous_intensity)
    try:
        return tuple(Fraction(str(x)) for x in raw)
    except (ValueError, ZeroDivisionError, TypeError) as exc:
        raise ValueError("invalid dimension coordinate") from exc


def _canonical_integer_group(vector: Sequence[Fraction], quantity_ids: Sequence[str]) -> tuple[tuple[str, int], ...]:
    vals = [Fraction(x) for x in vector]
    den = 1
    for x in vals:
        den = math.lcm(den, x.denominator)
    ints = [int(x * den) for x in vals]
    gcd = 0
    for x in ints:
        if x:
            gcd = math.gcd(gcd, abs(x))
    if gcd:
        ints = [x // gcd for x in ints]
    first = next((x for x in ints if x), 1)
    if first < 0:
        ints = [-x for x in ints]
    return tuple((str(q), int(e)) for q, e in zip(quantity_ids, ints) if e)


def _formula_text(group: Sequence[tuple[str, int]]) -> str:
    def term(q: str, e: int) -> str:
        return q if e == 1 else f"{q}^{e}"
    return " * ".join(term(q, e) for q, e in group) + " = C_DIMENSIONLESS"


class DimensionalScalarLawBirthOwner:
    owner_id = OWNER_ID

    def quantity_projection(self, record: Mapping[str, Any], catalog: Any, *, quantity_registry=None) -> Mapping[str, Any]:
        # Direct physical quantities are distinct from descriptive/categorical
        # axes. Only registered quantity IDs may supply dimensions here.
        selected=record.get('payload',{}).get('physical_quantity_ids')
        if selected is not None:
            if quantity_registry is None or len(selected)!=len(set(selected)) or not set(selected)<=set(quantity_registry):
                raise ValueError('unregistered or duplicate physical quantity coordinate')
            projection=[]
            for qid in sorted(selected):
                q=quantity_registry[qid]; d=tuple(Fraction(q['dimension'][k]) for k in ('length','mass','time','current','temperature','amount','luminous_intensity'))
                projection.append({'quantity_id':qid,'dimension':[_fraction_json(x) for x in d],
                    'name_ru':q['name_ru'],'canonical_unit':q['canonical_unit'],'quantity_registry_digest':q['digest'],
                    'source_owner_ids':[],'symbols':[]})
            return {'quantity_count':len(projection),'quantities':projection,
                    'dimensionless_quantities_excluded_from_rank':False,'direct_registered_quantity_space':True,
                    'axis_ids_are_not_treated_as_physical_quantities':True}
        by_q: dict[str, dict[str, Any]] = {}
        for owner_id in record.get("source_owner_ids", record.get("owner_ids", ())):
            passport = catalog.passports.get(str(owner_id))
            if passport is None:
                continue
            for symbol in passport.symbols:
                qid = str(symbol.quantity_id or "").strip()
                dim = _dim_tuple(symbol)
                if not qid or dim is None or not any(dim):
                    # §3 of the Atlas paper: dimensionless/categorical coordinates
                    # do not reduce the dimension matrix and are not counted here.
                    continue
                row = by_q.setdefault(qid, {"quantity_id": qid, "dimension": dim, "source_owner_ids": set(), "symbols": set()})
                if row["dimension"] != dim:
                    raise ValueError(f"inconsistent dimensions for quantity {qid}")
                row["source_owner_ids"].add(str(owner_id))
                row["symbols"].add(str(symbol.display))
        rows = []
        for qid in sorted(by_q):
            row = by_q[qid]
            rows.append({
                "quantity_id": qid,
                "dimension": [_fraction_json(x) for x in row["dimension"]],
                "source_owner_ids": sorted(row["source_owner_ids"]),
                "symbols": sorted(row["symbols"]),
            })
        return {
            "quantity_count": len(rows),
            "quantities": rows,
            "dimensionless_quantities_excluded_from_rank": True,
            "axis_ids_are_not_treated_as_physical_quantities": True,
        }

    def freeze(self, record: Mapping[str, Any], catalog: Any, *, quantity_registry=None) -> Mapping[str, Any]:
        projection = self.quantity_projection(record, catalog,quantity_registry=quantity_registry)
        qrows = list(projection["quantities"])
        qids = [row["quantity_id"] for row in qrows]
        if not qids:
            core = {
                "schema": "phi-dimensional-scalar-law-birth/v1", "owner": OWNER_ID,
                "candidate_id": record.get("candidate_id"), "status": "NO_DIMENSIONFUL_QUANTITY_PROJECTION",
                "quantity_projection": projection, "scalar_equation_frozen": False,
                "claim_boundary": {"law_established": False, "candidate_formula_established": False},
            }
            return {**core, "digest": digest_payload(core)}
        dims = [tuple(Fraction(str(x)) for x in row["dimension"]) for row in qrows]
        matrix = [[dims[j][i] for j in range(len(qids))] for i in range(7)]
        _rref, pivots = _fraction_rref(matrix)
        nullspace = _fraction_nullspace(matrix)
        nullity = len(nullspace)
        base = {
            "schema": "phi-dimensional-scalar-law-birth/v1", "owner": OWNER_ID,
            "candidate_id": record.get("candidate_id"), "candidate_record_digest": record.get("record_digest") or record.get("digest"),
            "quantity_projection": projection, "rank": len(pivots), "nullity": nullity,
        }
        if nullity != 1:
            status = "DIMENSIONAL_RELATION_ABSENT_P0" if nullity == 0 else "FUNCTION_FORM_REQUIRED_P_GT_1"
            # Preserve the ENTIRE rational nullspace, not just its dimension.
            # Integer primitive vectors form a Q-basis of ker(M), and each
            # exponent vector is verified against the original SI matrix.
            basis = [_canonical_integer_group(vector, qids) for vector in nullspace]
            if len({tuple(group) for group in basis}) != len(basis):
                raise ValueError("dimensional nullspace basis collapsed")
            for group in basis:
                exponent = dict(group)
                if any(sum(dims[j][i] * exponent.get(q, 0) for j, q in enumerate(qids))
                       for i in range(7)):
                    raise ValueError("non-dimensionless nullspace basis element")
            pi_basis = [
                {"group_index": k + 1,
                 "exponents": [{"quantity_id": q, "exponent": e} for q, e in group],
                 "monomial": _formula_text(group).split(" = ")[0],
                 "signature": digest_payload({"group": group})}
                for k, group in enumerate(basis)
            ]
            core = {**base, "status": status, "scalar_equation_frozen": False,
                    "pi_basis": pi_basis, "pi_basis_dimension": nullity,
                    "pi_basis_exactly_verified": True,
                    "claim_boundary": {"law_established": False, "candidate_formula_established": False,
                                       "function_form_search_required": nullity > 1}}
            return {**core, "digest": digest_payload(core)}
        group = _canonical_integer_group(nullspace[0], qids)
        signature = digest_payload({"group": group})
        core = {
            **base,
            "status": "DIMENSIONAL_PI_CONSTANT_CANDIDATE_FROZEN",
            "representation_kind": "SCALAR_DIMENSIONAL_PI_CONSTANT_CANDIDATE",
            "scalar_equation_frozen": True,
            "pi_group": [{"quantity_id": q, "exponent": e} for q, e in group],
            "pi_signature": signature,
            "formula": _formula_text(group),
            "constant_symbol": "C_DIMENSIONLESS",
            "claim_boundary": {
                "law_established": False,
                "universal_constant_established": False,
                "candidate_formula_established": True,
                "dimension_analysis_alone_establishes_world_relation": False,
                "data_collapse_and_ood_still_required": True,
            },
        }
        return {**core, "digest": digest_payload(core)}

    def explore_physical_subspace(self, record, catalog, *, cursor=None, expression_budget=16, quantity_registry=None):
        """Open exact formula research on the *physical* projection of a native subspace.

        The Pi basis is an exact chart on a nonzero quantity stratum, not evidence
        of a constraint among its coordinates. No observation is synthesized.
        Each possible response coordinate receives an independent fair address.
        """
        from source.organs.mathematics.scientific_axis_space import AtlasLawSpaceSearchOwner as Search
        if type(expression_budget) is not int or expression_budget < 1:
            raise ValueError('positive finite expression tranche required')
        frozen=self.freeze(record,catalog,quantity_registry=quantity_registry)
        axes=list(record.get('payload',{}).get('axis_ids',()))
        domains=list(record.get('domain_ids',()))
        bound={'parent_candidate_id':record['candidate_id'],'parent_record_digest':record['record_digest'],
               'source_axis_ids':axes,'source_domains':domains,'source_owner_ids':list(record.get('source_owner_ids',())),
               'dimensional_receipt_digest':frozen['digest']}
        basis=list(frozen.get('pi_basis',()))
        if frozen.get('scalar_equation_frozen'):
            basis=[{'group_index':1,'exponents':frozen['pi_group'],'monomial':frozen['formula'].split(' = ')[0],'signature':frozen['pi_signature']}]
        physical_axes=[]
        for row in basis:
            definition={'kind':'EXACT_DIMENSIONLESS_PHYSICAL_MONOMIAL','quantity_exponents':row['exponents'],
                'domain_guards':[{'quantity_id':e['quantity_id'],'condition':'NONZERO'} for e in row['exponents'] if e['exponent']<0],
                'dimension':[0]*7,'source_quantity_projection_digest':digest_payload(frozen['quantity_projection']),
                'source_binding_digest':digest_payload(bound)}
            physical_axes.append({'axis_id':'RAX-PHYS-'+digest_payload(definition)[:24].upper(),
                'name':'pi_'+str(row['group_index']),'definition':definition,'canonical':False,'executable':True})
        old=dict(cursor or {}); offsets=dict(old.get('offsets',{})); step=int(old.get('next_target',0))
        if old and old.get('source_digest')!=digest_payload(bound):
            raise ValueError('physical subspace continuation source changed')
        names=tuple(a['name'] for a in physical_axes); candidates=[]; target=None; addresses=0
        if names:
            target=names[step%len(names)]; predictors=tuple(n for n in names if n!=target)
            specs={n:{'dimension':(Fraction(0),)*7} for n in names}
            start=int(offsets.get(target,0))
            poly=Search._exact_hypothesis_tranche(predictors,target,specs,start=start,budget=expression_budget)
            # With one Pi coordinate the open univariate polynomial lane
            # enumerates exact rational constants and algebraic relations.
            # No fabricated predictor is needed. The graph lane needs predictors.
            expr=Search._exact_expression_tranche(predictors,target,specs,start=start,budget=expression_budget,identity=poly) if predictors else {'candidates': []}
            for raw in poly['candidates']+expr['candidates']:
                # Preserve the full physical chart: equal syntax on distinct physical
                # subspaces is NOT an identical scientific hypothesis.
                c=dict(raw); c.pop('digest'); c['candidate_id']='MATH-PHYS-'+digest_payload({'source':bound,'syntax':raw['candidate_id']})[:24].upper()
                c['semantic_context']={**c['semantic_context'],'frozen_problem_statement':'Exact physical-axis relation '+record['candidate_id'],
                    'scientific_domains':domains,'physical_source_binding':bound}
                c['physical_pi_axis_ids']=[a['axis_id'] for a in physical_axes]
                c['physical_chart_digest']=digest_payload(physical_axes)
                c['derived_axes']=list(c.get('derived_axes',()))
                axis_map={a['axis_id']:'RAX-PHYS-EXPR-'+digest_payload([bound,a['axis_id']])[:24].upper() for a in c['derived_axes']}
                c['derived_axes']=[{**a,'axis_id':axis_map[a['axis_id']], 'physical_source_binding_digest':digest_payload(bound)} for a in c['derived_axes']]
                c['representation_signature']={**c['representation_signature'],'research_local_axis_ids':list(axis_map.values())}
                c['claim_boundary']={**c['claim_boundary'],'dimensionally_admissible_only':True,'physical_coordinate_identification_required':True}
                c['digest']=digest_payload(c); candidates.append(c)
            offsets[target]=start+expression_budget; addresses=(2 if predictors else 1)*expression_budget; step+=1
        continuation={'source_digest':digest_payload(bound),'offsets':offsets,'next_target':step,'fixed_address_ceiling':None}
        body={'status':'EXACT_PHYSICAL_SUBSPACE_RESEARCH_OPEN','candidate_id':record['candidate_id'],'source_binding':bound,
              'dimension_certificate':frozen,'physical_axes':physical_axes,'target':target,'visited_addresses':addresses,
              'hypotheses':candidates,'continuation':continuation,'fit_performed':False,'observation_count':0,
              'physical_law_established':False,'search_complete':False}
        return {**body,'digest':digest_payload(body)}

    def audit_records(self, records: Sequence[Mapping[str, Any]], catalog: Any, *, u4_candidate_ids: Sequence[str] = ()) -> Mapping[str, Any]:
        births = [self.freeze(row, catalog) for row in records]
        frozen = [b for b in births if b.get("scalar_equation_frozen") is True]
        sigs: dict[str, list[str]] = {}
        for b in frozen:
            sigs.setdefault(str(b["pi_signature"]), []).append(str(b["candidate_id"]))
        u4 = set(str(x) for x in u4_candidate_ids)
        u4_frozen = [b for b in frozen if str(b["candidate_id"]) in u4]
        u4_sigs = {str(b["pi_signature"]) for b in u4_frozen}
        summary = {
            "subspace_count": len(records),
            "with_dimensionful_quantity_projection": sum(int(b.get("quantity_projection", {}).get("quantity_count", 0)) > 0 for b in births),
            "with_at_least_two_dimensionful_quantities": sum(int(b.get("quantity_projection", {}).get("quantity_count", 0)) >= 2 for b in births),
            "p0_count": sum(b.get("status") == "DIMENSIONAL_RELATION_ABSENT_P0" for b in births),
            "p1_frozen_formula_count": len(frozen),
            "p_gt_1_function_form_required_count": sum(b.get("status") == "FUNCTION_FORM_REQUIRED_P_GT_1" for b in births),
            "no_dimensionful_quantity_projection_count": sum(b.get("status") == "NO_DIMENSIONFUL_QUANTITY_PROJECTION" for b in births),
            "unique_pi_signature_count": len(sigs),
            "u4_candidate_count": len(u4),
            "u4_p1_frozen_formula_count": len(u4_frozen),
            "u4_unique_pi_signature_count": len(u4_sigs),
        }
        core = {
            "schema": "phi-dimensional-scalar-law-birth-audit/v1", "owner": OWNER_ID,
            "status": "PASS_DIMENSIONAL_SCALAR_LAW_BIRTH_AUDIT", "summary": summary,
            "unique_pi_classes": [
                {"pi_signature": sig, "candidate_count": len(ids), "candidate_ids": sorted(ids),
                 "representative": next(b for b in frozen if b["pi_signature"] == sig)}
                for sig, ids in sorted(sigs.items())
            ],
            "births": births,
            "claim_boundary": {
                "p1_births_are_confirmed_laws": False,
                "candidate_id_count_equals_mathematical_diversity": False,
                "unique_pi_signature_is_the_dimensional_equivalence_key": True,
            },
        }
        return {**core, "digest": digest_payload(core)}


def collapse_score(x, y, *, nbins: int = 12, min_pts: int = 6) -> float:
    """Exact operational collapse metric used by the Atlas v1.0 methodology."""
    import numpy as np
    x=np.asarray(x,float); y=np.asarray(y,float)
    if len(x)!=len(y) or len(x)==0 or np.any(x<=0) or np.any(y<=0):
        raise ValueError("collapse_score requires positive paired observations")
    lx=np.log10(x); edges=np.linspace(lx.min(),lx.max(),int(nbins)+1); sc=[]
    for i in range(int(nbins)):
        mask=(lx>=edges[i])&(lx<edges[i+1])
        if int(mask.sum())>=int(min_pts):
            sc.append(float(np.std(np.log(y[mask]))))
    if not sc:
        raise ValueError("no collapse bins satisfy min_pts")
    denom=float(np.std(np.log(y)))
    if denom<=0:
        raise ValueError("target has zero log-variance")
    return float(np.mean(sc)/denom)


class ScalarLawUtilityOwner:
    """SO-WHAT assessment executed only for an already frozen scalar candidate."""
    owner_id="SCALAR-LAW-UTILITY/1.0.0"

    def assess_collapse(self, *, frozen_formula: Mapping[str, Any], pi_values, response_values,
                        alternative_coordinates: Mapping[str, Sequence[float]] = {}, system_ids: Sequence[str] = (),
                        collapse_threshold: float = 0.15) -> Mapping[str, Any]:
        if frozen_formula.get("scalar_equation_frozen") is not True:
            raise ValueError("SO-WHAT requires a frozen scalar formula/coordinate before data access")
        primary=collapse_score(pi_values,response_values)
        alternatives={str(k):collapse_score(v,response_values) for k,v in dict(alternative_coordinates).items()}
        best_alt=min(alternatives.values()) if alternatives else None
        systems=sorted(set(str(x) for x in system_ids))
        core={
            "schema":"phi-scalar-law-utility/v1","owner":self.owner_id,
            "status":"SCALAR_LAW_COLLAPSE_UTILITY_MEASURED",
            "frozen_formula_digest":frozen_formula.get("digest"),
            "primary_collapse_score":primary,"collapse_threshold":float(collapse_threshold),
            "collapse_pass":primary<float(collapse_threshold),"alternative_collapse_scores":alternatives,
            "best_alternative_collapse_score":best_alt,
            "improvement_factor_vs_best_alternative":(best_alt/primary if best_alt is not None and primary>0 else None),
            "cross_system_count":len(systems),"system_ids":systems,
            "problem_utility":{
                "single_coordinate_replaces_separate_empirics":bool(primary<float(collapse_threshold) and len(systems)>1),
                "dimension_reduction_is_measured":True,
                "world_problem_solved_claimed":False,
            },
            "claim_boundary":{"collapse_is_world_law_proof":False,"ood_and_null_still_required":True},
        }
        return {**core,"digest":digest_payload(core)}
