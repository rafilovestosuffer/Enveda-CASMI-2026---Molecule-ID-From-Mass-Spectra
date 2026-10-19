import copy
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'EXP/EXP002/harness'))
from npx_panel_gate import assess


def panel(smoke=False):
    n = 10 if smoke else 250
    return [dict(result=dict(mask=m, smoke=smoke, molecules=n, healthy=True),
                 labels=(n, 'same-labels'),
                 purge=dict(mask=m, smoke=smoke, query=dict(manifest_sha256='expected', query_molecules=n)),
                 equality=dict(mask=m, all_equal=True, cells_match_kernel=True),
                 health=dict(healthy=True, molecules=n, engine2_covered=n, short_final_lists=0,
                             soft_assert_failures={},
                             dbdrop_purge_violations=dict(base_pool=0, engine2=0, dreams_tail=0) if m == 'dbdrop' else {},
                             **{c + '_meta': dict(status='ok', errors=0) for c in ('ice', 'gl', 'e1')}))
            for m in ('lib', 'nospec', 'dbdrop')]


def test_pass_is_not_submit_authorization():
    r = assess(panel(), 'expected')
    assert r['integrity_pass'] and not r['submission_authorized']


def test_smoke_cannot_pass_full_gate():
    assert not assess(panel(True), 'expected')['integrity_pass']
    assert assess(panel(True), 'expected', smoke=True)['integrity_pass']


@pytest.mark.parametrize('defect', ['population', 'manifest', 'parity', 'purge', 'channel', 'missing', 'duplicate'])
def test_invalid_evidence_fails(defect):
    p = copy.deepcopy(panel())
    if defect == 'population':
        p[0]['labels'] = (250, 'different-labels')
    elif defect == 'manifest':
        p[0]['purge']['query']['manifest_sha256'] = 'different'
    elif defect == 'parity':
        p[0]['equality']['all_equal'] = False
    elif defect == 'purge':
        p[2]['health']['dbdrop_purge_violations']['base_pool'] = 1
    elif defect == 'channel':
        p[0]['health']['e1_meta']['errors'] = 1
    elif defect == 'missing':
        p.pop()
    else:
        p.append(copy.deepcopy(p[0]))
    assert not assess(p, 'expected')['integrity_pass']
