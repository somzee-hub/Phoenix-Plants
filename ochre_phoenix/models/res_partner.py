from odoo import fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    ochre_dealer_state = fields.Selection([('appointed', 'Appointed'), ('suspended', 'Suspended')], string='Dealer status', index=True, tracking=True)
    ochre_dealer_type = fields.Selection([('distributor', 'Distributor'), ('retailer', 'Retailer')], string='Dealer type')
    ochre_district_id = fields.Many2one('ochre.phoenix.district', string='Sales district', index=True)
    ochre_fert_licence_no = fields.Char(string='Fertilizer licence no.')
    ochre_fert_licence_valid = fields.Date(string='Fertilizer licence valid till', tracking=True)
    ochre_currency_id = fields.Many2one('res.currency', compute='_compute_ochre_currency')
    ochre_credit_limit = fields.Monetary(string='Credit limit', currency_field='ochre_currency_id')
    ochre_credit_days = fields.Integer(string='Credit days')
    ochre_appointed_on = fields.Date(string='Appointed on')
    ochre_tso_id = fields.Many2one('res.users', string='Field executive')
    ochre_licence_state = fields.Selection([('valid', 'Valid'), ('expiring', 'Expiring soon'), ('expired', 'Expired')],
                                           compute='_compute_licence_state', string='Licence')
    ochre_booking_ids = fields.One2many('crm.lead', 'partner_id', string='Bookings', domain=[('ochre_kind', '=', 'booking')])

    def _compute_ochre_currency(self):
        for p in self:
            p.ochre_currency_id = self.env.company.currency_id

    def _compute_licence_state(self):
        from .crm_lead import phoenix_param
        from datetime import timedelta
        today = fields.Date.context_today(self)
        warn = int(phoenix_param(self.env, 'licence_warn_days', 30))
        for p in self:
            d = p.ochre_fert_licence_valid
            if not p.ochre_dealer_state or not d:
                p.ochre_licence_state = False
            elif d < today:
                p.ochre_licence_state = 'expired'
            elif d <= today + timedelta(days=warn):
                p.ochre_licence_state = 'expiring'
            else:
                p.ochre_licence_state = 'valid'


class ResUsers(models.Model):
    _inherit = 'res.users'

    ochre_role = fields.Char(compute='_compute_ochre_role', string='Agri CRM role')

    def _compute_ochre_role(self):
        order = [('group_director', 'Director'), ('group_sales_head', 'Sales Head'), ('group_field_exec', 'Field Executive'),
                 ('group_helpline_head', 'Helpline Head'), ('group_helpline', 'Helpline Executive'),
                 ('group_accounts', 'Accounts'), ('group_marketing', 'Marketing'), ('group_support', 'Support, view only')]
        for user in self:
            role = ''
            for xid, label in order:
                if user.sudo().has_group('ochre_phoenix.%s' % xid):
                    role = label
                    break
            if user.sudo().has_group('base.group_system'):
                role = 'Odoo administrator'
            user.ochre_role = role

    def action_ochre_change_access(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window', 'res_model': 'ochre.phoenix.give.access', 'view_mode': 'form',
            'target': 'new', 'name': 'Give Access',
            'context': {'default_mode': 'existing', 'default_user_id': self.id},
        }
