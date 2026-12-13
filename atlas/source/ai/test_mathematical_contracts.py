"""Regression contracts for the Atlas AI mathematical execution slice.

Run from the complete Atlas repository, not this source-only partial archive:
    python -m unittest source.ai.test_mathematical_contracts

No synthetic outcome in this suite is WORLD evidence or a scientific discovery.
"""
from __future__ import annotations

import itertools
import math
import random
import unittest
from fractions import Fraction

import numpy as np

from source.ai.cognitive_genesis import calc
from source.ai.collective_coordination import (
    CoordinationArchitecture, CollectiveCoordinationOwner, _exact_runtime_plan,
)
from source.ai.resident_cognitive import OpenWorldPhiExplorerOwner


def _reference_objective(rows, arch):
    q = lambda x: Fraction(str(x))
    raw = sum((q(x['estimated_information']) *
               (q(x['calibration']) if arch.calibration_weighted_information else 1)
               for x in rows), Fraction(0))
    if not rows:
        return Fraction(0)
    result = raw
    if arch.domain_complementarity:
        result += Fraction(18, 100) * (len({x['domain'] for x in rows}) - 1) * raw / len(rows)
    if arch.evidence_complementarity:
        result += Fraction(13, 100) * (len({x['evidence_class'] for x in rows}) - 1) * raw / len(rows)
    if arch.soft_risk_penalty:
        result -= Fraction(30, 100) * sum((q(x['risk']) for x in rows), Fraction(0))
    return result


def _brute_oracle(rows, budget, arch):
    best_score, best_cost, best_ids = Fraction(0), Fraction(0), ()
    for choices in itertools.product((False, True), repeat=len(rows)):
        plan = [row for row, take in zip(rows, choices) if take]
        if len({x['action_id'] for x in plan}) != len(plan):
            continue
        groups = {}
        possible = True
        for row in plan:
            g = row.get('conflict_group')
            if g and g in groups and groups[g] != row['action_id']:
                possible = False
                break
            if g:
                groups[g] = row['action_id']
        cost = sum((Fraction(str(x['cost'])) for x in plan), Fraction(0))
        if not possible or cost > Fraction(str(budget)):
            continue
        score = _reference_objective(plan, arch)
        ids = tuple(sorted(x['proposal_id'] for x in plan))
        if score > best_score or (score == best_score and
             (cost < best_cost or (cost == best_cost and ids < best_ids))):
            best_score, best_cost, best_ids = score, cost, ids
    return best_score, best_cost, best_ids


class RationalCoordinationContracts(unittest.TestCase):
    def test_independent_exhaustive_oracle(self):
        rng = random.Random(42)
        for _ in range(120):
            n = rng.randrange(1, 12)
            rows = [{
                'proposal_id': f'p{k:02}',
                'action_id': f'a{rng.randrange(max(1, n//2))}',
                'core_id': f'core{k%3}',
                'domain': f'd{rng.randrange(4)}',
                'evidence_class': f'e{rng.randrange(3)}',
                'conflict_group': rng.choice((None, None, 'conflict_1', 'conflict_2')),
                'estimated_information': rng.choice((-.5, 0, .1, .5, 1, 2)),
                'calibration': rng.choice((0, .25, .75, 1)),
                'cost': rng.choice((.1, .2, .4, .6, 1, 1.2)),
                'risk': rng.choice((0, .2, .4, 1)),
            } for k in range(n)]
            arch = CoordinationArchitecture(
                action_fusion=rng.choice(('NONE', 'MEAN', 'CALIBRATED_MEAN')),
                resource_mode=rng.choice(('NONE', 'SOFT_PENALTY', 'HARD_FEASIBILITY')),
                joint_subset_selection=bool(rng.randrange(2)),
                calibration_weighted_information=bool(rng.randrange(2)),
                hard_conflict_exclusion=bool(rng.randrange(2)),
                evidence_complementarity=bool(rng.randrange(2)),
                domain_complementarity=bool(rng.randrange(2)),
                soft_risk_penalty=bool(rng.randrange(2)),
            )
            budget = rng.choice((.1, .5, .7, 1.1, 1.5, 2.5))
            plan, certificate = _exact_runtime_plan(rows, budget, arch)
            actual = (
                Fraction(certificate['objective_value_numerator'], certificate['objective_value_denominator']),
                Fraction(certificate['cost_numerator'], certificate['cost_denominator']),
                tuple(sorted(x['proposal_id'] for x in plan)),
            )
            self.assertEqual(_brute_oracle(rows, budget, arch), actual)

    def test_runtime_no_hidden_truth_required(self):
        proposal = dict(proposal_id='P', action_id='A', core_id='C', domain='D',
                        evidence_class='analytic', estimated_information=1.0,
                        calibration=.8, cost=.25, risk=.1)
        result = CollectiveCoordinationOwner().coordinate(proposals=[proposal], budget=.3)
        self.assertEqual(result['selected_proposal_ids'], ['P'])
        self.assertTrue(result['conflict_free'])
        self.assertTrue(result['selection_certificate']['proven_optimal_for_declared_objective'])
        self.assertEqual(result['runtime_policy_source'], 'DECLARED_UNTUNED_DEFAULT')
        for override in ({'cost': -1}, {'cost': float('nan')}, {'calibration': 2}):
            with self.assertRaises(ValueError):
                CollectiveCoordinationOwner().coordinate(proposals=[{**proposal, **override}], budget=1)

    def test_deep_frontier_without_recursion_limit(self):
        rows = [dict(proposal_id=f'p{i}', action_id=f'a{i}', core_id='c',
                     domain='d', evidence_class='e', cost=2, risk=0,
                     calibration=1, estimated_information=1) for i in range(1100)]
        plan, certificate = _exact_runtime_plan(rows, 1, CoordinationArchitecture(
            'NONE', 'HARD_FEASIBILITY', True, False, True, False, False, False))
        self.assertEqual(plan, [])
        self.assertTrue(certificate['proven_optimal_for_declared_objective'])


class RealExpressionDomains(unittest.TestCase):
    def test_domain_and_sign(self):
        x = np.array([[-8.0], [-1.0], [0.0], [1e-12], [4.0]])
        candidates = {
            '3': [-512, -1, 0, 1e-36, 64],
            '2': [64, 1, 0, 1e-24, 16],
            '1/3': [-2, -1, 0, 1e-4, 4 ** (1/3)],
            '1/2': [float('nan'), float('nan'), 0, 1e-6, 2],
            '0': [1, 1, float('nan'), 1, 1],
        }
        for exponent, expected in candidates.items():
            with self.subTest(exponent=exponent):
                np.testing.assert_allclose(calc(('real_power', ('axis', 0), exponent), x),
                                           expected, rtol=1e-12, atol=0)
        self.assertTrue(math.isnan(calc(('reciprocal', ('axis', 0)), x)[2]))
        self.assertAlmostEqual(calc(('reciprocal', ('axis', 0)), x)[3], 1e12)
        self.assertAlmostEqual(calc(('log_abs', ('axis', 0)), x)[3], math.log(1e-12))


class BayesianProbabilityContracts(unittest.TestCase):
    def test_information_and_posterior(self):
        owner = OpenWorldPhiExplorerOwner()
        freeze = {'action_frontier': [{'action_id': 'A', 'axis_id': 'a'}, {'action_id': 'B', 'axis_id': 'b'}]}
        table = {'A': {'H0': {'left': 1.0}, 'H1': {'right': 1.0}},
                 'B': {'H0': {'same': 1.0}, 'H1': {'same': 1.0}}}
        result = owner.select_action(freeze, hypotheses=('H0', 'H1'), likelihoods=table)
        self.assertEqual(result['selected_action']['action_id'], 'A')
        self.assertAlmostEqual(result['selected_action']['expected_information_gain_bits'], 1.0)
        post = owner.update_belief(hypotheses=('H0', 'H1'), action_id='A', observation='left',
                                   likelihoods=table, priors={'H0': .5, 'H1': .5})
        self.assertEqual(post['posterior'], {'H0': 1.0, 'H1': 0.0})
        impossible = owner.update_belief(hypotheses=('H0', 'H1'), action_id='A', observation='absent',
                                         likelihoods=table, priors={'H0': .5, 'H1': .5})
        self.assertEqual(impossible['status'], 'OBSERVATION_OUTSIDE_FROZEN_HYPOTHESIS_SET')
        for bad_prior in ({'H0': -.2, 'H1': 1.2}, {'H0': 0, 'H1': 0}, {'H0': float('nan'), 'H1': 1}):
            with self.assertRaises(ValueError):
                owner.select_action(freeze, hypotheses=('H0', 'H1'), likelihoods=table, priors=bad_prior)
        bad_table = {'A': {'H0': {'left': .5}, 'H1': {'right': 1.0}}}
        with self.assertRaises(ValueError):
            owner.select_action(freeze, hypotheses=('H0', 'H1'), likelihoods=bad_table)



class KnowledgeMemoryContracts(unittest.TestCase):
    def setUp(self):
        import tempfile
        from pathlib import Path
        from source.ai import knowledge_evolution as ke
        self.ke = ke
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "knowledge.json"

    def test_concurrent_updates_and_restart(self):
        from concurrent.futures import ThreadPoolExecutor
        def append(i):
            return self.ke._append_state(self.path, "hypothesis_materializations", {"i": i})
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(append, range(48)))
        state = self.ke._load_state(self.path)
        self.assertEqual({r["i"] for r in state["hypothesis_materializations"]}, set(range(48)))
        self.assertEqual(len(state["hypothesis_materializations"]), 48)
        self.assertEqual(append(0), state)

    def test_history_and_stale_write(self):
        ke = self.ke
        first = ke._append_state(self.path, "hypothesis_materializations", {"i": 1})
        old = ke._load_state(self.path)
        old["hypothesis_materializations"] = [{"i": 2}]
        updated = ke._atomic_write_state(self.path, old)
        self.assertIn({"i": 1}, updated["superseded_records"]["hypothesis_materializations"].values())
        with self.assertRaises(ValueError):
            ke._atomic_write_state(self.path, first)
        self.assertEqual(ke._load_state(self.path), updated)

    def test_failed_serialization_does_not_replace_state(self):
        ke = self.ke
        before = ke._append_state(self.path, "research_axis_proposals", {"i": 1})
        raw = self.path.read_bytes()
        bad = ke._load_state(self.path)
        bad["research_axis_proposals"].append({"i": object()})
        with self.assertRaises((TypeError, ValueError)):
            ke._atomic_write_state(self.path, bad)
        self.assertEqual(self.path.read_bytes(), raw)
        self.assertEqual(ke._load_state(self.path), before)

    def test_tampering_rejected(self):
        import json
        ke = self.ke
        state = ke._append_state(self.path, "research_axis_proposals", {"i": 1})
        state["research_axis_proposals"][0]["i"] = 7
        self.path.write_text(json.dumps(state), encoding="utf-8")
        with self.assertRaises(ValueError):
            ke._load_state(self.path)

    def test_frozen_identity_immutable(self):
        ke = self.ke
        fields = ("candidate_id", "dataset_id")
        row = {"candidate_id": "A", "dataset_id": "D", "v": 1}
        self.assertEqual(ke._immutable_freeze([], ("A", "D"), row, fields), [row])
        self.assertEqual(ke._immutable_freeze([row], ("A", "D"), row, fields), [row])
        with self.assertRaises(ValueError):
            ke._immutable_freeze([row], ("A", "D"), {**row, "v": 2}, fields)

    def test_stale_axis_transition(self):
        ke = self.ke
        owner = ke.AxisLifecycleOwner()
        receipt = owner.propose_transition(domain_id="test_unregistered_domain", axis_id="x",
            to_status="PROVISIONAL", evidence={"evidence_digests": ["a" * 64]}, state_path=self.path)
        owner.commit_transition(receipt, state_path=self.path)
        with self.assertRaises(ValueError):
            owner.commit_transition(receipt, state_path=self.path)
        self.assertEqual(owner.state_of("test_unregistered_domain", "x", state_path=self.path)["status"], "PROVISIONAL")

    def test_bridge_claim_is_not_proof(self):
        row = {"dimension_signature": "1", "validity_tags": ["real"], "operator_family": "derivative"}
        receipt = self.ke.CrossDomainBridgeOwner().certify_typed_law_bridge(source=row, target=row,
            mapping={"x": "y"}, consequence_transfer=True, independent_oos_validation=True)
        self.assertEqual(receipt["status"], "MATHEMATICAL_ANALOGY_ONLY")
        self.assertFalse(receipt["scientific_promotion_allowed"])

if __name__ == '__main__':
    unittest.main()
