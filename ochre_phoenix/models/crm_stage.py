from odoo import fields, models

KINDS = [('dealer', 'Dealer network'), ('booking', 'Season bookings'), ('farmer', 'Kisan helpline')]

GATES = [
    ('visit', 'Shop visit logged'),
    ('kyc', 'KYC and licence complete and valid'),
    ('credit', 'Credit limit approved'),
    ('appoint', 'Deposit confirmed, licence valid, territory clear'),
    ('requirement', 'Requirement lines entered'),
    ('offer', 'Scheme discount within limit or approved'),
    ('book', 'Advance confirmed, dealer licence valid'),
    ('callback', 'Farmer reached on call'),
    ('advice', 'Crop and advice recorded'),
    ('link', 'Linked to an appointed dealer in the district'),
]


class CrmTeam(models.Model):
    _inherit = 'crm.team'

    ochre_kind = fields.Selection(KINDS, string='Pipeline type')


class CrmStage(models.Model):
    _inherit = 'crm.stage'

    ochre_gate = fields.Selection(GATES, string='Gate to enter')
    ochre_group_ids = fields.Many2many('res.groups', 'ochre_phoenix_stage_group_rel', 'stage_id', 'group_id',
                                       string='Who can move a record into this stage',
                                       help='Empty means anyone with access to the record. Directors can always move.')
