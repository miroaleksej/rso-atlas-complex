from evaluation.autonomous_meta_language_ontology_birth_qualification import run_release_qualification


def test_final009_meta_language_ontology_birth_qualification():
    r=run_release_qualification()
    assert r['status']=='PASS_AUTONOMOUS_META_LANGUAGE_ONTOLOGY_BIRTH_FINAL_009'
    assert r['passed']==r['total']==14


def test_final009_does_not_claim_agi_or_unrestricted_free_ontology():
    r=run_release_qualification()
    assert r['claim_boundary']['qualification_proves_unrestricted_free_ontology_birth'] is False
    assert r['claim_boundary']['qualification_proves_agi'] is False


def test_final009_four_field_control_requires_born_arity_four():
    r=run_release_qualification()
    selected=r['four_field']['validation']['selected_constructor_program']
    assert r['four_field']['validation']['accepted'] is True
    assert selected['constructor_arity']==4
