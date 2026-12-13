"""Math-only native operator regression, independent of disabled neural profile."""
from pathlib import Path


def test_cubic_jerk_first_integral_degree_four_native_lie_kernel_and_negative_controls():
    """C127 extension: exact nonlinear first integral needs degree four, not three."""
    import sympy as sp
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    from source.organs.foundation.schema import digest_payload

    coords = ['x', 'y', 'z']
    integrable = {'x':'y', 'y':'z',
        'z':'-x-y-z+x**3+3*x**2*y+3*x*y**2+y**3'}
    no_degree_three = T.synthesize_polynomial_first_integrals(
        coordinates=coords, evolution=integrable, max_degree=3)
    assert no_degree_three['kernel_dimension'] == 0
    assert no_degree_three['searched_space_exhaustive_by_linear_algebra']
    frontier = T.plan_polynomial_first_integral_actions(
        coordinates=coords, evolution=integrable, degree_limit=4, monomial_budget=34)
    assert [r['max_degree'] for r in frontier['actions']] == [1, 2, 3, 4]
    assert frontier['digest'] == digest_payload({k:v for k,v in frontier.items() if k != 'digest'})
    chosen = sorted(frontier['actions'], key=lambda row: -row['max_degree'])
    executed = T.execute_polynomial_invariant_action_plan(
        coordinates=coords, evolution=integrable, frontier=frontier,
        ranked_actions=chosen, maximum_actions=1)
    assert executed['status'] == 'VERIFIED_INVARIANT_FOUND'
    birth = executed['last_birth']
    assert birth['requested_degree'] == 4
    assert birth['kernel_dimension'] == 1
    assert birth['lie_operator_rank'] == 33
    assert birth['monomial_dimension'] == 34
    assert birth['invariants'][0]['lie_certificate']['derivative'] == '0'
    x,y,z = sp.symbols('x y z',real=True)
    expected = (y+z)**2+(x+y)**2-sp.Rational(1,2)*(x+y)**4
    found = sp.sympify(birth['invariants'][0]['operator_definition'],
                       locals={'x':x,'y':y,'z':z})
    assert sp.expand(found-2*expected) == 0

    controls = (
        {'x':'y','y':'z','z':'-x-2*y-2*z'},
        {'x':'y','y':'z','z':'-x-2*y-2*z+x**3+x**2*y+2*x*y**2+3*y**3'},
    )
    for control in controls:
        negative = T.synthesize_polynomial_first_integrals(
            coordinates=coords, evolution=control, max_degree=4)
        assert negative['status'] == 'NO_INVARIANT_IN_EXAMINED_POLYNOMIAL_SPACE'
        assert not negative['invariants']
        assert negative['kernel_dimension'] == 0


def test_cubic_jerk_integrable_parameter_locus_exact_modulo_ideal():
    """Parameter-family theorem uses the same Atlas Lie derivative then exact ideal reduction."""
    import sympy as sp
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    coords=['x','y','z','a','b','k']
    evolution={'x':'y','y':'z',
        'z':'-x-a*y-b*z+k*(b*x+y)**3',
        'a':'0','b':'0','k':'0'}
    witness='(b*y+z)**2+a*(b*x+y)**2-k*(b*x+y)**4/2'
    receipt=T.derive(coordinates=coords,evolution=evolution,observable=witness)
    vars_=sp.symbols('x y z a b k',real=True)
    local=dict(zip(coords,vars_))
    residual=sp.Poly(sp.sympify(receipt['derivative'],locals=local),*vars_,domain=sp.QQ)
    assert residual != 0  # The identity is conditional on a*b=1.
    ideal=sp.groebner([local['a']*local['b']-1],*vars_,order='lex',domain=sp.QQ)
    assert ideal.reduce(residual.as_expr())[1] == 0
    assert sp.expand(residual.as_expr()-2*local['x']*(local['b']*local['y']+local['z'])*
                     (local['a']*local['b']-1)) == 0
    # Expansion must not silently fix the parser's default budget at degree 12.
    assert T.derive(coordinates=['x'],evolution={'x':'0'},observable='x**13',
                    max_exponent=13)['derivative'] == '0'


def test_full_kernel_basis_reports_functionally_dependent_powers_and_sink_precheck():
    """Do not confuse nullity with functional independence or numerical sinks with proof."""
    import sympy as sp
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    coords=['x','y','z']
    flow={'x':'y','y':'z','z':'-x-y-z'}
    row=T.synthesize_polynomial_first_integrals(coordinates=coords,evolution=flow,max_degree=4)
    assert row['kernel_dimension']==2
    assert len(row['full_lie_kernel_basis'])==2
    assert row['functionally_independent_representatives']==1
    x,y,z=sp.symbols('x y z',real=True)
    basis=[sp.sympify(r['polynomial'],locals={'x':x,'y':y,'z':z})
           for r in row['full_lie_kernel_basis']]
    assert sp.expand(basis[1]-basis[0]**2)==0
    assert all(r['lie_derivative_numerator']=='0' for r in row['full_lie_kernel_basis'])
    stable=T.certify_polynomial_sink_obstruction(coordinates=coords,evolution={
        'x':'y','y':'z','z':'-x-2*y-2*z'})
    assert stable['hurwitz_strictly_stable_proved']
    assert stable['nonconstant_global_polynomial_integrals_excluded']
    # Rational first integrals can be singular at an attracting equilibrium.
    rational_sink=T.certify_polynomial_sink_obstruction(coordinates=['x','y'],
        evolution={'x':'-x','y':'-y'})
    assert rational_sink['nonconstant_global_polynomial_integrals_excluded']
    assert not rational_sink['rational_integrals_with_poles_excluded']
    assert sp.cancel(sp.diff(x/y,x)*(-x)+sp.diff(x/y,y)*(-y))==0
    non_sink=T.certify_polynomial_sink_obstruction(coordinates=coords,evolution=flow)
    assert not non_sink['nonconstant_global_polynomial_integrals_excluded']


def test_native_darboux_degree_two_cofactor_and_rational_lie_certificate():
    """Cubic field: degree-2 cofactor essential; no polynomial integral at degree 2."""
    import sympy as sp
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    from source.organs.foundation.schema import digest_payload
    coords=['x','y','z']
    flow={'x':'x*(1+x*x+y*y)-y','y':'x+y*(1+x*x+y*y)',
          'z':'z*(1+x*x+y*y)'}
    poly=T.synthesize_polynomial_first_integrals(coordinates=coords,evolution=flow,max_degree=2)
    assert poly['kernel_dimension']==0
    depth_one=T.synthesize_darboux_cofactor_integrals(
        coordinates=coords,evolution=flow,max_factor_degree=2,max_cofactor_degree=1)
    assert not depth_one['verified_first_integrals']
    born=T.synthesize_darboux_cofactor_integrals(
        coordinates=coords,evolution=flow,max_factor_degree=2,max_cofactor_degree=2)
    assert born['status']=='EXACT_DARBOUX_FIRST_INTEGRAL_FOUND'
    assert born['tested_cofactor_count']<=born['candidate_cofactor_count']
    assert born['digest']==digest_payload({k:v for k,v in born.items() if k!='digest'})
    factors={row['polynomial']:row['cofactor'] for row in born['verified_darboux_factors']}
    assert factors['z']=='x**2 + y**2 + 1'
    assert factors['x**2 + y**2']=='2*x**2 + 2*y**2 + 2'
    assert any('x**2 + y**2' in row['expression'] for row in born['verified_first_integrals'])
    x,y,z=sp.symbols('x y z',real=True)
    lex={'x':x,'y':y,'z':z}
    for item in born['verified_first_integrals']:
        I=sp.sympify(item['expression'],locals=lex)
        numerator=sp.cancel(sum(sp.diff(I,lex[n])*sp.sympify(flow[n],locals=lex)
                                     for n in coords))
        assert numerator==0
        assert I.has(z) and I.has(x)
        assert item['denominator_zero_exclusions']
    # Finite, NOT globally exhaustive cofactor space.
    assert not born['all_possible_cofactors_examined']
    assert not born['exponential_factors_examined']


def test_darboux_research_through_existing_lawspace_api_and_portfolio(tmp_path,monkeypatch):
    """Use real orchestration and existing persistent external memory without neural module."""
    from pathlib import Path
    from source.organs.orchestration.api import LawSpaceAPI
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path))
    spec={'kind':'polynomial_flow','coordinates':['x','y','z'],
       'evolution':{'x':'x*(1+x*x+y*y)-y','y':'x+y*(1+x*x+y*y)',
           'z':'z*(1+x*x+y*y)'},
       'invariant_birth_degree':2,'action_monomial_budget':84,
       'mathematical_sink_precheck':True,'darboux_cofactor_research':True,
       'darboux_cofactor_degree':2,'darboux_factor_degree':2,
       'semantic_extension_on_obstruction':False}
    receipt=LawSpaceAPI(Path(__file__).resolve().parents[1]).run_universal_dynamics_research(
        question='Exact rational integral in preselected polynomial field',
        specification=spec,research_budget=8,persist=True)
    layer=receipt['darboux_cofactor_research'][0]
    assert layer['verified_first_integrals']
    assert not receipt['sink_polynomial_precheck'][0]['nonconstant_global_polynomial_integrals_excluded']
    assert layer['digest'] in receipt['generated_candidate']['representation_signature']['darboux_cofactor_search_digests']
    assert any(row.get('kind')=='EXACT_DARBOUX_RATIONAL_OPERATOR_FROM_NATIVE_FIXED_K'
               for row in receipt['grounded_relation_space']['algebraic_relation_births'])
    assert receipt['sealed_archives_modified'] is False
    assert receipt['persistent_external_memory'] is not None


def test_frozen_darboux_followup_preregistration_digest_and_research_scope():
    """The embedded preregistration must reproduce its ORIGINAL raw freeze hash."""
    import json,hashlib
    from pathlib import Path
    from source.organs.foundation.schema import digest_payload
    p=Path(__file__).resolve().parents[1]/'reports/ATLAS_CUBIC_FIRST_INTEGRAL_CURRENT.json'
    r=json.loads(p.read_text())
    follow=r['darboux_cofactor_followup']
    assert r['digest']==digest_payload({k:v for k,v in r.items() if k!='digest'})
    assert follow['digest']==digest_payload({k:v for k,v in follow.items() if k!='digest'})
    canonical=(json.dumps(follow['preregistration'],ensure_ascii=False,
                     sort_keys=True,indent=2)+'\n').encode('utf-8')
    assert hashlib.sha256(canonical).hexdigest()==follow['local_preregistration_sha256']
    assert not follow['preregistration_publicly_timestamped']
    assert not follow['novel_world_law_proved']
    assert not follow['unrestricted_K_space_exhausted']


def test_symbolic_linear_darboux_birth_is_coordinate_covariant_and_persisted(tmp_path,monkeypatch):
    """A rational integral survives an invertible affine-coordinate representation.

    Exact symbolic hyperplane ideals must recover K even when no vector-field
    component has a relevant polynomial factor. The test gives no first integral
    to the solver; the conjugacy is used only for the independent verification.
    """
    import sympy as sp
    from pathlib import Path
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    from source.organs.orchestration.api import LawSpaceAPI
    x,y,z=xs=sp.symbols('x y z')
    A=sp.Matrix([[1,1,0],[0,1,1],[1,2,3]])
    assert A.det()!=0
    u,v,w=A*sp.Matrix(xs)
    scale=1+u*u+v*v
    vector=A.inv()*sp.Matrix([scale*u-v,scale*v+u,scale*w])
    flow=dict(zip(('x','y','z'),map(str,vector)))
    controls={'coordinates':['x','y','z'],'evolution':flow,
              'max_factor_degree':2,'max_cofactor_degree':2}
    missed=T.synthesize_darboux_cofactor_integrals(**controls)
    assert missed['cofactor_seeds']==[]
    assert not missed['verified_first_integrals']
    found=T.synthesize_darboux_cofactor_integrals(**controls,
                                                   symbolic_linear_cofactors=True)
    assert found['all_rational_affine_hyperplanes_resolved']
    assert found['status']=='EXACT_DARBOUX_FIRST_INTEGRAL_FOUND'
    assert any(item['factor']==str(w)
               for chart in found['symbolic_linear_hyperplane_charts']
               for item in chart['rational_solutions'])
    assert found['verified_first_integrals']
    assert all(row['exact_lie_derivative_numerator']=='0'
               for row in found['verified_first_integrals'])
    # Independent exact rational check; no sampled trajectories.
    known=sp.cancel(w*w/(u*u+v*v))
    assert sp.cancel(sum(sp.diff(known,t)*f
                         for t,f in zip(xs,vector)))==0
    for row in found['verified_first_integrals']:
        born=sp.sympify(row['expression'],locals=dict(zip(('x','y','z'),xs)))
        assert sp.cancel(sum(sp.diff(born,t)*f
                             for t,f in zip(xs,vector)))==0
    # Native API and persistent portfolio, not a disconnected Python sidecar.
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path))
    spec={'kind':'polynomial_flow','coordinates':['x','y','z'],
          'evolution':flow,'invariant_birth_degree':2,
          'semantic_extension_on_obstruction':False,
          'darboux_cofactor_research':True,'darboux_factor_degree':2,
          'darboux_cofactor_degree':2,'darboux_symbolic_linear_cofactors':True}
    receipt=LawSpaceAPI(Path(__file__).resolve().parents[1]).run_universal_dynamics_research(
        question='Coordinate-neutral native symbolic Darboux discovery',
        specification=spec,research_budget=6,persist=True)
    layer=receipt['darboux_cofactor_research'][0]
    assert layer['verified_first_integrals']
    assert layer['all_rational_affine_hyperplanes_resolved']
    assert layer['digest'] in receipt['generated_candidate']['representation_signature']['darboux_cofactor_search_digests']
    assert receipt['persistent_external_memory'] is not None
    assert receipt['sealed_archives_modified'] is False


def test_full_symbolic_rank_locus_rotation_d2_all_complex_components():
    """All K on this D=2,d=0 shell, not a seeded list of guesses."""
    import sympy as sp
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    from source.organs.foundation.schema import digest_payload
    row=T.research_darboux_cofactor_rank_locus(
        coordinates=['x','y'],evolution={'x':'-y','y':'x'},
        max_factor_degree=2,max_cofactor_degree=0)
    assert row['whole_rank_locus_equations_proved']
    assert row['all_prime_components_decomposed']
    assert row['lie_minus_K_matrix_shape']==[6,6]
    k=sp.Symbol('_atlas_k0')
    assert sp.expand(sp.sympify(row['determinantal_ideal_groebner_basis'][0])-
                  k*k*(k*k+1)*(k*k+4))==0
    assert {c['cofactor_value'] for c in row['complex_isolated_point_components']}=={
        '0','I','-I','2*I','-2*I'}
    assert all(c['rank_deficient_verified'] for c in row['complex_isolated_point_components'])
    assert row['digest']==digest_payload({k:v for k,v in row.items() if k!='digest'})
    assert not row['arbitrary_factor_degree_exhaustion_claimed']


def test_affine_rank_locus_positive_dimensional_charts_fully_classify_cofactor_points():
    """A full positive-dimensional family is retained, not discarded as OPEN=no K."""
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    flow={'x':'x*(1+x*x+y*y)','y':'y*(1+x*x+y*y)',
          'z':'z*(1+x*x+y*y)'}
    row=T.research_darboux_cofactor_rank_locus(
        coordinates=['x','y','z'],evolution=flow,
        max_factor_degree=1,max_cofactor_degree=2)
    assert row['maximal_minors_count']==4845
    assert not row['maximal_minors_explicitly_computed']
    assert row['all_prime_components_decomposed']  # proved by ALL normalized charts
    assert row['all_cofactor_components_exhausted_by_affine_charts']
    assert set(row['complete_cofactor_point_components_from_affine_charts'])=={
        '0','x**2 + y**2 + 1'}
    assert len(row['affine_factor_charts'])==3
    assert all(c['chart_ideal_groebner_basis']==['_atlas_h0']
               for c in row['affine_factor_charts'])
    assert any(c['zero_dimensional'] is False for c in row['affine_factor_charts'])
    assert any(c['factor']=='x + y' and c['identity']=='0'
               for c in row['rational_factor_witnesses'])
    assert not row['arbitrary_factor_degree_exhaustion_claimed']


def test_preselected_jerk_has_no_complex_affine_darboux_factor():
    """Proved D=1 negative is stronger than an empty heuristic K proposal list."""
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    jerk={'x':'y','y':'z',
          'z':'-x-3*y-2*z-x**3+2*x**2*y+3*x*y**2-2*y**3'}
    row=T.research_darboux_cofactor_rank_locus(
        coordinates=['x','y','z'],evolution=jerk,
        max_factor_degree=1,max_cofactor_degree=2)
    assert row['all_prime_components_decomposed']
    assert row['complete_cofactor_point_components_from_affine_charts']==['0']
    assert all(c['unit_ideal'] for c in row['affine_factor_charts'])
    assert not row['rational_factor_witnesses']
    # K=0 exists solely from constant f. No claim on D>1, exponential h, or general I.
    assert not row['arbitrary_factor_degree_exhaustion_claimed']


def test_linear_exponential_factor_cofactor_cancellation_without_supplied_integral():
    """Existing native Darboux executor now finds an exponential that rational search misses."""
    import sympy as sp
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    from source.organs.foundation.schema import digest_payload
    flow={'x':'x','y':'(1+x)*y'}
    previous=T.synthesize_darboux_cofactor_integrals(coordinates=['x','y'],
        evolution=flow,max_factor_degree=2,max_cofactor_degree=1)
    assert not previous['verified_first_integrals']
    found=T.synthesize_darboux_cofactor_integrals(coordinates=['x','y'],
        evolution=flow,max_factor_degree=2,max_cofactor_degree=1,
        symbolic_rank_locus=True,exponential_numerator_degree=1)
    assert found['status']=='EXACT_DARBOUX_EXPONENTIAL_FIRST_INTEGRAL_FOUND'
    assert found['symbolic_rank_locus_research']['all_prime_components_decomposed']
    assert found['symbolic_rank_locus_research']['complete_cofactor_point_components_from_affine_charts']==['0','1','x + 1']
    exp=found['exponential_darboux_research']
    assert exp['status']=='EXACT_MIXED_EXPONENTIAL_INTEGRALS_FOUND'
    assert any(e['rational_exponent']=='x' and e['cofactor']=='x'
               for e in exp['verified_exponential_factors'])
    assert any('exp(x)' in i['expression'] and i['logarithmic_lie_derivative_numerator']=='0'
               for i in exp['mixed_exponential_first_integrals'])
    x,y=sp.symbols('x y',real=True)
    for item in exp['mixed_exponential_first_integrals']:
        I=sp.sympify(item['expression'],locals={'x':x,'y':y})
        assert sp.simplify(sp.diff(I,x)*x+sp.diff(I,y)*(1+x)*y)==0
    assert found['digest']==digest_payload({k:v for k,v in found.items() if k!='digest'})
    assert not exp['all_denominators_examined']
    assert not exp['world_novelty_established']


def test_rank_locus_and_exponential_factors_native_lawspace_persistence(tmp_path,monkeypatch):
    """Same API, mathematical core, shared portfolio; no detached parallel CAS."""
    from pathlib import Path
    from source.organs.orchestration.api import LawSpaceAPI
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path))
    spec={'kind':'polynomial_flow','coordinates':['x','y'],
          'evolution':{'x':'x','y':'(1+x)*y'},
          'invariant_birth_degree':2,
          'semantic_extension_on_obstruction':False,
          'darboux_cofactor_research':True,
          'darboux_factor_degree':2,'darboux_cofactor_degree':1,
          'darboux_symbolic_rank_locus':True,
          'darboux_rank_locus_factor_degree':1,
          'darboux_exponential_numerator_degree':1}
    receipt=LawSpaceAPI(Path(__file__).resolve().parents[1]).run_universal_dynamics_research(
        question='Darboux rank locus and exact exponential operator',
        specification=spec,research_budget=6,persist=True)
    native=receipt['darboux_cofactor_research'][0]
    assert native['exponential_darboux_research']['mixed_exponential_first_integrals']
    assert native['symbolic_rank_locus_research']['all_prime_components_decomposed']
    assert native['digest'] in receipt['generated_candidate']['representation_signature']['darboux_cofactor_search_digests']
    assert any(o['kind']=='EXACT_DARBOUX_MIXED_EXPONENTIAL_OPERATOR'
               for o in receipt['grounded_relation_space']['algebraic_relation_births'])
    assert receipt['persistent_external_memory'] is not None
    assert receipt['sealed_archives_modified'] is False


def test_cubic_jerk_quadratic_rank_locus_complex_complete_without_minors():
    """The full D=2,d=2 cofactor variety is {0}, over C, not an empty seed list."""
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    from source.organs.foundation.schema import digest_payload
    jerk={'x':'y','y':'z',
          'z':'-x-3*y-2*z-x**3+2*x**2*y+3*x*y**2-2*y**3'}
    result=T.research_darboux_cofactor_rank_locus(
        coordinates=['x','y','z'],evolution=jerk,
        max_factor_degree=2,max_cofactor_degree=2,maximum_explicit_minors=0)
    cert=result['structural_completion_certificate']
    assert result['all_prime_components_decomposed']
    assert result['whole_rank_locus_equations_proved']
    assert result['status']=='COMPLETE_FINITE_RANK_LOCUS_AND_COMPONENTS'
    assert result['lie_minus_K_matrix_shape']==[35,10]
    assert result['complete_cofactor_point_components_proved']==['0']
    assert len(result['set_theoretic_rank_locus_ideal_groebner_basis'])==10
    assert not result['maximal_minors_explicitly_computed']
    assert cert['degree_unbounded_cofactor_quadratic_part_vanishes_proved']
    assert cert['quadratic_factor_obstruction_groebner_basis']==['1']
    assert cert['no_nonconstant_darboux_factor_through_degree_2_over_C']
    assert result['digest']==digest_payload({k:v for k,v in result.items() if k!='digest'})
    assert not result['arbitrary_factor_degree_exhaustion_claimed']


def test_quadratic_jerk_obstruction_does_not_false_exclude_reducible_cubic():
    """If H=A*A_y can hold, the unit-ideal exclusion must NOT be asserted."""
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    jerk={'x':'y','y':'z','z':'-x-y-z+(x+y)**3'}
    result=T.research_darboux_cofactor_rank_locus(
        coordinates=['x','y','z'],evolution=jerk,
        max_factor_degree=2,max_cofactor_degree=2,maximum_explicit_minors=0)
    assert 'structural_completion_certificate' not in result
    assert not result['all_prime_components_decomposed']


def test_native_resumable_degree_traversal_keeps_unresolved_shells():
    """Dovetail closes D1-D3 and keeps D4-D5 as explicit OPEN obligations."""
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    jerk={'x':'y','y':'z',
          'z':'-x-3*y-2*z-x**3+2*x**2*y+3*x*y**2-2*y**3'}
    first=T.research_darboux_degree_dovetail(
        coordinates=['x','y','z'],evolution=jerk,
        start_factor_degree=1,number_of_shells=2,maximum_explicit_minors=0)
    assert first['next_factor_degree']==3
    assert first['all_visited_shells_fully_classified']
    assert [s['status'] for s in first['shells']]==['COMPLETE','COMPLETE']
    second=T.research_darboux_degree_dovetail(
        coordinates=['x','y','z'],evolution=jerk,
        start_factor_degree=first['next_factor_degree'],number_of_shells=1,
        maximum_explicit_minors=0)
    assert second['next_factor_degree']==4
    assert second['all_visited_shells_fully_classified']
    assert second['shells'][0]['status']=='COMPLETE'
    assert second['shells'][0]['certificate']['complete_cofactor_point_components_proved']==['0']
    next_open=T.research_darboux_degree_dovetail(
        coordinates=['x','y','z'],evolution=jerk,
        start_factor_degree=4,number_of_shells=2,maximum_explicit_minors=0)
    assert [r['status'] for r in next_open['shells']]==[
        'OPEN_INCOMPLETE_ALGEBRAIC_DECOMPOSITION']*2
    assert next_open['next_factor_degree']==6
    assert second['no_global_factor_degree_ceiling']
    assert not second['all_finite_degrees_already_examined']


def test_lawspace_api_persists_quadratic_rank_locus_and_dovetail(tmp_path,monkeypatch):
    """The same native organ and shared external memory receive the new theorem."""
    from pathlib import Path
    from source.organs.orchestration.api import LawSpaceAPI
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path))
    spec={'kind':'polynomial_flow','coordinates':['x','y','z'],
        'evolution':{'x':'y','y':'z',
            'z':'-x-3*y-2*z-x**3+2*x**2*y+3*x*y**2-2*y**3'},
        'invariant_birth_degree':2,
        'semantic_extension_on_obstruction':False,
        'darboux_cofactor_research':True,
        'darboux_factor_degree':2,'darboux_cofactor_degree':2,
        'darboux_symbolic_rank_locus':True,
        'darboux_rank_locus_factor_degree':2,
        'darboux_rank_locus_minor_budget':0,
        'darboux_degree_dovetail_start_degree':1,
        'darboux_degree_dovetail_shell_count':2}
    receipt=LawSpaceAPI(Path(__file__).resolve().parents[1]).run_universal_dynamics_research(
        question='Exact complex Darboux rank variety through quadratic degree',
        specification=spec,research_budget=6,persist=True)
    row=receipt['darboux_cofactor_research'][0]
    assert row['symbolic_rank_locus_research']['complete_cofactor_point_components_proved']==['0']
    assert row['darboux_degree_dovetail_research']['all_visited_shells_fully_classified']
    assert row['digest'] in receipt['generated_candidate']['representation_signature']['darboux_cofactor_search_digests']
    assert receipt['persistent_external_memory'] is not None
    assert receipt['sealed_archives_modified'] is False


def test_fair_diagonal_degree_effort_scheduler_revisits_open_shell():
    """Each (D,effort) is scheduled; D4 remains open after D3 is closed."""
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    jerk={'x':'y','y':'z',
          'z':'-x-3*y-2*z-x**3+2*x**2*y+3*x*y**2-2*y**3'}
    first=T.research_darboux_degree_dovetail(
        coordinates=['x','y','z'],evolution=jerk,
        number_of_shells=6,maximum_explicit_minors=1,diagonal_start_step=0)
    assert first['next_diagonal_step']==6
    assert [(r['factor_degree'],r['refinement_round']) for r in first['shells']]==[
        (1,1),(1,2),(2,1),(1,3),(2,2),(3,1)]
    assert first['shells'][-1]['status']=='COMPLETE'
    assert first['unresolved_degree_visits']==[]
    assert first['every_finite_degree_refinement_pair_eventually_visited_under_infinite_diagonal_schedule']
    second=T.research_darboux_degree_dovetail(
        coordinates=['x','y','z'],evolution=jerk,
        number_of_shells=4,maximum_explicit_minors=1,
        diagonal_start_step=first['next_diagonal_step'])
    assert [(r['factor_degree'],r['refinement_round']) for r in second['shells']]==[
        (1,4),(2,3),(3,2),(4,1)]
    assert second['shells'][2]['status']=='COMPLETE'
    assert second['shells'][3]['status']=='OPEN_INCOMPLETE_ALGEBRAIC_DECOMPOSITION'
    assert second['unresolved_degree_visits']==[4]
    assert second['next_diagonal_step']==10


def test_exact_cubic_jerk_degree_three_spectral_groebner_exclusion_and_open_higher_shells():
    """Complex spectral jets and Groebner certificates close D=3 but not D>=4."""
    import sympy as sp
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    from source.organs.foundation.schema import digest_payload
    jerk={'x':'y','y':'z',
          'z':'-x-3*y-2*z-x**3+2*x**2*y+3*x*y**2-2*y**3'}
    r=T.research_darboux_cofactor_rank_locus(coordinates=['x','y','z'],
        evolution=jerk,max_factor_degree=3,max_cofactor_degree=2,
        maximum_explicit_minors=0)
    assert r['status']=='COMPLETE_FINITE_RANK_LOCUS_AND_COMPONENTS'
    assert r['lie_minus_K_matrix_shape']==[56,20]
    assert r['complete_cofactor_point_components_proved']==['0']
    assert r['all_prime_components_decomposed']
    sink=T.certify_polynomial_sink_obstruction(coordinates=['x','y','z'],evolution=jerk)
    assert sink['characteristic_coefficients']==['1','2','3','1']
    assert sink['hurwitz_strictly_stable_proved']
    assert sink['nonconstant_global_polynomial_integrals_excluded']
    assert not sink['rational_integrals_with_poles_excluded']
    assert not r['maximal_minors_explicitly_computed']
    cert=r['structural_completion_certificate']
    assert cert['nonconstant_polynomial_darboux_factors_degree_at_most_three_over_C'] is False
    assert cert['initial_degree_one']['cofactor_linear_groebner_basis']==['1']
    for branch in cert['initial_degree_two']:
        assert branch['cofactor_linear_groebner_basis']==[
            '_atlas_kx','_atlas_ky','_atlas_kz']
        assert branch['remaining_degree_four_obstruction_nonzero']
    k=sp.symbols('_atlas_kx _atlas_ky _atlas_kz')
    exponent=cert['normalization_f0_nonzero']['pure_power_membership_exponents']
    assert all(exponent[str(q)]>=1 for q in k)
    assert r['digest']==digest_payload({k:v for k,v in r.items() if k!='digest'})
    for degree in (4,5):
        higher=T.research_darboux_cofactor_rank_locus(coordinates=['x','y','z'],
            evolution=jerk,max_factor_degree=degree,max_cofactor_degree=2,
            maximum_explicit_minors=0)
        assert higher['factor_degree_shell']==degree
        assert not higher['all_prime_components_decomposed']
        assert not higher['arbitrary_factor_degree_exhaustion_claimed']


def test_d3_structural_branch_does_not_overclaim_reducible_linearization():
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    integrable={'x':'y','y':'z','z':'-x-y-z+(x+y)**3'}
    r=T.research_darboux_cofactor_rank_locus(coordinates=['x','y','z'],
        evolution=integrable,max_factor_degree=3,max_cofactor_degree=2,
        maximum_explicit_minors=0)
    assert 'structural_completion_certificate' not in r
    assert not r['all_prime_components_decomposed']


def test_autonomous_exact_law_archived_frontier_resume_and_event_replay(tmp_path, monkeypatch):
    """A single resident organism remembers the C128 proof and the D4 open step."""
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    from source.organs.foundation.schema import digest_payload
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path / 'persistent-state'))
    api = LawSpaceAPI(Path(__file__).resolve().parents[1])
    first = api.run_autonomous_exact_law_cycle(action_budget=1, persist=True)
    row = first['actions_executed'][0]
    assert first['case_source'] == 'SEALED_EXISTING_C128_OPEN_JERK_FRONTIER'
    assert first['start_step'] == 13 and first['next_step'] == 14
    assert row['action']['action_id'] == 'DARBOUX_RANK_LOCUS_D4_R1'
    assert row['search_status'] == 'AFFINE_LOCUS_EXACT_HIGHER_DEGREE_DETERMINANTAL_IDEAL_OPEN'
    assert row['candidate']['claim_boundary']['world_first_discovery'] is False
    assert row['candidate']['native_search_certificate']['factor_degree_shell'] == 4
    assert row['candidate']['digest'] == digest_payload({
        k: v for k, v in row['candidate'].items() if k != 'digest'})
    assert row['memory']['state_commit']['status'] == 'PERSISTENT_RESEARCH_PORTFOLIO_COMMITTED'
    # Reinitialize BOTH API and scientific owner: no in-process-only cursor.
    fresh = LawSpaceAPI(Path(__file__).resolve().parents[1])
    second = fresh.run_autonomous_exact_law_cycle(action_budget=1, persist=True)
    assert second['start_step'] == 14 and second['next_step'] == 15
    assert second['actions_executed'][0]['action']['operation'] == 'POLYNOMIAL_LIE'
    assert second['actions_executed'][0]['search_status'] == 'NO_NONCONSTANT_POLYNOMIAL_INTEGRALS_ANY_DEGREE'
    assert fresh.get_autonomous_exact_law_progress(question=first['question'])['progress']['next_step'] == 15
    replay = PersistentResearchPortfolioOwner(fresh.runtime).verify_replay()
    assert replay['replay_verified'] is True and replay['event_count'] == 2
    assert replay['candidate_count'] == replay['scientific_computation_count'] == 2


def test_autonomous_exact_law_independent_formal_checker_exp_and_poly(tmp_path, monkeypatch):
    """No answer is supplied to either generator; proof and archive are separate."""
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path / 'state'))
    api = LawSpaceAPI(Path(__file__).resolve().parents[1])
    poly = api.run_autonomous_exact_law_cycle(
        question='Frozen quadratic oscillator no answer provided',
        coordinates=['x', 'y'], evolution={'x':'y','y':'-x'},
        action_budget=3, persist=True)
    assert poly['actions_executed'][-1]['local_formal_verified'] is True
    assert poly['actions_executed'][-1]['candidate']['independent_local_formal_checks'][0][
        'formal_check']['verified'] is True
    expo = api.run_autonomous_exact_law_cycle(
        question='Frozen exponential invariant no answer provided',
        coordinates=['x','y'], evolution={'x':'x','y':'(1+x)*y'},
        action_budget=4, persist=True)
    last = expo['actions_executed'][-1]
    assert last['action']['operation'] == 'EXPONENTIAL_DARBOUX'
    assert last['local_formal_verified'] is True
    assert any('exp(x)' in q['candidate_expression'] for q in last[
        'candidate']['independent_local_formal_checks'])
    assert last['candidate']['claim_boundary']['world_first_discovery'] is False
    assert PersistentResearchPortfolioOwner(api.runtime).verify_replay()['event_count'] == 7
    try:
        api.run_autonomous_exact_law_cycle(
            question='Frozen exponential invariant no answer provided',
            coordinates=['x','y'], evolution={'x':'x','y':'x*y'},
            action_budget=1, persist=True)
    except ValueError as err:
        assert 'different field' in str(err)
    else:
        raise AssertionError('reusing frozen question with altered flow must be refused')


def test_autonomous_exact_law_readonly_and_no_arbitrary_12_axis_ceiling(tmp_path, monkeypatch):
    """Run a 13-dimensional exact linear shell under a finite call budget."""
    from source.organs.orchestration.api import LawSpaceAPI
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path / 'state'))
    api=LawSpaceAPI(Path(__file__).resolve().parents[1])
    coords=[f'a{i}' for i in range(13)]
    flow={name:'0' for name in coords}
    row=api.run_autonomous_exact_law_cycle(
        question='13D exact finite Lie space',coordinates=coords,
        evolution=flow,action_budget=1,monomial_budget=30,persist=False)
    assert row['start_step'] == 0
    assert row['actions_executed'][0]['local_formal_verified']
    assert row['actions_executed'][0]['memory']['status'] == 'READ_ONLY_PREVIEW_NO_PERSISTENCE'
    assert api.get_autonomous_exact_law_progress(question=row['question'])['exists'] is False


def test_c131_darboux_singleton_cofactor_relation_and_native_replay(tmp_path, monkeypatch):
    """C131: one-supported-coordinate cofactor nullspace must not crash igcd.

    Regression of the C130 Lotka–Volterra EXPONENTIAL_DARBOUX continuation.
    Use the existing Atlas mathematical owner and the resident LawSpaceAPI.
    """
    import sympy as sp
    from source.organs.foundation.schema import digest_payload
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner

    coordinates = ['x', 'y', 'z']
    field = {'x': 'x*(y-z)', 'y': 'y*(z-x)', 'z': 'z*(x-y)'}
    direct = T.synthesize_darboux_cofactor_integrals(
        coordinates=coordinates, evolution=field, max_factor_degree=1,
        max_cofactor_degree=1, maximum_cofactor_tests=24,
        monomial_budget=64, exponential_numerator_degree=1)
    assert direct['status'] == 'EXACT_DARBOUX_FIRST_INTEGRAL_FOUND'
    assert direct['digest'] == digest_payload({k: v for k, v in direct.items() if k != 'digest'})
    assert direct['cofactor_relation_dimension'] >= 2
    assert {'x + y + z', 'x*y*z'} <= {
        row['expression'] for row in direct['verified_first_integrals']}
    x, y, z = sp.symbols('x y z', real=True)
    for row in direct['verified_first_integrals']:
        value = sp.sympify(row['expression'], locals={'x': x, 'y': y, 'z': z})
        remainder = sp.cancel(sp.diff(value, x)*x*(y-z)
                              + sp.diff(value, y)*y*(z-x)
                              + sp.diff(value, z)*z*(x-y))
        assert sp.Poly(sp.together(remainder).as_numer_denom()[0], x, y, z).is_zero

    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path / 'outside_sealed_tree'))
    api = LawSpaceAPI(Path(__file__).resolve().parents[1])
    first = api.run_autonomous_exact_law_cycle(
        question='C131 regression: cyclic Lotka-Volterra (no target formula)',
        coordinates=coordinates, evolution=field, action_budget=3,
        monomial_budget=64, persist=True)
    assert first['next_step'] == 3
    fresh = LawSpaceAPI(Path(__file__).resolve().parents[1])
    replayed = fresh.run_autonomous_exact_law_cycle(
        question='C131 regression: cyclic Lotka-Volterra (no target formula)',
        coordinates=coordinates, evolution=field, action_budget=1,
        monomial_budget=64, persist=True)
    assert replayed['start_step'] == 3 and replayed['next_step'] == 4
    action = replayed['actions_executed'][0]
    assert action['action']['operation'] == 'EXPONENTIAL_DARBOUX'
    assert action['local_formal_verified'] is True
    checked = action['candidate']['independent_local_formal_checks']
    assert {'x + y + z', 'x*y*z'} <= {
        r['candidate_expression'] for r in checked if r['verified']}
    assert all(r['formal_check']['verified'] for r in checked)
    portfolio = PersistentResearchPortfolioOwner(fresh.runtime)
    assert portfolio.verify_replay()['replay_verified'] is True
    assert portfolio.verify_replay()['event_count'] == 4
    assert action['candidate_id'] in portfolio.load()['entries']


def test_c134_full_lie_kernel_never_truncated_by_one_representative_quota():
    """A presentation limit cannot hide exact mathematical directions."""
    import sympy as sp
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    flow = {'x':'0','y':'0','z':'-z'}
    full = T.synthesize_polynomial_first_integrals(
        coordinates=['x','y','z'],evolution=flow,
        max_degree=2,maximum_invariants=1,monomial_budget=15)
    assert full['kernel_dimension']==5
    assert len(full['full_lie_kernel_basis'])==5
    assert full['full_lie_kernel_basis_complete']
    assert full['functionally_independent_representatives']==1
    assert not full['functional_independence_fully_classified']
    for row in full['full_lie_kernel_basis']:
        x,y,z=sp.symbols('x y z',real=True)
        expression=sp.sympify(row['polynomial'],locals={'x':x,'y':y,'z':z})
        assert sp.expand(sp.diff(expression,z)*(-z))==0


def test_c134_exact_linear_lumping_births_missing_axis_and_deep_law():
    """The born quotient is exact; an answer is not passed to synthesis."""
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    from source.organs.foundation.schema import digest_payload
    source={'x':'y+z','y':'-x**5','z':'0'}
    from source.organs.orchestration.api import LawSpaceAPI
    result=LawSpaceAPI(Path(__file__).resolve().parents[1]).derive_exact_linear_lumping_axes({
        'coordinates':['x','y','z'],'evolution':source,'seed_observables':['x']})
    assert result['status']=='EXACT_LINEAR_QUOTIENT_VERIFIED'
    assert result['source_dimension']==3
    assert result['quotient_dimension']==2
    assert result['born_axis_count']==1
    assert all(x=='0' for x in result['exact_intertwining_residuals'])
    assert result['digest']==digest_payload({k:v for k,v in result.items() if k!='digest'})
    small={'coordinates':result['reduced_coordinates'],'evolution':result['reduced_evolution']}
    for degree in range(1,6):
        assert not T.synthesize_polynomial_first_integrals(
            **small,max_degree=degree)['kernel_dimension']
    level6=T.synthesize_polynomial_first_integrals(**small,max_degree=6)
    assert level6['kernel_dimension']==1
    assert level6['invariants'][0]['lie_certificate']['derivative']=='0'
    # Negative: the same projection must not be certified if the derivative
    # depends on the hidden coordinate and exact closure needs a third axis.
    failure=T.discover_exact_linear_lumping(coordinates=['x','y','z'],
        evolution={'x':'y+z','y':'-x**5+z','z':'0'},seed_observables=['x'])
    assert failure['quotient_dimension']==3
    assert all(x=='0' for x in failure['exact_intertwining_residuals'])


def test_exact_meromorphic_obstruction_native_and_resonant_controls():
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as V
    from source.organs.foundation.schema import digest_payload
    verifier=V(Path(__file__).resolve().parents[1])
    positive=[{'x':'y','y':'z','z':'-x-3*y-2*z-x**3+2*x**2*y+3*x*y**2-2*y**3'},
              {'x':'y','y':'-x-3*y'},
              {'x':'y','y':'z','z':'w','w':'-x-w'},
              {'x':'x+x**2'}]
    for field in positive:
        args=dict(coordinates=list(field),evolution=field)
        c=T.certify_meromorphic_spectral_obstruction(**args)
        assert c['nonconstant_global_rational_integrals_excluded']
        assert verifier.verify_meromorphic_spectral_obstruction(**args,certificate=c)['verified']
        forged={**c,'trace':'999'}
        forged['digest']=digest_payload({k:v for k,v in forged.items() if k!='digest'})
        assert not verifier.verify_meromorphic_spectral_obstruction(**args,certificate=forged)['verified']
    # Known integrals x/y, x^2+y^2, xy; and a non-equilibrium origin.
    for field in [{'x':'-x','y':'-y'}, {'x':'y','y':'-x'}, {'x':'x','y':'-y'}, {'x':'1+x'}]:
        args=dict(coordinates=list(field),evolution=field)
        c=T.certify_meromorphic_spectral_obstruction(**args)
        assert not c['nonconstant_global_rational_integrals_excluded']
        assert not verifier.verify_meromorphic_spectral_obstruction(**args,certificate=c)['verified']
        assert not c['claim_boundary']['failed_sufficient_test_proves_resonance']
    # A prime degree above the Galois backend's degree-6 boundary.
    field={f'x{i}':f'x{i+1}' for i in range(6)}
    field['x6']='-2*x0-2*x6' # t^7+2t^6+2, Eisenstein at 2
    c=T.certify_meromorphic_spectral_obstruction(coordinates=list(field),evolution=field)
    assert c['method']=='IRREDUCIBLE_PRIME_DEGREE_CYCLOTOMIC'
    assert verifier.verify_meromorphic_spectral_obstruction(coordinates=list(field),evolution=field,certificate=c)['verified']


def test_meromorphic_obstruction_autonomous_memory_and_goal_binding(tmp_path, monkeypatch):
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    from source.organs.mathematics.mathematical_invention import FormalMathematicalVerificationOwner as V
    import copy
    root=Path(__file__).resolve().parents[1]
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    api=LawSpaceAPI(root)
    first=api.run_autonomous_exact_law_cycle(action_budget=1,persist=True)
    row=first['actions_executed'][0]; candidate=row['candidate']
    assert row['meromorphic_nonexistence_verified'] is True
    assert candidate['resolved_mathematical_obligations'][0]['kind']=='NO_NONCONSTANT_MEROMORPHIC_OR_RATIONAL_FIRST_INTEGRALS'
    assert any(o['kind']=='DARBOUX_FACTORS_AND_NONMEROMORPHIC_INTEGRABILITY' for o in candidate['proof_obligations'])
    assert candidate['meromorphic_spectral_verification']['verified']
    proof=copy.deepcopy(candidate['meromorphic_spectral_formal_proof'])
    proof['statement']='All analytic systems have no first integrals'
    assert not V(root).verify(proof)['verified']
    fresh=LawSpaceAPI(root)
    restored=fresh.get_persistent_formal_mathematical_candidate(candidate_id=row['candidate_id'])
    assert restored==candidate
    assert fresh.get_autonomous_exact_law_progress(question=first['question'])['progress']['meromorphic_nonexistence_verified']
    assert PersistentResearchPortfolioOwner(fresh.runtime).verify_replay()['replay_verified']
    frontier=fresh.get_persistent_formal_mathematical_frontier(question=first['question'])
    assert frontier['filtered_count']>=1
    assert fresh.runtime.verify_frozen_system_tree()['status']=='PASS_FROZEN_SYSTEM_TREE'


def test_exact_saturated_resonance_lattice_and_native_birth():
    import sympy as sp
    from sympy.matrices.normalforms import smith_normal_form
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as V
    v=V(Path(__file__).resolve().parents[1])
    for spectrum,rank in [([2,3,5],2),([0,0],2),([1,1],1),
            ([sp.sqrt(2),-sp.sqrt(2)],1),([sp.I,-sp.I],1),([1,sp.sqrt(2),1+sp.sqrt(2)],1),([1,sp.sqrt(2)],0)]:
        r=T.exact_algebraic_resonance_lattice(spectrum=spectrum)
        cols=r['integer_basis_columns']; assert len(cols)==rank
        for m in cols: assert sp.simplify(sum(a*b for a,b in zip(m,spectrum)))==0
        B=sp.Matrix(cols).T if cols else sp.zeros(len(spectrum),0)
        S=smith_normal_form(B,domain=sp.ZZ) if cols else B
        assert all(abs(S[i,i])==1 for i in range(rank))
    model={'coordinates':['x','y'],'evolution':{'x':'-x','y':'-2*y'}}
    birth=T.birth_integrals_from_resonance(**model)
    assert any(r['verified_first_integral'] for r in birth['directions'])
    assert v.verify_equilibrium_resonance_lattice(**model,certificate=birth['equilibrium_certificate'])['verified']
    changed={**model,'evolution':{'x':'-x','y':'-2*y+x**2'}}
    nonlinear=T.birth_integrals_from_resonance(**changed)
    assert nonlinear['directions'] and not any(r['verified_first_integral'] for r in nonlinear['directions'])
    assert not nonlinear['claim_boundary']['nonlinear_correction_search_complete']
    # Non-origin algebraic point; coefficients of the Jacobian are exact algebraic numbers.
    shifted=T.resonance_lattice_at_equilibrium(coordinates=['x'],evolution={'x':'x**2-2'},equilibrium=[sp.sqrt(2)])
    assert shifted['lattice']['lattice_rank']==0
    assert v.verify_equilibrium_resonance_lattice(coordinates=['x'],evolution={'x':'x**2-2'},equilibrium=[sp.sqrt(2)],certificate=shifted)['verified']


def test_exact_resonance_birth_joins_common_formal_memory(tmp_path,monkeypatch):
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    root=Path(__file__).resolve().parents[1]
    api=LawSpaceAPI(root)
    result=api.run_autonomous_exact_law_cycle(question='Find exact relations in an unknown linear flow',
        coordinates=['x','y'],evolution={'x':'-x','y':'-2*y'},action_budget=1,persist=True)
    candidate=result['actions_executed'][0]['candidate']
    rows=[r for r in candidate['independent_local_formal_checks'] if r.get('source_operator')=='EXACT_RESONANCE_LATTICE']
    assert rows and all(r['verified'] and r['nonzero_domain_condition'] for r in rows)
    assert not candidate['meromorphic_spectral_verification']['verified']
    fresh=LawSpaceAPI(root)
    assert fresh.get_persistent_formal_mathematical_candidate(candidate_id=candidate['candidate_id'])==candidate
    assert PersistentResearchPortfolioOwner(fresh.runtime).verify_replay()['replay_verified']


def test_universal_nonlinear_observation_generator_and_negative_control():
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as V
    v=V(Path(__file__).resolve().parents[1])
    # No target generator supplied; nonlinear products in two differently typed flows.
    cases=[({'coordinates':['x','y'],'evolution':{'x':'x','y':'2*y'},'observables':{'q':'x*y'}}, {'q':'3*q'}),
           ({'coordinates':['a','b'],'evolution':{'a':'a**2*b','b':'a*b**2'},'observables':{'p':'a*b'}}, {'p':'2*p**2'}),
           ({'coordinates':['u','v'],'evolution':{'u':'u*v','v':'-v**2'},'observables':{'s':'u*v'}}, {'s':'0'})]
    for model,expected in cases:
        rates={k:T.derive(coordinates=model['coordinates'],evolution=model['evolution'],observable=f)['derivative'] for k,f in model['observables'].items()}
        receipt=T.diagnose_representation_closure(coordinates=model['coordinates'],observables=model['observables'],lie_derivatives=rates)
        assert receipt['closure_method']=='EXACT_GRAPH_IDEAL_FACTORIZATION'
        assert receipt['closure_functions']==expected
        assert v.verify_polynomial_observation_closure(**model,closure_functions=expected)['verified']
        forged={k:'1+('+f+')' for k,f in expected.items()}
        assert not v.verify_polynomial_observation_closure(**model,closure_functions=forged)['verified']
    # The map x^2 does not determine 2xy; identical observations on x and -x.
    bad=T.diagnose_representation_closure(coordinates=['x','y'],observables={'q':'x**2'},lie_derivatives={'q':'2*x*y'})
    assert bad['status']=='PROVED_NOT_AUTONOMOUSLY_CLOSED' and bad['born_research_objects']


def test_universal_autonomous_dispatch_and_graph_closure_memory(tmp_path,monkeypatch):
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    root=Path(__file__).resolve().parents[1]; api=LawSpaceAPI(root)
    cases=[{'kind':'exact_symbolic_algebraic','algebraic_model':{'equations':['x-a','a-b'],'hidden_variables':['a'],'observable_variables':['x','b']}},
           {'kind':'exact_variational_principle','variational_model':{'coordinates':['q'],'velocities':['v'],'lagrangian':'(v**2-q**2)/2'}}]
    for spec in cases:
        result=api.run_autonomous_research({'question':'Find unknown conditional law from premises','dynamics_specification':spec})
        assert result['status']=='SELECTED_EXISTING_METHOD_EXECUTED'
        assert result['executed_research']['status'] in ('CONDITIONAL_ALGEBRAIC_THEOREM_REPLAYED','CONDITIONAL_VARIATIONAL_THEOREM_REPLAYED')
    spec={'kind':'polynomial_flow','coordinates':['x','y'],'evolution':{'x':'x','y':'2*y'},'observables':{'q':'x*y'}}
    result=api.run_autonomous_research({'question':'Find a closed generator without knowing the answer',
        'dynamics_specification':spec,'research_budget':8,'commit_resident_state':True})
    research=result['executed_research']; checks=research['exact_graph_closure_formal_checks']
    assert checks and checks[0]['formal_verification']['verified']
    candidate=research['generated_candidate']; fresh=LawSpaceAPI(root)
    restored=fresh.get_persistent_formal_mathematical_candidate(candidate_id=candidate['candidate_id'])
    assert restored['exact_graph_closure_research']==checks
    assert PersistentResearchPortfolioOwner(fresh.runtime).verify_replay()['replay_verified']


def test_exact_morphism_composition_and_incompatible_interface():
    import copy
    from source.organs.mathematics.mathematical_invention import MorphismDiscoveryOwner as M, FormalMathematicalVerificationOwner as V
    v=V(Path(__file__).resolve().parents[1])
    first={'frozen_model':{'coordinates':['x','y'],'evolution':{'x':'x','y':'2*y'},'observables':{'q':'x*y'}},'born_generator':{'q':'3*q'}}
    second={'frozen_model':{'coordinates':['a'],'evolution':{'a':'3*a'},'observables':{'r':'a**2'}},'born_generator':{'r':'6*r'}}
    third={'frozen_model':{'coordinates':['r'],'evolution':{'r':'6*r'},'observables':{'s':'r**3'}},'born_generator':{'s':'18*s'}}
    c=M.compose_polynomial_observation_maps(first=first,second=second)
    assert c['frozen_model']['observables']=={'r':'x**2*y**2'}
    assert c['middle_coordinate_identification']=={'a':'q'}
    assert v.verify_polynomial_morphism_composition(first=first,second=second,composite=c)['verified']
    left=M.compose_polynomial_observation_maps(first=c,second=third)
    right=M.compose_polynomial_observation_maps(first=first,second=M.compose_polynomial_observation_maps(first=second,second=third))
    assert left['frozen_model']==right['frozen_model']
    assert left['born_generator']==right['born_generator']=={'s':'18*s'}
    forged=copy.deepcopy(c); forged['frozen_model']['observables']['r']='2*x**2*y**2'
    assert not v.verify_polynomial_morphism_composition(first=first,second=second,composite=forged)['verified']
    bad=copy.deepcopy(second);bad['frozen_model']['evolution']['a']='4*a';bad['born_generator']['r']='8*r'
    assert M.compose_polynomial_observation_maps(first=first,second=bad) is None


def test_morphism_composition_reuses_native_memory_after_restart(tmp_path,monkeypatch):
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    root=Path(__file__).resolve().parents[1]
    models=[{'kind':'polynomial_flow','coordinates':['x','y'],'evolution':{'x':'x','y':'2*y'},'observables':{'q':'x*y'}},
            {'kind':'polynomial_flow','coordinates':['a'],'evolution':{'a':'3*a'},'observables':{'r':'a**2'}},
            {'kind':'polynomial_flow','coordinates':['r'],'evolution':{'r':'6*r'},'observables':{'s':'r**3'}}]
    results=[]
    for i,model in enumerate(models):
        api=LawSpaceAPI(root)
        result=api.run_autonomous_research({'question':f'Exact composition experiment {i}',
            'dynamics_specification':model,'research_budget':8,'commit_resident_state':True})['executed_research']
        results.append(result)
    first=results[0]['generated_candidate']; second=results[1]['generated_candidate']; third=results[2]['generated_candidate']
    assert any(r['source_candidate_id']==first['candidate_id'] and r['frozen_model']['observables']=={'r':'x**2*y**2'} for r in second['exact_morphism_composition_research'])
    assert any(r['frozen_model']['observables']=={'s':'x**6*y**6'} and r['formal_verification']['verified'] for r in third['exact_morphism_composition_research'])
    api=LawSpaceAPI(root)
    assert api.get_persistent_formal_mathematical_candidate(candidate_id=first['candidate_id'])==first
    assert api.get_persistent_formal_mathematical_candidate(candidate_id=third['candidate_id'])==third
    assert PersistentResearchPortfolioOwner(api.runtime).verify_replay()['replay_verified']


def test_exact_composition_search_retains_all_compatible_permutations():
    from source.organs.mathematics.mathematical_invention import MorphismDiscoveryOwner as M, FormalMathematicalVerificationOwner as V
    v=V(Path(__file__).resolve().parents[1])
    first={'frozen_model':{'coordinates':['x','y'],'evolution':{'x':'x','y':'y'},'observables':{'a':'x','b':'y'}},'born_generator':{'a':'a','b':'b'}}
    second={'frozen_model':{'coordinates':['u','v'],'evolution':{'u':'u','v':'v'},'observables':{'r':'u**2'}},'born_generator':{'r':'2*r'}}
    rows=list(M.iter_polynomial_observation_compositions(first=first,second=second))
    assert len(rows)==2
    assert {r['frozen_model']['observables']['r'] for r in rows}=={'x**2','y**2'}
    assert all(v.verify_polynomial_morphism_composition(first=first,second=second,composite=r)['verified'] for r in rows)
    # An interface with a different coupling is not licensed by matching dimensions.
    second['frozen_model']['evolution']['v']='2*v'
    assert not list(M.iter_polynomial_observation_compositions(first=first,second=second))


def test_morphism_composition_reuses_historical_organ_experience(tmp_path,monkeypatch):
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    from source.organs.foundation.schema import digest_payload
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    root=Path(__file__).resolve().parents[1]
    api=LawSpaceAPI(root)
    source={'continuous':{'coordinates':['x','y'],'vector_field':['-5*x-2*y-(x+y)**2','4*x+y+(x+y)**2']}}
    target={'continuous':{'coordinates':['q','p'],'vector_field':['p','-3*q-4*p']},'max_morphism_degree':2}
    old=api.discover_and_retain_phi_morphism(source=source,target=target)
    assert old['status']=='EXACT_UNPAIRED_CONTINUOUS_MORPHISM_DISCOVERED'
    spec={'kind':'polynomial_flow','coordinates':['q','p'],'evolution':{'q':'p','p':'-3*q-4*p'},'observables':{'s':'(p+q)*(p+3*q)'}}
    req={'question':'Research with an independently retained old coordinate morphism','dynamics_specification':spec,'research_budget':8,'commit_resident_state':True}
    req={**req,'request_digest':digest_payload(req),'idempotency_key':'compose-retained-morphism-once'}
    fresh=LawSpaceAPI(root)
    result=fresh.run_autonomous_research(req)['executed_research']
    candidate=result['generated_candidate']
    rows=candidate['exact_morphism_composition_research']
    assert any(r.get('source_receipt_digest')==old['frozen_evidence_digest'] and r['born_generator']=={'s':'-4*s'} and r['formal_verification']['verified'] for r in rows)
    assert fresh.get_persistent_formal_mathematical_candidate(candidate_id=candidate['candidate_id'])==candidate
    assert fresh.get_shared_research_organ_experiences()['count']==1
    # A repeat must not claim that a different candidate was committed.
    retried=LawSpaceAPI(root).run_autonomous_research(req)['executed_research']
    assert retried['generated_candidate']==candidate
    assert PersistentResearchPortfolioOwner(fresh.runtime).verify_replay()['replay_verified']


def test_exact_operator_algebra_closure_and_forgery():
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as V
    from source.organs.foundation.schema import digest_payload
    import copy
    base={'representation':'rational_matrix','coordinates':['x','y'],'generators':{'a':[[0,1],[0,0]],'b':[[0,0],[1,0]]}}
    for mode,dimension in [('associative',4),('lie',3),('jordan',3)]:
        model={**base,'closure':mode}
        r=T.close_exact_operator_algebra(model=model,action_budget=100)
        assert r['status']=='EXACT_GENERATED_SPAN_CLOSED' and len(r['basis'])==dimension
        assert V.verify_operator_algebra(model=model,certificate=r)['verified']
        bad=copy.deepcopy(r);bad['relations'][0]['coordinates'][0]='42';bad.pop('digest');bad['digest']=digest_payload(bad)
        assert not V.verify_operator_algebra(model=model,certificate=bad)['verified']
        bad=copy.deepcopy(r);bad['matrix_spaces'][0]['kernel']=[];bad.pop('digest');bad['digest']=digest_payload(bad)
        assert not V.verify_operator_algebra(model=model,certificate=bad)['verified']
    zero={**base,'generators':{'z':[[0,0],[0,0]]}}
    r=T.close_exact_operator_algebra(model=zero,action_budget=1)
    assert r['basis']==[] and V.verify_operator_algebra(model=zero,certificate=r)['verified']
    assert r['seed_relations'][0]['matrix_spaces']=={'kernel':[['1','0'],['0','1']],'image':[]}
    import pytest
    with pytest.raises(ValueError): T.close_exact_operator_algebra(model={**base,'generators':{'a':[[0.0,1],[0,0]]}},action_budget=1)


def test_exact_operator_algebra_unbounded_lie_frontier():
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as V
    m={'representation':'polynomial_derivation','coordinates':['x'],'generators':{'a':{'x':'x**2'},'b':{'x':'x**3'}}}
    a=T.close_exact_operator_algebra(model=m,action_budget=3)
    b=T.close_exact_operator_algebra(model=m,action_budget=30,previous=a)
    c=T.close_exact_operator_algebra(model=m,action_budget=33)
    assert b==c and b['status']=='OPEN_ACTION_BUDGET' and len(b['basis'])>len(a['basis'])
    assert V.verify_operator_algebra(model=m,certificate=b)['verified']
    assert any(any(term['powers']==[7] for term in row['x']) for row in b['basis'])
    m['generators']={'a':{'x':'1'},'b':{'x':'x**2'}}
    r=T.close_exact_operator_algebra(model=m,action_budget=100)
    assert r['status']=='EXACT_GENERATED_SPAN_CLOSED' and len(r['basis'])==3
    assert V.verify_operator_algebra(model=m,certificate=r)['verified']


def test_exact_operator_algebra_native_portfolio_resume(tmp_path,monkeypatch):
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    root=Path(__file__).resolve().parents[1]
    m={'representation':'rational_matrix','coordinates':['x','y'],'generators':{'a':[[0,1],[0,0]],'b':[[0,0],[1,0]]}}
    req={'question':'Exact operator closure','dynamics_specification':{'kind':'exact_operator_algebra','operator_model':m},'research_budget':1,'commit_resident_state':True}
    a=LawSpaceAPI(root).run_autonomous_research(req)['executed_research']['generated_candidate']
    api=LawSpaceAPI(root)
    step=api.run_autonomous_open_frontier_cycle(action_budget=1,persist=True,focus_candidate_id=a['candidate_id'])['actions'][0]
    advanced=step['native_owner_receipt']['produced_object']
    assert step['frozen_action']['required_obligation']=='CONTINUE_OPERATOR_ALGEBRA'
    assert advanced['source_candidate_id']==a['candidate_id'] and len(advanced['exact_operator_algebra']['relations'])==2
    assert api.get_persistent_formal_mathematical_candidate(candidate_id=advanced['candidate_id'])==advanced
    req['research_budget']=30
    api=LawSpaceAPI(root)
    b=api.run_autonomous_research(req)['executed_research']['generated_candidate']
    assert b['source_candidate_id']==advanced['candidate_id'] and b['exact_operator_algebra']['status']=='EXACT_GENERATED_SPAN_CLOSED'
    assert api.get_persistent_formal_mathematical_candidate(candidate_id=a['candidate_id'])==a
    q={'question':'Exact operator relation a squared','dynamics_specification':{'kind':'exact_operator_algebra','operator_relation_query':{'candidate_id':b['candidate_id'],'polynomial':[{'word':['a','a'],'coefficient':'1'}]}},'commit_resident_state':True}
    relation=api.run_autonomous_research(q)['executed_research']['generated_candidate']
    assert relation['formal_verification']['verified']
    assert api.get_persistent_formal_mathematical_candidate(candidate_id=relation['candidate_id'])==relation
    assert PersistentResearchPortfolioOwner(api.runtime).verify_replay()['replay_verified']


def test_exact_operator_algebra_differential_composition_and_frozen_goal():
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as V
    from source.organs.foundation.schema import digest_payload
    import copy
    base={'representation':'polynomial_differential_operator','coordinates':['x'],
        'generators':{'D':[{'derivative':[1],'coefficient':'1'}],
                      'X':[{'derivative':[0],'coefficient':'x'}]}}
    m={**base,'closure':'lie'}
    r=T.close_exact_operator_algebra(model=m,action_budget=40)
    assert r['status']=='EXACT_GENERATED_SPAN_CLOSED' and len(r['basis'])==3
    assert V.verify_operator_algebra(model=m,certificate=r)['verified']
    assert r['basis'][2]==[{'derivative':[0],'coefficient':[{'powers':[0],'value':'-1'}]}]
    a=T.close_exact_operator_algebra(model=base,action_budget=5)
    b=T.close_exact_operator_algebra(model=base,action_budget=19,previous=a)
    assert b==T.close_exact_operator_algebra(model=base,action_budget=24)
    assert b['status']=='OPEN_ACTION_BUDGET' and len(b['basis'])>len(a['basis'])
    bad=copy.deepcopy(b);bad['pending_pairs'].pop();bad.pop('digest');bad['digest']=digest_payload(bad)
    assert not V.verify_operator_algebra(model=base,certificate=bad)['verified']
    high={**base,'generators':{'D':[{'derivative':[7],'coefficient':1}],
                                  'X':[{'derivative':[0],'coefficient':'x**7'}]}}
    q=T.close_exact_operator_algebra(model=high,action_budget=4)
    assert V.verify_operator_algebra(model=high,certificate=q)['verified']
    index=q['origins'].index({'pair':[0,1]})
    assert {'derivative':[0],'coefficient':[{'powers':[0],'value':'5040'}]} in q['basis'][index]
    verifier=V(Path(__file__).resolve().parents[1]);statement=V.operator_algebra_conclusion(b)
    p={'theorem_id':'OPEN_OPERATOR_PREFIX','statement':statement,'assumptions':[],
        'lemmas':[{'id':'L','statement':statement,'depends_on':[],
                   'verification':{'method':'EXACT_OPERATOR_ALGEBRA','model':base,'certificate':b,'expected_conclusion':statement}}],
        'conclusion_id':'L'}
    assert verifier.verify(p)['verified']
    p['statement']='The entire infinite differential algebra has been exhausted'
    p['lemmas'][0]['statement']=p['statement'];p['lemmas'][0]['verification']['expected_conclusion']=p['statement']
    assert not verifier.verify(p)['verified']


def test_exact_operator_algebra_transport_and_reuse_previous_morphism(tmp_path,monkeypatch):
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.mathematics.mathematical_invention import MorphismDiscoveryOwner as M, FormalMathematicalVerificationOwner as V
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    from source.organs.foundation.schema import digest_payload
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    root=Path(__file__).resolve().parents[1]
    api=LawSpaceAPI(root)
    flow={'kind':'polynomial_flow','coordinates':['x','y'],'evolution':{'x':'x','y':'2*y'},'observables':{'q':'x*y'}}
    old=api.run_autonomous_research({'question':'Prior observation dynamics','dynamics_specification':flow,'research_budget':8,'commit_resident_state':True})['executed_research']['generated_candidate']
    assert old['exact_graph_closure_research'][0]['born_generator']=={'q':'3*q'}
    spec={'kind':'exact_operator_algebra','operator_model':{'representation':'polynomial_differential_operator','coordinates':['b'],'closure':'lie','generators':{'D':[{'derivative':[1],'coefficient':'1'}]}},
          'operator_sources':[{'candidate_id':old['candidate_id'],'kind':'observation_generator','index':0,'generator_name':'retained_flow','coordinate_identification':{'q':'b'}}]}
    req={'question':'New algebra from retained observation','dynamics_specification':spec,'research_budget':20,'commit_resident_state':True}
    api=LawSpaceAPI(root)
    c=api.run_autonomous_research(req)['executed_research']['generated_candidate']
    assert c['formal_verification']['verified'] and c['source_operator_bindings'][0]['transport_verification']['verified']
    assert c['operator_model']['generators']['retained_flow']==[{'derivative':[1],'coefficient':[{'powers':[1],'value':'3'}]}]
    assert c['exact_operator_algebra']['status']=='EXACT_GENERATED_SPAN_CLOSED' and len(c['exact_operator_algebra']['basis'])==2
    before=PersistentResearchPortfolioOwner(api.runtime).load()['digest']
    again=LawSpaceAPI(root).run_autonomous_research(req)['executed_research']
    assert again['generated_candidate']==c and PersistentResearchPortfolioOwner(api.runtime).load()['digest']==before
    # A different study imports one previously born basis operator into a renamed carrier.
    spec2={'kind':'exact_operator_algebra','operator_model':{'representation':'polynomial_differential_operator','coordinates':['z'],'closure':'lie','generators':{}},
        'operator_sources':[{'candidate_id':c['candidate_id'],'kind':'operator_basis','index':1,'generator_name':'carried','coordinate_identification':{'b':'z'}}]}
    req2={'question':'Reuse born operator in another study','dynamics_specification':spec2,'research_budget':10,'commit_resident_state':True}
    request_digest=digest_payload(req2);req2.update(idempotency_key='exact-operator-transport-1',request_digest=request_digest)
    second=LawSpaceAPI(root).run_autonomous_research(req2)['executed_research']['generated_candidate']
    assert second['source_operator_bindings'][0]['source_candidate_digest']==c['digest']
    assert second['formal_verification']['verified']
    assert LawSpaceAPI(root).run_autonomous_research(req2)['executed_research']['generated_candidate']==second
    assert PersistentResearchPortfolioOwner(api.runtime).verify_replay()['replay_verified']
    # Nontrivial two-dimensional coordinate permutation and a forged transport.
    m={'representation':'rational_matrix','coordinates':['x','y'],'generators':{'A':[[1,2],[3,4]]}}
    args={'source_model':m,'operator':m['generators']['A'],'target_representation':'rational_matrix','target_coordinates':['b','a'],'coordinate_identification':{'x':'a','y':'b'}}
    q=M.transport_exact_operator(**args);assert q==[['4','3'],['2','1']]
    assert V.verify_exact_operator_transport(**args,transported=q)['verified']
    assert not V.verify_exact_operator_transport(**args,transported=[['1','2'],['3','4']])['verified']


def test_original_generator_polynomial_kernel_and_v1_compatibility():
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as V
    from source.organs.foundation.schema import digest_payload
    import copy
    model={'representation':'rational_matrix','coordinates':['x','y'],'include_identity':True,
           'generators':{'a':[[0,1],[0,0]],'b':[[0,0],[1,0]]}}
    prefix=T.close_exact_operator_algebra(model=model,action_budget=1)
    assert prefix['free_algebra']['kernel_status']=='VERIFIED_RELATIONS_KERNEL_OPEN'
    legacy=copy.deepcopy(prefix); legacy.pop('free_algebra'); legacy['schema']='atlas-exact-operator-algebra/v1'; legacy.pop('digest'); legacy['digest']=digest_payload(legacy)
    assert V.verify_operator_algebra(model=model,certificate=legacy)['verified']
    closed=T.close_exact_operator_algebra(model=model,action_budget=40,previous=legacy)
    assert closed==T.close_exact_operator_algebra(model=model,action_budget=41)
    assert V.verify_operator_algebra(model=model,certificate=closed)['verified']
    presentation=closed['free_algebra']; assert presentation['kernel_status']=='TWO_SIDED_IDEAL_GENERATORS_COMPLETE'
    assert [{'word':['a','a'],'coefficient':'1'}] in [T.expand_operator_relation(presentation,i) for i in range(len(presentation['relations']))]
    bad=copy.deepcopy(closed); bad['free_algebra']['basis_expressions'][0]={'letter':'fake'}; bad.pop('digest');bad['digest']=digest_payload(bad)
    assert not V.verify_operator_algebra(model=model,certificate=bad)['verified']
    model={'representation':'polynomial_derivation','coordinates':['for'],'generators':{'a':{'for':[{'powers':[1],'value':'1'}]}}}
    r=T.close_exact_operator_algebra(model=model,action_budget=1); assert V.verify_operator_algebra(model=model,certificate=r)['verified']
    bad=copy.deepcopy(r);bad['basis'][0]['for']='x+';bad.pop('digest');bad['digest']=digest_payload(bad)
    assert not V.verify_operator_algebra(model=model,certificate=bad)['verified']
    assert not V.verify_operator_algebra(model=model,certificate=None)['verified']


def test_autonomous_operator_catalog_shared_portfolio(tmp_path,monkeypatch):
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    from source.organs.mathematics.mathematical_invention import FormalMathematicalVerificationOwner as V
    from source.organs.foundation.schema import digest_payload
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    root=Path(__file__).resolve().parents[1]
    flow={'kind':'polynomial_flow','coordinates':['x','y'],'evolution':{'x':'x','y':'2*y'},'observables':{'q':'x*y'}}
    source=LawSpaceAPI(root).run_autonomous_research({'question':'Catalog source law','dynamics_specification':flow,'research_budget':8,'commit_resident_state':True})['executed_research']['generated_candidate']
    assert source['exact_graph_closure_research']
    req={'question':'Catalog autonomously selects exact operators','dynamics_specification':{'kind':'exact_operator_algebra','operator_catalog':{'scope':'portfolio','closure':'lie'}},'research_budget':20,'commit_resident_state':True}
    frozen={**req,'request_digest':digest_payload(req),'idempotency_key':'operator-catalog-first'}
    first=LawSpaceAPI(root).run_autonomous_research(frozen)['executed_research']['generated_candidate']
    assert LawSpaceAPI(root).run_autonomous_research(frozen)['executed_research']['generated_candidate']==first
    second=LawSpaceAPI(root).run_autonomous_research(req)['executed_research']['generated_candidate']
    assert first['source_catalog_key']!=second['source_catalog_key']
    assert all(c['formal_verification']['verified'] and c['source_operator_bindings'][0]['source_candidate_digest']==source['digest'] for c in (first,second))
    assert any(len(c['exact_operator_algebra']['basis'])==2 for c in (first,second))
    api=LawSpaceAPI(root)
    assert api.get_persistent_formal_mathematical_candidate(candidate_id=first['candidate_id'])==first
    assert PersistentResearchPortfolioOwner(api.runtime).verify_replay()['replay_verified']
    assert api.run_autonomous_research(req)['executed_research']['status']=='OPEN_NO_UNPROCESSED_TYPED_CARRIER'


def test_recursive_operator_structure_and_exact_observation_boxes(tmp_path,monkeypatch):
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as V
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    root=Path(__file__).resolve().parents[1]
    m={'representation':'rational_matrix','coordinates':['x','y'],'closure':'lie',
       'generators':{'a':[[0,1],[0,0]],'b':[[0,0],[1,0]]}}
    s={'kind':'exact_operator_algebra','operator_model':m}
    recursive={'kind':'exact_operator_algebra','operator_catalog':{'scope':'recursive','closure':'lie'}}
    def run(spec,budget):
        return LawSpaceAPI(root).run_universal_dynamics_research(question='Recursive table test',specification=spec,research_budget=budget,persist=True)
    prefix=run(s,1)['generated_candidate']; assert prefix['exact_operator_algebra']['pending_pairs']
    assert run(recursive,20)['status']=='OPEN_NO_UNPROCESSED_TYPED_CARRIER'
    source=run(s,20)['generated_candidate']; assert source['formal_verification']['verified']
    born=run(recursive,20)['generated_candidate']; cert=born['exact_operator_algebra']
    assert len(cert['basis'])==3 and not cert['pending_pairs']
    assert V.verify_operator_algebra(model=born['operator_model'],certificate=cert)['verified']
    assert all(r['source_reference']['kind']=='operator_structure_action' and r['source_candidate_digest']==source['digest'] for r in born['source_operator_bindings'])
    assert born['operator_model']['generators']==T.operator_structure_carrier(source['exact_operator_algebra'])['generators']
    assert run(recursive,20)['status']=='OPEN_NO_UNPROCESSED_TYPED_CARRIER'
    api=LawSpaceAPI(root); assert PersistentResearchPortfolioOwner(api.runtime).verify_replay()['replay_verified']
    law=api.derive_exact_symbolic_laws({'equations':['z-x**2'],'hidden_variables':[],'observable_variables':['x','z']})
    boxes=[{'row_id':'consistent','coordinates':{'x':['-1','1'],'z':['0','1']}},
           {'row_id':'excluded','coordinates':{'x':['0','1'],'z':['2','3']}}]
    check=api.verify_exact_symbolic_laws(law,observation_boxes=boxes)
    assert check['excluded_row_count']==1 and not check['rows'][0]['excluded'] and check['rows'][1]['excluded']
    assert check['claim_boundary']['world_attested'] is False


def test_global_physical_axis_space_returns_to_native_ledger(tmp_path):
    from evaluation.unified_release_qualification import _global_physical_axis_probe
    checks, metrics=_global_physical_axis_probe(Path(__file__).resolve().parents[1],tmp_path)
    assert all(checks.values()), (checks,metrics)


def test_prime_field_domain_operator_and_symbolic_replay():
    """Identical integer premises can generate different exact field laws."""
    import copy
    import itertools
    import pytest
    import sympy as sp
    from source.organs.foundation.schema import digest_payload
    from source.organs.mathematics.mathematical_invention import (
        TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as V,
        MorphismDiscoveryOwner as M)
    def field(p): return {'kind':'prime_field','modulus':p}
    base={'representation':'rational_matrix','coordinates':['a','b'],
          'generators':{'C':[[1,2],[2,4]]},'include_identity':True}
    r=T.close_exact_operator_algebra(model=base,action_budget=20)
    assert V.verify_operator_algebra(model=base,certificate=r)['verified']
    for p in [2,3,5,7,11]:
        m={**base,'representation':'finite_field_matrix','coefficient_domain':field(p)}
        prefix=T.close_exact_operator_algebra(model=m,action_budget=1)
        c=T.close_exact_operator_algebra(model=m,action_budget=19,previous=prefix)
        assert c==T.close_exact_operator_algebra(model=m,action_budget=20)
        assert c['coefficient_domain']==field(p) and V.verify_operator_algebra(model=m,certificate=c)['verified']
        # Not given to discovery: independent verification of the polynomial law.
        terms=[{'word':['C','C'],'coefficient':'1'},{'word':['C'],'coefficient':'-5'}]
        n=T.reduce_operator_polynomial(model=m,certificate=c,polynomial=terms)
        assert n['identity_zero'] and V.verify_operator_polynomial(model=m,certificate=c,receipt=n)['verified']
        assert c['seed_relations'][0]['matrix_spaces']['image']==[['1',str(2%p)]]
        bad=copy.deepcopy(c);bad['relations'][0]['coordinates'][0]=str((int(bad['relations'][0]['coordinates'][0])+1)%p)
        bad['digest']=digest_payload({k:v for k,v in bad.items() if k!='digest'})
        assert not V.verify_operator_algebra(model=m,certificate=bad)['verified']
        args=dict(source_model=m,operator=c['basis'][0],target_representation='finite_field_matrix',target_coordinates=['b','a'],coordinate_identification=None,target_coefficient_domain=field(p))
        moved=M.transport_exact_operator(**args)
        assert V.verify_exact_operator_transport(**args,transported=moved)['verified']
        assert T.operator_structure_carrier(c)['coefficient_domain']==field(p)
        with pytest.raises(ValueError): M.transport_exact_operator(**{**args,'target_coefficient_domain':field(13)})
        for mode in ('formal_polynomial','finite_function'):
            spec=dict(equations=[f'y-x**{p}'],hidden_variables=[],observable_variables=['x','y'],coefficient_domain=field(p),polynomial_semantics=mode)
            law=T.derive_exact_algebraic_laws(**spec)
            assert T.verify_exact_algebraic_laws(law)['verified']
            x,y=sp.symbols('x y'); polys=[sp.Poly(row['relation_zero'],x,y,modulus=p) for row in law['derived_relations']]
            assert all(all(int(f.eval({x:a,y:b}))%p==0 for f in polys) for a,b in itertools.product(range(p),repeat=2) if (b-a**p)%p==0)
            assert any(f==sp.Poly(x-y,x,y,modulus=p) for f in polys)==(mode=='finite_function')
            with pytest.raises(ValueError): T.check_exact_algebraic_law_observation_boxes(law,[])
        with pytest.raises(ValueError): T.derive_exact_algebraic_laws(equations=[f'0*(1/{p})+x'],hidden_variables=[],observable_variables=['x'],coefficient_domain=field(p))
    with pytest.raises(ValueError): T.close_exact_operator_algebra(model={**base,'representation':'finite_field_matrix','coefficient_domain':field(9)},action_budget=1)
    inconsistent=T.derive_exact_algebraic_laws(equations=['x**2+1'],hidden_variables=[],observable_variables=['x'],coefficient_domain=field(3),polynomial_semantics='finite_function')
    assert inconsistent['status']=='INCONSISTENT_PREMISES_NO_LAW'
    assert T.verify_exact_algebraic_laws(inconsistent)['verified']
    nonunit=T.derive_exact_algebraic_laws(equations=['x*y'],hidden_variables=['x'],observable_variables=['y'],nonzero_assumptions=['x'],coefficient_domain=field(5))
    assert nonunit['derived_relations'][0]['relation_zero']=='y'


def test_open_structural_joint_quotient_connector_and_shared_memory(tmp_path, monkeypatch):
    """One exact API, no fixed dimension, arity or degree; prior facts remain intact."""
    import itertools, math, pytest, sympy as sp
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T, OperatorLanguageBirthEngine as O, FormalMathematicalVerificationOwner as V
    from source.organs.foundation.schema import digest_payload
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    root=Path(__file__).resolve().parents[1]; api=LawSpaceAPI(root)
    names=[f'x{i}' for i in range(17)]
    family={f'g{i}':{k:names[i+1] if k==names[i] else '0' for k in names} for i in range(16)}
    # One high degree term in an already reachable direction tests the parser budget.
    family['g0']['x0']='x1**19'
    model={'coordinates':names,'evolutions':family,'seed_observables':['x0']}
    spec={'kind':'exact_joint_linear_lumping','joint_lumping_model':model}
    before=api.get_shared_research_organ_experiences()['count']
    result=api.run_universal_dynamics_research(question='joint polynomial closure',specification=spec,persist=True)
    receipt=result['research_receipt']; cert=receipt['exact_derivation']
    assert cert['quotient_dimension']==17 and cert['born_axis_count']==16
    assert receipt['exact_replay']['minimality_verified'] and receipt['exact_replay']['verified_intertwining_identities']==272
    forged={**cert,'axis_expressions':['0']*17}; forged['digest']=digest_payload({k:v for k,v in forged.items() if k!='digest'})
    with pytest.raises(ValueError,match='projection axis mismatch'):
        T.verify_exact_joint_linear_lumping(model=model,certificate=forged)
    # Generator family: averaging loses the direction completely.
    two={'plus':{'a':'b','b':'0'},'minus':{'a':'-b','b':'0'}}
    avg=T.discover_exact_linear_lumping(coordinates=['a','b'],evolution={'a':'0','b':'0'},seed_observables=['a'])
    joint=T.discover_exact_linear_lumping(coordinates=['a','b'],evolutions=two,seed_observables=['a'])
    assert (avg['quotient_dimension'],joint['quotient_dimension'])==(1,2)
    # Direct address decoding must match an independent small exact enumeration.
    ids=['a','b','c']; units=dict.fromkeys(ids,'1')
    page=O.page_typed_product_connectors(axis_names=ids,units=units,arity=5,budget=100)
    assert [tuple(v['source_axes']) for v in page['expressions'].values()]==list(itertools.combinations_with_replacement(ids,5))
    first={'axis_names':names,'units':dict.fromkeys(names,'1'),'arity':70,'offset':1234567890}
    connector=api.run_universal_dynamics_research(question='open product connector',specification={'kind':'exact_product_connector_tranche','connector_model':first},research_budget=3,persist=True)
    row=connector['research_receipt']['exact_derivation']
    assert row['shell_cardinality']==math.comb(86,70) and len(row['expressions'])==3
    assert all(len(v['source_axes'])==70 for v in row['expressions'].values())
    second=O.page_typed_product_connectors(**{**first,'offset':row['next_offset']},budget=3)
    assert not set(row['expressions'])&set(second['expressions'])
    # Repeated operands and all prior coordinates, not just the local source budget.
    assert O.open_product_connector_tranche(source_units=units,research_round=10)['arity']==2
    assert O.open_product_connector_tranche(source_units=units,research_round=14)['arity']==6
    assert LawSpaceAPI(root).get_shared_research_organ_experiences()['count']==before+2
    # PSD uses an independent exact Schur congruence beyond the old 8D ceiling.
    psd=sp.ones(17)+sp.eye(17)
    assert V._verify_rational_quadratic_form_psd({'matrix':psd.tolist()})['verified']
    bad=sp.zeros(17);bad[0,1]=bad[1,0]=1
    assert not V._verify_rational_quadratic_form_psd({'matrix':bad.tolist()})['verified']
    # Compiler accepts a declared order and number of valid couplings above 64.
    p=70;couplings=[[i,0] for i in range(1,p+1)]
    transition={'tag':'learned_finite_delay_transition','order':p,'couplings':couplings,
        'coefficients':[0]*(1+1+p+p+len(couplings)),'input_center':[0],'input_scale':[1],
        'output_center':0,'output_scale':1,'time_step':1,'axis_units':['1'],'output_unit':'1'}
    formal=O.compile_observed_dynamic_transition(axis_ids=['a'],transition=transition)
    assert formal['state_order']==70 and len(formal['coupling_edges'])==70


def test_open_specialized_carriers_and_nonlinear_graph():
    from source.organs.mathematics.mathematical_invention import OperatorLanguageBirthEngine as O, FunctionalEstimateCalculus as F, TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as V
    # Above previous carrier, power, event number, primitive change count and query count ceilings.
    out=O.synthesize_sparse_causal_query_increments(dimension=20001,edges=[[0,1,1]],
        events=[[[1,2,1]]*65]+[[[1,2,1]]]*256,power=9,query_pairs=[[0,2]],
        verify_full=False,sequential=True)
    assert out['event_count']==257
    many=O.synthesize_sparse_causal_query_increments(dimension=3,edges=[[0,1,1]],
        events=[[[1,2,1]]],power=2,query_pairs=[[0,2]]*4097,verify_full=True)
    assert many['query_count']==4097
    check=O.synthesize_sparse_causal_query_increments(dimension=65,edges=[[0,1,1],[2,2,1]],
        events=[[[1,2,1]]*65]+[[[1,2,-1]]]*32,power=9,query_pairs=[[0,2]],verify_full=True,sequential=True)
    assert check['results'][0]['query_results'][0]['updated']==65
    assert check['results'][-1]['query_results'][0]['updated']==33
    # Numerical integration remains numerical, not a proof of exact trajectory.
    names=[f'x{i}' for i in range(17)]
    out=F.integrate_typed_polynomial_flow(coordinates=names,evolution=dict.fromkeys(names,'0'),
        initial_states=[{'name':str(i),'coordinates':{'x0':str(i)}} for i in range(9)],horizon=21,samples=102)
    assert out['sample_count']==102 and len(out['cases'])==9
    assert out['cases'][-1]['coordinates']['x0']==[8.0]*102
    assert not out['cases'][0]['is_exact_symbolic_trajectory']
    # General nonlinear tangent obstruction above old 6D limit.
    names=['x','y','z','a','b','c','d']
    flow=dict.fromkeys(names,'0');flow['x']='y'
    obs={'u':'x+y**2+y','v':'z'}
    rates={k:T.derive(coordinates=names,evolution=flow,observable=v,axis_id=k)['derivative'] for k,v in obs.items()}
    cert=T.diagnose_representation_closure(coordinates=names,observables=obs,lie_derivatives=rates)
    assert cert['status']=='PROVED_LOCALLY_NOT_AUTONOMOUSLY_CLOSED'
    # 11-dimensional dilation signature is meaningful independently of any PDE existence theorem.
    res=F.derive_spacetime_monomial_scaling(spatial_dimension=11,
        functionals=[{'axis_id':'q','field_factors':2,'total_spatial_derivatives':1}],monomial_powers={'q':'1'})
    assert res['spatial_dimension']==11 and res['spacetime_scaling_exponent']=='-10'


def test_open_polynomial_connectors_feed_resident_morphism_and_operator_catalog(tmp_path,monkeypatch):
    import itertools, pytest
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner, ScientificResearchCycleOwner
    from source.organs.mathematics.mathematical_invention import OperatorLanguageBirthEngine as O
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    names=['x','y'];units=dict.fromkeys(names,'1')
    grammar={'parameters':['a','b'],'expression':'a**2+b'}
    page=O.page_typed_product_connectors(axis_names=names,units=units,arity=2,budget=4,polynomial_connector=grammar)
    assert [tuple(r['source_axes']) for r in page['expressions'].values()]==list(itertools.product(names,repeat=2))
    assert [r['symbolic_expression'] for r in page['expressions'].values()]==['x**2 + x','x**2 + y','x + y**2','y**2 + y']
    p=70;params=[f'a{i}' for i in range(p)]
    args={'axis_names':names,'units':units,'arity':p,'polynomial_connector':{'parameters':params,'expression':'+'.join(params)}}
    a=O.page_typed_product_connectors(**args,offset=2**69,budget=2)
    b=O.page_typed_product_connectors(**args,offset=a['next_offset'],budget=2)
    assert a['shell_cardinality']==2**70 and set(a['expressions']).isdisjoint(b['expressions'])
    with pytest.raises(ValueError,match='dimensionless'):
        O.page_typed_product_connectors(axis_names=names,units={'x':'m','y':'1'},arity=2,polynomial_connector=grammar)
    root=Path(__file__).resolve().parents[1];api=LawSpaceAPI(root)
    model={'coordinates':names,'evolutions':{'g':{'x':'y','y':'0'},'h':{'x':'0','y':'x'}},'seed_observables':['x'],
        'connector_feedback':{'arity':2,'offset':1,'polynomial_connector':grammar}}
    receipt=api.run_universal_dynamics_research(question='Verified connector feedback',specification={'kind':'exact_joint_linear_lumping','joint_lumping_model':model},research_budget=2,persist=True)
    c=receipt['research_receipt']['connector_feedback_candidate']; cid=c['candidate_id']
    assert len(c['derived_axes'])==2 and len(c['exact_morphism_composition_research'])==2 and all(r['formal_verification']['verified'] for r in c['exact_graph_closure_research']+c['exact_morphism_composition_research'])
    api=LawSpaceAPI(root);owner=PersistentResearchPortfolioOwner(api.runtime)
    assert owner.load()['entries'][cid]['native_mathematical_candidate']==c
    assert owner.verify_replay()['replay_verified']
    # The ordinary source-binding route consumes a newly retained connector as a multiplier.
    row=c['exact_morphism_composition_research'][0]; name=c['derived_axes'][0]['axis_id']
    spec={'kind':'exact_operator_algebra','operator_model':{'representation':'polynomial_differential_operator','coordinates':names,'closure':'lie','generators':{}},
        'operator_sources':[{'candidate_id':cid,'kind':'observation_source_flow','collection':'exact_morphism_composition_research','index':0,'generator_name':'flow'},
          {'candidate_id':cid,'kind':'observation_multiplier','collection':'exact_morphism_composition_research','index':0,'observable':name,'generator_name':'connector'}]}
    r=api.run_universal_dynamics_research(question='Reuse verified connector in operator algebra',specification=spec,research_budget=4,persist=True)
    assert r['generated_candidate']['formal_verification']['verified']
    assert all(b['source_candidate_digest']==c['digest'] for b in r['generated_candidate']['source_operator_bindings'])
    assert owner.verify_replay()['replay_verified']


def test_exact_open_joint_checkpoint_and_countable_cylinder_evolution(tmp_path,monkeypatch):
    import pytest
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.foundation.schema import digest_payload
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    root=Path(__file__).resolve().parents[1];api=LawSpaceAPI(root)
    names=[f'x{i}' for i in range(12)]
    flow={n:names[i+1] if i+1<len(names) else '0' for i,n in enumerate(names)}
    model={'coordinates':names,'evolutions':{'g':flow},'seed_observables':['x0']}
    r=api.run_universal_dynamics_research(question='Joint exact prefix',specification={'kind':'exact_joint_linear_lumping','joint_lumping_model':model},research_budget=3,persist=True)
    prefix=r['research_receipt']['exact_derivation']
    assert prefix['processed_row_count']==3 and prefix['pending_row_count']==1
    assert not r['research_receipt']['exact_replay']['minimality_verified']
    again=LawSpaceAPI(root).run_universal_dynamics_research(question='Joint exact prefix',specification={'kind':'exact_joint_linear_lumping','joint_lumping_model':{**model,'previous':prefix}},research_budget=9,persist=True)
    final=again['research_receipt']['exact_derivation']
    assert final==T.discover_exact_linear_lumping(**model) and again['research_receipt']['exact_replay']['minimality_verified']
    bad={**prefix,'projection_rows':prefix['projection_rows'][::-1]};bad['digest']=digest_payload({k:v for k,v in bad.items() if k!='digest'})
    with pytest.raises(ValueError,match='failed exact replay'):
        T.discover_exact_linear_lumping(**model,row_budget=9,previous=bad)
    # A countable exact shift: no fixed finite carrier is assumed.
    c={'rule_offsets':{'right':1},'rule_expression':'right','observation_indices':{'u':0},'observation':'u'}
    a=api.run_universal_dynamics_research(question='Countable shift',specification={'kind':'exact_countable_local_evolution','countable_model':c},research_budget=3,persist=True)['research_receipt']['exact_derivation']
    b=LawSpaceAPI(root).run_universal_dynamics_research(question='Countable shift',specification={'kind':'exact_countable_local_evolution','countable_model':{**c,'previous':a}},research_budget=67,persist=True)['research_receipt']['exact_derivation']
    assert b==T.derive_countable_local_polynomial_evolution(**c,steps=70)
    assert b['jets'][-1]['expression']=='atlas_z_p70' and b['jets'][-1]['support']==[70]
    assert not b['claim_boundary']['analytic_flow_existence_proved']
    # A nonlinear rule with negative offsets has an exact growing dependency cone.
    nl=T.derive_countable_local_polynomial_evolution(rule_offsets={'left':-1,'right':1},rule_expression='left*right',observation_indices={'u':0},observation='u',steps=2)
    assert nl['jets'][1]['expression']=='atlas_z_m1*atlas_z_p1'
    assert nl['jets'][2]['support']==[-2,-1,0,1,2]


def test_exact_countable_analytic_flow_and_guarded_connector(tmp_path,monkeypatch):
    import pytest
    from fractions import Fraction as Q
    import sympy as sp
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T, OperatorLanguageBirthEngine as O
    from source.organs.foundation.schema import digest_payload
    from source.organs.orchestration.api import LawSpaceAPI
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    root=Path(__file__).resolve().parents[1]; api=LawSpaceAPI(root)
    model={'rule_offsets':{'center':0},'rule_expression':'center**2','observation_indices':{'u':0},
           'observation':'u','initial_radius':1,'working_radius':2}
    a=api.run_universal_dynamics_research(question='Local analytic quadratic flow',specification={
        'kind':'exact_countable_analytic_flow','countable_model':model},research_budget=3,persist=True)
    r=a['research_receipt']['exact_derivation']
    assert a['research_receipt']['exact_replay']['verified']
    assert r['majorants']=={'field_sup_norm':'4','field_lipschitz':'4','observable_sup_norm':'2',
        'closed_time_disk_radius':'1/8','picard_displacement_bound':'1/2','picard_contraction_bound':'1/2'}
    assert not r['global_affine_l_infinity_flow']
    b=LawSpaceAPI(root).run_universal_dynamics_research(question='Local analytic quadratic flow',specification={
        'kind':'exact_countable_analytic_flow','countable_model':{**model,'previous':r}},research_budget=5,persist=True)
    rr=b['research_receipt']['exact_derivation']; assert rr==T.certify_countable_analytic_flow(**model,steps=8)
    assert rr['algebraic_jet_certificate']['jets'][-1]['expression']=='40320*atlas_z_p0**9'
    # For the constant unit initial sequence, the exact scalar solution is 1/(1-t).
    # Compare the exact rational remainder, not a numerical fit.
    t=Q(rr['taylor']['evaluation_time']);u=1/(1-t);approx=sum(t**k for k in range(9))
    assert abs(u-approx)<=Q(rr['taylor']['absolute_remainder_bound'])
    assert Q(rr['taylor']['absolute_remainder_bound'])<Q(r['taylor']['absolute_remainder_bound'])
    bad={**r,'majorants':{**r['majorants'],'field_lipschitz':'0'}}
    bad['digest']=digest_payload({k:v for k,v in bad.items() if k!='digest'})
    with pytest.raises(ValueError,match='failed exact replay'): T.verify_countable_analytic_flow(certificate=bad)
    with pytest.raises(ValueError,match='strictly inside'): T.certify_countable_analytic_flow(**model,steps=1,evaluation_time='1/8')
    linear={**model,'rule_offsets':{'right':1},'rule_expression':'right'}
    lin=T.certify_countable_analytic_flow(**linear,steps=70)
    assert lin['global_affine_l_infinity_flow'] and lin['bounded_linear_l_p_generator_for_1_le_p_le_infinity']
    assert lin['algebraic_jet_certificate']['jets'][-1]['support']==[70]
    assert T.verify_countable_analytic_flow(certificate=lin)['verified']
    connector={'axis_names':['x','y'],'units':{'x':'1','y':'1'},'arity':2,
        'rational_connector':{'parameters':['a','b'],'expression':'(a-b)/(a-b)'}}
    page=api.run_universal_dynamics_research(question='Guarded ordered connector',specification={
        'kind':'exact_product_connector_tranche','connector_model':connector},research_budget=4,persist=True)['research_receipt']
    rows=list(page['exact_derivation']['expressions'].values())
    assert page['exact_replay']['verified'] and [x['domain_status'] for x in rows]==[
        'EMPTY_DOMAIN_PROVED','CONDITIONAL_NONZERO_GUARDS','CONDITIONAL_NONZERO_GUARDS','EMPTY_DOMAIN_PROVED']
    assert rows[1]['symbolic_expression']=='1' and rows[1]['nonzero_guards']==['x - y']
    assert rows[0]['symbolic_expression'] is None
    # Arbitrary arity, direct address without enumerating its prefix.
    names=[f'a{i}' for i in range(70)]
    page=O.page_typed_product_connectors(axis_names=['x','y'],units={'x':'1','y':'1'},arity=70,
        rational_connector={'parameters':names,'expression':'1/(1+'+'+'.join(names)+')'},offset=2**69,budget=2)
    assert page['shell_cardinality']==2**70 and page['next_offset']==2**69+2
    assert all(row['nonzero_guards'] for row in page['expressions'].values())


def test_exact_structural_frontier_persistent_fair_birth(tmp_path,monkeypatch):
    from source.organs.orchestration.api import LawSpaceAPI
    from source.organs.research.research_cycle import PersistentResearchPortfolioOwner
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    root=Path(__file__).resolve().parents[1]
    sources=[{'kind':'exact_joint_linear_lumping','joint_lumping_model':{'coordinates':['x','y'],
                'evolutions':{'g':{'x':'y','y':'0'}},'seed_observables':['x']}},
             {'kind':'exact_countable_analytic_flow','countable_model':{'rule_offsets':{'right':1},'rule_expression':'right',
                'observation_indices':{'u':0},'observation':'u','initial_radius':1,'working_radius':2}}]
    visits=[];candidate=None
    for i in range(7):
        api=LawSpaceAPI(root)
        result=api.run_universal_dynamics_research(question='Mixed structural frontier',specification={
            'kind':'exact_structural_frontier_cycle','sources':sources if i==0 else []},research_budget=2,persist=True)
        visits.append(result['visited_kind']);cursor=result['research_continuation']
        assert cursor['next_epoch']==i+1 and cursor['fixed_address_ceiling'] is None
        assert not cursor['search_complete'] and len(cursor['queue'])==len(set(cursor['queue']))
        if result['visited_kind']=='internal_bound_operator_algebra':
            candidate=result['lane_result']['generated_candidate']
            assert candidate['formal_verification']['verified'] and candidate['source_operator_bindings']
    assert visits==['exact_joint_linear_lumping','exact_countable_analytic_flow','internal_joint_connector_feedback',
        'exact_countable_analytic_flow','internal_bound_operator_algebra','internal_joint_connector_feedback','exact_countable_analytic_flow']
    assert candidate is not None
    owner=PersistentResearchPortfolioOwner(LawSpaceAPI(root).runtime)
    assert owner.load()['entries'][candidate['candidate_id']]['native_mathematical_candidate']==candidate
    assert owner.verify_replay()['replay_verified']
    analytic=[v for v in cursor['lanes'].values() if v['source']['kind']=='exact_countable_analytic_flow'][0]
    assert analytic['previous']['computed_order']==6


def test_exact_sobolev_spectral_semigroup_frontier(tmp_path, monkeypatch):
    import pytest
    from fractions import Fraction
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
    from source.organs.orchestration.api import LawSpaceAPI
    monkeypatch.setenv('PHI_STATE_DIR',str(tmp_path/'state'))
    root=Path(__file__).resolve().parents[1]
    model={'dimension':3,'symbol_coefficients':[0,'1/2'],'sobolev_order':0,
           'smoothing_order':2,'time':'1/4','cutoff':10}
    api=LawSpaceAPI(root)
    spec={'kind':'exact_sobolev_semigroup','countable_model':model}
    a=api.run_universal_dynamics_research(question='Spectral diffusion',specification=spec,research_budget=1,persist=True)
    r=a['research_receipt']['exact_derivation']
    assert a['research_receipt']['exact_replay']['verified']
    assert r['generator']['domain_sobolev_order']==2
    assert r['bounds']['smoothing_squared_norm_bound']=='128'
    assert r['bounds']['compact_embedding_squared_tail_bound']=='1/122'
    assert r['bounds']['semigroup_squared_tail_bound']=='4/125'
    # Independent rational verification of the elementary inequalities used in the proof.
    for z in range(1,201):
        assert Fraction(1+z,1)**2 / (Fraction(z,4)**2/2) <= 128
        if z>=121: assert 1/(1+Fraction(z,4)) <= Fraction(4,125)
    for d in (1,3,17):
        rr=T.certify_sobolev_semigroup(**{**model,'dimension':d,'symbol_coefficients':[0,0,0,1],'sobolev_order':-2,'smoothing_order':7})
        assert rr['generator']['domain_sobolev_order']==4
        assert T.verify_sobolev_semigroup(certificate=rr)['verified']
    bad={**r,'bounds':{**r['bounds'],'smoothing_squared_norm_bound':'1'}}
    with pytest.raises(ValueError,match='failed exact replay'): T.verify_sobolev_semigroup(certificate=bad)
    with pytest.raises(ValueError): T.certify_sobolev_semigroup(**{**model,'symbol_coefficients':[0,-1]})
    nonlinear={**model,'time':'1/16','reaction_coefficients':[0,0,1],'initial_radius':1,'working_radius':2}
    nr=T.certify_sobolev_semigroup(**nonlinear)
    assert nr['reaction_mild_flow']['time_interval_end']=='1/8'
    assert nr['reaction_mild_flow']['picard_contraction_bound']=='1/4'
    assert T.verify_sobolev_semigroup(certificate=nr)['verified']
    with pytest.raises(ValueError,match='outside certified'): T.certify_sobolev_semigroup(**{**nonlinear,'time':1})
    # Derivative nonlinearity is treated by the heat kernel, not by the scalar reaction bound.
    nse={**model,'time':'1/256','incompressible_navier_stokes':True,'initial_radius':1,'working_radius':2}
    ns=T.certify_sobolev_semigroup(**nse)
    nf=ns['incompressible_navier_stokes_mild_flow']
    assert nf['time_interval_end']=='1/256'
    assert nf['picard_displacement_squared_bound']=='1/4'
    assert nf['picard_contraction_squared_bound']=='1/4'
    assert nf['galerkin_strong_convergence_on_certified_interval']
    assert not nf['global_regular_solution_proved']
    assert T.verify_sobolev_semigroup(certificate=ns)['verified']
    with pytest.raises(ValueError,match='outside certified'): T.certify_sobolev_semigroup(**{**nse,'time':'1/128'})
    with pytest.raises(ValueError): T.certify_sobolev_semigroup(**{**nse,'symbol_coefficients':[1,'1/2']})
    native=api.run_universal_dynamics_research(question='NSE local mild bound',specification={'kind':'exact_sobolev_semigroup','countable_model':nse},research_budget=1,persist=True)
    assert native['research_receipt']['exact_derivation']==ns
    # Existing persistent scheduler, then restart and check the exhausted lane.
    b=api.run_universal_dynamics_research(question='Spectral mixed frontier',specification={'kind':'exact_structural_frontier_cycle','sources':[spec]},research_budget=1,persist=True)
    assert b['visited_kind']=='exact_sobolev_semigroup'
    assert not b['research_continuation']['queue']
    c=LawSpaceAPI(root).run_universal_dynamics_research(question='Spectral mixed frontier',specification={'kind':'exact_structural_frontier_cycle','sources':[]},research_budget=1,persist=True)
    assert c['status']=='OPEN_NO_ACTIVE_STRUCTURAL_SOURCE'
