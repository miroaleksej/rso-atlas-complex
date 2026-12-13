from __future__ import annotations
import itertools, math, re
from fractions import Fraction
from typing import Sequence
import numpy as np
from source.organs.foundation.constraint_atlas import _fraction_nullspace, _fraction_rref, _fraction_json

from contextvars import ContextVar

# Dimensions in this execution are supplied by the Atlas metrology/quantity layer.
# The core owner contains no benchmark-variable dictionary.
_QUANTITY_CONTEXT: ContextVar[dict] = ContextVar('atlas_quantity_context', default={})

def _spec(name):
    ctx=_QUANTITY_CONTEXT.get()
    if name not in ctx:
        raise KeyError(f'missing typed quantity specification for {name!r}')
    return ctx[name]

CANONICAL_DIMENSION_BASIS=("L","M","T","I","Theta","N","J")

def _canonical_dimension_vector(raw):
    """Normalize typed metrology dimensions to the canonical seven-base SI basis.

    Historical adapters used a five-coordinate reduced basis.  They remain
    accepted at the boundary and are padded only for compatibility; all search,
    exact-kernel and born-axis logic operates on the seven-coordinate authority.
    """
    dim=tuple(Fraction(str(x)) for x in raw)
    if len(dim)==7:
        return dim
    if len(dim)==5:
        return dim+(0,0)
    raise ValueError(f"dimension must have 7 canonical coordinates (or legacy 5 at adapter boundary), got {len(dim)}")

def _dim(name): return _canonical_dimension_vector(_spec(name)['dimension'])
ZERO=(0,0,0,0,0,0,0)

def canonicalize_conserved_invariant(
    terms, *, trajectory_constant_factors=(), extensive_carrier_powers=None, normalization_anchor=0
):
    """Choose a reproducible physical representative of a conserved quantity.

    Constancy alone identifies an equivalence class: if I is constant along a
    trajectory then f(I) is also constant for every injective monotone f on the
    observed range, and multiplication by a trajectory-constant factor preserves
    constancy.  A physical representative therefore requires an external
    composition principle.  Atlas uses declared extensive carriers when supplied
    and normalizes by one declared anchor term.  Without that composition metadata
    the routine fails closed instead of pretending E and E/m are distinguishable
    from trajectory constancy alone.

    ``terms`` is a sequence of mappings ``{coefficient, powers}``, with integer
    monomial powers.  The routine intentionally does not parse arbitrary formula
    strings; it canonicalizes an already typed additive invariant.
    """
    raw=[dict(t) for t in terms]
    if not raw:
        raise ValueError("at least one additive invariant term is required")
    constants={str(x) for x in trajectory_constant_factors}
    carriers={str(k):int(v) for k,v in dict(extensive_carrier_powers or {}).items() if int(v)}
    if carriers and not set(carriers).issubset(constants):
        raise ValueError("every extensive carrier must be declared trajectory-constant")
    if not carriers:
        payload={
            "status":"CANONICALIZATION_BLOCKED_COMPOSITION_LAW_REQUIRED",
            "observational_equivalence":"I ~ f(I) for injective monotone f on the observed range; I ~ c I for trajectory-constant c",
            "canonical_representative":None,
            "reason":"Trajectory constancy alone cannot choose an extensive invariant over a specific or monotone-transformed invariant.",
        }
        return payload
    normalized=[]
    for term in raw:
        c=Fraction(str(term.get("coefficient",1)))
        powers={str(k):int(v) for k,v in dict(term.get("powers",{})).items() if int(v)}
        for name,power in carriers.items():
            powers[name]=powers.get(name,0)+power
            if powers[name]==0: powers.pop(name)
        normalized.append({"coefficient":c,"powers":powers})
    anchor=int(normalization_anchor)
    if not 0 <= anchor < len(normalized):
        raise ValueError("normalization_anchor is outside the term list")
    anchor_c=normalized[anchor]["coefficient"]
    if anchor_c==0:
        raise ValueError("normalization anchor coefficient cannot be zero")
    if anchor_c < 0:
        anchor_c=-anchor_c
    scale=Fraction(1,1)/anchor_c
    out=[]
    for term in normalized:
        c=term["coefficient"]*scale
        out.append({
            "coefficient":{"numerator":c.numerator,"denominator":c.denominator},
            "powers":dict(sorted(term["powers"].items())),
        })
    payload={
        "status":"CANONICAL_ADDITIVE_EXTENSIVE_INVARIANT",
        "observational_equivalence":"I ~ f(I) for injective monotone f on the observed range; I ~ c I for trajectory-constant c",
        "canonicalization_principle":"DECLARED_COMPOSITION_ADDITIVITY_THEN_ANCHOR_NORMALIZATION",
        "trajectory_constant_factors":sorted(constants),
        "extensive_carrier_powers":dict(sorted(carriers.items())),
        "normalization_anchor":anchor,
        "canonical_terms":out,
        "claim_boundary":{"constancy_alone_selects_canonical_form":False,"composition_law_required":True},
    }
    from source.organs.foundation.schema import digest_payload
    return {**payload,"digest":digest_payload(payload)}


def exact_dimension_kernel(quantity_names):
    """Exact Buckingham kernel over the canonical 7D metrology authority.

    The arithmetic owner is the existing rational RREF/nullspace implementation
    in ``foundation.constraint_atlas``; this function only projects typed quantity
    descriptors into that authority and canonicalizes basis vectors for Atlas
    qualification metadata.
    """
    names=tuple(str(n) for n in quantity_names)
    if not names:
        return {"basis":list(CANONICAL_DIMENSION_BASIS),"quantity_names":[],"rank":0,"nullity":0,"groups":[]}
    columns=[_dim(n) for n in names]
    matrix=[[columns[j][i] for j in range(len(names))] for i in range(7)]
    rref,pivots=_fraction_rref(matrix)
    nullspace=_fraction_nullspace(matrix)
    groups=[]
    for vector in nullspace:
        groups.append({names[i]:_fraction_json(v) for i,v in enumerate(vector) if v})
    return {
        "basis":list(CANONICAL_DIMENSION_BASIS),
        "quantity_names":list(names),
        "rank":len(pivots),
        "nullity":len(nullspace),
        "groups":groups,
    }


def discover(names, X, y, target_name, max_dimless=160, max_scales=160,
             search_shell=0, *, quantity_specs=None, hypothesis_budget=32):
    """Legacy entry, now a delegate to the authoritative exact search.

    The historical named-physics templates and sample-driven fitter are no
    longer executable. Old resource arguments are accepted for call syntax
    compatibility only; they never select a formula or bound the exact space.
    """
    if quantity_specs is None:
        raise ValueError("exact typed quantity_specs required; historical formula fitting removed")
    return AtlasLawSpaceSearchOwner().discover(
        variable_names=names, values=X, target_values=y, target_name=target_name,
        quantity_specs=quantity_specs, search_shell=search_shell,
        hypothesis_budget=hypothesis_budget)

ATLAS_LAW_SPACE_OWNER = "ATLAS-LAW-SPACE-SEARCH/1.0.1"
SCIENTIFIC_AXIS_SPACE_OWNER = "SCIENTIFIC-AXIS-SPACE/1.0.0"  # compatibility adapter id

def _normalize_quantity_specs(variable_names, target_name, quantity_specs):
    specs={str(k):dict(v) for k,v in dict(quantity_specs or {}).items()}
    required=list(variable_names)+[str(target_name)]
    missing=[n for n in required if n not in specs]
    if missing: raise ValueError(f"Atlas law-space search requires typed quantity descriptors for {missing}")
    for n in required:
        d=specs[n].get('dimension')
        if not isinstance(d,(list,tuple)) or len(d) not in (5,7):
            raise ValueError(f"{n}: dimension must be canonical 7D or legacy 5D boundary descriptor")
        specs[n]['_input_dimension_arity']=len(d)
        specs[n]['dimension']=_canonical_dimension_vector(d)
        specs[n]['tags']=tuple(str(x) for x in specs[n].get('tags',()))
    return specs


class AtlasLawSpaceSearchOwner:
    """Generic Atlas search over typed scientific coordinates.

    The owner consumes observations plus metrology/state descriptors supplied by
    the domain/adapter layer.  It owns no benchmark-variable dictionary and no
    target-law catalogue.  Reusable coordinate classes resolve to canonical
    DomainAxisRegistry axes; relation results remain hypotheses and are routed to
    the ordinary scientific-promotion boundary rather than becoming laws here.
    """
    owner_id = ATLAS_LAW_SPACE_OWNER

    def contract(self):
        from source.organs.foundation.schema import digest_payload
        payload = {
            "owner_id": self.owner_id,
            "atlas_role": "OWNER_CONNECTED_MULTIDIMENSIONAL_LAW_SPACE_SEARCH",
            "scientific_space": [
                "canonical_domain_axes", "metrology_quantity_descriptors", "state_relations",
                "geometry", "scale_invariance", "dimensionless_groups", "periodic_phase",
                "thermal_coupling", "relativistic_coupling", "resonance", "coherence",
                "response_coordinates", "adaptive_axis_lifecycle",
            ],
            "target_expression_visible": False,
            "direct_axis_law_search": {"target_required_from_caller":False,"implicit_polynomial_scope":"ALL_AXES","explicit_chart_schedule":"FAIR_ROUND_ROBIN","scientific_attestation_required":True},
            "known_law_catalog_required": False,
            "expression_tree_is_primary_search_space": False,
            "open_typed_expression_tree_lane": True,
            "benchmark_variable_dictionary_in_owner": False,
            "canonical_dimension_basis": list(CANONICAL_DIMENSION_BASIS),
            "dimension_authority": "EXACT_RATIONAL_7D_KERNEL_VIA_PHI_COMPILER_OWNER",
            "legacy_five_coordinate_descriptors": "BOUNDARY_COMPATIBILITY_ONLY_PADDED_TO_7D",
            "qualification_kernel": {
                "exact_dimension_kernel": True,
                "numeric_regression_allowed_for_law_discovery": False,
                "fitted_relation_can_be_promoted": False,
                "symbolic_identity_certificate_required": True,
                "conservation_invariant_canonicalization": "COMPOSITION_ADDITIVITY_REQUIRED__TRAJECTORY_CONSTANCY_ALONE_INSUFFICIENT",
                "mdl_exponent_complexity": True,
                "convention_artifact_gate": "REQUIRES_DECLARED_ALTERNATE_METROLOGY_CONVENTION",
                "known_derivability_gate": "OWNED_BY_EXISTING_SOURCE_LAW_AND_PROMOTION_PATHS",
                "data_collapse_gate": "NOT_A_LAW_PROOF_EVEN_WITH_MULTI_SYSTEM_OBSERVATIONS",
                "regime_transition_gate": "DOMAIN_EVIDENCE_REQUIRED",
                "cross_system_transfer_gate": "DOMAIN_EVIDENCE_REQUIRED",
                "whole_pipeline_permutation_null": "REQUIRED_BEFORE_SCIENTIFIC_PROMOTION_NOT_EXECUTED_ON_RAW_COORDINATE_BIRTH",
            },
            "axis_birth_policy": "CANONICAL_AXES_FIRST__RESEARCH_LOCAL_BIRTH__COMMON_ADMISSION_PROMOTION_FOR_NOVEL_AXES",
            "axis_birth_cardinality_contract": {
                "axis_birth_cardinality": "ADAPTIVE",
                "multi_axis_birth": "ALLOWED",
                "higher_order_interaction_axes": "ALLOWED",
                "fixed_axis_count_per_cycle": None,
                "search": ["SPARSE", "ADAPTIVE", "OPEN_ENDED"],
                "problem_structure_selects_birth_cardinality": True,
                "single_axis_greedy_growth_required": False,
                "finite_execution_cycle_materializes_finite_axis_set": True,
                "each_axis_requires_individual_typed_admission_and_promotion_receipts": True,
                "batch_birth_bypasses_axis_lifecycle": False,
            },
            "axis_persistence_policy": "CANONICAL_AXES_ARE_APPEND_ONLY_AND_REUSABLE; DORMANT_DOES_NOT_MEAN_FORGOTTEN",
            "relation_promotion_owner": "SCIENTIFIC-PROMOTION-CORE/9.2.0",
            "dynamic_axis_admission_owner": "DYNAMIC-AXIS-ADMISSION/6.24.0",
            "dynamic_axis_promotion_owner": "DYNAMIC-AXIS-PROMOTION/8.0.0",
            "fixed_global_axis_ceiling": None,
            "fixed_global_response_family_ceiling": None,
            "fair_local_search_shell": {
                "parameter": "search_shell >= 0",
                "fixed_maximum_shell": None,
                "shell_zero_preserves_15_13_behavior": False,
                "structural_hypothesis_addresses": "FAIR_BINOMIAL_AND_FINITE_RATIONAL_POLYNOMIAL_ENUMERATION",
                "finite_batch_is_not_a_search_ceiling": True,
                "observations_do_not_generate_coefficients_or_rank_hypotheses": True,
                "feature_caps_are_per_shell_execution_budgets": True,
                "support_order_grows_without_fixed_ceiling": True,
                "exponent_order_grows_without_fixed_ceiling": True,
                "sparse_term_budget_grows_without_fixed_ceiling": True,
                "persistent_shell_schedule_owner": "CandidateGenerationPipeline/6.27.0::DOVETAIL",
            },
            "adaptive_subspace_navigation": {
                "authoritative_frontier_owner": "CandidateGenerationPipeline",
                "hypothesis_space": "UNION_OVER_LOCAL_AXIS_SUBSPACES_S_K",
                "fixed_subspace_order_ceiling": None,
                "all_axes_used_simultaneously_by_default": False,
                "lower_order_projection_required_before_higher_order_nomination": False,
                "nomination_sources": [
                    "EXACT_PAIR_FRONTIER", "OWNER_COBOUND_HIGHER_ORDER", "TYPED_BRIDGE_MOTIF",
                    "BRIDGE_CONNECTED_OWNER_MERGE", "SEMANTIC_ROLE_HIGHER_ORDER_MOTIF",
                ],
                "candidate_absent_from_literature_is_false": False,
                "candidate_requires_problem_applicability_experiment_contract": True,
                "persistent_fair_dovetail_state": True,
                "fixed_dovetail_step_ceiling": None,
                "all_finite_axis_subsets_eventually_addressable_under_repeated_advance": True,
            },
            "claim_boundary": "EXACT_DIMENSIONAL_STRUCTURE_ONLY__SYMBOLIC_MODEL_AND_PROOF_REQUIRED",
        }
        return {**payload, "digest": digest_payload(payload)}

    @staticmethod
    def scoped_relation_class(candidate):
        """Conservative exact equivalence certificate, never a deletion criterion.

        On the same typed carrier, context and domain, nonzero rational scaling
        and repeated factors do not change a polynomial zero set. Keep every
        distinct original object (and its multiplicities and guards). General
        analytic equivalence, or equivalence across physical contexts, is open.
        """
        from source.organs.foundation.schema import digest_payload
        import sympy as sp
        sig=candidate.get('representation_signature',{})
        ctx=candidate.get('semantic_context',{})
        carrier=ctx.get('carrier',{})
        names=tuple(sig.get('coordinate_names',()))
        if not names or len(set(names))!=len(names) or tuple(carrier.get('coordinates',()))!=names:
            return None
        dimensions=carrier.get('dimensions',())
        if len(dimensions)!=len(names): return None
        dims={n:tuple(Fraction(str(v)) for v in d) for n,d in zip(names,dimensions)}
        symbols={n:sp.Symbol(n,real=True) for n in names}
        guards=[]
        if sig.get('operator_family')=='EXACT_POLYNOMIAL_RELATION_HYPOTHESIS':
            expression=sp.Add(*(sp.Rational(t['coefficient'])*sp.prod(symbols[n]**e for n,e in zip(names,t['powers'])) for t in sig['terms']))
        elif sig.get('operator_family')=='EXACT_EXPRESSION_GRAPH_HYPOTHESIS':
            target=sig['target_name']
            expression,dim,raw_guards,_=AtlasLawSpaceSearchOwner._expression_tree(sig['tree'],tuple(n for n in names if n!=target),dims)
            if dim!=dims[target]: return None
            guards=sorted(set((k,sp.srepr(v)) for k,v in raw_guards))
            expression=symbols[target]-expression
        else: return None
        scope={'coordinates':[[n,list(map(str,dims[n]))] for n in sorted(names)],
               'context':{k:v for k,v in ctx.items() if k!='carrier'},
               'physical_chart_digest':candidate.get('physical_chart_digest'),
               'physical_pi_axis_ids':candidate.get('physical_pi_axis_ids'),
               'guards':guards}
        try:
            # Project to the actual polynomial support before the exact gcd.
            # Keep every carrier coordinate in the scope and re-embed powers.
            # This avoids dense multivariate representations of unused axes.
            ordered=sorted(names); active=[n for n in ordered if symbols[n] in expression.free_symbols]
            if expression==0: return None
            if not active and expression.is_Rational:
                terms=[[[0]*len(ordered),'1']]
            else:
                poly=sp.Poly(expression,*(symbols[n] for n in active),domain=sp.QQ)
                reduced=poly.sqf_part().monic()
                terms=[[[dict(zip(active,m)).get(n,0) for n in ordered],str(c)] for m,c in reduced.terms()]
            normal={'kind':'RATIONAL_SQUAREFREE_ZERO_SET','terms':terms}
        except (sp.PolynomialError,sp.CoercionFailed):
            # Exact structural identity only; no analytic equivalence guessed.
            normal={'kind':'STRUCTURAL_EXACT_EXPRESSION_IDENTITY','expression':sp.srepr(expression)}
        body={'schema':'atlas-scoped-relation-equivalence/v1','scope':scope,'normal_form':normal}
        return {**body,'class_digest':digest_payload(body),'original_preserved':True,
                'world_equivalence_claimed':False,'scientific_novelty_decided':False}

    @staticmethod
    def direct_polynomial_class(candidate, *, source_scope):
        """One class across temporary charts of the SAME frozen physical source.

        Only scalar normalization is used here: factors and singular strata are
        not discarded. The original hypothesis and provenance remain untouched.
        """
        from source.organs.foundation.schema import digest_payload
        if candidate.get('digest') != digest_payload({k:v for k,v in candidate.items() if k!='digest'}):
            raise ValueError('invalid frozen hypothesis')
        sig=candidate['representation_signature']; carrier=candidate['semantic_context']['carrier']
        if sig['operator_family']!='EXACT_POLYNOMIAL_RELATION_HYPOTHESIS' or carrier.get('relation_scope')!='ALL_AXES':
            raise ValueError('direct polynomial hypothesis required')
        original=list(sig['coordinate_names']); names=sorted(original)
        if len(set(original))!=len(original) or original!=carrier['coordinates']:
            raise ValueError('inconsistent direct carrier')
        order=[original.index(n) for n in names]
        dimensions=[carrier['dimensions'][j] for j in order]
        terms={}
        for row in sig['terms']:
            powers=tuple(row['powers'][j] for j in order)
            terms[powers]=terms.get(powers,Fraction())+Fraction(row['coefficient'])
        terms={p:c for p,c in terms.items() if c}
        if not terms: raise ValueError('zero polynomial is not a law candidate')
        lead=terms[max(terms)]
        body={'schema':'atlas-direct-polynomial-class/v1','source_scope':source_scope,
              'coordinates':names,'dimensions':dimensions,'terms':[{'powers':list(p),'coefficient':str(terms[p]/lead)} for p in sorted(terms,reverse=True)]}
        return {**body,'class_digest':digest_payload(body)}

    @staticmethod
    def investigate_direct_polynomial(candidate, *, source_scope, observation_rows=(), companion_directions=()):
        """Constructive study of a frozen law: exact guarded closure and witness.

        A derived coordinate is a definition, not a new independent physical
        quantity. The nonzero and zero strata are both preserved. Observations
        never select the coordinate, coefficient, or grammar. No claim of
        physical feasibility follows from a witness in the algebraic carrier.
        """
        import sympy as sp
        from source.organs.foundation.schema import digest_payload
        C=AtlasLawSpaceSearchOwner.direct_polynomial_class(candidate,source_scope=source_scope)
        names=C['coordinates']; dims=[tuple(Fraction(v) for v in d) for d in C['dimensions']]
        rows=C['terms']; active=[j for j in range(len(names)) if any(r['powers'][j] for r in rows)]
        syms={n:sp.Symbol(n) for n in names}; xs=[syms[names[j]] for j in active]
        def monomial(row):
            return sp.prod(syms[names[j]]**row['powers'][j] for j in active)
        if len({tuple(sum(Fraction(r['powers'][j])*dims[j][i] for j in active) for i in range(7)) for r in rows})!=1:
            raise ValueError('inhomogeneous frozen candidate')
        F=sp.Add(*(sp.Rational(r['coefficient'])*monomial(r) for r in rows))
        # A deterministic algebraic countermodel to universality on the full
        # free carrier. A nonzero polynomial in one variable has at most d
        # roots; choosing from 1..d+1 preserves nonzeroness at each restriction.
        remainder=F; witness={n:1 for n in names}
        for x in xs:
            degree=int(sp.degree(remainder,x))
            for value in range(1,degree+2):
                r=sp.expand(remainder.subs(x,value))
                if r!=0:
                    witness[str(x)]=value; remainder=r; break
            else: raise ArithmeticError('nonzero polynomial witness construction failed')
        residual=sp.expand(F.subs({syms[n]:v for n,v in witness.items()}))
        if residual==0: raise ArithmeticError('invalid distinguishing witness')
        axis=None; singular=None; point_checks=[]; companions=[]; intervention=None; quotient=None
        if len(rows)==1:
            singular={'kind':'MONOMIAL_ZERO_SET','zero_coordinate_branches':[names[j] for j in active],
                      'no_solution_on_all_nonzero_carrier':True}
        else:
            # For binomials normalize the ratio independently of the coefficient.
            # For general sums retain the complete residual normalized by a term.
            if len(rows)==2:
                numerator=monomial(rows[0]); denominator=monomial(rows[1]); target=-sp.Rational(rows[1]['coefficient'])/sp.Rational(rows[0]['coefficient']); scale=sp.Rational(rows[0]['coefficient'])
            else:
                denominator=monomial(rows[0]); numerator=-sp.Add(*(sp.Rational(r['coefficient'])*monomial(r) for r in rows[1:])); target=sp.Rational(rows[0]['coefficient']); scale=sp.Integer(-1)
            # Retain denominator BEFORE any algebraic cancellation. On the
            # singular stratum the original equation remains an obligation.
            expression=sp.cancel(numerator/denominator)
            definition={'numerator':str(numerator),'denominator':str(denominator),'dimension':['0']*7,
                        'coordinates':sorted(str(x) for x in numerator.free_symbols|denominator.free_symbols),'nonzero_assumptions':[] if denominator==1 else [str(denominator)]}
            zid='zeta_'+digest_payload(definition)[:20]; z=sp.Symbol(zid)
            while zid in syms:
                zid+='x'; z=sp.Symbol(zid)
            graph=sp.expand(denominator*z-numerator)
            # F = scale * [denominator*(z-target)-graph] identically.
            if sp.expand(F-scale*(denominator*(z-target)-graph))!=0:
                raise ArithmeticError('guarded law reconstruction failed')
            axis={'axis_id':zid,'definition':definition,'definition_digest':digest_payload(definition),'expression':str(expression),'graph_equation':str(graph),
                  'law_on_guard':str(z-target),'required_value':str(target),'reconstruction_scale':str(scale),
                  'is_existing_coordinate_or_constant':bool(expression.is_Number or expression in syms.values()),
                  'definition_not_independent_physical_axis':True}
            singular={'kind':'DENOMINATOR_ZERO_STRATUM','condition':str(denominator)+'=0',
                      'equation_on_stratum':str(numerator),'empty_if_denominator_constant':bool(denominator.is_Number)}
            if len(rows)==2:
                v=[a-b for a,b in zip(rows[0]['powers'],rows[1]['powers'])]
                # On the positive branch, independently perturb one quantity
                # or compensate a perturbation along the exact exponent kernel.
                # These are conditional predictions, not asserted physical interventions.
                used=[j for j,e in enumerate(v) if e]
                i=used[0]; alternatives=[]
                for j in used:
                    if j==i: continue
                    changes={names[i]:v[j],names[j]:-v[i]}
                    if sum(v[names.index(n)]*e for n,e in changes.items())!=0:
                        raise ArithmeticError('intervention exponent mismatch')
                    alternatives.append({'scale_exponents':changes,'ratio_exponent':0})
                intervention={'positive_coordinate_branch_only':True,
                    'log_differential_coefficients':{n:e for n,e in zip(names,v) if e},
                    'single_axis_perturbation':{'axis':names[i],'scale_factor':'t>0','ratio_factor_exponent':v[i]},
                    'compensating_perturbations':alternatives,'required_ratio':str(target),
                    'positive_branch_excluded_if_required_ratio_negative':bool(target<0),
                    'physical_intervention_feasibility_established':False}
                if target==1:
                    base={n:1 for n in names};changed={**base,names[i]:2}
                    if F.subs({syms[n]:x for n,x in base.items()})!=0 or F.subs({syms[n]:x for n,x in changed.items()})==0:
                        raise ArithmeticError('distinguishing pair failed replay')
                    intervention['exact_pair']={'law_satisfying':base,'law_excluding':changed}
                # Complete a rational exponent basis from the SAME dimensional
                # nullspace owner. No domain labels or expected law are used.
                # Each independent group is a possible additional coordinate,
                # not evidence that the closure actually depends on it.
                basis=[list(map(Fraction,v))]; matrix=[[d[i] for d in dims] for i in range(7)]
                _, dimension_pivots=_fraction_rref(matrix)
                kernel_dimension=len(names)-len(dimension_pivots)
                # Prefer already born sparse directions sharing coordinates for
                # the choice of basis only. All law hypotheses remain queued.
                # The full kernel is the exact fallback; data never order it.
                supplied=[]
                for raw in companion_directions:
                    if len(raw)!=len(names): raise ValueError('invalid companion exponent dimension')
                    w=[Fraction(e) for e in raw]
                    if not any(w) or any(sum(c*e for c,e in zip(row,w)) for row in matrix):
                        raise ValueError('companion direction must belong to dimensional kernel')
                    supplied.append(w)
                supplied.sort(key=lambda w:(-sum(bool(a and b) for a,b in zip(v,w)),sum(bool(e) for e in w),tuple(w)))
                for w in supplied+list(_fraction_nullspace(matrix)):
                    _, piv=_fraction_rref(basis+[list(w)])
                    if len(piv)==len(basis): continue
                    basis.append(list(w)); den=math.lcm(*(u.denominator for u in w)); powers=[int(u*den) for u in w]
                    g=math.gcd(*powers); powers=[u//g for u in powers]
                    N=sp.prod(syms[n]**max(0,e) for n,e in zip(names,powers)); D=sp.prod(syms[n]**max(0,-e) for n,e in zip(names,powers))
                    expr=sp.cancel(N/D)
                    definition2={'numerator':str(N),'denominator':str(D),'dimension':['0']*7,'coordinates':sorted(str(x) for x in N.free_symbols|D.free_symbols),
                                 'nonzero_assumptions':[] if D==1 else [str(D)]}
                    aid='zeta_'+digest_payload(definition2)[:20]
                    while aid in syms or aid==zid: aid+='x'
                    companions.append({'axis_id':aid,'definition':definition2,'definition_digest':digest_payload(definition2),'expression':str(expr),
                        'graph_equation':str(sp.expand(D*sp.Symbol(aid)-N)), 'exponents':powers,
                        'is_existing_coordinate_or_constant':bool(expr.is_Number or expr in syms.values()),
                        'definition_not_independent_physical_axis':True})
                    if len(basis)==kernel_dimension: break
                if len(basis)!=kernel_dimension: raise ArithmeticError('dimensionless quotient basis incomplete')
                quotient={'positive_coordinate_carrier_only':True,'dimension_matrix_rank':len(dimension_pivots),
                          'quotient_dimension':kernel_dimension,'exponent_basis':[[str(e) for e in w] for w in basis],
                          'complete_unit_scaling_quotient':True,'physical_dependency_between_groups_proved':False}
            else:
                intervention={'tangent_condition_coefficients':{str(x):str(sp.diff(F,x)) for x in xs},
                    'applies_to_differentiable_curves_satisfying_law':True,'physical_intervention_feasibility_established':False}
        for index,row in enumerate(observation_rows):
            if set(row)!=set(names): raise ValueError('complete exact row required')
            sub={syms[n]:sp.Rational(str(row[n])) for n in names}
            value=sp.expand(F.subs(sub)); item={'row_index':index,'exact_residual':str(value),'zero':bool(value==0)}
            if axis:
                den=denominator.subs(sub); item['guard_holds']=bool(den!=0)
                if den!=0: item['derived_axis_value']=str(numerator.subs(sub)/den)
            if companions:
                # Evaluate only definition graphs on the supplied exact rows;
                # do not infer or rank any dependency from these values.
                item['companion_values']={}
                for companion in companions:
                    d=companion['definition']; N=sp.prod(syms[n]**max(0,e) for n,e in zip(names,companion['exponents'])); D=sp.prod(syms[n]**max(0,-e) for n,e in zip(names,companion['exponents']))
                    if D.subs(sub)!=0: item['companion_values'][companion['axis_id']]=str(N.subs(sub)/D.subs(sub))
            point_checks.append(item)
        body={'schema':'atlas-direct-law-investigation/v1','status':'OPEN_CONSTRUCTIVE_LAW_RESEARCH',
              'source_candidate_id':candidate['candidate_id'],'source_candidate_digest':candidate['digest'],
              'relation_class':C,'polynomial':str(F),'born_axis':axis,'singular_stratum':singular,
              'independent_exponent_companions':companions,'conditional_intervention':intervention,'positive_dimensionless_quotient':quotient,
              'algebraic_distinguishing_state':{'coordinates':witness,'residual':str(residual),'physical_realizability_established':False},
              'point_checks':point_checks,'proof_obligations':[{'kind':'INDEPENDENT_GOVERNING_MODEL_AND_PHYSICAL_SCOPE','status':'OPEN'},
                 {'kind':'INDEPENDENT_DISCRIMINATING_EXPERIMENT','status':'OPEN'},
                 {'kind':'DISTINGUISH_DEFINITION_FROM_PHYSICAL_CLOSURE','status':'OPEN'}],
              'claim_boundary':{'scientific_law_established':False,'global_physical_refutation':False,'numeric_fit_performed':False,'new_physical_axis_established':False}}
        return {**body,'digest':digest_payload(body)}

    @staticmethod
    def _native_polynomial_candidate(carrier, poly):
        """Shared canonical object factory for enumerated and born laws."""
        from source.organs.foundation.schema import digest_payload
        names=carrier['coordinates']; dims=[[Fraction(x) for x in d] for d in carrier['dimensions']]
        question='Exact structural observation hypotheses '+digest_payload(carrier)
        signature=digest_payload({'carrier':carrier,'terms':poly})
        combined={tuple(r['powers']):Fraction(r['coefficient']) for r in poly}
        def dimension(p):
            return tuple(sum((p[j]*dims[j][i] for j in range(len(names))),Fraction()) for i in range(7))
        if not combined or len({dimension(p) for p in combined})!=1:
            raise ValueError('nonhomogeneous polynomial candidate')
        axes=[k for j,k in enumerate(names) if any(p[j] for p in combined)]
        derived_axes=[]
        for row in poly:
            powers=row['powers']
            definition={'kind':'EXACT_MONOMIAL','coordinates':list(names),'powers':powers,
                'dimension':[str(v) for v in dimension(powers)],'domain':'RATIONAL_COORDINATE_VALUES'}
            aid='RAX-POLY-'+digest_payload(definition)[:24].upper()
            derived_axes.append({'axis_id':aid,'definition':definition,'canonical':False,'executable':True})
        body={'candidate_id':'MATH-OBSHYP-'+signature[:24].upper(),
            'status':'UNRESOLVED_STRUCTURAL_POLYNOMIAL_HYPOTHESIS',
            'representation_family_id':'RATIONAL_HOMOGENEOUS_POLYNOMIAL',
            'semantic_context':{'frozen_problem_statement':question,'carrier':carrier},
            'representation_signature':{'operator_family':'EXACT_POLYNOMIAL_RELATION_HYPOTHESIS',
                'coordinate_names':list(names),'research_local_axis_ids':[r['axis_id'] for r in derived_axes],
                'source_axis_names':axes,'terms':poly},
            'derived_axes':derived_axes,
            'proof_obligations':[{'obligation_id':signature[:24]+'-MODEL','kind':'DERIVE_FROM_INDEPENDENT_GOVERNING_MODEL','status':'OPEN'},
                {'obligation_id':signature[:24]+'-WORLD','kind':'INDEPENDENT_DISCRIMINATING_OBSERVATIONS','status':'OPEN'}],
            'claim_boundary':{'theorem_proved':False,'scientific_law_established':False,'coefficient_fit_performed':False}}
        return {**body,'digest':digest_payload(body)}

    @staticmethod
    def direct_closure_premises(investigation, companion, *, quantity_specs, observation_rows=()):
        """Birth competing guarded closures from two exact dimensionless axes.

        The first structural shell is independent of observation values. The
        existing open polynomial/expression grammar explores higher shells.
        These are hypotheses, not new governing premises or WORLD evidence.
        """
        import sympy as sp
        from source.organs.foundation.schema import digest_payload
        if investigation.get('digest')!=digest_payload({k:v for k,v in investigation.items() if k!='digest'}):
            raise ValueError('invalid law investigation')
        axis=investigation['born_axis']
        if not axis or companion not in investigation['independent_exponent_companions']:
            raise ValueError('independent companion from investigation required')
        q,p=sp.symbols(' '.join([axis['axis_id'],companion['axis_id']]))
        c=sp.Rational(axis['required_value'])
        # One small generic structural shell; no named physical model.
        alternatives=[q-c*p,q*p-c,q-c-(p-1),q-c+(p-1)]
        # Match the first child chart exactly, including its coordinate order.
        names=sorted(n for n in quantity_specs if n!=str(q))+[str(q)]
        dims=[[str(x) for x in _canonical_dimension_vector(quantity_specs[n]['dimension'])] for n in names]
        carrier={'coordinates':names,'dimensions':dims,'relation_scope':'ALL_AXES'}
        if any(Fraction(x) for n in (str(q),str(p)) for x in dims[names.index(n)]):
            raise ValueError('closure axes must be dimensionless')
        symbols=[sp.Symbol(n) for n in names]
        N,D=(sp.sympify(axis['definition'][k]) for k in ('numerator','denominator'))
        A,B=(sp.sympify(companion['definition'][k]) for k in ('numerator','denominator'))
        graph_q=D*q-N; graph_p=B*p-A
        guards=list(dict.fromkeys(axis['definition']['nonzero_assumptions']+companion['definition']['nonzero_assumptions']))
        records={}
        for H in alternatives:
            polynomial=sp.Poly(H,*symbols,domain=sp.QQ).monic()
            terms=[{'powers':list(v),'coefficient':str(k)} for v,k in polynomial.terms()]
            candidate=AtlasLawSpaceSearchOwner._native_polynomial_candidate(carrier,terms)
            cid=candidate['candidate_id']
            if cid in records: continue
            H=polynomial.as_expr()
            # H is multi-affine in q,p. Exact telescoping identity certifies
            # the cleared relation without assuming the hypothesis is true.
            cleared=sp.cancel(D*B*H.subs({q:N/D,p:A/B}, simultaneous=True))
            mq=sp.cancel(B*sp.diff(H,q)); mp=sp.cancel(D*sp.diff(H,p).subs(q,N/D))
            if sp.expand(D*B*H-cleared-mq*graph_q-mp*graph_p)!=0:
                raise ArithmeticError('closure pullback identity failed')
            checks=[]
            for index,row in enumerate(observation_rows):
                if set(row)!=set(names): raise ValueError('complete closure observation required')
                sub={x:sp.Rational(str(row[str(x)])) for x in symbols}
                if D.subs(sub)==0 or B.subs(sub)==0:
                    raise ValueError('closure observation belongs to an excluded denominator stratum')
                if graph_q.subs(sub)!=0 or graph_p.subs(sub)!=0:
                    raise ValueError('closure observation is inconsistent with the exact axis definitions')
                residual=H.subs(sub)
                checks.append({'row_index':index,'exact_residual':str(residual),'zero':bool(residual==0)})
            records[cid]={'candidate':candidate,'relation':str(H),'cleared_original_relation':str(cleared),
                'graph_multipliers':[str(mq),str(mp)],'guards':guards,'pullback_identity_verified':True,
                'point_checks':checks,'status':'OPEN_ALTERNATIVE_CLOSURE_HYPOTHESIS',
                'refuted_on_supplied_exact_rows':any(not x['zero'] for x in checks),
                'physical_premise_established':False}
        body={'schema':'atlas-competing-closure-premises/v1','source_investigation_digest':investigation['digest'],
              'axis_ids':[str(q),str(p)],'alternatives':list(records.values()),
              'unknown_correction':{'equation':str(q-c)+' = unknown_dimensionless_function',
                 'independent_physical_axis_established':False,'status':'OPEN'},
              'higher_shells':'EXISTING_OPEN_POLYNOMIAL_AND_EXPRESSION_FRONTIER',
              'scientific_law_established':False,'coefficient_fit_performed':False}
        return {**body,'digest':digest_payload(body)}

    @staticmethod
    def _exact_hypothesis_tranche(names, target, specs, *, start, budget, all_axes=False):
        """Fair structural enumeration, independent of all observation values.

        Even addresses visit binomial hypotheses (fast structural lane); odd
        addresses enumerate all finite rational polynomial lists via a pairing
        bijection. Invalid or dimensionally inconsistent addresses are accounted
        for, not scored. No coefficient is solved from sample values.
        """
        from source.organs.foundation.schema import digest_payload
        names=tuple(names)+(target,)
        n=len(names)
        dims=[specs[k]['dimension'] for k in names]
        carrier={'coordinates':list(names),'dimensions':[[str(x) for x in d] for d in dims]}
        if all_axes: carrier['relation_scope']='ALL_AXES'
        carrier_id=digest_payload(carrier)
        question='Exact structural observation hypotheses '+carrier_id
        def unpair(z):
            w=(math.isqrt(8*z+1)-1)//2
            b=z-w*(w+1)//2
            return w-b,b
        def vector(z,k):
            # Recursive pairing is a bijection N -> N^k for fixed positive k.
            if k == 0:
                return ()
            result=[]
            for _ in range(k-1):
                v,z=unpair(z); result.append(v)
            return tuple(result+[z])
        def rational(z):
            a,b=unpair(z//2)
            return Fraction((1 if z%2==0 else -1)*(a+1),b+1)
        def term(z):
            e,c=unpair(z)
            return vector(e,n),rational(c)
        def dimension(p):
            return tuple(sum((p[j]*dims[j][i] for j in range(n)),Fraction()) for i in range(7))
        # Extra exact dimension-guided lane: integer combinations of a rational
        # kernel basis, split into positive and negative monomial powers.
        # It is independent of response samples, source-law names and formulas.
        # Legacy addresses are retained unchanged; the new lane uses the same
        # address as a second, independently enumerable operation.
        kernel=_fraction_nullspace([[dims[j][i] for j in range(n)] for i in range(7)]) if all_axes or any(any(d) for d in dims) else []
        def signed(z):
            return (z+1)//2 if z%2 else -(z//2)
        def subset_at(rank):
            # Cardinality-then-lexicographic unranking over ALL nonempty
            # finite axis subsets of the frozen carrier. No materialization.
            size=1
            while rank>=math.comb(n,size):
                rank-=math.comb(n,size);size+=1
            selected=[];lo=0
            for j in range(size):
                remaining=size-j-1
                for v in range(lo,n-remaining):
                    count=math.comb(n-v-1,remaining)
                    if rank<count:
                        selected.append(v);lo=v+1;break
                    rank-=count
            return selected
        def addressed_terms():
            for address in range(start,start+budget):
                z=address//2
                if address%2==0:
                    a,b=unpair(z); q,c=unpair(b)
                    yield [((0,)*(n-1)+(q+1,),Fraction(1)),(vector(a,n-1)+(0,),-rational(c))]
                else:
                    terms=[]
                    while z:
                        h,z=unpair(z-1); terms.append(term(h))
                    yield terms
                if kernel:
                    a,b=unpair(address)
                    weights=[signed(x) for x in vector(a+1,len(kernel))]
                    v=[sum((weights[k]*kernel[k][j] for k in range(len(kernel))),Fraction()) for j in range(n)]
                    den=math.lcm(*(x.denominator for x in v))
                    powers=tuple(int(x*den) for x in v)
                    yield [(tuple(max(0,x) for x in powers),Fraction(1)),
                           (tuple(max(0,-x) for x in powers),-rational(b))]
                    if all_axes:
                        # Visit each dimension-kernel basis relation directly,
                        # not only mixed integer combinations. Addresses are
                        # fixed by the carrier, never by observation residuals.
                        j,c=unpair(address)
                        v=kernel[j%len(kernel)]
                        den=math.lcm(*(x.denominator for x in v))
                        powers=tuple(int(x*den) for x in v)
                        yield [(tuple(max(0,x) for x in powers),Fraction(1)),
                               (tuple(max(0,-x) for x in powers),-rational(c))]
                if all_axes:
                    # A global kernel basis can obscure sparse relations when
                    # independent domains share fundamental dimensions. Visit
                    # all subspaces and all rational coefficients, retaining
                    # exact polynomial hypotheses in the SAME full carrier.
                    coefficient,subindex=divmod(address,(1<<n)-1)
                    subset=subset_at(subindex)
                    subkernel=_fraction_nullspace([[dims[j][i] for j in subset] for i in range(7)])
                    for v in subkernel:
                        den=math.lcm(*(x.denominator for x in v)); powers=[0]*n
                        for j,x in zip(subset,v): powers[j]=int(x*den)
                        yield [(tuple(max(0,x) for x in powers),Fraction(1)),
                               (tuple(max(0,-x) for x in powers),-rational(coefficient))]
        candidates={}; rejected=0; duplicates=0
        for terms in addressed_terms():
            combined={}
            for powers,coef in terms:
                combined[powers]=combined.get(powers,Fraction())+coef
            combined={p:c for p,c in combined.items() if c}
            if (not combined or not any(any(p) for p in combined)
                    or (not all_axes and not any(p[-1] for p in combined))
                    or len({dimension(p) for p in combined})!=1):
                rejected+=1; continue
            # Normalize scalar multiples; do not divide by variable factors
            # (that would change the zero set on singular strata).
            ordered=sorted(combined,reverse=True); lead=combined[ordered[0]]
            poly=[{'powers':list(p),'coefficient':str(combined[p]/lead)} for p in ordered]
            signature=digest_payload({'carrier':carrier,'terms':poly})
            if signature in candidates:
                duplicates+=1; continue
            candidates[signature]=AtlasLawSpaceSearchOwner._native_polynomial_candidate(carrier,poly)
        return {'question':question,'carrier_digest':carrier_id,'start_address':start,'next_address':start+budget,
            'visited_address_count':budget,'nonadmissible_address_count':rejected,'duplicate_address_count':duplicates,
            'dimension_kernel_address_count':budget if kernel else 0,
            'candidates':list(candidates.values()),'fixed_address_ceiling':None,'search_complete':False,
            **({'relation_scope':'ALL_AXES','subset_address_count':budget,'subsets_per_coefficient_shell':(1<<n)-1} if all_axes else {})}

    @staticmethod
    def _expression_tree(tree, names, dims):
        """Lower a typed finite AST without eval; retain guards before simplification."""
        import sympy as sp
        symbols={n:sp.Symbol(n, real=True) for n in names}
        zero=(Fraction(0),)*7
        def lower(t):
            op=t[0]
            if op=='axis' and len(t)==2 and t[1] in symbols:
                return symbols[t[1]],tuple(dims[t[1]]),[]
            if op=='rational' and len(t)==2:
                q=Fraction(t[1]); return sp.Rational(q.numerator,q.denominator),zero,[]
            if op in ('neg','exp','log','sin','cos','sqrt') and len(t)==2:
                a,d,g=lower(t[1])
                if op=='neg': return -a,d,g
                if op=='sqrt': return sp.sqrt(a),tuple(x/2 for x in d),g+[('positive',a)]
                if d!=zero: raise ValueError('dimensionless function argument required')
                return {'exp':sp.exp,'log':sp.log,'sin':sp.sin,'cos':sp.cos}[op](a),zero,g+([('positive',a)] if op=='log' else [])
            if op=='partial' and len(t)==3 and t[1] in symbols:
                a,d,g=lower(t[2]); return sp.diff(a,symbols[t[1]]),tuple(x-y for x,y in zip(d,dims[t[1]])),g
            if op in ('add','mul','div') and len(t)==3:
                a,d,g=lower(t[1]); b,e,h=lower(t[2]); guards=g+h
                if op=='add':
                    if d!=e: raise ValueError('addition of incompatible dimensions')
                    return a+b,d,guards
                if op=='mul': return a*b,tuple(x+y for x,y in zip(d,e)),guards
                if b==0: raise ValueError('identically zero denominator')
                return a/b,tuple(x-y for x,y in zip(d,e)),guards+[('nonzero',b)]
            raise ValueError('unregistered expression operation')
        result,dim,guards=lower(tree)
        return result,dim,guards,symbols

    @staticmethod
    def _exact_expression_tranche(names,target,specs,*,start,budget,identity,seed_tree=None):
        """Two fair lanes: finite typed ASTs and compact subset/function compositions.

        The grammar is not a catalogue of laws. Every finite tree over its
        current primitives has a natural address, independent of observations.
        Invalid addresses are retained as counts, not selected by numerical error.
        """
        from source.organs.foundation.schema import digest_payload
        import sympy as sp
        names=tuple(names); dims={n:specs[n]['dimension'] for n in names+(target,)}
        unary=('neg','exp','log','sin','cos','sqrt'); binary=('add','mul','div')
        atoms=([seed_tree] if seed_tree is not None else [])+[['axis',n] for n in names]
        def unpair(z):
            w=(math.isqrt(8*z+1)-1)//2; b=z-w*(w+1)//2; return w-b,b
        def atom(z):
            if z<len(atoms): return atoms[z]
            a,b=unpair((z-len(atoms))//2); sign=(-1 if (z-len(atoms))%2 else 1)
            return ['rational',str(Fraction(sign*a,b+1))]
        def decode(z):
            k,z=divmod(z,1+len(unary)+len(binary)+1)
            if z==0: return atom(k)
            if z<=len(unary): return [unary[z-1],decode(k)]
            if z==len(unary)+len(binary)+1:
                index,child=divmod(k,len(names)); return ['partial',names[child],decode(index)]
            a,b=unpair(k); return [binary[z-len(unary)-1],decode(a),decode(b)]
        def priority(z):
            # Enumerate nonempty subsets and arbitrary unary words by dovetail.
            # For every finite carrier, all subsets and every unary word occur.
            mask,word=unpair(z); mask+=1
            if mask>=1<<len(atoms): raise ValueError('subset outside current carrier')
            leaves=[a for i,a in enumerate(atoms) if mask>>i&1]
            tree=leaves[0]
            for leaf in leaves[1:]: tree=['add',tree,leaf]
            # word digits 1..len(unary) (bijective base); zero is identity.
            while word:
                word,op=divmod(word-1,len(unary)); tree=[unary[op],tree]
            return tree
        candidates={}; rejected=duplicates=0
        for address in range(start,start+budget):
            try:
                tree=priority(address//2) if address%2==0 else decode(address//2)
                expr,dim,guards,_=AtlasLawSpaceSearchOwner._expression_tree(tree,names,dims)
                if dim!=dims[target] or not expr.free_symbols: raise ValueError('incompatible or constant graph')
                # Keep tree and guard provenance even when two forms simplify equally.
                signature=digest_payload({'carrier':identity['carrier_digest'],'tree':tree})
                if signature in candidates: duplicates+=1; continue
                derived={}
                def visit(t):
                    for child in t[1:]:
                        if isinstance(child,list): visit(child)
                    if t[0] in ('axis','rational'): return
                    e,d,g,_=AtlasLawSpaceSearchOwner._expression_tree(t,names,dims)
                    definition={'kind':'EXACT_TYPED_EXPRESSION','tree':t,'coordinates':list(names),'expression':str(e),
                        'dimension':[str(v) for v in d],'domain_guards':[{'kind':k,'expression':str(v)} for k,v in g]}
                    aid='RAX-EXPR-'+digest_payload(definition)[:24].upper()
                    derived[aid]={'axis_id':aid,'definition':definition,'canonical':False,'executable':True}
                visit(tree)
                body={'candidate_id':'MATH-EXPR-'+signature[:24].upper(),'status':'UNRESOLVED_TYPED_EXPRESSION_HYPOTHESIS',
                    'representation_family_id':'OPEN_TYPED_REAL_EXPRESSION_GRAPH',
                    'semantic_context':{'frozen_problem_statement':identity['question'],'carrier':{'coordinates':list(names)+( [target]),'dimensions':[[str(x) for x in dims[n]] for n in names+(target,)],**({'relation_scope':'ALL_AXES'} if identity.get('relation_scope')=='ALL_AXES' else {})}},
                    'representation_signature':{'operator_family':'EXACT_EXPRESSION_GRAPH_HYPOTHESIS','coordinate_names':list(names)+( [target]),'tree':tree,'expression':str(expr),'target_name':target,
                        'source_axis_names':[n for n in names if sp.Symbol(n,real=True) in expr.free_symbols],
                        'research_local_axis_ids':list(derived),'domain_guards':[{'kind':k,'expression':str(v)} for k,v in guards]},
                    'derived_axes':list(derived.values()),'proof_obligations':[{'obligation_id':signature[:24]+'-MODEL','kind':'INDEPENDENT_DIFFERENTIAL_OR_SYMBOLIC_MODEL','status':'OPEN'},
                    {'obligation_id':signature[:24]+'-WORLD','kind':'INDEPENDENT_DISCRIMINATING_OBSERVATIONS','status':'OPEN'}],
                    'claim_boundary':{'theorem_proved':False,'scientific_law_established':False,'coefficient_fit_performed':False}}
                candidates[signature]={**body,'digest':digest_payload(body)}
            except (ValueError,ZeroDivisionError,TypeError): rejected+=1
        return {'start_address':start,'next_address':start+budget,'visited_address_count':budget,'nonadmissible_address_count':rejected,'duplicate_address_count':duplicates,'candidates':list(candidates.values()),'fixed_address_ceiling':None,'search_complete':False,'grammar':{'unary':list(unary),'binary':list(binary),'indexed_operators':['partial'],'atoms':'typed axes and exact rationals'}}

    @staticmethod
    def _expression_point_checks(frontier, points, names, target, specs):
        import sympy as sp
        dims={n:specs[n]['dimension'] for n in tuple(names)+(target,)}
        out=[]
        for c in frontier['candidates']:
            expr,_,guards,symbols=AtlasLawSpaceSearchOwner._expression_tree(c['representation_signature']['tree'],names,dims)
            zero=nonzero=unknown=outside=0
            for row in points:
                sub={symbols[n]:sp.Rational(v.numerator,v.denominator) for n,v in zip(names,row)}
                valid=[(v.subs(sub).is_positive if k=='positive' else v.subs(sub).is_nonzero) for k,v in guards]
                if False in valid: outside+=1; continue
                if None in valid: unknown+=1; continue
                residual=sp.Rational(row[-1].numerator,row[-1].denominator)-expr.subs(sub)
                if residual.is_zero is True: zero+=1
                elif residual.is_zero is False: nonzero+=1
                else: unknown+=1
            out.append({'candidate_id':c['candidate_id'],'exact_zero_count':zero,'exact_nonzero_count':nonzero,'undecided_count':unknown,'outside_domain_count':outside,'tested_point_count':len(points),'point_table_only':True,'scientific_law_established':False})
        return out

    def discover(self, *, variable_names, values, target_values, target_name, quantity_specs, domain_ids=("physics","metrology"), search_shell=0, hypothesis_budget=32, hypothesis_cursor=None, expression_cursor=None, all_axes=False):
        """Exact dimensional structure and open structural hypotheses, never fitting.

        Finite numeric observations cannot uniquely determine an exact function:
        infinitely many distinct functions interpolate the same sample. The
        formal discovery lane is the already installed exact Lie/identity owner.
        """
        from source.organs.foundation.domains import DOMAIN_REGISTRIES
        from source.organs.foundation.schema import digest_payload
        X=np.asarray(values,dtype=object); y=np.asarray(target_values,dtype=object)
        names=tuple(str(x) for x in variable_names); target=str(target_name)
        if not names or len(set(names+(target,)))!=len(names)+1: raise ValueError("distinct typed predictor and target names required")
        if X.ndim!=2 or y.ndim!=1 or X.shape[0]!=y.shape[0] or X.shape[1]!=len(names):
            raise ValueError('typed observation matrix shape mismatch')
        specs=_normalize_quantity_specs(names,target,quantity_specs)
        missing=[d for d in domain_ids if d not in DOMAIN_REGISTRIES]
        if missing: raise ValueError(f'unknown Atlas domains {missing}')
        token=_QUANTITY_CONTEXT.set(specs)
        try:
            target_basis=exact_dimension_kernel(names+(target,))
            predictor_basis=exact_dimension_kernel(names)
        finally:
            _QUANTITY_CONTEXT.reset(token)
        start=int(search_shell if hypothesis_cursor is None else hypothesis_cursor)
        budget=int(hypothesis_budget)
        if start<0 or budget<0: raise ValueError('nonnegative hypothesis address and finite budget required')
        tranche=self._exact_hypothesis_tranche(names,target,specs,start=start,budget=budget,all_axes=all_axes)
        expression_start=int(start if expression_cursor is None else expression_cursor)
        if expression_start<0: raise ValueError('nonnegative expression cursor required')
        expressions=self._exact_expression_tranche(names,target,specs,start=expression_start,budget=budget,identity=tranche)
        # Freeze the complete structural batch before reading any target value
        # for evidence. Exact decimal equality is only a point-table check, not
        # a physical uncertainty model, a proof or a ranking criterion.
        evidence=[]
        raw_rows=[tuple(row)+(v,) for row,v in zip(X,y)]
        try: points=[tuple(Fraction(str(v)) for v in row) for row in raw_rows]
        except (ValueError,TypeError,ZeroDivisionError) as exc: raise ValueError("finite rational observation entries required") from exc
        for candidate in tranche['candidates']:
            terms=candidate['representation_signature']['terms']
            zero_count=0
            for row in points:
                residual=sum((Fraction(t['coefficient'])*math.prod(v**e for v,e in zip(row,t['powers'])) for t in terms),Fraction())
                zero_count+=int(residual==0)
            evidence.append({'candidate_id':candidate['candidate_id'],'exact_decimal_zero_count':zero_count,
                'tested_point_count':len(points),'point_table_only':True,'physical_refutation_established':False,
                'scientific_law_established':False})
        body={
            'schema':'atlas-exact-structure-observations/v1',
            'owner_id':self.owner_id,
            'status':'EXACT_SYMBOLIC_MODEL_REQUIRED_NOT_A_FITTED_LAW',
            'domain_ids':list(domain_ids),
            'observation_count':int(len(y)),
            'quantity_descriptor_count':len(specs),
            'target_expression_visible':False,
            'known_law_catalog_used':False,
            'dimensional_qualification':{
                'canonical_basis':list(CANONICAL_DIMENSION_BASIS),
                'predictor_kernel':predictor_basis,
                'relation_kernel_with_target':target_basis,
                'exact_arithmetic':True,
                'legacy_dimension_padding_used':any(specs[n]['_input_dimension_arity']==5 for n in names+(target,)),
                'status':'EXACT_DIMENSION_KERNEL_COMPUTED',
            },
            'selected_relation':None,
            'relation_hypothesis':None,
            'canonical_axis_bindings':[],
            'structural_hypothesis_frontier':tranche,
            'hypothesis_point_checks':evidence,
            'expression_hypothesis_frontier':expressions,
            'expression_point_checks':self._expression_point_checks(expressions,points,names,target,specs),
            'hypotheses_ranked_or_selected_by_observations':False,
            'model_fit_performed':False,
            'next_obligation':'EXACT_SYMBOLIC_LAW_AND_IDENTITY_CERTIFICATE',
            'claim_boundary':{
                'observational_interpolation_is_law':False,
                'fit_can_be_promoted_to_law':False,
                'finite_samples_imply_unique_exact_formula':False,
                'independent_world_attestation_verified':False,
                'scientific_law_established':False,
            },
        }
        return {**body,'digest':digest_payload(body)}


class ScientificAxisSpaceOwner:
    """Compatibility adapter for 15.5 callers.

    It delegates to AtlasLawSpaceSearchOwner.  New callers must pass typed
    ``quantity_specs``; benchmark-specific name semantics are intentionally not
    retained in source code.
    """
    owner_id = SCIENTIFIC_AXIS_SPACE_OWNER
    def contract(self):
        c=dict(AtlasLawSpaceSearchOwner().contract())
        c.update({"owner_id":self.owner_id,"compatibility_adapter":True,"authoritative_owner":ATLAS_LAW_SPACE_OWNER})
        from source.organs.foundation.schema import digest_payload
        c['digest']=digest_payload({k:v for k,v in c.items() if k!='digest'}); return c
    def discover(self, *, variable_names, values, target_values, target_name, quantity_specs=None, domain_ids=("physics","metrology"), search_shell=0, hypothesis_budget=32, hypothesis_cursor=None, expression_cursor=None):
        if quantity_specs is None:
            raise ValueError("SCIENTIFIC-AXIS-SPACE compatibility adapter no longer owns variable semantics; supply quantity_specs")
        return AtlasLawSpaceSearchOwner().discover(variable_names=variable_names,values=values,target_values=target_values,target_name=target_name,quantity_specs=quantity_specs,domain_ids=domain_ids,search_shell=search_shell,hypothesis_budget=hypothesis_budget,hypothesis_cursor=hypothesis_cursor,expression_cursor=expression_cursor)


# -- Universal multidimensional research evidence (F22 continuation) --
from typing import Mapping, Any

def chronological_candidate_axis_evidence(
    response: np.ndarray, features: Mapping[str, np.ndarray],
    incumbent: Mapping[str, np.ndarray],
) -> dict[str, Any]:
    """Evidence-based research *priority*, not a law or a promotion decision.

    Every fit is confined to the earlier prefix of each chronological fold;
    the compared incumbent is the COMPLETE current multidimensional design.
    No future target or mutable neural weight is involved. An unsuccessful
    candidate remains in the frontier as an explicitly untrusted proposal.
    """
    n = len(response)
    if n < 40 or not np.all(np.isfinite(response)):
        raise ValueError("chronological neural trust requires finite training response")
    if set(features) & set(incumbent):
        raise ValueError("candidate and incumbent coordinate IDs must be distinct")
    for k, v in incumbent.items():
        if v.shape != (n,) or not np.all(np.isfinite(v)):
            raise ValueError("incumbent coordinate training alignment invalid")
    base = np.column_stack((np.ones(n), *(incumbent[k] for k in sorted(incumbent))))
    # Nonoverlapping validation windows. There is no interleaving, and the
    # final 15% is never used for fitting before its own evaluation.
    fold_starts = (int(n * .55), int(n * .70), int(n * .85))
    fold_ends = (int(n * .70), int(n * .85), n)
    receipts = {}
    if any(start < base.shape[1] + 2 for start in fold_starts):
        return {
            "schema": "atlas-train-only-multidimensional-neural-trust/v1",
            "status": "INSUFFICIENT_TRAIN_PREFIX_FOR_FULL_INCUMBENT",
            "incumbent_axis_ids": sorted(incumbent),
            "fold_prefixes": list(fold_starts),
            "fold_validation_ends": list(fold_ends),
            "candidate_evidence": {key: {
                "trusted_for_attention": False,
                "mean_relative_mse_gain": 0.0,
                "worst_relative_mse_gain": 0.0,
                "relative_mse_gain_by_forward_fold": [],
                "incumbent_mse_by_fold": [],
                "augmented_mse_by_fold": [],
            } for key in sorted(features)},
            "scientific_promotion": False,
            "future_observations_used": False,
            "note": "Research remains open: incumbent has too many coordinates for the current causal prefix",
        }
    for axis, values in sorted(features.items()):
        extended = np.column_stack((base, values))
        gains, before, after = [], [], []
        for stop, end in zip(fold_starts, fold_ends):
            if end <= stop:
                raise ValueError("chronological fold requires a nonempty future window")
            y_tr, y_ev = response[:stop], response[stop:end]
            a = np.linalg.lstsq(base[:stop], y_tr, rcond=None)[0]
            b = np.linalg.lstsq(extended[:stop], y_tr, rcond=None)[0]
            old = float(np.mean((y_ev-base[stop:end] @ a)**2))
            new = float(np.mean((y_ev-extended[stop:end] @ b)**2))
            before.append(old); after.append(new)
            gains.append(float((old-new)/max(old, 1e-20)))
        mean = float(np.mean(gains))
        # Negative fold evidence stays visible even for a positive average.
        trusted = mean >= .005 and min(gains) >= -.02
        residual_feature = values - base @ np.linalg.lstsq(base, values, rcond=None)[0]
        centered = values - np.mean(values)
        scale = float(np.linalg.norm(centered))
        independent_fraction = float(np.linalg.norm(residual_feature) / scale) if scale > 0 else 0.0
        identifiable = bool(independent_fraction >= 1e-3)
        trusted = bool(trusted and identifiable)
        receipts[axis] = {
            "identifiability_fraction_against_full_incumbent": independent_fraction,
            "identifiable_against_full_incumbent": identifiable,
            "mean_relative_mse_gain": mean,
            "worst_relative_mse_gain": float(min(gains)),
            "relative_mse_gain_by_forward_fold": gains,
            "incumbent_mse_by_fold": before,
            "augmented_mse_by_fold": after,
            "trusted_for_attention": bool(trusted),
        }
    # Equivalence classes are identifiability obligations, not deleted history.
    support = [key for key in sorted(features) if receipts[key]["trusted_for_attention"]]
    ambiguities = []
    for i, first in enumerate(support):
        for second in support[i+1:]:
            r1 = features[first] - base @ np.linalg.lstsq(base, features[first], rcond=None)[0]
            r2 = features[second] - base @ np.linalg.lstsq(base, features[second], rcond=None)[0]
            n1, n2 = float(np.linalg.norm(r1)), float(np.linalg.norm(r2))
            if n1 > 0 and n2 > 0 and abs(float(r1 @ r2) / (n1*n2)) >= 0.999:
                ambiguities.append([first, second])
    return {
        "candidate_equivalent_pairs_on_train": ambiguities,
        "mechanism_identifiability_status": "INDETERMINATE_CORRELATED_CANDIDATES" if ambiguities else "NO_NEAR_EQUIVALENT_SUPPORTED_CANDIDATES_DETECTED",
        "schema": "atlas-train-only-multidimensional-neural-trust/v1",
        "status": "TRAIN_ONLY_CHRONOLOGICAL_COMPARISON",
        "incumbent_axis_ids": sorted(incumbent),
        "fold_prefixes": list(fold_starts),
        "fold_validation_ends": list(fold_ends),
        "candidate_evidence": receipts,
        "scientific_promotion": False,
        "future_observations_used": False,
        "note": "Selection evidence cannot detect an unobservable future regime switch",
    }


def candidate_residual_correlations(response, candidate_axes):
    """Numerical residual/axis association for existing Neural Owner.

    This is an *attention signal* and cannot establish physical causality.
    Preserve the original F22 float/correlation convention for replay identity.
    """
    residual = np.asarray(response, dtype=float)
    scores = {}
    for axis, raw in sorted(candidate_axes.items()):
        feature = np.asarray(raw, dtype=float)
        if feature.shape != residual.shape:
            raise ValueError("candidate/residual alignment mismatch")
        corr = (float(np.corrcoef(feature, residual)[0, 1])
                if np.std(feature)>1e-12 and np.std(residual)>1e-12 else 0.)
        scores[str(axis)] = abs(corr) if np.isfinite(corr) else 0.
    return scores


def frozen_prediction_probe_comparison(
    observed: np.ndarray,
    frozen_predictions: Mapping[str, np.ndarray],
    *, minimum_relative_mse_gain: float = 0.01,
    minimum_z_score: float = 2.0,
) -> dict[str, Any]:
    """Rank FROZEN model predictions and abstain unless their losses separate.

    A paired difference is computed on identical, newly measured observations.
    Short-lag HAC standard errors reduce false certainty from temporal memory.
    This tests *predictive* identifiability, never physical causal provenance.
    No coefficients are refitted, no holdout is read, and all alternatives survive.
    """
    y = np.asarray(observed, dtype=float)
    if y.ndim != 1 or len(y) < 5 or not np.all(np.isfinite(y)):
        raise ValueError("finite measured prefix with at least 5 observations required")
    if not np.isfinite(minimum_relative_mse_gain) or not 0 <= minimum_relative_mse_gain < 1:
        raise ValueError("invalid minimum_relative_mse_gain")
    if not np.isfinite(minimum_z_score) or minimum_z_score < 0:
        raise ValueError("invalid minimum_z_score")
    p = {str(k): np.asarray(v, dtype=float) for k,v in frozen_predictions.items()}
    if len(p) < 2 or any(v.shape != y.shape or not np.all(np.isfinite(v)) for v in p.values()):
        raise ValueError("two or more aligned finite frozen predictions required")
    squared_errors = {k: (y-v)**2 for k,v in p.items()}
    losses = {k: float(np.mean(x)) for k,x in squared_errors.items()}
    ranked = sorted(p, key=lambda k: (losses[k],k))
    best=ranked[0]
    # The lowest probe loss was itself selected from this set. Protect
    # against the best-of-many effect by correcting across *all possible*
    # candidate pairs, not just the comparisons made after picking a winner.
    # A 2-model experiment retains the previous nominal threshold.
    from statistics import NormalDist
    normal = NormalDist()
    familywise_comparisons=max(1, len(p)*(len(p)-1)//2)
    if minimum_z_score == 0:
        familywise_z=0.0
    else:
        nominal_two_sided_alpha=2.*normal.cdf(-minimum_z_score)
        familywise_z=normal.inv_cdf(1.-nominal_two_sided_alpha/(2.*familywise_comparisons))
    # HAC bandwidth increases with the observed sample size; fixed lag 2 can
    # falsely overstate certainty about time-dependent physical residuals.
    hac_max_lag=min(len(y)-1, max(2, int(round(len(y)**(1./3.)))))
    comparisons=[]
    unresolved=[]
    for alt in ranked[1:]:
        advantage = squared_errors[alt] - squared_errors[best]
        delta = float(np.mean(advantage))
        centered=advantage-delta
        n=len(y)
        # Newey-West short-lag covariance on the *paired* loss difference.
        lag=hac_max_lag
        var=float(centered @ centered)/n
        for h in range(1,lag+1):
            var += 2.0*(1.0-h/(lag+1))*float(centered[h:] @ centered[:-h])/n
        se=float(np.sqrt(max(var,0.0)/n))
        relative=delta/max(losses[alt],1e-20)
        decisive=bool(delta>max(1e-14,minimum_relative_mse_gain*max(losses[alt],1e-14))
                      and delta>familywise_z*se)
        if not decisive:unresolved.append(alt)
        comparisons.append({"axis":alt,"best_axis":best,
                            "paired_mean_loss_advantage":delta,
                            "paired_hac_standard_error":se,
                            "relative_loss_advantage":relative,
                            "decisively_worse_than_best":decisive})
    resolved=not unresolved
    return {"decision_status":"DISCRIMINATING_PROBE_DECISIVE" if resolved else "DISCRIMINATING_PROBE_INDETERMINATE",
            "decision_axis":best if resolved else None,
            "unresolved_axes":([best]+unresolved if unresolved else []),
            "ranked_axes":ranked,"mse_by_frozen_axis":losses,
            "paired_comparisons":comparisons,
            "decision_thresholds":{"minimum_relative_mse_gain":minimum_relative_mse_gain,
                                   "minimum_z_score":minimum_z_score,
                                   "familywise_corrected_z_score":familywise_z,
                                   "familywise_comparisons":familywise_comparisons,
                                   "hac_max_lag":hac_max_lag},
            "physical_causality_established":False,"refit_performed":False}



def score_frozen_blind_portfolio(*, observed, frozen_predictions, primary_model_id):
    """Domain-neutral assessment of *already frozen* aligned numeric predictions.

    Mathematical computation belongs to this existing numeric module.  It does
    not fit, revise, manufacture hypotheses, or decide scientific provenance.
    All models see exactly the same previously sequestered observations.
    """
    import numpy as np
    y=np.asarray(observed,dtype=float)
    p={str(k):np.asarray(v,dtype=float) for k,v in frozen_predictions.items()}
    if y.ndim!=1 or len(y)<5 or not np.all(np.isfinite(y)):
        raise ValueError('at least five finite blind targets required')
    if len(p)<3 or primary_model_id not in p:
        raise ValueError('primary, baseline, and null control predictions required')
    if any(v.shape!=y.shape or not np.all(np.isfinite(v)) for v in p.values()):
        raise ValueError('frozen predictions must be aligned finite vectors')
    losses={k:float(np.mean((y-v)**2)) for k,v in p.items()}
    from source.organs.mathematics.scientific_axis_space import frozen_prediction_probe_comparison
    significance=frozen_prediction_probe_comparison(
        observed=y,
        frozen_predictions=p,
        minimum_relative_mse_gain=0.01,
        minimum_z_score=1.96,
    )
    return {
        'mse_by_model':losses,
        'rmse_by_model':{k:float(np.sqrt(v)) for k,v in losses.items()},
        'primary_model_id':primary_model_id,
        'primary_mse':losses[primary_model_id],
        'predictive_comparison':significance,
        'prediction_fitting_after_reveal':False,
        'physical_causality_established':False,
    }


def build_observational_competition(*, numeric_predictions, future_times, max_probe_times=8):
    """Pre-reveal numerical competition over EVERY executable frozen model.

    Existing prediction engines, not this function, generate all hypotheses.
    This domain-neutral mathematical component computes disagreement and
    prospective observation locations from already frozen responses. Disagreement
    is NOT expected information gain, mechanism-family diversity, or truth.
    """
    times = np.asarray(future_times, dtype=float)
    if times.ndim != 1 or not len(times) or not np.isfinite(times).all():
        raise ValueError('finite future sampling times required')
    if not isinstance(numeric_predictions, dict) or not numeric_predictions:
        raise ValueError('frozen prediction channels required')
    channels = {}
    for response, raw_models in sorted(numeric_predictions.items()):
        if not isinstance(raw_models, dict) or not raw_models:
            raise ValueError('each response requires executable frozen models')
        models = {str(name):np.asarray(values, dtype=float) for name,values in raw_models.items()}
        if any(values.shape != times.shape or not np.isfinite(values).all() for values in models.values()):
            raise ValueError('incompatible or nonfinite frozen predictions')
        names = sorted(models)
        pairs = []
        profile = np.zeros(len(times), dtype=float)
        # Scale by the existing prediction magnitude; no target statistics enter.
        scale = max(np.finfo(float).tiny, *(float(np.sqrt(np.mean(x*x))) for x in models.values()))
        for i, left in enumerate(names):
            for right in names[i+1:]:
                distance = np.abs(models[left]-models[right]) / scale
                if not np.isfinite(distance).all():
                    raise ValueError('nonfinite disagreement')
                profile = np.maximum(profile, distance)
                pairs.append({'left':left, 'right':right,
                    'normalized_rms_disagreement':float(np.sqrt(np.mean(distance**2))),
                    'numerically_coincident':bool(float(np.sqrt(np.mean(distance**2))) <= 1e-10)})
        if pairs and float(np.max(profile)) > 0:
            ranked = sorted(range(len(times)), key=lambda index:(-float(profile[index]),index))
            selected = sorted(ranked[:max(1,min(int(max_probe_times),len(times)))])
        else:
            selected = []
        channels[str(response)] = {
            'candidate_ids':names,
            'candidate_count':len(names),
            'pairwise_prediction_disagreements':pairs,
            'probe_time_indices':selected,
            'probe_times':[float(times[i]) for i in selected],
            'probe_disagreement_scores':[float(profile[i]) for i in selected],
            'status': ('PREDICTIONS_COINCIDE_NEW_INDEPENDENT_OBSERVABLE_REQUIRED'
                if len(names)<2 or not selected else 'DISCRIMINATING_OBSERVATIONS_IDENTIFIED'),
            'next_required_evidence': 'INDEPENDENT_POSTFREEZE_MEASUREMENTS',
        }
    return {
        'schema':'atlas-frozen-observational-competition/v1',
        'status':'RESEARCH_LOCAL_PREDICTION_COMPETITION_FROZEN',
        'channels':channels,
        'selection_metric':'NORMALIZED_PREDICTION_DISAGREEMENT_NOT_EIG',
        'all_executable_competitors_retained':True,
        'fixed_hypothesis_count_required':False,
        'physical_mechanism_diversity_proven':False,
        'new_scientific_law_established':False,
        'future_response_access':False,
    }


def adjudicate_observational_competition(*, frozen_competition, numeric_predictions, measured_responses):
    """Compare pre-existing hypotheses AFTER reveal without refitting/erasure."""
    from source.organs.mathematics.scientific_axis_space import frozen_prediction_probe_comparison
    if frozen_competition.get('schema') != 'atlas-frozen-observational-competition/v1':
        raise ValueError('frozen observational competition receipt required')
    channels = {}
    for response, frozen in sorted(frozen_competition['channels'].items()):
        y=np.asarray(measured_responses[response], dtype=float)
        p={k:np.asarray(v,dtype=float) for k,v in numeric_predictions[response].items()}
        if set(p)!=set(frozen['candidate_ids']):
            raise ValueError('pre-reveal candidate portfolio changed')
        if y.ndim != 1 or len(y)<5 or not np.isfinite(y).all():
            raise ValueError('at least five finite measured observations required')
        if any(v.shape!=y.shape or not np.isfinite(v).all() for v in p.values()):
            raise ValueError('measured and predicted response axes must align')
        losses={k:float(np.mean((y-v)**2)) for k,v in p.items()}
        if len(p)>=2:
            decision=frozen_prediction_probe_comparison(y,p)
        else:
            decision={'decision_status':'DISCRIMINATING_PROBE_INDETERMINATE',
                'decision_axis':None,'unresolved_axes':sorted(p),
                'reason':'ONE_EXECUTABLE_MODEL_CANNOT_DISCRIMINATE'}
        channels[response]={
            'mse_by_frozen_candidate':losses,
            'selection':decision,
            'scientific_claim':'OBSERVED_PREDICTIVE_COMPARISON_NOT_MECHANISM_PROOF',
            'all_competitors_retained':True,
        }
    return {
        'schema':'atlas-revealed-observational-competition/v1',
        'status':'POSTFREEZE_PREDICTION_DISCRIMINATION_EVALUATED',
        'channels':channels,
        'mechanism_identification_established':False,
        'scientific_law_established':False,
        'reveal_used_to_refit':False,
        'next_required_evidence':'INDEPENDENT_WORLD_OR_CAUSAL_INTERVENTION',
    }


def decompose_frozen_prediction_gain(*, observed_response, incumbent_prediction, revised_prediction):
    """Exact finite-sample transfer accounting for any pair of frozen predictions.

    Inputs must refer to already measured responses. The increment is the FULL
    prediction difference, including changes in incumbent coefficients after a
    refit; this is not falsely attributed to the new axis alone. In an unseen
    world E[(y-f0)*(f1-f0)] is unknown until target outcomes are measured, so
    this identity never certifies prospective transfer from geometry alone.
    """
    from source.organs.foundation.schema import digest_payload
    y = np.asarray(observed_response, dtype=float)
    baseline = np.asarray(incumbent_prediction, dtype=float)
    revised = np.asarray(revised_prediction, dtype=float)
    if (y.ndim != 1 or y.size == 0 or baseline.shape != y.shape
            or revised.shape != y.shape or not all(np.all(np.isfinite(v))
                                                   for v in (y, baseline, revised))):
        raise ValueError('prediction gain requires matching nonempty finite observed vectors')
    residual = y - baseline
    correction = revised - baseline
    alignment = float(np.mean(residual * correction))
    energy = float(np.mean(correction * correction))
    observed_gain = float(np.mean(residual * residual)
                          - np.mean((y - revised) ** 2))
    moment_gain = 2.0 * alignment - energy
    payload = {
        'schema': 'atlas-frozen-prediction-gain-moments/v1',
        'status': 'OBSERVED_RESPONSES_REQUIRED_NOT_PROSPECTIVE_CERTIFICATION',
        'residual_correction_alignment': alignment,
        'prediction_correction_energy': energy,
        'identity_implied_absolute_mse_gain': moment_gain,
        'observed_absolute_mse_gain': observed_gain,
        'identity_numerical_error': abs(moment_gain - observed_gain),
        'positive_transfer_observed': bool(observed_gain > 0.0),
        'revised_minus_incumbent_is_full_correction': True,
        'future_residual_alignment_known': False,
        'new_scientific_law_established': False,
    }
    return {**payload, 'digest': digest_payload(payload)}


def grouped_forward_axis_evidence(response, incumbent_axes, candidate_axes, group_ids):
    """Research-only leave-one-observed-world-out axis transfer.

    The study/group identifiers come only from TRAINING provenance. Every fold
    learns numerical scaling and coefficients from *other* whole groups. The
    procedure neither calls a domain-specific model nor reads future responses.
    Inconsistent group gains nominate a missing regime coordinate; they do not
    reject an axis universally. Group labels themselves never become a numeric
    causal coordinate or a physical theory.
    """
    from source.organs.foundation.schema import digest_payload
    y=np.asarray(response,dtype=float)
    if y.ndim != 1 or not np.all(np.isfinite(y)):
        raise ValueError('grouped transfer needs finite training responses')
    n=len(y)
    if len(group_ids)!=n:
        raise ValueError('group identifiers must align with training response')
    tags=[str(x) for x in group_ids]
    groups=sorted(set(tags))
    if len(groups)<3:
        raise ValueError('grouped transfer requires at least three observed training worlds')
    full={**dict(incumbent_axes),**dict(candidate_axes)}
    if set(incumbent_axes)&set(candidate_axes):
        raise ValueError('candidate names must not reuse incumbent names')
    raw={str(k):np.asarray(v,dtype=float) for k,v in full.items()}
    if any(z.shape!=(n,) or not np.all(np.isfinite(z)) for z in raw.values()):
        raise ValueError('grouped transfer axis size or finiteness mismatch')
    tags=np.asarray(tags,dtype=object)
    output={}
    keys=sorted(str(k) for k in incumbent_axes)
    for extra in sorted(str(k) for k in candidate_axes):
        gains={}; before={}; after={}; moments={}
        for g in groups:
            tr=tags!=g; ev=~tr
            if int(np.sum(tr))<=len(keys)+4 or int(np.sum(ev))<5:
                continue
            # All normalization is fitted inside this fold on other worlds.
            def norm(k):
                z=raw[k];scale=float(np.std(z[tr]));
                if scale<=1e-14*max(1.,float(np.max(np.abs(z[tr])))):
                    return np.zeros_like(z)
                return (z-float(np.mean(z[tr])))/scale
            b=np.column_stack((np.ones(n),*(norm(k) for k in keys)))
            aug=np.column_stack((b,norm(extra)))
            p=np.linalg.lstsq(b[tr],y[tr],rcond=None)[0]
            q=np.linalg.lstsq(aug[tr],y[tr],rcond=None)[0]
            old=float(np.mean((y[ev]-b[ev]@p)**2))
            new=float(np.mean((y[ev]-aug[ev]@q)**2))
            before[g]=old;after[g]=new
            gains[g]=float((old-new)/max(old,1e-20))
            # A leave-one-WHOLE-world-out diagnostic: the target group's
            # responses are used only after both models were fitted elsewhere.
            moments[g]=decompose_frozen_prediction_gain(
                observed_response=y[ev], incumbent_prediction=b[ev]@p,
                revised_prediction=aug[ev]@q)
        vals=list(gains.values())
        if len(vals)<3:
            status='INSUFFICIENT_GROUP_EVIDENCE'
        elif np.mean(vals)>=.005 and min(vals)>=-.02:
            status='GROUP_TRANSFER_SUPPORTED_PROVISIONAL'
        elif max(vals)>0.02 and min(vals)<-.02:
            status='REGIME_DEPENDENT_TRANSFER_MISSING_COORDINATE'
        else:
            status='GROUP_TRANSFER_NOT_SUPPORTED'
        output[extra]={
            'status':status,
            'groups_evaluated':len(vals),
            'gain_by_training_world':gains,
            'incumbent_mse_by_world':before,
            'augmented_mse_by_world':after,
            'prediction_correction_moments_by_training_world':moments,
            'moments_are_post_evaluation_diagnostics_not_target_blind_forecasts':True,
            'mean_relative_mse_gain':float(np.mean(vals)) if vals else None,
            'worst_relative_mse_gain':float(min(vals)) if vals else None,
            'future_worlds_read':False,
            'numeric_group_label_used_as_causal_axis':False,
        }
    core={
        'schema':'atlas-observed-world-group-transfer/v1',
        'status':'GROUPED_TRAIN_ONLY_TRANSFER_ASSESSMENT',
        'available_training_groups':groups,
        'candidate_assessments':output,
        'unobserved_regime_is_a_measured_fact':False,
        'scientific_promotion':False,
        'independent_future_responses_used':False,
    }
    return {**core,'digest':digest_payload(core)}



def screen_measurable_regime_descriptors(*, observed_axes, observed_world_ids,
                                         world_gain_by_candidate, null_permutations=96):
    """Nominate measured CONTEXT for unresolved whole-world transfer, not a law.

    All inputs must belong to the previously observed training worlds. Each
    measured axis becomes a candidate *world descriptor* via its within-world
    median. Predictions are evaluated by leave-one-whole-world-out; the best
    descriptor is compared against a maximum-over-descriptors permutation null
    (accounting for searching many axes). No unknown zeta receives a fabricated
    numerical value. No context descriptor becomes causal/canonical here.
    """
    from source.organs.foundation.schema import digest_payload
    from itertools import permutations
    groups=np.asarray([str(t) for t in observed_world_ids],dtype=object)
    worlds=sorted(set(groups.tolist()))
    n=len(groups)
    if any(np.asarray(z).shape != (n,) or not np.all(np.isfinite(z))
           for z in observed_axes.values()):
        raise ValueError('all regime descriptors require measured finite training rows')
    if len(worlds)<5:
        result={'schema':'atlas-measurable-transfer-regime-screen/v1',
                'status':'INSUFFICIENT_INDEPENDENT_TRAINING_WORLDS',
                'training_world_count':len(worlds),'nominees':[],
                'independent_future_responses_used':False,'law_established':False}
        return {**result,'digest':digest_payload(result)}
    axes=sorted(str(k) for k in observed_axes)
    # Group summaries are *measured* coordinates and use no response data.
    summaries={k:np.array([np.median(np.asarray(observed_axes[k],dtype=float)[groups==w])
                            for w in worlds],dtype=float) for k in axes}
    def cv_gain(x,y):
        errors=[];refs=[]
        for j in range(len(y)):
            mask=np.arange(len(y))!=j
            xm=float(np.mean(x[mask])); xs=float(np.std(x[mask]))
            ym=float(np.mean(y[mask])); ys=float(np.std(y[mask]))
            xx=(x[mask]-xm)/xs if xs>1e-12*max(1.,abs(xm)) else np.zeros(mask.sum())
            xv=(x[j]-xm)/xs if xs>1e-12*max(1.,abs(xm)) else 0.
            # One-parameter ridge stabilizes tiny scientific world portfolios.
            slope=float(np.dot(xx,y[mask]-ym)/(np.dot(xx,xx)+1.))
            errors.append((float(y[j])-(ym+slope*xv))**2)
            refs.append((float(y[j])-ym)**2)
        return float(1.-sum(errors)/max(sum(refs),1e-30))
    candidates=[]
    for source,values in sorted(world_gain_by_candidate.items()):
        if set(values)!=set(worlds):
            continue
        raw_y=np.array([float(values[w]) for w in worlds],dtype=float)
        if not np.all(np.isfinite(raw_y)):
            continue
        # Large negative relative gains have a valid meaning but could otherwise
        # dominate all group comparisons by scale alone.
        target=np.arcsinh(raw_y)
        scores={k:cv_gain(v,target) for k,v in summaries.items() if np.std(v)>1e-12}
        if not scores:
            continue
        ranking=sorted(scores, key=lambda k:(-scores[k],k))
        best=ranking[0]
        # Fixed local PRNG derived from TRAIN-only data; no holdout, no clocks.
        seed=int(digest_payload({'groups':worlds,'target':target.tolist(),
                                 'axes':axes})[:12],16)%(2**32)
        rng=np.random.default_rng(seed)
        null=[]
        for _ in range(int(null_permutations)):
            shifted=target[rng.permutation(len(target))]
            null.append(max(cv_gain(v,shifted) for v in summaries.values()
                            if np.std(v)>1e-12))
        p=(1+sum(v>=scores[best] for v in null))/(1+len(null))
        admitted=bool(scores[best]>0.05 and p<=0.05)
        candidates.append({
            'unresolved_source_candidate':source,
            'measurable_world_descriptor':best,
            'measurement_definition':'MEDIAN_OF_MEASURED_TRAIN_ONLY_AXIS_WITHIN_WORLD',
            'world_descriptor_values_by_training_world':dict(zip(worlds,map(float,summaries[best]))),
            'leave_one_world_out_relative_gain':scores[best],
            'maximum_axis_search_permutation_p':float(p),
            'axis_candidates_evaluated':len(scores),
            'status':('PROVISIONAL_MEASURABLE_CONTEXT_NOMINATED' if admitted
                      else 'MEASURED_CONTEXT_NOT_IDENTIFIED'),
            'alternatives_retained':ranking,
            'future_world_values_imputed':False,
            'causal_identity_established':False,
            'independent_world_confirmation':False,
        })
    # Multiple unresolved sources were also discovered on the same training
    # worlds: correct across those source-level screens, not only across the
    # descriptors considered within each source (maximum-statistic null).
    source_tests=max(1,len(candidates))
    for item in candidates:
        adjusted=min(1.,item['maximum_axis_search_permutation_p']*source_tests)
        item['across_unresolved_sources_adjusted_p']=adjusted
        item['status']=('PROVISIONAL_MEASURABLE_CONTEXT_NOMINATED'
                        if item['leave_one_world_out_relative_gain']>0.05
                        and adjusted<=0.05 else 'MEASURED_CONTEXT_NOT_IDENTIFIED')
    status=('PROVISIONAL_CONTEXT_NOMINATED_FOR_INDEPENDENT_TEST'
            if any(x['status']=='PROVISIONAL_MEASURABLE_CONTEXT_NOMINATED' for x in candidates)
            else 'MEASURABLE_REGIME_UNRESOLVED_NEW_WORLDS_REQUIRED')
    body={'schema':'atlas-measurable-transfer-regime-screen/v1','status':status,
          'training_world_count':len(worlds),'null_maximum_over_all_tested_axes':True,
          'nominees':candidates,'unknown_regime_not_assigned_a_number':True,
          'independent_future_responses_used':False,'law_established':False}
    return {**body,'digest':digest_payload(body)}


def navigate_interdisciplinary_research_space(
    *, training_response, incumbent_axes, available_axes, axis_domains,
    research_goal="reduce forward prediction residual",
    pulse_axis_budget=24, pulse_bridge_budget=16, axis_costs=None,
    observed_training_world_ids=None,
):
    """Plan one evidence-directed research pulse without discarding the frontier.

    This is numerical *research navigation*, not a physical-law verifier. Only
    training observations enter. The prefix chooses an exploration neighborhood;
    later chronological folds assess marginal value against the complete
    incumbent. Cross-domain products are typed as provisional dimensionless
    observational proxies, never automatically physical laws or new operators.
    Existing research/experiment owners retain all promotion and action authority.
    """
    from source.organs.foundation.schema import digest_payload
    from collections import Counter
    import math

    y = np.asarray(training_response, dtype=float)
    if y.ndim != 1 or not np.all(np.isfinite(y)):
        raise ValueError("training_response must be a finite one-dimensional series")
    n = len(y)
    if int(pulse_axis_budget) < 1 or int(pulse_bridge_budget) < 0:
        raise ValueError("pulse budgets must be finite positive per-pulse resource limits")
    if set(available_axes) & set(incumbent_axes):
        raise ValueError("available axes must be different from incumbent axes")
    if len(available_axes) != len(set(available_axes)):
        raise ValueError("duplicate axis identifiers")
    raw = {}
    for axis, values in {**dict(incumbent_axes), **dict(available_axes)}.items():
        z = np.asarray(values, dtype=float)
        if z.shape != (n,) or not np.all(np.isfinite(z)):
            raise ValueError(f"axis {axis!r} must have exactly {n} finite measurements")
        raw[str(axis)] = z
    if any(not str(a).strip() for a in raw):
        raise ValueError("axis IDs must be nonempty")
    metadata = {}
    for axis in available_axes:
        value = axis_domains.get(axis, ())
        if isinstance(value, str):
            domains = [value.strip()] if value.strip() else []
        else:
            domains = sorted({str(v).strip() for v in value if str(v).strip()})
        metadata[str(axis)] = tuple(domains)
    costs = {str(a): float((axis_costs or {}).get(a, 1.0)) for a in available_axes}
    if any(not math.isfinite(x) or x <= 0 for x in costs.values()):
        raise ValueError("axis costs must be finite and positive")

    def _seal(body):
        return {**body, "digest": digest_payload(body)}

    if n < 40:
        return _seal({
            "schema": "atlas-interdisciplinary-research-navigation/v1",
            "status": "MORE_TRAINING_EVIDENCE_REQUIRED",
            "research_goal": str(research_goal), "observed_axis_count": len(raw),
            "deferred_axis_ids": sorted(str(x) for x in available_axes),
            "next_action": "REQUEST_GROUNDED_MEASUREMENTS",
            "new_law_established": False, "scientific_promotion": False,
            "independent_future_responses_used": False,
        })

    # Normalization uses an early prefix only and is safe even for SI-scale
    # coordinates (e.g. 1e-20). The order of samples is preserved.
    prefix = max(25, int(.50*n))
    def scaled(axis):
        z = raw[axis]
        scale = float(np.max(np.abs(z[:prefix])))
        if scale == 0:
            return np.zeros_like(z)
        zr = z / scale
        mean = float(np.mean(zr[:prefix]))
        std = float(np.std(zr[:prefix]))
        return (zr-mean)/std if std > 1e-12 else np.zeros_like(z)

    incumbent = {str(k): scaled(str(k)) for k in incumbent_axes}
    measured = {str(k): scaled(str(k)) for k in available_axes}
    base = np.column_stack([np.ones(prefix), *(incumbent[k][:prefix] for k in sorted(incumbent))])
    coef = np.linalg.lstsq(base, y[:prefix], rcond=None)[0]
    residual = y[:prefix]-base@coef
    res_norm = float(np.linalg.norm(residual))
    y_norm = float(np.linalg.norm(y[:prefix]-float(np.mean(y[:prefix]))))
    # An exactly explained baseline has no scientific residual frontier.
    if res_norm <= 1e-10 * max(y_norm, 1e-300):
        res_norm = 0.0

    def partial_signal(z):
        # Explicitly residualize on the *whole* incumbent so that a duplicate
        # of an old coordinate cannot masquerade as new knowledge.
        clean = z[:prefix]-base@np.linalg.lstsq(base, z[:prefix], rcond=None)[0]
        denom = float(np.linalg.norm(clean))*res_norm
        return abs(float(clean@residual))/denom if denom > 1e-20 else 0.0

    priority = {}
    nonlinear_signal = {}
    linear_signal = {}
    for name, z in measured.items():
        # The squared channel detects even/zero-linear-correlation patterns.
        squared = z*z
        linear_signal[name] = partial_signal(z)
        nonlinear_signal[name] = partial_signal(squared)
        priority[name] = max(linear_signal[name], nonlinear_signal[name])

    # Navigation selects a finite local neighborhood, but preserves all other
    # source axes and bridge families as DEFERRED, never FALSE. Reserve fair
    # attention to different scientific domains before ranking by residual.
    axes_sorted = sorted(measured, key=lambda a: (-priority[a], a))
    shortlisted = []
    domain_groups = {}
    for axis in axes_sorted:
        group = metadata[axis][0] if metadata[axis] else "UNSPECIFIED"
        domain_groups.setdefault(group, []).append(axis)
    for group in sorted(domain_groups):
        if len(shortlisted) >= int(pulse_axis_budget):
            break
        shortlisted.append(domain_groups[group][0])
    shortlisted.extend(a for a in axes_sorted if a not in shortlisted)
    shortlisted = shortlisted[:int(pulse_axis_budget)]
    shortlisted_set = set(shortlisted)

    # Search for an *unmeasured relation* between known domain coordinates by
    # composing existing dimensionaless observational proxies. Physics and
    # canonical axis birth remain strictly unclaimed. Pair discovery is bounded
    # by the pulse budget and driven by early-prefix residuals, not by holdout.
    pool = shortlisted  # one bounded research pulse, no hard global axis ceiling
    bridge_pool = []
    for i, first in enumerate(pool):
        for second in pool[i+1:]:
            if not metadata[first] or not metadata[second]:
                continue  # a missing domain label cannot establish a bridge
            if set(metadata[first]) & set(metadata[second]):
                continue
            pair = measured[first]*measured[second]
            sig = partial_signal(pair)
            bridge_pool.append((sig, first, second, pair))
    bridge_pool.sort(key=lambda r: (-r[0], r[1], r[2]))
    bridges = bridge_pool[:int(pulse_bridge_budget)]
    feature_map = {a: measured[a] for a in shortlisted}
    for _, left, right, vec in bridges:
        feature_map[f"CROSS::{left}::{right}"] = vec
    result = chronological_candidate_axis_evidence(
        y, feature_map, incumbent,
    )

    group_evidence=(grouped_forward_axis_evidence(
        y, incumbent, feature_map, observed_training_world_ids)
        if observed_training_world_ids is not None else None)
    ranked = []
    for name, evidence in result["candidate_evidence"].items():
        is_bridge = name.startswith("CROSS::")
        parts = name.split("::") if is_bridge else [name]
        domains = sorted(set().union(*(set(metadata[p]) for p in (parts[1:] if is_bridge else parts))))
        cost = (sum(costs[p] for p in parts[1:]) if is_bridge else costs[name])
        gain = float(evidence["mean_relative_mse_gain"])
        worst = float(evidence["worst_relative_mse_gain"])
        confidence = bool(evidence["trusted_for_attention"])
        transfer = (group_evidence['candidate_assessments'].get(name)
                    if group_evidence is not None else None)
        ranked.append({
            "candidate_id": name,
            "candidate_type": "CROSS_DOMAIN_INTERACTION_PROXY" if is_bridge else "OBSERVED_COORDINATE",
            "domain_ids": domains,
            "source_axis_ids": parts[1:] if is_bridge else [name],
            "early_prefix_attention_signal": (next((s for s,a,b,_ in bridges if name == f"CROSS::{a}::{b}"),0.0)
                                                if is_bridge else priority[name]),
            "mean_forward_relative_mse_gain": gain,
            "worst_forward_relative_mse_gain": worst,
            "forward_gain_by_fold": list(evidence["relative_mse_gain_by_forward_fold"]),
            "identifiability_fraction": float(evidence.get("identifiability_fraction_against_full_incumbent", 0)),
            "research_cost_units": cost,
            "priority_gain_per_cost": gain/cost,
            "evidence_state": "POSITIVE_TRAIN_ONLY" if confidence else "INSUFFICIENT_OR_NEGATIVE",
            "observed_world_transfer": transfer,
            "general_cross_world_law_admitted": False,
            "physical_interpretation_verified": False,
            "independent_world_evidence": False,
        })
    ranked.sort(key=lambda c: (-bool(c["evidence_state"]=="POSITIVE_TRAIN_ONLY"),
                               -c["priority_gain_per_cost"], c["candidate_id"]))
    positive = [c for c in ranked if c["evidence_state"]=="POSITIVE_TRAIN_ONLY"]
    near_equiv = result.get("candidate_equivalent_pairs_on_train", [])
    nonlinear_open = [a for a in shortlisted if
                      nonlinear_signal[a] > max(.15, 1.5*linear_signal[a])]
    nonlinear_open.sort(key=lambda a: (-nonlinear_signal[a], a))
    # An unresolved strong nonlinear cue should not be hidden merely because
    # one unrelated extra linear proxy happened to win a small noisy fold.
    strong_forward_gain = max((c["mean_forward_relative_mse_gain"] for c in positive), default=0.0)
    operator_gap = bool(nonlinear_open and
                        max(nonlinear_signal[a]**2 for a in nonlinear_open) - strong_forward_gain > .20)
    if operator_gap:
        next_action = "REQUEST_EXISTING_OPERATOR_LANGUAGE_BIRTH_IN_LOCAL_REGION"
    elif positive:
        next_action = "FREEZE_RESEARCH_CANDIDATE_AND_REQUEST_INDEPENDENT_VALIDATION"
    elif near_equiv:
        next_action = "REQUEST_DISCRIMINATING_MEASUREMENT"
    elif (len(shortlisted_set) < len(available_axes)) or len(bridge_pool)>len(bridges):
        next_action = "EXPLORE_DEFERRED_INTERDISCIPLINARY_REGION"
    else:
        next_action = "REQUEST_NEW_COORDINATE_OR_MEASUREMENT"
    # A longitudinal success that fails between whole worlds is evidence for
    # an unresolved *regime*, not a universal law or an invalid axis.
    # A sign reversal across WHOLE WORLDS remains a missing-regime question
    # even when an additional axis did not win the within-world scalar search.
    unstable = [c['candidate_id'] for c in ranked
                if c.get('observed_world_transfer') and
                c['observed_world_transfer']['status']=='REGIME_DEPENDENT_TRANSFER_MISSING_COORDINATE']
    if unstable and next_action == 'FREEZE_RESEARCH_CANDIDATE_AND_REQUEST_INDEPENDENT_VALIDATION':
        next_action='REQUEST_MEASURABLE_TASK_REGIME_OR_NEW_DISCRIMINATING_WORLD'
    # An unexplained reversal between whole measured worlds nominates an
    # unresolved research OBJECT (not a guessed numerical latent variable).
    # The world evidence remains attributable to each source coordinate.
    # A fresh experiment must identify measurable descriptors for that object.
    from source.organs.foundation.schema import digest_payload
    missing_regime_obligations=[]
    for candidate_id in unstable:
        g=next(c['observed_world_transfer'] for c in ranked if c['candidate_id']==candidate_id)
        group_differences=dict(g['gain_by_training_world'])
        spec={
            'source_candidate_id':candidate_id,
            'status':'UNRESOLVED_RESEARCH_OBJECT_NOT_AN_ADMITTED_AXIS',
            'research_symbol':'zeta::'+digest_payload({'candidate':candidate_id,'group_evidence':group_differences})[:16],
            'observed_training_world_evidence':group_differences,
            'required_next_measurements':[
                'MEASURABLE_WORLD_CONTEXT_AND_REPRESENTATION_GEOMETRY',
                'INDEPENDENT_NEW_WORLDS_ACROSS_OBSERVED_REGIMES',
                'PRE_FROZEN_CONDITIONAL_TRANSFER_PREDICTIONS',
                'PREFREEZE_RESIDUAL_CORRECTION_ALIGNMENT_AND_ENERGY_FORECAST',
            ],
            'value_assigned_without_evidence':False,
            'law_admitted':False,
        }
        missing_regime_obligations.append(spec)
    # World-level descriptor nomination is a separate TRAIN-only research
    # obligation. It cannot create a measured zeta or certify a physical law.
    measurable_regime_screen = (screen_measurable_regime_descriptors(
        observed_axes=raw,
        observed_world_ids=observed_training_world_ids,
        world_gain_by_candidate={o['source_candidate_id']:
                                 o['observed_training_world_evidence']
                                 for o in missing_regime_obligations},
    ) if missing_regime_obligations else None)
    # `axis_domains` is supplied provenance, not a claim of genuine linkage.
    domain_count = Counter(d for ds in metadata.values() for d in ds)
    summary = {
        "schema": "atlas-interdisciplinary-research-navigation/v1",
        "status": "TRAIN_ONLY_RESEARCH_COURSE_PROPOSED",
        "research_goal": str(research_goal),
        "compass": "REDUCE_FORWARD_RESIDUAL_RELATIVE_TO_FULL_INCUMBENT_WITHOUT_HOLDOUT_LEAKAGE",
        "observed_axis_count": len(raw),
        "available_domain_counts": dict(sorted(domain_count.items())),
        "evaluation_prefix_length": prefix,
        "measured_axis_count": len(available_axes),
        "evaluated_axis_ids": sorted(shortlisted_set),
        "deferred_axis_ids": sorted(set(measured)-shortlisted_set),
        "nonlinear_unresolved_axis_ids": nonlinear_open,
        "nonlinear_operator_birth_required": operator_gap,
        "evaluated_cross_domain_proxy_count": len(bridges),
        "deferred_cross_domain_proxy_count_within_local_pool": len(bridge_pool)-len(bridges),
        "candidate_assessments": ranked,
        "observed_world_group_transfer": group_evidence,
        "regime_dependent_candidate_ids": unstable,
        "missing_regime_research_obligations": missing_regime_obligations,
        "measurable_regime_screen": measurable_regime_screen,
        "unmeasured_regime_cannot_be_assigned_a_numerical_value": True,
        "candidate_equivalent_pairs_on_train": near_equiv,
        "best_supported_candidate_id": positive[0]["candidate_id"] if positive else None,
        "course_decision": next_action,
        "next_action": next_action,
        "unresolved_obligations": [
            "INDEPENDENT_PHYSICAL_MEASUREMENT",
            "PHYSICAL_DIMENSION_AND_CAUSAL_SEMANTICS",
            "COMPARE_WITH_STRONG_EXTERNAL_BASELINE",
        ],
        "deferred_regions_are_false": False,
        "early_prefix_used_for_locality_only": True,
        "later_chronological_folds_used_for_attentional_evidence": True,
        "independent_future_responses_used": False,
        "automatic_new_operator_created": False,
        "new_law_established": False,
        "scientific_promotion": False,
    }
    return _seal(summary)


# F22: research-frontier navigation when *no joint measurement* yet exists.
# The graph is constructed only from supplied evidence-bearing relations. An
# open two-hop junction nominates a discriminating observation, not a law.
def map_unmeasured_interdisciplinary_gaps(
    *, axis_domains, grounded_relations, known_joint_observations=(),
    pulse_budget=16, research_goal="unknown cross-domain mechanisms",
):
    from source.organs.foundation.schema import digest_payload
    from collections import defaultdict
    from itertools import combinations
    if not 1 <= int(pulse_budget) <= 10000:
        raise ValueError("pulse_budget must be a finite positive research tranche")
    domains = {}
    for axis, labels in dict(axis_domains).items():
        if not isinstance(axis, str) or not axis.strip():
            raise ValueError("axis identities must be grounded nonempty strings")
        labels = (labels,) if isinstance(labels, str) else labels
        typed = tuple(sorted({str(label).strip() for label in labels if str(label).strip()}))
        if not typed:
            raise ValueError("each nominated axis needs a domain identity")
        domains[axis] = typed
    adjacency = defaultdict(dict)
    for relation in grounded_relations:
        if not isinstance(relation, dict):
            raise ValueError("grounded relations must be typed dictionaries")
        a, b = relation.get('axis_a'), relation.get('axis_b')
        evidence = relation.get('evidence_digest')
        if a not in domains or b not in domains or a == b:
            raise ValueError("relationship endpoints must identify different registered axes")
        if not isinstance(evidence, str) or len(evidence) != 64 or any(c not in '0123456789abcdef' for c in evidence.lower()):
            raise ValueError("relationship requires provenance digest, not inferred evidence")
        edge = tuple(sorted((a, b)))
        adjacency[a][b] = evidence
        adjacency[b][a] = evidence
    observed = set()
    for pair in known_joint_observations:
        if len(pair) != 2 or any(x not in domains for x in pair):
            raise ValueError("observed junction must bind two registered axes")
        observed.add(tuple(sorted(pair)))
    candidates = {}
    # Traverse measured/evidenced edges, not the Cartesian product of 655 axes.
    for center in sorted(adjacency):
        for left, right in combinations(sorted(adjacency[center]), 2):
            pair = tuple(sorted((left, right)))
            if pair in observed or right in adjacency[left]:
                continue
            if set(domains[left]) & set(domains[right]):
                continue
            row = candidates.setdefault(pair, {
                'candidate_id': 'OPEN_JUNCTION::' + '::'.join(pair),
                'axis_ids': list(pair), 'domain_ids': sorted(set(domains[left]) | set(domains[right])),
                'intermediate_axis_ids': [], 'source_relation_evidence_digests': [],
                'measured_joint_response': False,
                'numerical_gain_estimate': None,
                'evidence_class': 'GROUNDED_PATH_UNMEASURED_JUNCTION',
                'required_discriminating_evidence': 'JOINT_OBSERVATION_OR_CAUSAL_INTERVENTION',
                'new_law_established': False,
            })
            row['intermediate_axis_ids'].append(center)
            row['source_relation_evidence_digests'].extend((adjacency[center][left], adjacency[center][right]))
    rows = []
    for row in candidates.values():
        row['intermediate_axis_ids'] = sorted(set(row['intermediate_axis_ids']))
        row['source_relation_evidence_digests'] = sorted(set(row['source_relation_evidence_digests']))
        row['supporting_path_count'] = len(row['intermediate_axis_ids'])
        rows.append(row)
    rows.sort(key=lambda r: (-r['supporting_path_count'], r['candidate_id']))
    selected = rows[:int(pulse_budget)]
    result = {
        'schema': 'atlas-unmeasured-cross-domain-frontier/v1',
        'status': 'MEASUREMENT_OBLIGATIONS_PROPOSED' if selected else 'NO_GROUNDED_CROSS_DOMAIN_PATH',
        'research_goal': str(research_goal),
        'registered_axis_count': len(domains),
        'grounded_edge_count': sum(len(v) for v in adjacency.values()) // 2,
        'candidate_count': len(rows), 'evaluated_candidates': selected,
        'deferred_candidate_ids': [r['candidate_id'] for r in rows[int(pulse_budget):]],
        'missing_joint_data_is_negative_evidence': False,
        'numerical_improvement_without_measurements_claimed': False,
        'source_digest_is_world_attestation': False,
        'new_scientific_law_established': False,
    }
    return {**result, 'digest': digest_payload(result)}


def assess_research_practical_impact(*, application_goal, performance_metrics,
                                     deployment_constraints=()):
    """Research-local engineering compass; no societal benefit from MSE alone.

    Compare measured effects in their own units. Unknown/missing evidence stays
    UNKNOWN. Feasibility requires independent engineering/world qualification.
    """
    from source.organs.foundation.schema import digest_payload
    import math
    if not str(application_goal).strip():
        raise ValueError('application_goal must name an operational problem')
    rows = []
    blocked = []
    for item in performance_metrics:
        if not isinstance(item, dict) or not str(item.get('metric_id', '')).strip():
            raise ValueError('performance metrics must have a stable metric_id')
        metric_id = str(item['metric_id'])
        role = item.get('role', 'benefit')
        if role not in ('benefit', 'cost', 'safety'):
            raise ValueError('metric role must be benefit, cost or safety')
        direction = item.get('better')
        if direction not in ('higher', 'lower'):
            raise ValueError('metric direction required')
        vals = [item.get(k) for k in ('baseline', 'candidate', 'uncertainty')]
        evidence = item.get('evidence_digest')
        measured = (item.get('evidence_scope') in ('INDEPENDENT_REAL_MEASUREMENT', 'OBSERVED_RESEARCH_LOCAL')
                    and isinstance(evidence, str) and len(evidence) == 64
                    and all(c in '0123456789abcdef' for c in evidence.lower())
                    and all(isinstance(v, (int,float)) and math.isfinite(v) for v in vals)
                    and vals[2] >= 0)
        if measured:
            improvement = (vals[1] - vals[0]) * (1 if direction == 'higher' else -1)
            lower_bound = improvement - vals[2]
        else:
            improvement = lower_bound = None
            blocked.append(metric_id + ':MEASURED_EFFECT_UNAVAILABLE')
        rows.append({'metric_id':metric_id, 'role':role, 'unit':item.get('unit'),
                     'improvement':improvement, 'conservative_improvement':lower_bound,
                     'scope':item.get('evidence_scope','UNKNOWN'),
                     'measurement_available':measured,
                     'not_a_scientific_truth_probability':True})
    if not rows:
        blocked.append('NO_MEASURED_APPLICATION_METRICS')
    for constraint in deployment_constraints:
        metric_id = constraint.get('metric_id')
        row = next((r for r in rows if r['metric_id'] == metric_id), None)
        if row is None or not row['measurement_available']:
            blocked.append(f'{metric_id}:SAFETY_OR_COST_UNVERIFIED')
        elif row['conservative_improvement'] < float(constraint.get('minimum_conservative_improvement',0)):
            blocked.append(f'{metric_id}:CONSTRAINT_NOT_MET')
    observed_benefit = any(r['role']=='benefit' and r['measurement_available'] and
                           r['conservative_improvement'] > 0 for r in rows)
    if not observed_benefit:
        blocked.append('POSITIVE_BENEFIT_NOT_ESTABLISHED')
    status = ('PRELIMINARY_PRACTICAL_RESEARCH_CANDIDATE' if not blocked
              else 'PRACTICAL_APPLICATION_EVIDENCE_PENDING')
    result = {'schema':'atlas-research-practical-impact/v1', 'status':status,
              'application_goal':str(application_goal), 'metric_assessments':rows,
              'unresolved_obligations':sorted(set(blocked)),
              'independent_deployment_validation_established':False,
              'scientific_law_established':False,
              'utility_is_not_truth_probability':True}
    return {**result, 'digest':digest_payload(result)}



def map_observational_lawspace_landscape(
    *, observed_axes, observed_response, born_coordinates=(), future_axes=None,
    sample_semantics="INDEPENDENT_SAMPLES", regions_per_component=2,
    fold_count=5, random_seed=17031, ridge_penalty=8.0,
):
    """Describe *observed* multi-axis relations and their unresolved regions.

    Independent samples must not acquire causal lags by their row ordering.
    The only outcomes read are training outcomes. Born coordinates are typed,
    executable, pre-existing Atlas proposals; independent-world confirmation is
    deliberately outside this diagnostic. This is a research map, not a law.
    """
    from source.organs.foundation.schema import digest_payload

    if sample_semantics != "INDEPENDENT_SAMPLES":
        raise ValueError("landscape map requires explicitly independent samples; use the dynamic research path otherwise")
    if not isinstance(observed_axes, Mapping) or len(observed_axes) < 2:
        raise ValueError("at least two measured coordinates required")
    names = sorted(str(k) for k in observed_axes)
    if len(names) != len(observed_axes) or any(not k or k.startswith('atlas:event') for k in names):
        raise ValueError("invalid measured axis identifiers")
    y = np.asarray(observed_response, dtype=float)
    n = len(y)
    if n < 80 or y.shape != (n,) or not np.all(np.isfinite(y)):
        raise ValueError("at least 80 finite independent measured outcomes required")
    X = np.column_stack([np.asarray(observed_axes[k], dtype=float) for k in names])
    if X.shape != (n, len(names)) or not np.all(np.isfinite(X)):
        raise ValueError("all measured coordinates must be finite and have identical lengths")
    if fold_count < 3 or fold_count > 10 or int(regions_per_component) != 2 or ridge_penalty <= 0:
        raise ValueError("invalid bounded diagnostic budget")
    # Numerical coordinates are normalized from training measurements only.
    center = X.mean(axis=0)
    scale = X.std(axis=0)
    scale = np.where(scale > 1e-12, scale, 1.0)
    A = (X - center)/scale
    _, sv, vt = np.linalg.svd(A, full_matrices=False)
    P = A @ vt[:2].T
    total_variation = float(np.sum(sv * sv))
    explained = [float((sv[i]*sv[i]) / total_variation) if total_variation > 0 and i < len(sv) else 0.0 for i in range(2)]

    def ridge_fit_predict(train, valid, feature_matrix):
        F = feature_matrix[train]
        V = feature_matrix[valid]
        mean_x = F.mean(axis=0)
        centered = F-mean_x
        means_y = float(y[train].mean())
        penalty = float(ridge_penalty)*np.eye(centered.shape[1])
        w = np.linalg.solve(centered.T@centered+penalty, centered.T@(y[train]-means_y))
        return means_y+(V-mean_x)@w

    # No time interpretation: permutation of independent patients before CV.
    shuffle = np.random.default_rng(int(random_seed)).permutation(n)
    folds = [np.asarray(idx, dtype=int) for idx in np.array_split(shuffle, int(fold_count))]
    def out_of_fold(matrix):
        pred = np.empty(n, dtype=float)
        for validation in folds:
            mask = np.ones(n, dtype=bool)
            mask[validation] = False
            train = np.flatnonzero(mask)
            pred[validation] = ridge_fit_predict(train, validation, matrix)
        return pred

    baseline_pred = out_of_fold(A)
    residual = y-baseline_pred
    baseline_mse = float(np.mean(residual*residual))
    correlation = np.corrcoef(A.T)
    correlations = []
    for i, left in enumerate(names):
        for j in range(i+1, len(names)):
            val = float(correlation[i,j]) if np.isfinite(correlation[i,j]) else 0.0
            correlations.append({"axis_left": left, "axis_right": names[j], "pearson_r": val,
                                 "observational_only": True})
    correlations.sort(key=lambda t:(-abs(t["pearson_r"]),t["axis_left"],t["axis_right"]))

    born = []
    unprocessed_born = []
    for coordinate in born_coordinates:
        item = dict(coordinate)
        identifier = str(item.get('axis_id','')).strip()
        operation = str(item.get('operation',''))
        sources = [str(a) for a in item.get('source_axes', [])]
        if operation == 'POINTWISE_PRODUCT' and len(sources)==2 and all(s in names for s in sources):
            raw = X[:,names.index(sources[0])] * X[:,names.index(sources[1])]
        elif operation == 'TRAIN_PARAMETERIZED_GAUSSIAN_COORDINATE' and len(sources)==2 and all(s in names for s in sources):
            center_gauss = float(item['center'])
            width_gauss = float(item['width'])
            if not np.isfinite(center_gauss) or not np.isfinite(width_gauss) or width_gauss <= 0:
                raise ValueError('invalid born Gaussian parameters')
            u = X[:,names.index(sources[0])] * X[:,names.index(sources[1])]
            raw = np.exp(-.5*((u-center_gauss)/width_gauss)**2)
        else:
            unprocessed_born.append({"axis_id": identifier, "reason": "NO_TYPED_EXECUTOR_FOR_THIS_RESEARCH_MAP"})
            continue
        if not identifier or len(raw) != n or not np.all(np.isfinite(raw)):
            raise ValueError("malformed born coordinate")
        raw_std = float(np.std(raw))
        z = (raw - float(np.mean(raw)))/raw_std if raw_std > 1e-12 else np.zeros(n)
        next_pred = out_of_fold(np.column_stack([A,z]))
        paired_gain = residual*residual-(y-next_pred)**2
        mean_gain = float(np.mean(paired_gain))
        # Paired sampling uncertainty, not a post-selection confirmation test.
        rng = np.random.default_rng(2000+len(born))
        bootstrap = [float(paired_gain[rng.integers(0,n,n)].mean()) for _ in range(400)]
        low, high = np.quantile(bootstrap,[.025,.975])
        born.append({"axis_id":identifier,"operation":operation,"source_axes":sources,
                     "train_oof_mse_change":mean_gain,
                     "train_oof_relative_mse_change": mean_gain/baseline_mse if baseline_mse>0 else 0.,
                     "exploratory_paired_bootstrap_interval": [float(low),float(high)],
                     "independently_confirmed":False,
                     "selection_on_same_train_outcomes":True,
                     "axis_values":z.tolist()})

    # Regions are formed by outcome-blind geometry; residuals are out-of-fold.
    m0 = float(np.median(P[:,0]))
    m1 = float(np.median(P[:,1]))
    regions = []
    for b0 in [0,1]:
        for b1 in [0,1]:
            mask = ((P[:,0] > m0) == bool(b0)) & ((P[:,1] > m1) == bool(b1))
            count = int(mask.sum())
            if count == 0:
                continue
            local = residual[mask]
            rmse = float(np.sqrt(np.mean(local*local)))
            regions.append({"region_id":f"PC1_{'HIGH' if b0 else 'LOW'}__PC2_{'HIGH' if b1 else 'LOW'}",
                            "sample_count":count, "sample_fraction":count/n,
                            "mean_outcome_train":float(y[mask].mean()),
                            "out_of_fold_rmse":rmse,"relative_rmse":rmse / (baseline_mse**.5) if baseline_mse>0 else 0,
                            "signed_mean_residual":float(np.mean(local)),
                            "research_state":"EXPLORATORY_TRAIN_ONLY",
                            "uncertainty_is_not_a_new_law":True})
    regions.sort(key=lambda z:(-z['relative_rmse'], z['region_id']))

    # kNN-support distance, calibrated ONLY from the learning inputs.
    def knn_distance(query, reference, k=5, self_reference=False):
        # n is bounded by the observation count (not by law space cardinality).
        sq = np.sum((query[:,None,:]-reference[None,:,:])**2,axis=2)
        if self_reference:
            np.fill_diagonal(sq,np.inf)
        order = min(k-1,reference.shape[0]-1)
        return np.sqrt(np.partition(sq,order,axis=1)[:,order])
    train_radius = knn_distance(A,A,self_reference=True)
    support_radius = float(np.quantile(train_radius,.95))
    future = None
    if future_axes is not None:
        if sorted(str(k) for k in future_axes) != names:
            raise ValueError("future input coordinates must match the learned measured axes")
        values = [np.asarray(future_axes[k],dtype=float) for k in names]
        m = len(values[0]); H=np.column_stack(values)
        if m<1 or H.shape != (m,len(names)) or not np.all(np.isfinite(H)):
            raise ValueError("future axes must be finite and aligned")
        future_A=(H-center)/scale
        distances=knn_distance(future_A,A)
        future={"input_count":m,"training_95pct_fifth_neighbor_radius":support_radius,
                "input_within_empirical_support_count":int(np.sum(distances<=support_radius)),
                "input_outside_empirical_support_count":int(np.sum(distances>support_radius)),
                "per_input_fifth_neighbor_distances":distances.tolist(),
                "target_responses_read":False,"guaranteed_law_applicability":False}

    worst = regions[0]
    # Open objects, not fabricated mechanisms. Measurable next actions are
    # universal and explicitly limited by observational identifiability.
    open_objects = [
       {"unknown_id":"zeta:REGIONAL_RESIDUAL_MECHANISM","region_id":worst['region_id'],
        "evidence":"OUT_OF_FOLD_UNEXPLAINED_RESPONSE_VARIATION",
        "measured_realization":None,
        "possible_explanations":["MISSING_OBSERVABLE","INSUFFICIENT_SAMPLE_SIZE","MODEL_MISSPECIFICATION","MEASUREMENT_NOISE"],
        "numerical_gain_claimed":False},
       {"unknown_id":"zeta:INDEPENDENT_WORLD_TRANSFER","region_id":None,
        "evidence":"ONLY_ONE_OBSERVATIONAL_COHORT",
        "measured_realization":None,"possible_explanations":["COHORT_SHIFT","VARIABLE_SEMANTICS_SHIFT"],
        "numerical_gain_claimed":False},
    ]
    next_action={"action":"ACQUIRE_INDEPENDENT_MEASUREMENTS_AND_TEST_REGIONAL_HYPOTHESES",
                 "priority_region_id":worst['region_id'],
                 "proposed_measurements":["NEW_INDEPENDENT_COHORT_WITH_SAME_MEASURED_AXES",
                                           "ADDITIONAL_GROUNDED_COVARIATES_WITH_PROVENANCE",
                                           "REPEATED_WITHIN_SUBJECT_MEASUREMENTS_IF_DYNAMIC_CAUSAL_CLAIMS_ARE_NEEDED"],
                 "frozen_discriminator":"COMPARE_REGIONAL_OUT_OF_FOLD_RESIDUAL_PATTERNS_AND_BORN_AXIS_EFFECT_ON_NEW_COHORT",
                 "expected_numeric_improvement":None,
                 "justification":"largest out-of-fold residual region, not a confirmed biological regime"}
    result={"schema":"atlas-native-multidimensional-research-landscape/v1",
            "status":"EXPLORATORY_OBSERVATIONAL_LANDSCAPE_WITH_OPEN_UNKNOWNS",
            "semantics":sample_semantics,"n_train":n,
            "measured_axes":names,"observational_projection":{
                 "method":"TRAIN_INPUT_ONLY_PCA","explained_variance_ratio_first_two":explained,
                 "train_projected_points":P.tolist(),"median_split_boundaries":[m0,m1]},
            "observed_axis_relations":correlations,
            "born_axis_evidence":born,"unexecuted_born_axis_definitions":unprocessed_born,
            "out_of_fold_base_rmse":float(np.sqrt(baseline_mse)),
            "regions":regions,"open_research_objects":open_objects,
            "empirical_input_applicability":future,
            "next_discriminating_research_action":next_action,
            "time_lags_assumed":False,"independent_future_responses_used":False,
            "independent_scientific_confirmation":False,"new_law_established":False,
            "note":"PCA is a 2D diagnostic projection; all residual and born-axis assessments use the full measured axis space. The born axes were selected on these historical training outcomes; OOF effects are exploratory, not independent confirmation."}
    return {**result,"digest":digest_payload(result)}


def resolved_experience_log_information_gain(*, priors, likelihoods, action_id, observation, resolved_hypothesis_id):
    """Post-reveal proper log-score increment; never a pre-action truth signal.

    Information about the correct hypothesis is scored only after resolution:
    log P(H=true|observed action outcome) - log P(H=true) .  Negative results
    are retained; a misleading measurement must not strengthen a synapse.
    """
    import math
    h = str(resolved_hypothesis_id)
    a = str(action_id)
    y = str(observation)
    prior = {str(k): float(v) for k, v in dict(priors).items()}
    if h not in prior or len(prior) < 2 or any(not (0 < v <= 1) or not math.isfinite(v) for v in prior.values()):
        raise ValueError('non-degenerate frozen hypothesis prior required')
    if abs(sum(prior.values()) - 1.0) > 1e-8:
        raise ValueError('hypothesis priors must sum to one')
    rows = dict(likelihoods).get(a)
    if not isinstance(rows, dict) or set(rows) != set(prior):
        raise ValueError('selected action missing from frozen learned model')
    probabilities = {}
    for hypothesis in prior:
        dist = dict(rows[hypothesis])
        if y not in dist or not dist or any(not math.isfinite(float(v)) or float(v) < 0 for v in dist.values()) or abs(sum(float(v) for v in dist.values()) - 1.0) > 1e-7:
            raise ValueError('invalid calibrated likelihood for observed outcome')
        probabilities[hypothesis] = float(dist[y])
    denom = sum(prior[k] * probabilities[k] for k in prior)
    if denom <= 0 or probabilities[h] <= 0:
        raise ValueError('zero predicted probability; cannot produce finite learning signal')
    p = prior[h] * probabilities[h] / denom
    return {'log_information_for_resolved_hypothesis': math.log(p / prior[h]),
            'posterior_true': p, 'prior_true': prior[h]}


def evidence_conditioned_action_associations(events, *, min_support=12, one_sided_z=1.645, min_gain=0.01, recent_per_action=None):
    """Select context/action associations with uncertainty, not a fitted truth label.

    Two or more actions are necessary; requires a positive lower confidence bound
    for the difference of mean proper-score increments.  This approximate
    criterion is exploratory and its validity is tested out-of-sample.
    """
    import math
    groups = {}
    for e in events:
        context = str(e['context_id'])
        aid = str(e['action_id'])
        gain = float(e['log_information_gain'])
        if not math.isfinite(gain):
            raise ValueError('nonfinite action-feedback gain')
        groups.setdefault(context, {}).setdefault(aid, []).append(gain)
    selected = {}
    for context, arms in sorted(groups.items()):
        if recent_per_action is not None:
            n_recent=int(recent_per_action)
            if n_recent < min_support: raise ValueError('recent window cannot be smaller than required support')
            arms={aid: vals[-n_recent:] for aid, vals in arms.items()}
        if len(arms) < 2 or any(len(v) < min_support for v in arms.values()):
            continue
        statistics = {}
        for aid, values in arms.items():
            n = len(values)
            m = sum(values) / n
            var = sum((x - m) ** 2 for x in values) / (n - 1)
            statistics[aid] = {'mean_log_gain': m, 'variance': var, 'count': n}
        ranked = sorted(statistics, key=lambda a: (-statistics[a]['mean_log_gain'], a))
        best, other = ranked[0], ranked[1]
        delta = statistics[best]['mean_log_gain'] - statistics[other]['mean_log_gain']
        stderr = math.sqrt(statistics[best]['variance']/statistics[best]['count'] + statistics[other]['variance']/statistics[other]['count'])
        lower = delta - one_sided_z * stderr
        if lower > min_gain and statistics[best]['mean_log_gain'] > 0:
            selected[context] = {'action_id': best, 'mean_advantage': delta,
                'lower_confidence_advantage': lower, 'standard_error': stderr,
                'action_statistics': statistics, 'observed_event_count': sum(len(v) for v in arms.values()),
                'statistical_status': 'EXPLORATORY_PROPER_SCORE_ASSOCIATION_NOT_LAW'}
    return selected



def compose_weightless_experience_thoughts(
    *, context_id, base_junctions, learned_junctions, active_junction_id,
    max_thoughts=8, eligible_axis_ids=None,
):
    """Derive typed, *unverified* research questions by relation composition.

    No embeddings, tunable weights, model coefficients, or outcome-bearing test
    data enter the search.  At least one admitted Resident-feedback junction
    and one separately sourced, pre-existing candidate junction are necessary.
    A path is a reason to investigate, never a proof of its proposed relation.
    """
    from collections import defaultdict
    from source.organs.foundation.schema import digest_payload

    context_id = str(context_id).strip()
    if not context_id or not active_junction_id:
        return []
    permitted = None if eligible_axis_ids is None else set(str(x) for x in eligible_axis_ids)
    grounded = []
    for r in learned_junctions:
        if str(r.get('junction_id')) != str(active_junction_id) or r.get('feedback_context_id') != context_id:
            continue
        if not r.get('source_feedback_digest') or int(r.get('support_count', 0)) < 12:
            continue
        if r.get('epistemic_status') != 'POST_ACTION_OUTCOME_GUIDED_ATTENTION_NOT_WORLD_TRUTH':
            continue
        entities = {(str(e.get('kind')), str(e.get('id'))) for e in r.get('entities', ())}
        if ('OBSERVABLE', 'research_context:' + context_id) not in entities:
            continue
        for kind, axis in entities:
            if kind == 'AXIS' and (permitted is None or axis in permitted):
                grounded.append((axis, r))
    if not grounded:
        return []
    paths = defaultdict(list)
    for row in base_junctions:
        if row.get('origin') != 'SEALED_CANDIDATE':
            continue
        ents = {(str(e[0]), str(e[1])) for e in row.get('entities', ())}
        for axis, r in grounded:
            if ('AXIS', axis) not in ents:
                continue
            for kind, target in sorted(ents):
                if (kind, target) == ('AXIS', axis) or kind not in ('DOMAIN', 'AXIS'):
                    continue
                if kind == 'DOMAIN' and target == axis.split('.', 1)[0]:
                    continue
                paths[(kind, target, axis)].append({
                    'experience_junction_id': r['junction_id'],
                    'source_feedback_digest': r['source_feedback_digest'],
                    'candidate_junction_id': row['junction_id'],
                })
    thoughts = []
    for (kind, target, mediator), supports in sorted(paths.items()):
        unique = {s['candidate_junction_id']: s for s in supports}
        evidence = [unique[k] for k in sorted(unique)]
        thought_id = 'RELATIONAL-THOUGHT-' + digest_payload({
            'context': context_id, 'target': [kind, target], 'axis': mediator,
            'source_junction_ids': sorted(unique),
            'experience_junction_ids': sorted({s['experience_junction_id'] for s in supports}),
        })[:24].upper()
        thoughts.append({
            'thought_id': thought_id,
            'thought_type': 'EXPERIENCE_GROUNDED_RELATIONAL_COMPOSITION',
            'status': 'UNVERIFIED_RESEARCH_QUESTION',
            'premise_context': context_id,
            'mediating_axis': mediator,
            'proposed_relation': {
                'from': {'kind': 'OBSERVABLE', 'id': 'research_context:' + context_id},
                'relation': 'POSSIBLE_REGIME_DEPENDENT_RELEVANCE',
                'to': {'kind': kind, 'id': target},
            },
            'evidence_paths': evidence,
            'distinct_candidate_junction_count': len(unique),
            'next_discriminating_question': (
                'Does ' + kind + '::' + target + ' add a measurable, holdout-stable '
                'explanation in context ' + context_id + ' beyond AXIS::' + mediator +
                '? Test alternatives and the null relation before acceptance.'
            ),
            'epistemic_boundary': 'PROPOSAL_NOT_LAW_NOT_VALIDATED_CAUSAL_TRANSFER',
        })
    # Structural support is not assumed independent scientific confirmation.
    # Deterministic ordering uses a cardinality, not learned similarity weights.
    thoughts.sort(key=lambda t: (-t['distinct_candidate_junction_count'],
                                t['mediating_axis'], t['proposed_relation']['to']['kind'],
                                t['proposed_relation']['to']['id']))
    return thoughts[:max(1, int(max_thoughts))]


def lower_weightless_thought_research_obligation(thought):
    """Bind an experience-born relation to a falsifiable research obligation.

    Pure transformation; no scoring, trained coefficients, oracle, or claim
    promotion.  Existing invention/experiment owners execute later stages.
    """
    from source.organs.foundation.schema import digest_payload
    if (thought.get('thought_type') != 'EXPERIENCE_GROUNDED_RELATIONAL_COMPOSITION'
        or thought.get('status') != 'UNVERIFIED_RESEARCH_QUESTION'
        or not thought.get('evidence_paths')):
        raise ValueError('not an experience-grounded unresolved thought')
    relation = thought['proposed_relation']
    source = relation['from']; target = relation['to']
    if (source.get('kind') != 'OBSERVABLE' or relation.get('relation') != 'POSSIBLE_REGIME_DEPENDENT_RELEVANCE'
        or target.get('kind') not in ('DOMAIN', 'AXIS')):
        raise ValueError('unsupported relational thought semantics')
    context = str(thought['premise_context'])
    if source.get('id') != 'research_context:' + context:
        raise ValueError('thought context does not match relation source')
    question = str(thought.get('next_discriminating_question', '')).strip()
    if not question:
        raise ValueError('thought requires a discriminating question')
    payload = {
        'schema': 'atlas-weightless-thought-obligation/v1',
        'thought_id': str(thought['thought_id']),
        'research_context_id': context,
        'mediating_axis': str(thought['mediating_axis']),
        'target': dict(target),
        'question': question,
        'null_hypothesis': 'NO_ADDITIONAL_PREDICTIVE_VALUE_OVER_MEDIATING_AXIS',
        'alternatives': ['REGIME_DEPENDENT_RELATION', 'SPURIOUS_OR_MEASUREMENT_ARTIFACT',
                         'MISSING_REPRESENTATION', 'NULL_RELATION'],
        'obligations': ['EXECUTABLE_CANDIDATE_AND_NULL',
                        'FREEZE_PREDICTIONS_BEFORE_HOLDOUT_REVEAL',
                        'INDEPENDENT_SOURCE_AND_PROVENANCE_REVIEW',
                        'EVALUATE_COUNTEREXAMPLE_REGIMES'],
        'source_paths': list(thought['evidence_paths']),
        'source_thought_digest': digest_payload(dict(thought)),
        'scientific_truth_established': False,
    }
    payload['digest'] = digest_payload(payload)
    return payload
