# -*- coding: utf-8 -*-
"""The customer and where the work is: said together, told apart by a tap."""
import importlib.util
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parent
_SITE = [
    '|', ['id', '=', '{partner_id}'],
    '&', ['id', 'child_of', '{partner_id}'],
    ['type', 'in', ['delivery', 'other']],
]


def _bench():
    spec = importlib.util.spec_from_file_location(
        'draft_script_bench', _HERE / 'test_draft_script.py',
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _Field(object):
    store = True
    related = compute = groups = None

    def __init__(self, type='char', comodel=None):
        self.type = type
        self.comodel_name = comodel


class _Row(object):
    def __init__(self, model, vals):
        self._fields = model._fields
        self._vals = vals
        self.id = vals['id']
        self.display_name = vals.get('name', '')

    def __getitem__(self, name):
        return self._vals.get(name) or ''


class _Found(list):
    @property
    def ids(self):
        return [row.id for row in self]

    @property
    def display_name(self):
        return self[0].display_name

    def read(self, names, load='_classic_read'):
        return [dict({n: row._vals.get(n) for n in names}, id=row.id)
                for row in self]


class _Table(object):
    """A handful of rows and just enough of a domain to search them."""

    def __init__(self, name, fields, rows):
        self._name = name
        self._fields = fields
        self.rows = rows

    def with_context(self, **kw):
        return self

    def browse(self, ids):
        ids = ids if isinstance(ids, (list, tuple)) else [ids]
        return _Found(_Row(self, r) for i in ids for r in self.rows if r['id'] == i)

    def search_count(self, domain):
        return len(self.search(domain))

    def search(self, domain, limit=None, order=None):
        found = _Found(
            _Row(self, r) for r in self.rows if self._holds(list(domain), r)
        )
        return _Found(found[:limit]) if limit else found

    def _holds(self, domain, row):
        def take():
            bit = domain.pop(0)
            if bit in ('|', '&'):
                left, right = take(), take()
                return (left or right) if bit == '|' else (left and right)
            return self._leaf(bit, row)

        out = True
        while domain:
            out = take() and out
        return out

    def _leaf(self, leaf, row):
        name, op, value = leaf
        if name.startswith('child_ids.'):
            return any(
                self._leaf([name.split('.', 1)[1], op, value], kid)
                for kid in self.rows if kid.get('parent_id') == row['id']
            )
        have = row.get(name) or False
        if op == 'ilike':
            return value.lower() in str(have or '').lower()
        if op == 'in':
            return have in value
        if op == 'child_of':
            return row['id'] == value or row.get('parent_id') == value
        return have == value


class _Env(dict):
    uid = 5


def _env(leads=()):
    partner = {name: _Field() for name in ('name', 'street', 'city')}
    partner['child_ids'] = _Field('one2many', 'res.partner')
    rows = [
        {'id': 1, 'name': 'ACME Logística', 'city': 'Villaejemplo'},
        {'id': 2, 'name': 'ACME Montajes', 'city': 'Otraciudad'},
        {'id': 3, 'name': 'ACME Obras', 'city': 'Villaejemplo'},
        {'id': 4, 'name': 'Ejemplo Hotel', 'city': 'Pruebalia'},
        {'id': 11, 'name': 'Nave Sur', 'parent_id': 1, 'type': 'delivery',
         'street': 'Pol. Ind. Sur, 4', 'city': 'Pruebalia'},
        {'id': 12, 'name': 'Nave Norte', 'parent_id': 1, 'type': 'delivery',
         'street': 'Calle Mayor, 1', 'city': 'Villaejemplo'},
        {'id': 13, 'name': 'Juan Pérez', 'parent_id': 1, 'type': 'contact'},
    ]
    lead = {
        'partner_id': _Field('many2one', 'res.partner'),
        'site_id': _Field('many2one', 'res.partner'),
    }
    return _Env({
        'res.partner': _Table('res.partner', partner, rows),
        'crm.lead': _Table('crm.lead', lead, list(leads)),
    })


def _lead(n, partner, who=9, site=None):
    return {'id': n, 'partner_id': partner, 'create_uid': who, 'site_id': site}


def _mod():
    """The script module, with a name lookup that only reads names."""
    bench = _bench()
    mod = bench._draft_script()

    def by_name(env, model, needles, fields=None, domain=None, limit=None):
        wanted = needles[0].lower()
        return [
            {'id': row.id, 'name': row.display_name}
            for row in env[model].search(domain or [])
            if wanted in row.display_name.lower()
        ]

    bench._affinity(by_name)
    return mod


def _script(**extra):
    return dict({
        'model': 'crm.lead', 'label': 'Aviso',
        'fields': [
            {'name': 'site_id', 'label': 'Site', 'type': 'many2one',
             'relation': 'res.partner', 'source': 'form', 'choices': [],
             'hangs_on': ['partner_id'], 'hangs_domain': _SITE},
            {'name': 'partner_id', 'label': 'Customer', 'type': 'many2one',
             'relation': 'res.partner', 'source': 'model', 'choices': [],
             'rows_from': [['parent_id', '=', False]]},
        ],
    }, **extra)


def _ids(choice):
    return [row['id'] for row in choice['rows']]


def test_name_and_town_in_one_breath_are_one_customer():
    values, labels, _c = _mod().resolve(
        _env(), _script(), {}, {'partner_id': 'ACME la de Otraciudad'},
    )
    assert values['partner_id'] == 2
    assert labels['partner_id'] == 'ACME Montajes'


def test_the_town_of_one_of_its_addresses_finds_the_customer():
    values, _l, _c = _mod().resolve(
        _env(), _script(), {}, {'partner_id': 'ACME Pruebalia'},
    )
    assert values['partner_id'] == 1


def test_a_doubt_is_a_list_with_the_address_and_what_i_use_first():
    leads = [_lead(1, 3), _lead(2, 3), _lead(3, 3), _lead(4, 2, who=5)]
    values, _l, choices = _mod().resolve(
        _env(leads), _script(), {}, {'partner_id': 'acme'},
    )
    assert 'partner_id' not in values
    # Mine first, then everybody's, then the rest.
    assert _ids(choices[0]) == [2, 3, 1]
    assert choices[0]['rows'][1]['detail'] == 'Villaejemplo · Aviso: 3'
    assert choices[0]['rows'][2]['detail'] == 'Villaejemplo'


def test_what_was_said_of_the_site_tells_which_customer():
    values, _l, choices = _mod().resolve(
        _env(), _script(), {},
        {'site_id': 'la nave de Pruebalia', 'partner_id': 'ACME'},
    )
    assert values == {'partner_id': 1, 'site_id': 11}
    assert not choices


def test_a_customer_with_one_address_needs_nobody_to_say_it():
    values, labels, choices = _mod().resolve(
        _env(), _script(), {'partner_id': 4}, {},
    )
    assert values['site_id'] == 4
    assert labels['site_id'] == 'Ejemplo Hotel'
    assert not choices


def test_a_customer_with_several_offers_only_its_own():
    leads = [_lead(1, 1, site=12)]
    _v, _l, choices = _mod().resolve(
        _env(leads), _script(), {'partner_id': 1}, {},
    )
    # The used one first; the person who works there is not an address.
    assert _ids(choices[0]) == [12, 1, 11]


def test_changing_the_customer_drops_the_old_address():
    values, _l, _c = _mod().resolve(
        _env(), _script(), {'partner_id': 4, 'site_id': 11}, {},
    )
    assert values['site_id'] == 4


def test_an_existing_record_is_not_asked_for_an_address_it_never_had():
    script = _script(record={'id': 9}, values={'partner_id': 1})
    values, _l, choices = _mod().resolve(
        _env(), script, {'partner_id': 1}, {},
    )
    assert 'site_id' not in values
    assert not choices


def test_there_is_no_list_until_there_is_a_customer():
    """The braces never reach the database as if they were a number."""
    mod = _mod()
    field = {'name': 'site_id', 'type': 'many2one', 'relation': 'res.partner'}
    assert mod.options_of(_env(), 'crm.lead', field, {'domain': _SITE}) == []
    values, _l, choices = mod.resolve(_env(), _script(), {}, {})
    assert values == {} and not choices
    # A list filter hands the line's domain over as it is written.
    rows, _more = mod.candidates_for(
        _env(), dict(field, rows_from=_SITE), 'nave sur',
    )
    assert [row['id'] for row in rows] == [11]


def test_a_word_everybody_has_tells_nobody_apart():
    mod = _mod()
    import sys
    named = sys.modules['odoo.addons.pns_secretary.utils.named_row']
    named._TOO_COMMON = 2
    held, useful, _strong = named.coverage(
        _env()['res.partner'], 'ACME Otraciudad', ['name', 'city'],
    )
    # Three carry the first word: only the town counts.
    assert useful == 1
    assert list(held) == [2]
    assert mod is not None


def test_the_phone_paints_what_tells_the_rows_apart():
    app = (_ROOT / 'common/static/src/app/js/app.js').read_text(encoding='utf-8')
    assert 'where.textContent = row.detail' in app
