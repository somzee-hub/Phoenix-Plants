from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError

PARTY_TYPES = [
    ('distributor', 'Distributor'),
    ('retailer', 'Retailer'),
    ('fpo', 'FPO or cooperative'),
    ('institution', 'Institution or large grower'),
    ('farmer', 'Farmer'),
]

CHANNELS = [
    ('toll_free', 'Toll-free helpline'),
    ('whatsapp', 'WhatsApp'),
    ('youtube', 'Kisan Dharohar bulletin (YouTube)'),
    ('instagram', 'Instagram'),
    ('website', 'Website'),
    ('kisan_meeting', 'Kisan meeting'),
    ('field_visit', 'Field visit'),
    ('dealer_referral', 'Dealer referral'),
]


def phoenix_param(env, key, default=0.0):
    value = env['ir.config_parameter'].sudo().get_str('ochre_phoenix.%s' % key, '')
    try:
        return float(value) if value not in ('', False, None) else float(default)
    except (TypeError, ValueError):
        return float(default)


def lakh(amount):
    amount = amount or 0.0
    if abs(amount) >= 1e7:
        return '₹%.2f Cr' % (amount / 1e7)
    if abs(amount) >= 1e5:
        return '₹%.2f L' % (amount / 1e5)
    return '₹{:,.0f}'.format(amount)


class CrmLead(models.Model):
    _inherit = 'crm.lead'

    ochre_kind = fields.Selection(related='team_id.ochre_kind', store=True, string='Pipeline type')
    ochre_party_type = fields.Selection(PARTY_TYPES, string='Party type')
    ochre_district_id = fields.Many2one('ochre.phoenix.district', string='District', index=True)
    ochre_tehsil = fields.Char(string='Tehsil or village')
    ochre_channel = fields.Selection(CHANNELS, string='Came through')
    ochre_meeting_id = fields.Many2one('ochre.phoenix.meeting', string='Kisan meeting', index=True)

    # Dealer appointment
    ochre_fert_licence_no = fields.Char(string='Fertilizer licence no.')
    ochre_fert_licence_valid = fields.Date(string='Fertilizer licence valid till')
    ochre_pest_licence_no = fields.Char(string='Insecticide licence no.')
    ochre_pest_licence_valid = fields.Date(string='Insecticide licence valid till')
    ochre_gstin = fields.Char(string='GSTIN')
    ochre_pan = fields.Char(string='PAN')
    ochre_shop_photo = fields.Image(string='Shop photo', max_width=1024, max_height=1024)
    ochre_annual_potential = fields.Monetary(string='Annual potential', currency_field='company_currency')
    ochre_credit_requested = fields.Monetary(string='Credit limit asked', currency_field='company_currency')
    ochre_credit_days = fields.Integer(string='Credit days', default=30)
    ochre_credit_state = fields.Selection([
        ('draft', 'Not requested'), ('requested', 'Waiting approval'),
        ('approved', 'Approved'), ('rejected', 'Rejected'),
    ], default='draft', string='Credit approval', tracking=True, copy=False)
    ochre_credit_requested_by = fields.Many2one('res.users', copy=False, string='Credit requested by')
    ochre_credit_approved_by = fields.Many2one('res.users', copy=False, string='Credit approved by')
    ochre_credit_approved_on = fields.Date(copy=False)
    ochre_deposit_required = fields.Monetary(compute='_compute_deposit_required', currency_field='company_currency', string='Security deposit due')
    ochre_deposit_received = fields.Monetary(string='Deposit received', currency_field='company_currency', copy=False)
    ochre_deposit_utr = fields.Char(string='Deposit UTR', copy=False)
    ochre_deposit_confirmed_by = fields.Many2one('res.users', string='Deposit confirmed by', copy=False, tracking=True)
    ochre_deposit_confirmed_on = fields.Date(copy=False)

    # Season booking
    ochre_season_id = fields.Many2one('ochre.phoenix.season', string='Season', index=True)
    ochre_booking_line_ids = fields.One2many('ochre.phoenix.booking.line', 'lead_id', string='Booking lines')
    ochre_booking_total = fields.Monetary(compute='_compute_booking_total', store=True, currency_field='company_currency', string='Booking value')
    ochre_booking_packs = fields.Float(compute='_compute_booking_total', store=True, string='Packs booked')
    ochre_discount_pct = fields.Float(string='Scheme discount %', tracking=True)
    ochre_discount_approved_pct = fields.Float(string='Discount approved up to %', copy=False, tracking=True)
    ochre_discount_approved_by = fields.Many2one('res.users', copy=False)
    ochre_discount_state = fields.Selection([('ok', 'Within limit'), ('needed', 'Needs Director approval'), ('approved', 'Approved')],
                                            compute='_compute_discount_state', string='Discount check')
    ochre_advance_required = fields.Monetary(compute='_compute_advance_required', currency_field='company_currency', string='Advance due')
    ochre_advance_received = fields.Monetary(string='Advance received', currency_field='company_currency', copy=False)
    ochre_advance_utr = fields.Char(string='Advance UTR', copy=False)
    ochre_advance_confirmed_by = fields.Many2one('res.users', string='Advance confirmed by', copy=False, tracking=True)
    ochre_advance_confirmed_on = fields.Date(copy=False)
    ochre_dealer_licence_valid = fields.Date(related='partner_id.ochre_fert_licence_valid', string='Dealer licence valid till')
    ochre_dealer_state = fields.Selection(related='partner_id.ochre_dealer_state', string='Dealer status')

    # Kisan helpline
    ochre_crop_ids = fields.Many2many('ochre.phoenix.crop', string='Crops')
    ochre_acreage = fields.Float(string='Acres')
    ochre_problem = fields.Text(string='What the farmer asked')
    ochre_advice = fields.Text(string='Advice given')
    ochre_received_at = fields.Datetime(string='Enquiry received', default=fields.Datetime.now, copy=False)
    ochre_response_due = fields.Datetime(compute='_compute_sla', string='Call back by')
    ochre_first_response_at = fields.Datetime(string='First call back', copy=False)
    ochre_call_attempts = fields.Integer(copy=False)
    ochre_call_outcome = fields.Selection([('reached', 'Reached'), ('not_reachable', 'Not reachable')], copy=False, string='Last call')
    ochre_sla_state = fields.Selection([('open', 'Within time'), ('breached', 'Past call-back time'), ('met', 'Called in time'), ('late', 'Called late')],
                                       compute='_compute_sla', search='_search_sla_state', string='Call-back')
    ochre_dealer_partner_id = fields.Many2one('res.partner', string='Referred to dealer', domain=[('ochre_dealer_state', '=', 'appointed')])

    # Field activity and control
    ochre_visit_ids = fields.One2many('ochre.phoenix.visit', 'lead_id', string='Visits')
    ochre_visit_count = fields.Integer(compute='_compute_visit_count', string='Visits logged')
    ochre_last_visit = fields.Date(compute='_compute_visits', store=True, string='Last visit')
    ochre_override_ids = fields.One2many('ochre.phoenix.override', 'lead_id', string='Gate overrides')
    ochre_override_count = fields.Integer(compute='_compute_override_count')
    ochre_blocker = fields.Char(compute='_compute_blocker', string='What is stopping it')
    ochre_next_stage_id = fields.Many2one('crm.stage', compute='_compute_blocker', string='Next stage')
    ochre_blocker_title = fields.Char(compute='_compute_blocker')
    ochre_days_in_stage = fields.Integer(compute='_compute_days_in_stage', string='Days in stage')

    # ------------------------------------------------------------------ computes
    @api.depends('ochre_party_type')
    def _compute_deposit_required(self):
        for lead in self:
            if lead.ochre_party_type == 'distributor':
                lead.ochre_deposit_required = phoenix_param(self.env, 'deposit_distributor', 100000)
            elif lead.ochre_party_type in ('retailer', 'fpo'):
                lead.ochre_deposit_required = phoenix_param(self.env, 'deposit_retailer', 25000)
            else:
                lead.ochre_deposit_required = 0.0

    @api.depends('ochre_booking_line_ids.amount', 'ochre_booking_line_ids.quantity')
    def _compute_booking_total(self):
        for lead in self:
            lead.ochre_booking_total = sum(lead.ochre_booking_line_ids.mapped('amount'))
            lead.ochre_booking_packs = sum(lead.ochre_booking_line_ids.mapped('quantity'))

    @api.depends('ochre_discount_pct', 'ochre_discount_approved_pct')
    def _compute_discount_state(self):
        floor = phoenix_param(self.env, 'discount_floor', 5)
        for lead in self:
            if (lead.ochre_discount_pct or 0.0) <= floor + 1e-6:
                lead.ochre_discount_state = 'ok'
            elif lead.ochre_discount_approved_pct >= lead.ochre_discount_pct - 1e-6:
                lead.ochre_discount_state = 'approved'
            else:
                lead.ochre_discount_state = 'needed'

    @api.depends('ochre_booking_total')
    def _compute_advance_required(self):
        pct = phoenix_param(self.env, 'booking_advance_pct', 10)
        for lead in self:
            lead.ochre_advance_required = round(lead.ochre_booking_total * pct / 100.0)

    def _compute_sla(self):
        hours = phoenix_param(self.env, 'helpline_sla_hours', 24)
        now = fields.Datetime.now()
        for lead in self:
            due = lead.ochre_received_at and lead.ochre_received_at + timedelta(hours=hours) or False
            lead.ochre_response_due = due
            if lead.ochre_kind != 'farmer' or not due:
                lead.ochre_sla_state = False
            elif lead.ochre_first_response_at:
                lead.ochre_sla_state = 'met' if lead.ochre_first_response_at <= due else 'late'
            elif lead.won_status == 'lost' or not lead.active:
                lead.ochre_sla_state = False
            else:
                lead.ochre_sla_state = 'breached' if now > due else 'open'

    def _search_sla_state(self, operator, value):
        if operator not in ('=', 'in'):
            return []
        values = [value] if operator == '=' else list(value)
        hours = phoenix_param(self.env, 'helpline_sla_hours', 24)
        limit = fields.Datetime.now() - timedelta(hours=hours)
        domains = []
        if 'breached' in values:
            domains.append(['&', '&', ('ochre_kind', '=', 'farmer'), ('ochre_first_response_at', '=', False), ('ochre_received_at', '<', limit)])
        if 'open' in values:
            domains.append(['&', '&', ('ochre_kind', '=', 'farmer'), ('ochre_first_response_at', '=', False), ('ochre_received_at', '>=', limit)])
        if not domains:
            return [('id', '=', 0)]
        result = domains[0]
        for d in domains[1:]:
            result = ['|'] + result + d
        return result

    def _compute_visit_count(self):
        for lead in self:
            lead.ochre_visit_count = len(lead.ochre_visit_ids)

    @api.depends('ochre_visit_ids.date')
    def _compute_visits(self):
        for lead in self:
            dates = lead.ochre_visit_ids.mapped('date')
            lead.ochre_last_visit = max(dates) if dates else False

    def _compute_override_count(self):
        for lead in self:
            lead.ochre_override_count = len(lead.ochre_override_ids)

    def _compute_days_in_stage(self):
        now = fields.Datetime.now()
        for lead in self:
            start = lead.date_last_stage_update or lead.create_date or now
            lead.ochre_days_in_stage = max((now - start).days, 0)

    def _compute_blocker(self):
        for lead in self:
            lead.ochre_blocker = False
            lead.ochre_next_stage_id = False
            lead.ochre_blocker_title = False
            if not lead.ochre_kind or lead.won_status != 'pending' or not lead.active:
                continue
            nxt = lead._ochre_next_stage()
            lead.ochre_next_stage_id = nxt
            if nxt:
                issues = lead._ochre_open_issues(nxt)
                lead.ochre_blocker = '; '.join(i[0] for i in issues) or False
                lead.ochre_blocker_title = 'Before %s:' % nxt.name

    # ------------------------------------------------------------------ helpers
    def _ochre_team_stages(self):
        self.ensure_one()
        return self.env['crm.stage'].sudo().search([('team_ids', 'in', self.team_id.id)], order='sequence, id')

    def _ochre_next_stage(self):
        self.ensure_one()
        stages = self._ochre_team_stages()
        if self.stage_id not in stages:
            return stages[:1]
        idx = list(stages).index(self.stage_id)
        return stages[idx + 1] if idx + 1 < len(stages) else self.env['crm.stage']

    def _ochre_is_director(self, user=None):
        user = user or self.env.user
        return user._is_superuser() or user.has_group('ochre_phoenix.group_director') or user.has_group('base.group_system')

    def _ochre_gate_issues(self, stage):
        """Return a list of (text, overridable) for the gate of ``stage``."""
        self.ensure_one()
        issues = []
        gate = stage.ochre_gate
        today = fields.Date.context_today(self)
        if not gate:
            return issues
        if gate == 'visit':
            if not self.ochre_visit_ids:
                issues.append(('No shop visit logged', True))
        elif gate == 'kyc':
            if not self.ochre_fert_licence_no or not self.ochre_fert_licence_valid:
                issues.append(('Fertilizer licence number and validity not entered', False))
            elif self.ochre_fert_licence_valid < today:
                issues.append(('Fertilizer licence expired on %s, no override' % self.ochre_fert_licence_valid.strftime('%d %b %Y'), False))
            if not self.ochre_gstin or len(self.ochre_gstin.strip()) != 15:
                issues.append(('GSTIN missing or not 15 characters', True))
            if not self.ochre_pan:
                issues.append(('PAN missing', True))
            if not self.ochre_district_id:
                issues.append(('District not set', False))
            if not self.ochre_shop_photo:
                issues.append(('Shop photo not attached', True))
        elif gate == 'credit':
            if not self.ochre_credit_requested:
                issues.append(('Credit limit not asked', True))
            elif self.ochre_credit_state != 'approved':
                issues.append(('Credit limit of %s not approved' % lakh(self.ochre_credit_requested), True))
        elif gate == 'appoint':
            if self.ochre_fert_licence_valid and self.ochre_fert_licence_valid < today:
                issues.append(('Fertilizer licence expired on %s, no override' % self.ochre_fert_licence_valid.strftime('%d %b %Y'), False))
            if self.ochre_deposit_required and (not self.ochre_deposit_confirmed_by or self.ochre_deposit_received < self.ochre_deposit_required):
                issues.append(('Security deposit of %s not confirmed by Accounts' % lakh(self.ochre_deposit_required), True))
            if self.ochre_party_type == 'distributor' and self.ochre_district_id:
                other = self.env['res.partner'].sudo().search([
                    ('ochre_district_id', '=', self.ochre_district_id.id), ('ochre_dealer_state', '=', 'appointed'),
                    ('ochre_dealer_type', '=', 'distributor'), ('id', '!=', self.partner_id.id or 0)], limit=1)
                if other:
                    issues.append(('%s is already our distributor in %s' % (other.name, self.ochre_district_id.name), True))
        elif gate == 'requirement':
            if not self.ochre_season_id:
                issues.append(('Season not set', False))
            if not self.ochre_booking_line_ids:
                issues.append(('No products and quantities entered', False))
        elif gate == 'offer':
            if self.ochre_discount_state == 'needed':
                issues.append(('Scheme discount %.1f%% is above the %.1f%% limit and needs Director approval'
                               % (self.ochre_discount_pct, phoenix_param(self.env, 'discount_floor', 5)), False))
        elif gate == 'book':
            partner = self.partner_id
            if not partner or partner.ochre_dealer_state != 'appointed':
                issues.append(('Party is not an appointed dealer', False))
            elif not partner.ochre_fert_licence_valid or partner.ochre_fert_licence_valid < today:
                issues.append(('Dealer fertilizer licence expired on %s, no override'
                               % (partner.ochre_fert_licence_valid and partner.ochre_fert_licence_valid.strftime('%d %b %Y') or 'unknown'), False))
            if self.ochre_discount_state == 'needed':
                issues.append(('Scheme discount not approved', False))
            if self.ochre_advance_required and (not self.ochre_advance_confirmed_by or self.ochre_advance_received < self.ochre_advance_required):
                issues.append(('Booking advance of %s not confirmed by Accounts' % lakh(self.ochre_advance_required), True))
        elif gate == 'callback':
            if self.ochre_call_outcome != 'reached':
                issues.append(('Farmer not reached on call yet', False))
        elif gate == 'advice':
            if not self.ochre_crop_ids:
                issues.append(('Crop not recorded', False))
            if not self.ochre_advice:
                issues.append(('Advice not recorded', False))
        elif gate == 'link':
            dealer = self.ochre_dealer_partner_id
            if not dealer:
                issues.append(('No dealer chosen', False))
            elif dealer.ochre_dealer_state != 'appointed':
                issues.append(('%s is not an appointed dealer' % dealer.name, False))
            elif self.ochre_district_id and dealer.ochre_district_id != self.ochre_district_id:
                issues.append(('%s is outside the farmer\'s district (%s)' % (dealer.name, self.ochre_district_id.name), True))
        return issues

    def _ochre_open_issues(self, stage):
        """Issues still blocking ``stage`` after any Director override on it."""
        self.ensure_one()
        issues = self._ochre_gate_issues(stage)
        if self.ochre_override_ids.filtered(lambda o: o.stage_id == stage):
            issues = [i for i in issues if not i[1]]
        return issues

    def _ochre_check_move(self, target):
        self.ensure_one()
        stages = self._ochre_team_stages()
        if target not in stages or self.stage_id not in stages:
            return
        cur_idx, tgt_idx = list(stages).index(self.stage_id), list(stages).index(target)
        if tgt_idx <= cur_idx:
            return
        user = self.env.user
        for stage in stages[cur_idx + 1:tgt_idx + 1]:
            if stage.ochre_group_ids and not self._ochre_is_director(user) and not (stage.ochre_group_ids & user.all_group_ids):
                raise AccessError('%s cannot move "%s" into %s. That step belongs to: %s.' % (
                    user.name, self.name, stage.name, ', '.join(stage.ochre_group_ids.mapped('name'))))
            issues = self._ochre_open_issues(stage)
            if issues:
                lines = '\n'.join('- %s' % i[0] for i in issues)
                hint = ''
                if any(i[1] for i in issues) and not all(i[1] for i in issues):
                    hint = '\n\nA Director can override only some of these points.'
                elif all(i[1] for i in issues):
                    hint = '\n\nA Director can override these with a written reason.'
                raise UserError('"%s" cannot move to %s yet:\n%s%s' % (self.name, stage.name, lines, hint))

    # ------------------------------------------------------------------ ORM
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('ochre_district_id') and not vals.get('user_id') and vals.get('team_id'):
                team = self.env['crm.team'].browse(vals['team_id'])
                if team.ochre_kind in ('dealer', 'booking'):
                    district = self.env['ochre.phoenix.district'].browse(vals['ochre_district_id'])
                    if district.tso_id:
                        vals['user_id'] = district.tso_id.id
        leads = super().create(vals_list)
        leads.filtered(lambda l: l.ochre_kind == 'booking')._ochre_sync_revenue()
        return leads

    def write(self, vals):
        if 'stage_id' in vals and not self.env.context.get('ochre_skip_gate'):
            target = self.env['crm.stage'].browse(vals['stage_id'])
            for lead in self.filtered('ochre_kind'):
                if lead.stage_id != target:
                    lead._ochre_check_move(target)
        newly_won = self.env['crm.lead']
        if 'stage_id' in vals:
            target = self.env['crm.stage'].browse(vals['stage_id'])
            if target.is_won:
                newly_won = self.filtered(lambda l: l.ochre_kind and l.won_status != 'won')
        res = super().write(vals)
        if 'ochre_booking_line_ids' in vals or 'ochre_discount_pct' in vals:
            self.filtered(lambda l: l.ochre_kind == 'booking')._ochre_sync_revenue()
        for lead in newly_won:
            lead._ochre_on_won()
        return res

    def _ochre_sync_revenue(self):
        for lead in self:
            if lead.ochre_kind == 'booking' and lead.expected_revenue != lead.ochre_booking_total:
                super(CrmLead, lead).write({'expected_revenue': lead.ochre_booking_total})

    def _ochre_on_won(self):
        self.ensure_one()
        if self.ochre_kind == 'dealer':
            partner = self.partner_id
            vals = {
                'ochre_dealer_state': 'appointed',
                'ochre_dealer_type': 'distributor' if self.ochre_party_type == 'distributor' else 'retailer',
                'ochre_district_id': self.ochre_district_id.id,
                'ochre_fert_licence_no': self.ochre_fert_licence_no,
                'ochre_fert_licence_valid': self.ochre_fert_licence_valid,
                'ochre_credit_limit': self.ochre_credit_state == 'approved' and self.ochre_credit_requested or 0.0,
                'ochre_credit_days': self.ochre_credit_days,
                'ochre_appointed_on': fields.Date.context_today(self),
                'ochre_tso_id': self.user_id.id,
                'vat': self.ochre_gstin or False,
            }
            if not partner:
                partner = self.env['res.partner'].sudo().create({
                    'name': self.partner_name or self.name,
                    'is_company': True,
                    'email': self.email_from, 'phone': self.phone,
                    'city': self.city, 'state_id': self.state_id.id,
                    'country_id': self.country_id.id or self.env.ref('base.in').id,
                })
                super(CrmLead, self).write({'partner_id': partner.id})
            partner.sudo().write(vals)
            partner.message_post(body='Appointed as %s from %s.' % (dict(PARTY_TYPES).get(self.ochre_party_type, 'dealer'), self.name))
        elif self.ochre_kind == 'farmer' and self.ochre_dealer_partner_id:
            tso = self.ochre_dealer_partner_id.ochre_tso_id or self.ochre_district_id.tso_id
            if tso:
                self.sudo().activity_schedule(
                    'mail.mail_activity_data_todo', user_id=tso.id,
                    date_deadline=fields.Date.context_today(self) + timedelta(days=3),
                    summary='Farmer referred to %s' % self.ochre_dealer_partner_id.name,
                    note='Check that %s bought from %s.' % (self.contact_name or self.name, self.ochre_dealer_partner_id.name))

    # ------------------------------------------------------------------ buttons
    def action_ochre_next_stage(self):
        for lead in self:
            nxt = lead._ochre_next_stage()
            if not nxt:
                raise UserError('"%s" is already at the last stage.' % lead.name)
            if nxt.is_won:
                lead.action_set_won()
            else:
                lead.stage_id = nxt
        return True

    def action_ochre_request_credit(self):
        for lead in self:
            if not lead.ochre_credit_requested:
                raise UserError('Enter the credit limit the dealer asked for.')
            if lead.ochre_credit_state == 'approved':
                raise UserError('Credit is already approved.')
            lead.write({'ochre_credit_state': 'requested', 'ochre_credit_requested_by': self.env.user.id,
                        'ochre_credit_approved_by': False, 'ochre_credit_approved_on': False})
            limit = phoenix_param(self.env, 'credit_head_limit', 500000)
            group = 'ochre_phoenix.group_director' if lead.ochre_credit_requested > limit else 'ochre_phoenix.group_sales_head'
            approvers = self.env.ref(group).all_user_ids.filtered(lambda u: u != self.env.user and u.active and not u.share and u.login != 'ochre')[:1]
            if approvers:
                lead.sudo().activity_schedule('mail.mail_activity_data_todo', user_id=approvers.id,
                                              summary='Approve credit %s' % lakh(lead.ochre_credit_requested))
            lead.message_post(body='Credit limit of %s for %s days requested by %s.' % (
                lakh(lead.ochre_credit_requested), lead.ochre_credit_days, self.env.user.name))
        return True

    def action_ochre_approve_credit(self):
        user = self.env.user
        limit = phoenix_param(self.env, 'credit_head_limit', 500000)
        for lead in self:
            if lead.ochre_credit_state != 'requested':
                raise UserError('There is no credit request waiting on "%s".' % lead.name)
            if lead.ochre_credit_requested_by == user:
                raise UserError('You raised this credit request, so someone else has to approve it.')
            if lead.ochre_credit_requested > limit:
                if not user.has_group('ochre_phoenix.group_director'):
                    raise AccessError('Credit above %s needs a Director.' % lakh(limit))
            elif not user.has_group('ochre_phoenix.group_sales_head'):
                raise AccessError('Credit approval needs the Sales Head or a Director.')
            lead.write({'ochre_credit_state': 'approved', 'ochre_credit_approved_by': user.id,
                        'ochre_credit_approved_on': fields.Date.context_today(self)})
            lead._ochre_close_activities('Approve credit')
            lead.message_post(body='Credit limit of %s approved by %s.' % (lakh(lead.ochre_credit_requested), user.name))
        return True

    def action_ochre_reject(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window', 'res_model': 'ochre.phoenix.reject.wizard', 'view_mode': 'form',
            'target': 'new', 'name': 'Reject',
            'context': {'default_lead_id': self.id, 'default_what': self.env.context.get('reject_what', 'credit')},
        }

    def action_ochre_confirm_deposit(self):
        user = self.env.user
        if not user.has_group('ochre_phoenix.group_accounts'):
            raise AccessError('Only Accounts can confirm money received.')
        for lead in self:
            if not lead.ochre_deposit_received or not lead.ochre_deposit_utr:
                raise UserError('Enter the deposit amount and UTR before confirming.')
            lead.write({'ochre_deposit_confirmed_by': user.id, 'ochre_deposit_confirmed_on': fields.Date.context_today(self)})
            lead._ochre_close_activities('Confirm deposit')
            lead.message_post(body='Security deposit of %s (UTR %s) confirmed by %s.' % (lakh(lead.ochre_deposit_received), lead.ochre_deposit_utr, user.name))
        return True

    def action_ochre_approve_discount(self):
        user = self.env.user
        if not user.has_group('ochre_phoenix.group_director'):
            raise AccessError('Scheme discounts above the limit need a Director.')
        for lead in self:
            if lead.ochre_discount_state != 'needed':
                raise UserError('Nothing to approve on "%s".' % lead.name)
            lead.write({'ochre_discount_approved_pct': lead.ochre_discount_pct, 'ochre_discount_approved_by': user.id})
            lead._ochre_close_activities('Approve discount')
            lead.message_post(body='Scheme discount of %.1f%% approved by %s.' % (lead.ochre_discount_pct, user.name))
        return True

    def action_ochre_ask_discount(self):
        for lead in self:
            if lead.ochre_discount_state != 'needed':
                raise UserError('The discount is within the limit, no approval needed.')
            director = self.env.ref('ochre_phoenix.group_director').all_user_ids.filtered(lambda u: u.active and u.login != 'ochre')[:1]
            if director:
                lead.sudo().activity_schedule('mail.mail_activity_data_todo', user_id=director.id,
                                              summary='Approve discount %.1f%%' % lead.ochre_discount_pct)
            lead.message_post(body='Approval asked for a scheme discount of %.1f%%.' % lead.ochre_discount_pct)
        return True

    def action_ochre_confirm_advance(self):
        user = self.env.user
        if not user.has_group('ochre_phoenix.group_accounts'):
            raise AccessError('Only Accounts can confirm money received.')
        for lead in self:
            if not lead.ochre_advance_received or not lead.ochre_advance_utr:
                raise UserError('Enter the advance amount and UTR before confirming.')
            lead.write({'ochre_advance_confirmed_by': user.id, 'ochre_advance_confirmed_on': fields.Date.context_today(self)})
            lead._ochre_close_activities('Confirm advance')
            lead.message_post(body='Booking advance of %s (UTR %s) confirmed by %s.' % (lakh(lead.ochre_advance_received), lead.ochre_advance_utr, user.name))
        return True

    def _ochre_log_call(self, outcome):
        now = fields.Datetime.now()
        for lead in self:
            vals = {'ochre_call_outcome': outcome, 'ochre_call_attempts': lead.ochre_call_attempts + 1}
            if not lead.ochre_first_response_at:
                vals['ochre_first_response_at'] = self.env.context.get('ochre_call_time') or now
            lead.write(vals)
            lead.message_post(body='Call to farmer: %s (attempt %s).' % ('reached' if outcome == 'reached' else 'not reachable', vals['ochre_call_attempts']))
        return True

    def action_ochre_call_reached(self):
        return self._ochre_log_call('reached')

    def action_ochre_call_not_reached(self):
        return self._ochre_log_call('not_reachable')

    def action_ochre_override(self):
        self.ensure_one()
        if not self._ochre_is_director():
            raise AccessError('Only a Director can override a gate.')
        nxt = self._ochre_next_stage()
        return {
            'type': 'ir.actions.act_window', 'res_model': 'ochre.phoenix.override.wizard', 'view_mode': 'form',
            'target': 'new', 'name': 'Director override',
            'context': {'default_lead_id': self.id, 'default_stage_id': nxt.id},
        }

    def action_ochre_open_visits(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window', 'name': 'Visits', 'res_model': 'ochre.phoenix.visit',
            'view_mode': 'list,form', 'domain': [('lead_id', '=', self.id)], 'context': {'default_lead_id': self.id},
        }

    def _ochre_close_activities(self, summary_start):
        acts = self.sudo().activity_ids.filtered(lambda a: (a.summary or '').startswith(summary_start))
        acts.action_feedback(feedback='Done')

    def action_ochre_print_letter(self):
        self.ensure_one()
        if self.ochre_kind != 'dealer' or self.won_status != 'won':
            raise UserError('The appointment letter prints once the dealer is appointed.')
        return self.env.ref('ochre_phoenix.action_report_appointment').report_action(self)

    def action_ochre_print_booking(self):
        self.ensure_one()
        if self.ochre_kind != 'booking':
            raise UserError('Booking confirmation is for season bookings.')
        return self.env.ref('ochre_phoenix.action_report_booking').report_action(self)

    # ------------------------------------------------------------------ crons
    @api.model
    def _cron_ochre_daily(self):
        """Licence expiry warnings on appointed dealers."""
        days = int(phoenix_param(self.env, 'licence_warn_days', 30))
        today = fields.Date.context_today(self)
        Partner = self.env['res.partner'].sudo()
        dealers = Partner.search([('ochre_dealer_state', '=', 'appointed'), ('ochre_fert_licence_valid', '!=', False),
                                  ('ochre_fert_licence_valid', '<=', today + timedelta(days=days))])
        todo = self.env.ref('mail.mail_activity_data_todo')
        for dealer in dealers:
            summary = 'Licence renewal: valid till %s' % dealer.ochre_fert_licence_valid.strftime('%d %b %Y')
            if dealer.activity_ids.filtered(lambda a: (a.summary or '').startswith('Licence renewal')):
                continue
            user = dealer.ochre_tso_id or self.env.user
            dealer.activity_schedule(activity_type_id=todo.id, user_id=user.id, summary=summary,
                                     date_deadline=min(dealer.ochre_fert_licence_valid, today + timedelta(days=7)) if dealer.ochre_fert_licence_valid > today else today,
                                     note='Collect the renewed fertilizer authorisation. Bookings stop once it lapses.')
        return True
