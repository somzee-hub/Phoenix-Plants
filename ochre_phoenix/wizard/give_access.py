from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError

ROLES = [
    ('field_exec', 'Field Executive: own prospects and bookings'),
    ('sales_head', 'Sales Head: every dealer and booking, approves credit'),
    ('helpline', 'Helpline Executive: every farmer enquiry'),
    ('helpline_head', 'Helpline Head'),
    ('accounts', 'Accounts: confirms deposits and advances'),
    ('marketing', 'Marketing: Kisan meetings, reads every lead'),
    ('support', 'Support, view only: reads everything, changes nothing'),
]
ROLE_GROUP = {
    'field_exec': 'ochre_phoenix.group_field_exec',
    'sales_head': 'ochre_phoenix.group_sales_head',
    'helpline': 'ochre_phoenix.group_helpline',
    'helpline_head': 'ochre_phoenix.group_helpline_head',
    'accounts': 'ochre_phoenix.group_accounts',
    'marketing': 'ochre_phoenix.group_marketing',
    'support': 'ochre_phoenix.group_support',
}
CLEAR = list(ROLE_GROUP.values()) + ['ochre_phoenix.group_director', 'sales_team.group_sale_manager',
                                     'sales_team.group_sale_salesman_all_leads', 'sales_team.group_sale_salesman']


class PhoenixGiveAccess(models.TransientModel):
    _name = 'ochre.phoenix.give.access'
    _description = 'Give access'

    mode = fields.Selection([('existing', 'Existing user'), ('new', 'New user')], default='existing', required=True)
    user_id = fields.Many2one('res.users', domain=[('share', '=', False)])
    name = fields.Char()
    login = fields.Char()
    password = fields.Char(string='First password', default='1234')
    role = fields.Selection(ROLES, required=True, default='field_exec')
    district_ids = fields.Many2many('ochre.phoenix.district', string='Districts (field executives)')
    allowed = fields.Boolean(string='Access allowed', default=True)
    preview = fields.Text(compute='_compute_preview')

    @api.depends('role', 'district_ids', 'allowed')
    def _compute_preview(self):
        Partner = self.env['res.partner'].sudo()
        for w in self:
            if not w.allowed:
                w.preview = 'The user is blocked and cannot log in.'
                continue
            text = dict(ROLES)[w.role]
            if w.role == 'field_exec':
                if w.district_ids:
                    dealers = Partner.search_count([('ochre_district_id', 'in', w.district_ids.ids), ('ochre_dealer_state', '=', 'appointed')])
                    text += '\nNew dealer enquiries from %s will go to this person (%s appointed dealers there today).' % (
                        ', '.join(w.district_ids.mapped('name')), dealers)
                else:
                    text += '\nNo district chosen: the person sees only records assigned to them by hand.'
            w.preview = text

    @api.onchange('user_id')
    def _onchange_user(self):
        if self.user_id:
            self.district_ids = self.env['ochre.phoenix.district'].search([('tso_id', '=', self.user_id.id)])
            self.allowed = self.user_id.active

    def action_apply(self):
        self.ensure_one()
        if not self.env.user.has_group('ochre_phoenix.group_director'):
            raise AccessError('Only a Director can give access.')
        Users = self.env['res.users'].sudo().with_context(active_test=False)
        if self.mode == 'new':
            if not self.name or not self.login:
                raise UserError('Enter the name and login.')
            if Users.search_count([('login', '=', self.login)]):
                raise UserError('Login %s is already taken.' % self.login)
            user = Users.create({'name': self.name, 'login': self.login, 'password': self.password or '1234',
                                 'email': '%s@example.com' % self.login, 'notification_type': 'inbox'})
        else:
            user = self.user_id.sudo()
            if not user:
                raise UserError('Choose a user.')
        if user.login in ('ochre', '__system__') or user.id in (self.env.ref('base.user_admin').id, self.env.ref('base.user_root').id) \
                or user.has_group('ochre_phoenix.group_director'):
            raise UserError('Directors and the Ochre admin cannot be changed from this screen.')
        cmds = [(3, self.env.ref(x).id) for x in CLEAR]
        cmds.append((4, self.env.ref(ROLE_GROUP[self.role]).id))
        user.write({'group_ids': cmds})
        Districts = self.env['ochre.phoenix.district'].sudo()
        Districts.search([('tso_id', '=', user.id), ('id', 'not in', self.district_ids.ids)]).write({'tso_id': False})
        if self.role == 'field_exec' and self.district_ids:
            self.district_ids.sudo().write({'tso_id': user.id})
        if user.active != self.allowed:
            user.write({'active': self.allowed})
        return {'type': 'ir.actions.client', 'tag': 'display_notification',
                'params': {'message': '%s now has: %s' % (user.name, dict(ROLES)[self.role].split(':')[0]),
                           'type': 'success', 'next': {'type': 'ir.actions.act_window_close'}}}
