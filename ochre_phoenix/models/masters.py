from odoo import api, fields, models


class PhoenixDistrict(models.Model):
    _name = 'ochre.phoenix.district'
    _description = 'Sales district'
    _order = 'zone, name'

    name = fields.Char(required=True)
    state_id = fields.Many2one('res.country.state', string='State')
    zone = fields.Char(help='Sales zone, e.g. Haryana North')
    tso_id = fields.Many2one('res.users', string='Field executive', help='New dealer enquiries from this district go to this person.')
    active = fields.Boolean(default=True)
    dealer_count = fields.Integer(compute='_compute_dealer_count', string='Appointed dealers')

    _name_uniq = models.Constraint('UNIQUE(name)', 'District names must be unique.')

    def _compute_dealer_count(self):
        Partner = self.env['res.partner'].sudo()
        for rec in self:
            rec.dealer_count = Partner.search_count([('ochre_district_id', '=', rec.id), ('ochre_dealer_state', '=', 'appointed')])


class PhoenixCrop(models.Model):
    _name = 'ochre.phoenix.crop'
    _description = 'Crop'
    _order = 'name'

    name = fields.Char(required=True)
    season = fields.Selection([('kharif', 'Kharif'), ('rabi', 'Rabi'), ('zaid', 'Zaid'), ('all', 'All year')], default='all')


class PhoenixSeason(models.Model):
    _name = 'ochre.phoenix.season'
    _description = 'Selling season'
    _order = 'date_start desc'

    name = fields.Char(required=True)
    date_start = fields.Date(required=True)
    date_end = fields.Date(required=True)
    target_amount = fields.Monetary(string='Booking target', currency_field='currency_id')
    currency_id = fields.Many2one('res.currency', default=lambda s: s.env.company.currency_id)
    active = fields.Boolean(default=True)
    booked_amount = fields.Monetary(compute='_compute_booked', currency_field='currency_id', string='Booked')
    booked_pct = fields.Float(compute='_compute_booked', string='Booked %')

    def _compute_booked(self):
        Lead = self.env['crm.lead'].sudo()
        for rec in self:
            leads = Lead.search([('ochre_season_id', '=', rec.id), ('won_status', '=', 'won')])
            rec.booked_amount = sum(leads.mapped('ochre_booking_total'))
            rec.booked_pct = rec.target_amount and rec.booked_amount * 100.0 / rec.target_amount or 0.0


class PhoenixMeeting(models.Model):
    _name = 'ochre.phoenix.meeting'
    _description = 'Kisan meeting or field event'
    _inherit = ['mail.thread']
    _order = 'date desc'

    name = fields.Char(required=True, tracking=True)
    date = fields.Date(required=True, default=fields.Date.context_today)
    meeting_type = fields.Selection([
        ('kisan_meeting', 'Kisan meeting'),
        ('demo_day', 'Demo plot field day'),
        ('dealer_meet', 'Dealer meet'),
        ('mela', 'Kisan mela stall'),
    ], default='kisan_meeting', required=True, string='Type')
    district_id = fields.Many2one('ochre.phoenix.district', required=True)
    village = fields.Char()
    user_id = fields.Many2one('res.users', string='Organised by', default=lambda s: s.env.user)
    farmers_attended = fields.Integer()
    cost = fields.Monetary(currency_field='currency_id', tracking=True)
    currency_id = fields.Many2one('res.currency', default=lambda s: s.env.company.currency_id)
    lead_ids = fields.One2many('crm.lead', 'ochre_meeting_id', string='Enquiries')
    lead_count = fields.Integer(compute='_compute_stats', string='Enquiries captured')
    won_count = fields.Integer(compute='_compute_stats', string='Converted')
    cost_per_lead = fields.Monetary(compute='_compute_stats', currency_field='currency_id')
    notes = fields.Text()

    def _compute_stats(self):
        Lead = self.env['crm.lead'].sudo().with_context(active_test=False)
        for rec in self:
            leads = Lead.search([('ochre_meeting_id', '=', rec.id)])
            rec.lead_count = len(leads)
            rec.won_count = len(leads.filtered(lambda l: l.won_status == 'won'))
            rec.cost_per_lead = rec.lead_count and rec.cost / rec.lead_count or 0.0

    def action_open_leads(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window', 'name': self.name, 'res_model': 'crm.lead',
            'view_mode': 'list,form', 'domain': [('ochre_meeting_id', '=', self.id)],
            'context': {'active_test': False},
        }


class PhoenixVisit(models.Model):
    _name = 'ochre.phoenix.visit'
    _description = 'Field visit'
    _order = 'date desc, id desc'

    lead_id = fields.Many2one('crm.lead', required=True, ondelete='cascade', index=True)
    date = fields.Date(required=True, default=fields.Date.context_today)
    user_id = fields.Many2one('res.users', string='Visited by', default=lambda s: s.env.user, required=True)
    visit_type = fields.Selection([
        ('shop', 'Shop visit'),
        ('farmer', 'Farmer meeting'),
        ('demo_plot', 'Demo plot'),
        ('followup', 'Payment or booking follow-up'),
    ], default='shop', required=True, string='Type')
    notes = fields.Char(string='What happened')
    next_date = fields.Date(string='Next visit')
    district_id = fields.Many2one(related='lead_id.ochre_district_id', store=True, string='District')


class PhoenixBookingLine(models.Model):
    _name = 'ochre.phoenix.booking.line'
    _description = 'Season booking line'
    _order = 'lead_id, sequence, id'

    sequence = fields.Integer(default=10)
    lead_id = fields.Many2one('crm.lead', required=True, ondelete='cascade', index=True)
    product_id = fields.Many2one('product.product', required=True, domain=[('sale_ok', '=', True)])
    pack = fields.Char(related='product_id.ochre_pack', string='Pack')
    quantity = fields.Float(string='Packs', default=1.0)
    price_unit = fields.Float(string='Rate per pack')
    discount = fields.Float(related='lead_id.ochre_discount_pct', string='Scheme %')
    amount = fields.Float(compute='_compute_amount', store=True, string='Amount')

    @api.depends('quantity', 'price_unit', 'lead_id.ochre_discount_pct')
    def _compute_amount(self):
        for line in self:
            line.amount = line.quantity * line.price_unit * (1 - (line.lead_id.ochre_discount_pct or 0.0) / 100.0)

    @api.onchange('product_id')
    def _onchange_product(self):
        if self.product_id:
            self.price_unit = self.product_id.lst_price


class PhoenixOverride(models.Model):
    _name = 'ochre.phoenix.override'
    _description = 'Director override of a stage gate'
    _order = 'id desc'

    lead_id = fields.Many2one('crm.lead', required=True, ondelete='cascade', index=True)
    stage_id = fields.Many2one('crm.stage', required=True)
    reason = fields.Text(required=True)
    user_id = fields.Many2one('res.users', default=lambda s: s.env.user)
    date = fields.Datetime(default=fields.Datetime.now)


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    ochre_pack = fields.Char(string='Pack size')
    ochre_line = fields.Selection([
        ('primary', 'Primary fertilizer'),
        ('wsf', 'Water soluble fertilizer'),
        ('micro', 'Micro nutrient'),
        ('advance', 'Advance fertilizer'),
    ], string='Product line')
