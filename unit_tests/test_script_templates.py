# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""The script as rows somebody can read, instead of JSON nobody could.

Three jobs, three templates, and lines in the order they get asked. Seeded
by whoever owns the record, changed in Odoo web afterwards.
"""
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_TPL = (
    _ROOT / 'common' / 'models' / 'secretary_script_template.py'
).read_text(encoding='utf-8')
_KIND = (
    _ROOT / 'common' / 'models' / 'secretary_draft_kind.py'
).read_text(encoding='utf-8')
_SCRIPT = (
    _ROOT / 'common' / 'utils' / 'draft_script.py'
).read_text(encoding='utf-8')
_VIEW = (
    _ROOT / 'common' / 'views' / 'secretary_script_template_views.xml'
).read_text(encoding='utf-8')
_PICK = (
    _ROOT / 'common' / 'models' / 'secretary_script_picker.py'
).read_text(encoding='utf-8')
_PICK_VIEW = (
    _ROOT / 'common' / 'views' / 'secretary_script_picker_views.xml'
).read_text(encoding='utf-8')

sys.path.insert(0, str(_ROOT / 'common'))

from utils.view_fields import fields_in_arch  # noqa: E402


def test_a_line_says_the_four_things_it_has_to_say():
    """Which column, what it is called, what else it is called, and if it is owed."""
    for field in ('field_name', 'label', 'aka', 'required'):
        assert '%s = fields.' % field in _TPL
    # The order is the order it gets asked in.
    assert "_order = 'sequence, id'" in _TPL
    assert 'def write(self, vals):' in _TPL
    assert "kind.sudo().write({'sequence': tpl.sequence})" in _TPL
    assert 'kind.script().sequence if kind.script()' in (
        _ROOT / 'common' / 'models' / 'secretary_draft_kind.py'
    ).read_text(encoding='utf-8')
    assert "order='sequence, id'" not in _TPL
    assert 'sequence = fields.Integer' in _TPL
    assert 'sortable' in _TPL.split('def _valid_field_parameter')[1].split(
        '\n    def ',
    )[0]


def test_the_three_jobs_are_three_scripts():
    """Creating, changing and listing ask different things in different shapes."""
    assert "JOB_ADD = 'add'" in _TPL
    assert "JOB_EDIT = 'edit'" in _TPL
    assert "JOB_LIST_SELECT = 'list-select'" in _TPL
    assert "JOB_LIST_TABLE = 'list-table'" in _TPL
    assert "unique(kind_id, job)" in _TPL
    # And a blank one and an existing one are two of them, told apart by
    # the kind and not by whoever happens to be asking.
    assert 'def script_of(self, record=None):' in _KIND
    assert 'kind.script_of(record)' in _SCRIPT


def test_what_the_orm_will_not_write_empty_has_to_be_on_the_script():
    """Asked and not owed is a decision. Never asked at all is a dead card."""
    check = _TPL.split('def _check_the_record_can_be_born')[1].split(
        '\n    def ',
    )[0]
    assert 'ValidationError' in check
    assert "tpl.job != JOB_ADD" in check
    demands = _TPL.split('def _orm_demands_but_nobody_asks')[1].split(
        '\n    def ',
    )[0]
    assert "getattr(field, 'required', False)" in demands
    assert 'born_with' in demands
    assert 'asked' in demands


def test_the_seed_writes_one_script_per_job_and_names_them_after_the_kind():
    """notice-add, notice-edit, notice-list-select: named after the kind and the job."""
    seed = _KIND.split('def _seed_scripts')[1].split('\n    def ')[0]
    assert "key='%s-%s' % (self.key, job)" in seed
    for job in ('JOB_ADD', 'JOB_EDIT', 'JOB_LIST_SELECT', 'JOB_LIST_TABLE'):
        assert '%s: self._seeded_' % job in seed
    # The link to the kind is a field. Splitting the key on a dash to work
    # out which kind it is would break the day a key carries one.
    assert "kind_id = fields.Many2one(" in _TPL
    assert "kind_id=self.id" in seed


def test_the_seed_starts_a_script_off_and_never_takes_it_back():
    """It runs on every boot and cannot tell an edit from a mistake.

    What it overwrites is work that vanishes with nobody to ask, and the
    fingerprint it compared moved on its own: it is worked out from the
    live form view, which is rewritten during an upgrade.
    """
    seed = _KIND.split('def _seed_scripts')[1].split('\n    def ')[0]
    assert 'stamp = Template.print_of(' in seed
    # Created once. After that only a note, never a write over the lines.
    assert 'if not row:' in seed
    assert "row.write({'seed_print_now': note})" in seed
    assert 'seed_print_now = fields.Char(' in _TPL
    assert 'seed_is_stale' in _TPL
    # Nor does it delete one whose job the module stopped publishing.
    assert 'unlink' not in seed.split('if (self.key, job) in forced:')[0]


def test_taking_the_modules_script_again_is_a_button_and_not_a_restart():
    """The one thing that overwrites work done by hand is asked for."""
    seed = _KIND.split('def _seed_scripts')[1].split('\n    def ')[0]
    assert 'if (self.key, job) in forced:' in seed
    assert 'row.line_ids.unlink()' in seed
    assert 'def _refresh_from_models(self, force_keys=None)' in _KIND
    reseed = _TPL.split('def action_reseed')[1].split('\n    def ')[0]
    assert 'reload_from_seed(keys={self.key})' in reseed
    assert 'force_keys' not in reseed
    assert 'action_reseed' in _VIEW
    assert 'confirm=' in _VIEW
    # And the screen says when the module has moved on, instead of moving
    # the script on its own.
    assert "[('seed_is_stale', '=', False)]" in _VIEW


def test_the_form_title_column_is_dropped_on_upgrade():
    """Odoo 14 would leave ``name`` on the table after the field is gone."""
    gone = _TPL.split('GONE_COLUMNS')[1].split(')')[0]
    assert "'name'," in gone
    drop = _TPL.split('class SecretaryScriptTemplate')[1]
    drop = drop.split('def init(self)')[1].split('\n    def ')[0]
    assert 'DROP COLUMN' in drop
    assert 'secretary_script_template' in drop


def test_the_script_used_to_be_json_and_the_columns_do_not_linger():
    """A fossil still holding last year's labels reads as the truth."""
    assert 'GONE_COLUMNS = (' in _KIND
    for gone in ('labels_json', 'heads_json', 'listing_json', 'edit_json'):
        assert "'%s'," % gone in _KIND
    # Odoo 14 never runs migrations/3.1.*, so the drop goes where the -u
    # does reach.
    drop = _KIND.split('def init(self)')[1].split('\n    def ')[0]
    assert 'DROP COLUMN' in drop
    assert 'information_schema.columns' in drop


def test_the_words_in_braces_are_written_on_the_form():
    """The list lives in one tuple. The form reads it, so it cannot go stale."""
    head = _VIEW.split('<notebook>')[0]
    assert 'starts_as_legend' in head
    assert 'text-muted' not in _VIEW
    assert 'Words in braces:' not in _VIEW
    assert _VIEW.count('starts_as_legend') == 1


def test_the_design_is_odoo_web_and_never_the_phone():
    """Dictating and designing the script are two jobs, and one has a keyboard."""
    assert 'secretary.script.template' in _VIEW
    assert 'editable="bottom"' in _VIEW
    assert 'widget="handle"' in _VIEW
    # The grid is the handle order, never a click on Called or Field.
    # Odoo 14's tree RNG rejects sortable= on <field>, so the renderer
    # drops the click. The flag on the Python field is what Odoo 19 reads.
    assert 'default_order="sequence"' in _VIEW
    assert 'default_order="sequence, id"' in _VIEW
    assert 'name="sequence" widget="handle"' in _VIEW.split('<notebook>')[0]
    header = _VIEW.split('<notebook>')[0]
    assert '<field name="sequence"/>' not in header
    assert 'oe_title' not in _VIEW
    assert 'What this script is called' not in _VIEW
    assert "_rec_name = 'key'" in _TPL
    assert 'parent="pns_ai_mcp.menu_ai_knowledge"' in _VIEW
    assert 'name="App Scripts"' in _VIEW
    assert 'sequence="90"' in _VIEW
    assert 'action="action_secretary_script_template"' in _VIEW
    assert 'sortable="' not in _VIEW
    assert 'sortable="' not in _PICK_VIEW
    assert 'sortable=False' in _TPL
    app = (
        _ROOT / 'common' / 'static' / 'src' / 'app' / 'js' / 'app.js'
    ).read_text(encoding='utf-8')
    assert 'script.template' not in app
    assert 'template_id' not in app


def test_the_fields_come_off_a_view_in_the_order_the_view_lists_them():
    """Typed by hand is how a script asks for a column renamed two versions ago."""
    names = fields_in_arch(
        '<form>'
        '<field name="name"/>'
        '<field name="partner_id"/>'
        '<field name="name"/>'
        '</form>'
    )
    assert names == ['name', 'partner_id']


def test_a_field_inside_another_one_belongs_to_the_other_model():
    """The columns of a one2many subview are questions about somebody else."""
    names = fields_in_arch(
        '<form>'
        '<field name="partner_id"/>'
        '<field name="line_ids"><tree><field name="product_id"/></tree></field>'
        '</form>'
    )
    assert names == ['partner_id', 'line_ids']


def test_odoos_own_bookkeeping_is_never_a_question():
    """Nobody says a write date out loud."""
    names = fields_in_arch(
        '<form><field name="write_date"/><field name="name"/></form>'
    )
    assert names == ['name']
    # A view this cannot read has no fields to offer; it is not a crash.
    assert fields_in_arch('<form><field') == []
    assert fields_in_arch('') == []


def test_the_view_is_a_place_to_pick_from_and_not_a_link():
    """Edited next month, the view changes and the script does not."""
    assert 'def action_open_field_picker' in _TPL
    assert 'fields_in_arch(view.arch_db)' in _PICK
    take = _PICK.split('def action_take')[1].split('\n\nclass ')[0]
    assert "template.write({'line_ids': added})" in take
    # Nothing is stored pointing back at the view.
    assert 'view_id = fields.Many2one(' in _PICK
    assert 'view_id' not in _TPL
    # What is already asked for is not offered twice, and neither is what
    # the record is born with.
    offers = _PICK.split('def _offers_of')[1].split('\n    def ')[0]
    assert 'already' in offers and 'born_with' in offers
    # Nor a field the ORM will not let anybody write.
    assert "getattr(field, 'readonly', False)" in offers
    # The job of the script is filter vs table, not a flag on the line.
    assert 'role' not in take
    assert 'editable="bottom"' in _PICK_VIEW
    assert "domain=\"[('model', '=', model_name)]\"" in _PICK_VIEW


def test_a_script_can_be_written_to_a_file_and_put_back():
    """The only copy of work done by hand is the one somebody made."""
    assert 'def to_backup' in _TPL
    assert 'def to_backup' in _KIND
    assert 'def backup_payload' in _TPL
    assert 'def restore_backup' in _TPL
    back = _TPL.split('def to_backup')[1].split('\n    @api.model')[0]
    # The kind goes in the file: a key on its own does not say which table.
    assert "'kind_key': src.kind_id.key" in back
    assert "'lines': lines" in back
    assert 'compact(' in back
    assert 'seed_is_stale' not in back
    assert 'starts_as_legend' not in back
    assert "'model_name': src.model_name or ''" not in back
    assert "'provider': line.provider or ''" in back
    # English stays the source. Other languages travel in langs.
    assert 'with_context(lang=False)' in back
    assert 'backup_langs(' in back
    assert "out['langs'] = spoken" in back
    assert "one['langs'] = spoken" in back
    assert "'default_value': line.default_value or ''" in back
    payload = _TPL.split('def backup_payload')[1].split('\n    @api.model')[0]
    assert "'kinds':" in payload
    assert "'what': 'secretary.script.template'" in payload
    assert "'version':" not in payload
    put = _TPL.split('def restore_backup')[1].split('\n    def _put_kind')[0]
    assert 'scripts_from_payload' in put
    assert 'kinds_from_payload' in put
    # One bad line does not throw the rest of the file away.
    assert 'savepoint()' in _TPL
    assert 'secretary_import' in _TPL
    assert 'def _put_lines' in _TPL
    assert 'def _put_langs' in _TPL
    assert 'template.line_ids.unlink()' not in _TPL.split('def _put_lines')[1].split('\n    def ')[0]
    skip = _TPL.split('def _put_script')[1].split('def _put_lines')[0]
    assert "errors" in skip
    assert 'no job' in skip


def test_the_three_buttons_are_the_same_jobs_skills_uses():
    """Restore is the module; Export writes a file; Import reads one."""
    tools = (
        _ROOT / 'common' / 'models' / 'secretary_script_tools.py'
    ).read_text(encoding='utf-8')
    view = (
        _ROOT / 'common' / 'views' / 'secretary_script_tools_views.xml'
    ).read_text(encoding='utf-8')
    for name in ('action_reload', 'action_export', 'action_import'):
        assert 'def %s' % name in tools
        assert 'name="%s"' % name in view
    reload = tools.split('def action_reload')[1].split('\n    def ')[0]
    assert 'reload_from_seed(' in reload
    assert 'replace_existing=self.replace_existing' in reload
    assert 'refresh_from_models' not in reload
    # Same labels as skills. A fourth verb is the thing that hid them.
    assert 'string="Restore"' in view
    assert 'string="Export"' in view
    assert 'string="Import"' in view
    assert 'From the module' not in view
    assert 'string="Backup"' not in view
    # The one that cannot be undone asks first.
    wipe = view.split('name="action_reload"')[1].split('/>')[0]
    assert 'confirm=' in wipe
    assert 'btn-warning' in wipe
    # Written where everything else in the suite writes its reports.
    assert "_inherit = ['pns.operation.report.wizard']" in tools
    assert '_apply_operation_result(' in tools
    assert 'view_secretary_script_tools_result_form' in view
    assert 'view_secretary_script_restore_result_form' in view
    # Admin only, like every other import and export.
    assert 'ensure_ai_admin(self.env)' in tools
    # The wizard checks, then sudo(). The method has to check too: RPC
    # calls it without passing through the button.
    for name in (
        'drop_gone_templates', 'fold_kind_scripts', 'action_reseed',
        'reload_from_seed', 'take_published_lines', 'restore_backup',
    ):
        body = _TPL.split('def %s' % name)[1].split('\n    def ')[0]
        assert 'ensure_ai_admin(self.env)' in body
        if '.sudo()' in body:
            assert body.index('ensure_ai_admin(self.env)') < body.index('.sudo()')
    acl = (
        _ROOT / 'common' / 'security' / 'ir.model.access.csv'
    ).read_text(encoding='utf-8')
    assert 'model_secretary_script_tools_wizard' in acl
    assert 'model_secretary_script_restore_wizard' in acl


def test_tools_open_from_the_list_like_every_other_artefact():
    """Ajustes is not the door. The list is, same as skills."""
    owl1 = (
        _ROOT / 'stacks' / 'owl1' / 'pns_secretary' / 'static' / 'src'
        / 'js' / 'secretary_script_tree_v14.js'
    ).read_text(encoding='utf-8')
    owl2 = (
        _ROOT / 'stacks' / 'owl2' / 'pns_secretary' / 'static' / 'src'
        / 'js' / 'secretary_script_action_buttons.js'
    ).read_text(encoding='utf-8')
    # pns_base draws Tools (pns_base.tools / addTools); the module says where.
    assert "model: 'secretary.script.template'" in owl1
    assert "action: 'pns_secretary.action_secretary_script_tools'" in owl1
    assert 'web.ListRenderer' in owl1
    assert '_onSortColumn' in owl1
    assert "'secretary.script.template.line'" in owl1
    assert "'secretary.script.picker.line'" in owl1
    assert 'addTools("secretary_script_tools"' in owl2
    assert 'secretary.script.template' in owl2
    assert 'pns_secretary.action_secretary_script_tools' in owl2
    assert 'onClickSortColumn' in owl2
    assert 'secretary.script.template.line' in owl2
    assert 'secretary.script.picker.line' in owl2
    assets = (
        _ROOT / 'stacks' / 'owl1' / 'pns_secretary' / 'views' / 'assets.xml'
    ).read_text(encoding='utf-8')
    assert 'secretary_script_tree_v14.js' in assets
    manifest = (
        _ROOT / 'stacks' / 'owl2' / 'pns_secretary' / '__manifest__.py'
    ).read_text(encoding='utf-8')
    assert 'secretary_script_action_buttons.js' in manifest
    settings = ''
    for stack in ('owl1', 'owl2', 'owl3'):
        settings += (
            _ROOT / 'stacks' / stack / 'pns_secretary' / 'views'
            / 'res_config_settings_mcp_agents_views.xml'
        ).read_text(encoding='utf-8')
    assert 'Scripts backup' not in settings
    assert 'action_open_secretary_script_tools' not in settings
    assert 'action_open_secretary_scripts' in settings
    py = (
        _ROOT / 'common' / 'models' / 'res_config_settings.py'
    ).read_text(encoding='utf-8')
    assert 'def action_open_secretary_script_tools' not in py


def test_the_list_says_who_and_which_day_or_it_is_not_offered():
    """A button that opens onto a blank card is not a button."""
    check = _TPL.split('def _check_a_list_says_what_it_filters')[1].split(
        '\n    def ',
    )[0]
    assert 'JOB_LIST_SELECT' in check
    assert 'FROM' in check and 'TO' in check
    listing = _TPL.split('def listing_from_parts')[1].split('\n    def ')[0]
    assert 'if not columns:' in listing
    assert "'filters': extra" in listing
    # And the door asks the list itself, not the create script next door.
    door = (
        _ROOT / 'common' / 'controllers' / 'secretary.py'
    ).read_text(encoding='utf-8')
    assert "spec.get('who_also')" in door
    assert 'field_words()' not in door
