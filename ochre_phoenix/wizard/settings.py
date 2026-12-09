from odoo import api, fields, models
from odoo.exceptions import AccessError

PARAMS = {
    'credit_head_limit': 500000,
    'deposit_distributor': 100000,
    'deposit_retailer': 25000,
    'discount_floor': 5,
    'booking_advance_pct': 10,
    'helpline_sla_hours': 24,
    'licence_warn_days': 30,
    'visit_stale_days': 30,
}


class PhoenixSettingsWizard(models.TransientModel):
    _name = 'ochre.phoenix.settings.wizard'
    _description = 'Agri Sales CRM settings'

    credit_head_limit = fields.Float(string='Sales Head can approve credit up to (₹)')
    deposit_distributor = fields.Float(string='Security deposit, distributor (₹)')
    deposit_retailer = fields.Float(string='Security deposit, retailer or FPO (₹)')
    discount_floor = fields.Float(string='Scheme discount without approval, up to (%)')
    booking_advance_pct = fields.Float(string='Booking advance (% of booking value)')
    helpline_sla_hours = fields.Float(string='Call back a farmer within (hours)')
    licence_warn_days = fields.Float(string='Warn before dealer licence lapses (days)')
    visit_stale_days = fields.Float(string='Flag prospects not visited for (days)')

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        ICP = self.env['ir.config_parameter'].sudo()
        for key, default in PARAMS.items():
            try:
                res[key] = float(ICP.get_str('ochre_phoenix.%s' % key, '') or default)
            except ValueError:
                res[key] = default
        return res

    def action_save(self):
        if not self.env.user.has_group('ochre_phoenix.group_director'):
            raise AccessError('Only a Director can change these settings.')
        ICP = self.env['ir.config_parameter'].sudo()
        for key in PARAMS:
            value = self[key]
            ICP.set_str('ochre_phoenix.%s' % key, ('%g' % value))
        return {'type': 'ir.actions.client', 'tag': 'display_notification',
                'params': {'message': 'Settings saved.', 'type': 'success', 'next': {'type': 'ir.actions.act_window_close'}}}
