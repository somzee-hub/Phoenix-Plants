from odoo import fields, models
from odoo.exceptions import AccessError, UserError


class PhoenixOverrideWizard(models.TransientModel):
    _name = 'ochre.phoenix.override.wizard'
    _description = 'Director override of a stage gate'

    lead_id = fields.Many2one('crm.lead', required=True)
    stage_id = fields.Many2one('crm.stage', required=True, string='Move to')
    open_points = fields.Text(compute='_compute_open_points')
    reason = fields.Text(required=True, string='Written reason')

    def _compute_open_points(self):
        for w in self:
            issues = w.lead_id._ochre_gate_issues(w.stage_id) if w.lead_id and w.stage_id else []
            w.open_points = '\n'.join('%s %s' % ('Can override:' if i[1] else 'No override:', i[0]) for i in issues) or 'Nothing open.'

    def action_apply(self):
        self.ensure_one()
        lead = self.lead_id
        if not lead._ochre_is_director():
            raise AccessError('Only a Director can override a gate.')
        issues = lead._ochre_gate_issues(self.stage_id)
        hard = [i[0] for i in issues if not i[1]]
        if hard:
            raise UserError('These points have no override:\n%s' % '\n'.join('- %s' % h for h in hard))
        if not (self.reason or '').strip() or len(self.reason.strip()) < 10:
            raise UserError('Write a proper reason; it stays on the record.')
        self.env['ochre.phoenix.override'].create({'lead_id': lead.id, 'stage_id': self.stage_id.id, 'reason': self.reason.strip()})
        lead.message_post(body='Director override into %s by %s. Reason: %s. Points overridden: %s' % (
            self.stage_id.name, self.env.user.name, self.reason.strip(), '; '.join(i[0] for i in issues) or 'none'))
        if self.stage_id.is_won:
            lead.action_set_won()
        else:
            lead.stage_id = self.stage_id
        return {'type': 'ir.actions.act_window_close'}


class PhoenixRejectWizard(models.TransientModel):
    _name = 'ochre.phoenix.reject.wizard'
    _description = 'Reject a request with a reason'

    lead_id = fields.Many2one('crm.lead', required=True)
    what = fields.Selection([('credit', 'Credit request'), ('discount', 'Scheme discount')], required=True, default='credit')
    reason = fields.Text(required=True)

    def action_apply(self):
        self.ensure_one()
        lead = self.lead_id
        user = self.env.user
        if self.what == 'credit':
            if lead.ochre_credit_state != 'requested':
                raise UserError('No credit request is waiting.')
            if lead.ochre_credit_requested_by == user or not user.has_group('ochre_phoenix.group_sales_head'):
                raise AccessError('Only the Sales Head or a Director, other than the requester, can reject.')
            lead.write({'ochre_credit_state': 'rejected'})
            lead._ochre_close_activities('Approve credit')
        else:
            if not user.has_group('ochre_phoenix.group_director'):
                raise AccessError('Only a Director can reject a discount.')
            lead.write({'ochre_discount_approved_pct': 0.0})
            lead._ochre_close_activities('Approve discount')
        lead.message_post(body='%s rejected by %s: %s' % (dict(self._fields['what'].selection)[self.what], user.name, self.reason))
        return {'type': 'ir.actions.act_window_close'}
