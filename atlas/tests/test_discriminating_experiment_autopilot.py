from source.lawspace.discriminating_experiment_autopilot import DiscriminatingExperimentAutopilotOwner


class FakeKernel:
    def design(self, **kwargs):
        protocol = {
            "measurement_id": "M-TEST",
            "observable_id": "OBS",
            "experiment_id": "Q-TEST",
            "initial_state": "S0",
            "actions": ["A"],
            "measurement_owner": "PENDING_TYPED_WORLD_ACTION_OR_EXPERIMENT_OWNER",
            "protocol_digest": "p" * 64,
            "required_result_fields": ["data_digest"],
        }
        return {
            "status": "DISCRIMINATING_EXPERIMENT_SELECTED",
            "digest": "d" * 64,
            "selection": {
                "status": "DISCRIMINATING_EXPERIMENT_SELECTED",
                "digest": "s" * 64,
                "frontier_freeze_digest": "f" * 64,
                "selected_experiment": {"experiment_id": "Q-TEST"},
                "theory_promotion_allowed": False,
            },
            "attestation_bridge": {
                "status": "WORLD_ATTESTATION_PENDING_EXTERNAL_MEASUREMENT",
                "measurement_protocol": protocol,
            },
        }


def test_autopilot_selects_and_queues_without_promotion(tmp_path, monkeypatch):
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "state"))
    owner = DiscriminatingExperimentAutopilotOwner(tmp_path / "atlas", kernel=FakeKernel())
    out = owner.design(
        question="Q",
        candidate_theory={"digest": "c" * 64},
        baseline_theories=[{"digest": "b" * 64}],
        cost_budget=3.0,
    )
    assert out["status"] == "MEASUREMENT_REQUEST_READY"
    assert out["claim_boundary"]["theory_promotion_allowed"] is False
    queued = owner.queue(out)
    assert queued["queued"] is True
    assert queued["canonical_registry_mutated"] is False
    state = owner.queue_state()
    assert state["request_count"] == 1
    again = owner.queue(out)
    assert again["status"].startswith("IDEMPOTENT_")


def test_c4_fair_archival_queue_preserves_existing_requests_under_growth(tmp_path, monkeypatch):
    """A blocked old request cannot starve later evidence; old queue fields survive."""
    from source.lawspace.discriminating_experiment_autopilot import _with_digest
    from source.lawspace.schema import digest_payload
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "state"))

    class ArchiveKernel(FakeKernel):
        def assess_observational_discrimination_from_archive(self, *, freeze):
            if freeze['question'] == 'blocked':
                raise ValueError('source temporarily absent')
            return {'archive_evidence_verified': True, 'scientific_law_promoted': False,
                    'new_prospective_measurement_performed': False}

    owner = DiscriminatingExperimentAutopilotOwner(tmp_path / "atlas", kernel=ArchiveKernel())
    old = owner.design(question='Q', candidate_theory={'digest': 'c'*64},
                       baseline_theories=[{'digest': 'b'*64}], cost_budget=3.0)
    assert owner.queue(old)['queued']

    def freeze(question):
        body = dict(schema='atlas-empirical-discrimination-freeze/v1',
                    status='DISCRIMINATING_MEASUREMENT_REQUEST_FROZEN',
                    source_class='OBSERVATIONAL_ARCHIVE', question=question,
                    archival_evidence_binding={'archive_sha256':'a'*64})
        body['freeze_digest'] = digest_payload(body)
        return _with_digest(body)

    owner.enqueue_archival_discrimination(freeze('blocked'))
    for i in range(10):
        owner.enqueue_archival_discrimination(freeze(f'new-{i}'))
        owner.advance_archival_discrimination()
    for _ in range(45):
        owner.advance_archival_discrimination()
    state = owner.queue_state()
    assert state['request_count'] == 12  # previous typed query preserved
    assert state['requests'][0]['request_id'] == old['measurement_request']['request_id']
    archive_rows = state['requests'][1:]
    assert all(row['status'] == 'RETROSPECTIVE_ARCHIVE_OBSERVATION_SCORED'
               for row in archive_rows[1:])
    assert archive_rows[0]['status'] == 'ARCHIVE_EXECUTION_BLOCKED_RETRYABLE'
    assert archive_rows[0]['attempt_count'] > 1
    assert all(row['execution_receipt']['scientific_law_promoted'] is False
               for row in archive_rows[1:])
    assert owner.enqueue_archival_discrimination(freeze('blocked'))['status'].startswith('IDEMPOTENT_')
    bad = freeze('invalid'); bad['selected_index'] = 12
    import pytest
    with pytest.raises(ValueError, match='intact frozen'):
        owner.enqueue_archival_discrimination(bad)


def test_c4_real_archival_frozen_dlr_through_fair_scheduler(tmp_path, monkeypatch):
    """Actual digitized physical observations are opened only after a freeze."""
    import json, hashlib
    from pathlib import Path
    import numpy as np
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    from source.lawspace.discriminating_experiment import AutomaticDiscriminatingExperimentKernel
    root = Path(__file__).resolve().parents[1]
    monkeypatch.setenv("PHI_STATE_DIR", str(tmp_path / "state"))
    archive = root / 'data/external/aeronautics/dlr_olaf_gla_2024_digitized.json'
    data = json.loads(archive.read_bytes())['figure22_23_continuous_9hz']
    features = ['time_s','flap4_command_deg','flap5_command_deg']
    X = np.column_stack([data[c] for c in features])
    y = np.asarray(data['wrbm_gla_nm'], dtype=float)
    train = np.arange(len(y)) % 5 != 0
    hold = np.flatnonzero(~train).tolist()
    brain = AtlasGenesisBrain(root / 'data/runtime/unused_f229.json', memory_enabled=False)
    ops = [brain.invent_observational_operator(X[train], y[train], search_budget=b,
                 min_validation_gain=.005, episode_id=f'C4-DLR-{b}') for b in (8,24)]
    assert all(x['status'] == 'FROZEN_RESEARCH_LOCAL_OPERATOR' for x in ops)
    binding = dict(class_='OBSERVATIONAL_ARCHIVE', source_id='DLR-2024-IFASD-FIG22-23',
         archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
         archive_relative_path='aeronautics/dlr_olaf_gla_2024_digitized.json',
         archive_section='figure22_23_continuous_9hz', archive_feature_columns=features,
         archive_response_column='wrbm_gla_nm', archive_pool_row_indices=hold)
    binding['class'] = binding.pop('class_')
    freeze = AutomaticDiscriminatingExperimentKernel(root).design_observational_discrimination(
         question='C4: retrospective discrimination on authentic DLR measurements',
         candidate_operator=ops[1], competing_operators=[ops[0]],
         unlabeled_measurement_points=X[hold].tolist(), source_capability=binding)
    assert freeze['status'] == 'DISCRIMINATING_MEASUREMENT_REQUEST_FROZEN'
    api = LawSpaceAPI(root)
    enqueued = api.enqueue_archival_discrimination(freeze)
    result = api.advance_archival_discrimination()
    assert result['selected_request_id'] == enqueued['request_id']
    assert result['status'] == 'RETROSPECTIVE_ARCHIVE_OBSERVATION_SCORED'
    receipt = result['execution_receipt']
    assert receipt['archive_evidence_verified'] is True
    assert receipt['evidence']['source_file_sha256'] == binding['archive_sha256']
    assert receipt['observed_value'] == y[hold[freeze['selected_index']]]
    assert receipt['frozen_predictions_refitted'] is False
    assert receipt['world_attestation_ready'] is False
    assert receipt['new_prospective_measurement_performed'] is False
    assert api.advance_archival_discrimination()['status'] == 'NO_PENDING_ARCHIVAL_REQUESTS'


def test_existing_finite_discriminator_accepts_zero_intervention_observation(tmp_path):
    """Initial observations may distinguish models even when actions erase the gap."""
    from source.lawspace.discriminating_experiment import AutomaticDiscriminatingExperimentKernel
    from source.lawspace.theory_compiler import SCHEMA as EXECUTABLE_SCHEMA
    from source.lawspace.schema import digest_payload
    def compiled(label):
        core={
            'schema':EXECUTABLE_SCHEMA, 'status':'THEORY_EXECUTABLE_COMPILED',
            'executable_id':'C5-'+label,
            'executable_ir':{
                'state_schema':{'states':['s0','s1']},
                'update':{'actions':['go'], 'table':{'go':{'s0':'s1','s1':'s1'}}},
                'observe':{'table':{'s0':label,'s1':'COMMON'}}}}
        return dict(core,digest=digest_payload(core))
    from pathlib import Path
    result=AutomaticDiscriminatingExperimentKernel(Path(__file__).resolve().parents[1]).design(
       question='observe initial condition without unnecessary intervention',
       candidate_theory=compiled('A'), baseline_theories=[compiled('B')],cost_budget=1.0)
    assert result['status']=='DISCRIMINATING_EXPERIMENT_SELECTED'
    row=result['selection']['selected_experiment']
    assert row['actions']==[] and row['protocol_cost']==1.0
    assert row['candidate_final_observation']=='A'
    assert row['baseline_final_observations']==['B']
    assert result['attestation_bridge']['measurement_protocol']['actions']==[]


def test_c6_archive_reveal_updates_sequential_inference_with_prefrozen_noise(tmp_path, monkeypatch):
    """One existing Atlas route: genuine archive -> old verifier -> old Bayesian owner."""
    import hashlib, json
    import pytest
    import numpy as np
    from pathlib import Path
    from source.lawspace.api import LawSpaceAPI
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain
    from source.lawspace.discriminating_experiment import AutomaticDiscriminatingExperimentKernel
    root = Path(__file__).resolve().parents[1]
    monkeypatch.setenv('PHI_STATE_DIR', str(tmp_path / 'state'))
    archive = root / 'data/external/aeronautics/dlr_olaf_gla_2024_digitized.json'
    data = json.loads(archive.read_bytes())['figure22_23_continuous_9hz']
    features = ['time_s', 'flap4_command_deg', 'flap5_command_deg']
    X = np.column_stack([data[col] for col in features])
    y = np.asarray(data['wrbm_gla_nm'], dtype=float)
    train = np.arange(len(y)) % 5 != 0
    hold = np.flatnonzero(~train).tolist()
    brain = AtlasGenesisBrain(root / 'data/runtime/c6-unused.json', memory_enabled=False)
    ops = [brain.invent_observational_operator(X[train], y[train], search_budget=b,
             min_validation_gain=.005, episode_id=f'C6-DLR-{b}') for b in (8,24)]
    assert all(o['status'] == 'FROZEN_RESEARCH_LOCAL_OPERATOR' for o in ops)
    from source.lawspace.cognitive_genesis import AtlasGenesisBrain as Brain
    # Noise scales fixed from *training* residuals, never from withheld targets.
    std = [max(0.001, float(np.sqrt(np.mean((Brain.predict_invented_operator(o, X[train]) - y[train])**2)))) for o in (ops[1],ops[0])]
    binding = {'class': 'OBSERVATIONAL_ARCHIVE', 'source_id':'DLR-2024-IFASD-FIG22-23',
       'archive_sha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
       'archive_relative_path': 'aeronautics/dlr_olaf_gla_2024_digitized.json',
       'archive_section': 'figure22_23_continuous_9hz',
       'archive_feature_columns': features, 'archive_response_column': 'wrbm_gla_nm',
       'archive_pool_row_indices': hold}
    freeze = AutomaticDiscriminatingExperimentKernel(root).design_observational_discrimination(
       question='C6 real archive sequential bridge', candidate_operator=ops[1],
       competing_operators=[ops[0]], unlabeled_measurement_points=X[hold].tolist(),
       source_capability=binding)
    api = LawSpaceAPI(root)
    with pytest.raises(ValueError, match='noise scale'):
        api.enqueue_archival_discrimination(freeze, noise_standard_deviations=[-1, 1])
    queued = api.enqueue_archival_discrimination(freeze, noise_standard_deviations=std)
    with pytest.raises(ValueError, match='cannot change'):
        api.enqueue_archival_discrimination(freeze, noise_standard_deviations=[1., 1.])
    result = api.advance_archival_discrimination()
    assert result['selected_request_id'] == queued['request_id']
    assert result['status'] == 'RETROSPECTIVE_ARCHIVE_OBSERVATION_SCORED'
    assert result['revision_status'] == 'RETROSPECTIVE_NOISY_EVIDENCE_UPDATED', result
    bridge = result['sequential_revision_receipt']
    revision = bridge['sequential_revision']
    assert revision['observation_count'] == 1
    assert len(revision['hypothesis_ids']) == 2
    assert len(revision['posterior_weights']) == 2
    assert abs(sum(revision['posterior_weights'].values()) - 1) < 1e-12
    assert bridge['noise_model_independently_calibrated'] is False
    assert bridge['claim_boundary']['new_independent_measurement'] is False
    state = api.get_discriminating_measurement_request_queue()
    assert state['requests'][0]['sequential_revision_receipt']['digest'] == bridge['digest']
    # A different archival row with the same frozen operators updates the SAME
    # posterior chain; it is not treated as a separate first observation.
    remaining=[i for i in hold if i != hold[freeze['selected_index']]]
    other_binding=dict(binding, archive_pool_row_indices=remaining)
    other = AutomaticDiscriminatingExperimentKernel(root).design_observational_discrimination(
       question='C6 second source row from fixed operators',
       candidate_operator=ops[1], competing_operators=[ops[0]],
       unlabeled_measurement_points=X[remaining].tolist(), source_capability=other_binding)
    api.enqueue_archival_discrimination(other, noise_standard_deviations=std)
    second=api.advance_archival_discrimination()
    assert second['revision_status']=='RETROSPECTIVE_NOISY_EVIDENCE_UPDATED', second
    assert second['sequential_revision_receipt']['sequential_revision']['observation_count']==2
    assert len(set(second['sequential_revision_receipt']['sequential_revision']['observation_ids']))==2
    assert api.get_discriminating_measurement_request_queue()['request_count']==2
    # A renamed query exposing a previously used row must not be counted twice.
    again = dict(freeze,question='new query same original archive row')
    again.pop('freeze_digest'); again.pop('digest')
    from source.lawspace.schema import digest_payload
    again['freeze_digest']=digest_payload(again)
    again['digest']=digest_payload(again)
    api.enqueue_archival_discrimination(again,noise_standard_deviations=std)
    duplicate=api.advance_archival_discrimination()
    assert duplicate['status']=='RETROSPECTIVE_ARCHIVE_OBSERVATION_SCORED'
    assert duplicate['revision_status']=='NOISY_INFERENCE_BLOCKED'
    assert 'duplicate' in api.get_discriminating_measurement_request_queue()['requests'][-1]['revision_error']
    assert api.get_discriminating_measurement_request_queue()['request_count']==3
    assert api.advance_archival_discrimination()['status'] == 'NO_PENDING_ARCHIVAL_REQUESTS'

