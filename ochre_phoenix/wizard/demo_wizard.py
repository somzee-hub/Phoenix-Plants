from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError

from .. import demo_loader


class PhoenixDemoWizard(models.TransientModel):
    _name = 'ochre.phoenix.demo.wizard'
    _description = 'Demo data'

    demo_loaded = fields.Boolean(compute='_compute_status')
    record_count = fields.Integer(compute='_compute_status')
    waiting = fields.Html(compute='_compute_status', sanitize=False)

    def _compute_status(self):
        loaded = demo_loader.is_loaded(self.env)
        count = self.env['ochre.phoenix.demo.record'].sudo().search_count([])
        html = demo_loader.waiting_html(self.env) if loaded else ''
        for w in self:
            w.demo_loaded = loaded
            w.record_count = count
            w.waiting = html

    def _check(self):
        if not (self.env.user.has_group('ochre_phoenix.group_director') or self.env.user.has_group('base.group_system')):
            raise AccessError('Only a Director can load or remove demo data.')

    def action_load(self):
        self._check()
        if demo_loader.is_loaded(self.env):
            raise UserError('Demo data is already loaded. Use Reload.')
        if self.env['crm.lead'].sudo().with_context(active_test=False).search_count([('ochre_kind', '!=', False)]):
            raise UserError('This database already has dealer, booking or helpline records. Demo data loads only on a clean database.')
        from ..hooks import setup_all
        setup_all(self.env)
        demo_loader.load(self.env)
        return self._reopen()

    def action_reload(self):
        self._check()
        demo_loader.unload(self.env)
        from ..hooks import setup_all
        setup_all(self.env)
        demo_loader.load(self.env)
        return self._reopen()

    def action_unload(self):
        self._check()
        demo_loader.unload(self.env)
        return self._reopen()

    def _reopen(self):
        return {'type': 'ir.actions.act_window', 'res_model': self._name, 'view_mode': 'form', 'target': 'current',
                'name': 'Demo Data', 'res_id': self.create({}).id}
