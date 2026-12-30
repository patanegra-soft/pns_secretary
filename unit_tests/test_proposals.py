# -*- coding: utf-8 -*-
"""A line nobody said: the AI proposes it, and only a doubt opens the list."""
import importlib.util
import sys
import types
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parent
_ROWS = [
    {'id': 1, 'name': '[REP] Maintenance Repairs'},
    {'id': 2, 'name': '[YEA] Maintenance Yearly'},
    {'id': 3, 'name': '[NEW] Installations'},
]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _mod():
    bench = _load('draft_script_bench', _HERE / 'test_draft_script.py')
    bench._draft_script()
    index = types.ModuleType('odoo.addons.pns_ai_mcp.utils.domain_index')

    def accept(answer, criteria, floor):
        choice = answer.get('choice')
        if choice == 'none' or choice not in criteria:
            return None
        return choice if answer['confidence'] >= floor else None

    index.accept_pack_choice = accept
    sys.modules['odoo.addons.pns_ai_mcp.utils.domain_index'] = index
    cleaned = types.ModuleType('odoo.addons.pns_ai_mcp.utils.context_utils')
    cleaned.strip_xml_metadata = lambda text: text
    sys.modules['odoo.addons.pns_ai_mcp.utils.context_utils'] = cleaned
    audit = types.ModuleType('odoo.addons.pns_ai_mcp.utils.inference_audit')

    class _Audit(object):
        def __init__(self, env, **kw):
            self.log = env.setdefault('log', [])
            self.kw = kw

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def record(self, provider, usage, content_preview=''):
            self.log.append((self.kw['endpoint'], content_preview))

    audit.inference_audit = _Audit
    sys.modules['odoo.addons.pns_ai_mcp.utils.inference_audit'] = audit
    return _load('proposals', _ROOT / 'common' / 'utils' / 'proposals.py')




class _Leads(object):
    def __init__(self, rows):
        self.rows = rows
        self.asked = []

    def with_context(self, **kw):
        return self

    def search(self, domain, order=None, limit=None):
        self.asked.append(domain)
        out = []
        for row in self.rows:
            if all(
                row.get(name) in value if op == 'in' else row.get(name) == value
                for name, op, value in domain
            ):
                out.append(row)
        return out[:limit]


class _Contexts(object):
    def __init__(self, texts):
        self.texts = texts

    def search(self, domain, limit=None):
        text = self.texts.get(domain[0][2])
        return types.SimpleNamespace(content=text) if text else None


class _Provider(object):
    decision_min_confidence = 0.7


class _Engine(object):
    def __init__(self, answer):
        self.answer = answer
        self.calls = []

    def sudo(self):
        return self

    def _choose(self, state, criteria, instructions, agent_code, timeout=3):
        self.calls.append((state, criteria))
        self.told = instructions
        if isinstance(self.answer, Exception):
            raise self.answer
        return _Provider(), self.answer


def _env(answer, leads=()):
    return {
        'ai.execution.engine': _Engine(answer), 'crm.lead': _Leads(list(leads)),
    }


def _script(record=None):
    script = {
        'model': 'crm.lead', 'label': 'Notice',
        'fields': [
            {'name': 'name', 'label': 'Description', 'type': 'char'},
            {'name': 'partner_id', 'label': 'Customer', 'type': 'many2one'},
            {'name': 'team_id', 'label': 'Area', 'type': 'many2one',
             'choices': _ROWS, 'propose_from': 'partner_id'},
        ],
    }
    if record:
        script['record'] = record
    return script


_CARD = {'name': 'THE HOIST IS STUCK', 'partner_id': 7}
_SAID = {'name': 'THE HOIST IS STUCK', 'partner_id': 'ACME'}
_OWED = [{'field': 'team_id', 'label': 'Area', 'said': '', 'rows': _ROWS,
          'more': False}]
_LEADS = [
    {'name': 'YEARLY CHECK', 'partner_id': 7, 'team_id': 2, 'sub': 'notice'},
    {'name': 'NEW CRANE', 'partner_id': 8, 'team_id': 3, 'sub': 'notice'},
    {'name': 'OTHER KIND', 'partner_id': 7, 'team_id': 3, 'sub': 'chance'},
]


def _go(env, before=None, after=None, proposed=None, **kw):
    kw.setdefault('fixed', {'sub': 'notice'})
    return _mod().propose(
        env, kw.pop('script', None) or _script(), before or {},
        after or (_CARD, _SAID, _OWED), proposed or {}, 'pns_secretary', **kw
    )


def _sure(key='entry_1', confidence=0.9):
    return {'choice': key, 'confidence': confidence, 'probabilities': {}}


def test_sure_of_it_the_line_is_filled_and_there_is_no_list():
    env = _env(_sure(), _LEADS)
    values, labels, choices, proposed = _go(env, said='notice for ACME')
    assert values['team_id'] == 1
    assert labels['team_id'] == '[REP] Maintenance Repairs'
    assert choices == []
    mod = _mod()
    assert mod.still_proposed(proposed, values) == ['team_id']


def test_what_it_goes_by_is_the_job_and_that_owner_on_that_kind():
    env = _env(_sure(), _LEADS)
    _go(env)
    state, criteria = env['ai.execution.engine'].calls[0]
    assert 'THE HOIST IS STUCK' in state
    assert 'YEARLY CHECK -> [YEA] Maintenance Yearly' in state
    assert 'NEW CRANE' not in state and 'OTHER KIND' not in state
    # What lands on each entry, whoever the owner is.
    assert 'NEW CRANE' in criteria['entry_3']
    assert 'none' in criteria


def test_in_doubt_the_list_comes_out_likeliest_first():
    env = _env({
        'choice': 'entry_3', 'confidence': 0.5,
        'probabilities': {'entry_3': 0.5, 'entry_1': 0.4, 'entry_2': 0.1},
    }, _LEADS)
    values, _l, choices, proposed = _go(env)
    assert 'team_id' not in values and not proposed
    assert [row['id'] for row in choices[0]['rows']] == [3, 1, 2]
    assert len(choices) == 1


def test_without_a_provider_the_owners_use_orders_the_list():
    for answer in (None, RuntimeError('down')):
        values, _l, choices, _p = _go(_env(answer, _LEADS))
        assert 'team_id' not in values
        assert [row['id'] for row in choices[0]['rows']] == [2, 1, 3]


def test_it_waits_for_what_the_job_is():
    env = _env(_sure())
    got = _go(env, after=({'partner_id': 7}, {'partner_id': 'A'}, _OWED))
    assert got[2] == _OWED
    assert not env['ai.execution.engine'].calls


def test_it_does_not_wait_for_which_customer_it_is():
    """Three customers of that name: the area is not one more list."""
    which = {'field': 'partner_id', 'label': 'Customer', 'said': 'acme',
             'rows': [{'id': 7, 'name': 'A'}, {'id': 8, 'name': 'B'}]}
    env = _env(_sure(), _LEADS)
    job = {'name': 'THE HOIST IS STUCK'}
    values, labels, choices, proposed = _go(
        env, after=(job, job, [which] + _OWED),
    )
    assert values['team_id'] == 1 and choices == [which]
    assert 'YEARLY CHECK ->' not in env['ai.execution.engine'].calls[0][0]
    # The customer is tapped: weighed in, and a doubt does not undo it.
    env = _env({'choice': 'none', 'confidence': 0.9}, _LEADS)
    got = _go(env, before=values, after=(
        dict(values, partner_id=7), dict(labels, partner_id='A'), [],
    ), proposed=proposed)
    assert 'YEARLY CHECK ->' in env['ai.execution.engine'].calls[0][0]
    assert got[0]['team_id'] == 1 and got[2] == [] and got[3] == proposed


def test_the_rules_of_the_company_are_read_first():
    env = _env(_sure(), _LEADS)
    env['ai.context'] = _Contexts({'area_rules': 'A fault is a repair.'})
    script = _script()
    script['fields'][2]['guide_context'] = 'area_rules'
    _go(env, script=script)
    assert env['ai.execution.engine'].told.endswith('A fault is a repair.')
    # A context that is gone or hidden from this person: as without rules.
    script['fields'][2]['guide_context'] = 'gone'
    assert _go(env, script=script)[0]['team_id'] == 1
    assert env['ai.execution.engine'].told == _mod().INSTRUCTIONS


def test_the_same_title_over_and_over_is_one_example():
    env = _env(_sure(), [_LEADS[0]] * 5)
    _go(env)
    state, criteria = env['ai.execution.engine'].calls[0]
    assert state.count('YEARLY CHECK') == 1
    assert criteria['entry_2'].count('YEARLY CHECK') == 1


def _odds(**given):
    best = max(given, key=given.get)
    return {'choice': best, 'confidence': 0.45, 'probabilities': given}


def test_a_clear_lead_is_enough_whatever_the_confidence():
    """0.45 out of a long list with nobody near is an answer."""
    env = _env(_odds(entry_1=0.45, entry_2=0.1, entry_3=0.05, none=0.2), _LEADS)
    values, _l, choices, _p = _go(env)
    assert values['team_id'] == 1 and choices == []
    assert env['log'][0][1] == (
        '[REP] Maintenance Repairs (confidence 0.45). Odds: '
        '[REP] Maintenance Repairs 0.45, none 0.20, [YEA] Maintenance Yearly 0.10'
    )


def test_two_that_run_close_are_a_doubt():
    for odds in (
        dict(entry_1=0.45, entry_2=0.4, none=0.1),
        # «None of them» is a rival too, and it is never proposed.
        dict(entry_1=0.4, entry_2=0.05, none=0.3),
        dict(entry_1=0.1, entry_2=0.05, none=0.8),
    ):
        values, _l, choices, _p = _go(_env(_odds(**odds), _LEADS))
        assert 'team_id' not in values
        assert choices[0]['rows'][0]['id'] == 1


def test_without_the_odds_the_minimum_of_the_provider_counts():
    assert 'team_id' not in _go(_env(_sure(confidence=0.45)))[0]
    assert _go(_env(_sure(confidence=0.7)))[0]['team_id'] == 1


def test_what_was_answered_is_on_the_log():
    env = _env(_sure(confidence=0.4))
    _go(env)
    assert env['log'] == [
        ('field_proposal', '[REP] Maintenance Repairs (confidence 0.4)'),
    ]
    env = _env(None)
    _go(env)
    assert env['log'] == [('field_proposal', 'no answer')]


def test_an_existing_record_is_never_guessed_at():
    env = _env(_sure())
    values = _go(env, script=_script(record={'id': 9}))[0]
    assert 'team_id' not in values and not env['ai.execution.engine'].calls


def test_nothing_new_on_the_card_is_not_asked_twice():
    env = _env(_sure())
    _go(env, before=_CARD)
    assert not env['ai.execution.engine'].calls


def test_what_a_person_picked_or_emptied_is_left_alone():
    env = _env(_sure('entry_2'))
    picked = dict(_CARD, team_id=1)
    values, _l, _c, proposed = _go(
        env, before=_CARD, after=(picked, _SAID, []),
        proposed={'team_id': 1}, chose='team_id',
    )
    assert proposed == {'team_id': False} and values['team_id'] == 1
    # Another customer later does not undo it, and an emptied one stays so.
    assert _go(env, before=dict(picked, partner_id=8),
               after=(picked, _SAID, []), proposed=proposed)[0] == picked
    assert 'team_id' not in _go(env, proposed={'team_id': False})[0]
    assert not env['ai.execution.engine'].calls


def test_another_owner_weighs_the_proposal_again():
    env = _env(_sure('entry_2'))
    card = dict(_CARD, team_id=1)
    values, _l, _c, proposed = _go(
        env, before=dict(card, partner_id=8),
        after=(card, dict(_SAID, team_id='x'), []), proposed={'team_id': 1},
    )
    assert values['team_id'] == 2 and proposed == {'team_id': 2}


def test_deduced_from_the_sentence_is_a_proposal_and_said_is_not():
    card = dict(_CARD, team_id=1)
    labels = dict(_SAID, team_id=_ROWS[0]['name'])
    for sentence, mark in (
        ('the hoist is stuck at ACME', 1),
        ('ACME maintenance, the hoist is stuck', 1),
        ('a repair at ACME, the hoist is stuck', False),
    ):
        env = _env(_sure())
        got = _go(env, after=(card, labels, []), said=sentence,
                  spoken={'team_id': labels['team_id']})
        assert got[3] == {'team_id': mark}, sentence
        assert not env['ai.execution.engine'].calls


def test_the_line_the_card_and_the_backup_carry_it():
    read = lambda path: (_ROOT / 'common' / path).read_text(encoding='utf-8')
    assert "'propose_from': line.propose_from or ''" in read(
        'models/secretary_script_template.py')
    assert "line.get('propose_from')" in read('utils/script_backup.py')
    assert "line.get('guide_context')" in read('utils/script_backup.py')
    say = read('controllers/secretary.py').split('def draft_say(')[1]
    assert say.index('= resolve(') < say.index('= propose(')
    assert say.index('= propose(') < say.index('draft.plan_missing(')
    cleared = read('models/secretary_draft.py').split('def clear_field')[1]
    assert '{name: False}' in cleared.split('    def ')[0]
    app = read('static/src/app/js/app.js')
    assert "t('draft_proposed', 'proposed')" in app
