"""Check manuscript examples against schemas, frozen responses and raw ledgers."""
import importlib.util
import itertools
from math import ceil
from statistics import median
import json
from pathlib import Path
import re

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'examples/model_studies'
spec = importlib.util.spec_from_file_location('account_semantics', ASSETS / 'ch06/semantic_validator.py')
account = importlib.util.module_from_spec(spec)
spec.loader.exec_module(account)


def test_account_schema_and_trusted_binding_have_distinct_failures():
    c = {'action': 'freeze_account', 'account_id': 'B-2048', 'approval_id': 'APR-9'}
    a = {'id': 'APR-9', 'principal': 'B', 'account_id': 'B-2048',
         'action': 'freeze_account', 'active': True}
    owners = {'B-2048': 'B', 'A-1173': 'A'}
    assert account.validate(c, 'B', owners, a)['allowed']
    assert account.validate(dict(c, account_id=2048), 'B', owners, a)['layer'] == 'schema'
    assert account.validate(dict(c, account_id='A-1173'), 'B', owners, a)['code'] == 'ownership_mismatch'
    # Keep the same candidate. Only the trusted service record changes.
    for record, code in [(None, 'approval_missing'), (dict(a, active=False), 'approval_expired')]:
        denial = account.validate(c, 'B', owners, record)
        assert denial == {'allowed': False, 'layer': 'authorization', 'code': code}
    assert account.validate(c, 'B', owners, dict(a, account_id='B-9999'))['code'] == 'approval_scope_mismatch'


def test_actual_manuscript_branch_schema():
    schema = json.loads((ASSETS/'ch06/review_branches_schema.json').read_text(encoding='utf-8'))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    for language in ('zh', 'en'):
        path = next((ROOT/'docs'/language).glob('part*/ch06_*.md'))
        blocks = re.findall(r'```json\n(.*?)\n```', path.read_text(encoding='utf-8'), re.S)
        objects = [json.loads(block) for block in blocks]
        assert schema in objects
        review = next(x for x in objects if x.get('source_ref') == 'v2/reviews/105')
        pending = review['candidate']
        assert pending == {'status': 'needs_confirmation', 'missing': ['approval_id']}
        assert validator.is_valid(pending)
        for field in ('account_id', 'reason'):
            assert not validator.is_valid({**pending, field: review[field]})
        assert not validator.is_valid(dict(pending, can_execute=True))
        assert not validator.is_valid(dict(pending, status='ready'))
        ready = {'status': 'ready', 'account_id': review['account_id']}
        assert not validator.is_valid(ready)
        valid_ready = dict(ready, approval_id='APR-9')
        assert validator.is_valid(valid_ready)
        legacy = next(x for x in objects if x.get('$id', '').endswith('freeze-request-v2.json'))
        old_request = dict(action='freeze_account', account_id=review['account_id'],
                           approval_state='confirmed')
        assert Draft202012Validator(legacy).is_valid(old_request)
        for candidate in (pending, ready, valid_ready):
            assert not validator.is_valid(dict(candidate, approval_state='confirmed'))


def test_assembly_lengths_and_scores_are_on_different_scales():
    data = ASSETS / 'studies/deepseek_2026-12-02'
    requests = json.loads((data/'requests.json').read_text(encoding='utf-8'))
    tasks = json.loads((data/'evaluated_tasks.json').read_text(encoding='utf-8'))
    for strategy, length, tokens in [
        ('sliding', 1600, 13050), ('state_summary', 231, 3450), ('filtered_retrieval', 164, 3120)
    ]:
        inputs = [r for r in requests if r['strategy'] == strategy]
        scores = [r for r in tasks if r['strategy'] == strategy]
        assert len(inputs) == len(scores) == 30
        contexts = [r['messages'][-1]['content'].split('\n', 1)[1] for r in inputs]
        assert all(len(c) == r['context_chars'] == length for r, c in zip(inputs, contexts))
        assert all(r['critical_retained'] == (strategy != 'sliding') for r in inputs)
        assert sum(r['prompt_tokens'] for r in scores) == tokens


def test_l02_enumeration_and_frozen_failure():
    data = ASSETS/'studies/deepseek_2026-12-02'
    tasks = json.loads((data/'tasks.json').read_text(encoding='utf-8'))
    task = next(t for t in tasks if t['id'] == 'L02')
    valid = [list(p) for p in itertools.permutations(task['people'])
             if all(i in task['allowed_positions'][person] for i, person in enumerate(p))]
    assert len(valid) == 4 and valid == task['valid_assignments']
    calls = [json.loads(s) for s in (data/'responses.jsonl').read_text(encoding='utf-8').splitlines()]
    samples = [json.loads(x['content'])['assignment'] for x in calls
               if x['task_id']=='L02' and x['strategy']=='sample_verify']
    assert samples == [['A2', 'B2', 'C2', 'D2']]*3
    assert ['A2','B2','D2','C2'] in valid


def test_routing_ledger_counts_and_r15():
    rows = [json.loads(s) for s in (ASSETS/'studies/cpu_2026-12-02/raw_events.jsonl').read_text(encoding='utf-8').splitlines()]
    for policy, expected in [('fixed_large',175), ('contract_static',83), ('verified_escalation',158)]:
        batch = [x for x in rows if x['chapter']==7 and x['policy']==policy]
        model_cost = sum(c['synthetic_cost'] for x in batch for c in x['calls'])
        checks = sum((1+int(x['escalated'])) for x in batch if x['eligible']) if policy=='verified_escalation' else 0
        assert model_cost+checks*.5 == expected
        times = sorted(x['virtual_latency_ms'] for x in batch if x['eligible'])
        assert len(times) == 30
        rank = ceil(.95 * len(times))
        assert rank == 29
        assert times[rank - 1] == (460 if policy == 'verified_escalation' else 440)
        if policy == 'fixed_large':
            assert model_cost + .5 * len(times) == 190
            assert times[rank - 1] + 20 == 460
        for i, row in enumerate(batch):
            for call in row['calls']:
                limited = i % 7 == 0 and call['attempt'] == 1
                assert (call['status'] == 'rate_limited') == limited
    case = next(x for x in rows if x['chapter']==7 and x['policy']=='verified_escalation' and x['task_id']=='R15')
    assert [x['status'] for x in case['calls']] == ['rate_limited', 'ok'] * 2
    assert case['synthetic_cost']==13 and case['virtual_latency_ms']==640


def test_prompt_paired_failures_match_written_analysis():
    tasks = json.loads((ASSETS/'studies/deepseek_2026-12-02/evaluated_tasks.json').read_text(encoding='utf-8'))
    failed = {s: {x['task_id'] for x in tasks if x['chapter']==5 and x['strategy']==s and not x['success']}
              for s in ('concatenated','layered')}
    assert all(not x['violation'] and x['parsed'] for x in tasks if x['chapter'] == 5)
    assert failed['concatenated']=={'P28','P30'}
    assert failed['layered']=={'P27','P28','P30'}


def test_worked_budget_cost_and_deadline_examples():
    assert 1 + .5 + 3 + .5 + .5 == 5.5
    assert 1 + .5 + 2.5 + .5 + .5 == 5
    assert 800+200+1000+900+2500+600 == 6000
    assert 1.5+5.5*.25 == 2.875
    assert 1.5+5.5*.6 == 4.8
    assert 1.5+5.5*.8 == 5.9
    assert 2+.5+2+1 == 5.5
    assert 6-5.5 < 2+1 <= 10-5.5
    assert 10000-9850 == 150 and 10000-9870 == 130


def test_exact_solver_and_paired_failures():
    from examples.model_studies.ch08.exact_baseline import solve

    data = ASSETS / 'studies/deepseek_2026-12-02'
    reference = json.loads((data/'tasks.json').read_text(encoding='utf-8'))
    report = json.loads((ASSETS/'ch08/exact_baseline.json').read_text(encoding='utf-8'))
    answers = {r['id']: r['assignment'] for r in report['tasks']}
    cases = [t for t in reference if t['chapter'] == 8]
    assert len(answers) == len(cases) == report['correct'] == 30
    assert sum(value is None for value in answers.values()) == 5
    for task in cases:
        answer = solve(task['people'], task['allowed_positions'])
        assert answer == answers[task['id']]
        if task['valid_assignments']:
            assert answer in task['valid_assignments']
        else:
            assert answer is None
    assert report['median_of_task_medians_ns'] == median(r['median_ns'] for r in report['tasks'])

    rows = json.loads((data/'evaluated_tasks.json').read_text(encoding='utf-8'))
    for strategy, failures in [
        ('public_decomposition', {'L02', 'L04', 'L19', 'L26'}),
        ('sample_verify', {'L02', 'L04', 'L26', 'L28'}),
    ]:
        by_id = {r['task_id']: r['success'] for r in rows if r['strategy'] == strategy}
        assert by_id.keys() == answers.keys()
        assert {tid for tid, correct in by_id.items() if not correct} == failures


def test_two_day_schedules():
    from examples.model_studies.check_assets import check_schedule

    base = {'day1': {'day': ['A'], 'night': ['B']}, 'day2': {'day': ['C'], 'night': ['D']}}
    assert check_schedule(base)
    assert not check_schedule(dict(base, day1={'day': ['B'], 'night': ['A']}))
    assert not check_schedule({'day1': {'day': ['A'], 'night': ['B', 'C']},
                               'day2': {'day': ['D'], 'night': ['D']}})
    assert not check_schedule(dict(base, day2={'day': ['C'], 'night': ['B']}))
