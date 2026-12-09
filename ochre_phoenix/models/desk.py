from datetime import timedelta

from odoo import api, fields, models

from .crm_lead import lakh, phoenix_param


class PhoenixDesk(models.AbstractModel):
    _name = 'ochre.phoenix.desk'
    _description = 'Sales Desk data'

    @api.model
    def get_data(self):
        env = self.env
        user = env.user
        today = fields.Date.context_today(self)
        now = fields.Datetime.now()
        money = user.has_group('ochre_phoenix.group_sales_head') or user.has_group('ochre_phoenix.group_accounts') \
            or user.has_group('base.group_system')
        Lead = env['crm.lead']
        Partner = env['res.partner']
        can_lead = Lead.has_access('read')

        def tile(label, value, model, domain, sub='', tone='', name=None):
            return {'label': label, 'value': value, 'sub': sub, 'tone': tone,
                    'model': model, 'domain': domain, 'name': name or label}

        rows = []
        if can_lead:
            dealer_open = [('ochre_kind', '=', 'dealer'), ('won_status', '=', 'pending'), ('type', '=', 'opportunity')]
            open_dealers = Lead.search(dealer_open)
            stale_days = int(phoenix_param(env, 'visit_stale_days', 30))
            first_stage = {}
            for t in env['crm.team'].sudo().search([('ochre_kind', '!=', False)]):
                first_stage[t.id] = env['crm.stage'].sudo().search([('team_ids', 'in', t.id)], order='sequence, id', limit=1).id

            def is_stuck(l):
                return bool(l.ochre_blocker) and (l.stage_id.id != first_stage.get(l.team_id.id) or l.ochre_days_in_stage > stale_days)
            stuck = open_dealers.filtered(is_stuck)
            credit_wait = [('ochre_kind', '=', 'dealer'), ('ochre_credit_state', '=', 'requested'), ('won_status', '=', 'pending')]
            dep_wait = [('ochre_kind', '=', 'dealer'), ('ochre_deposit_received', '>', 0), ('ochre_deposit_confirmed_by', '=', False), ('won_status', '=', 'pending')]
            warn = int(phoenix_param(env, 'licence_warn_days', 30))
            lic_dom = [('ochre_dealer_state', '=', 'appointed'), ('ochre_fert_licence_valid', '<=', fields.Date.to_string(today + timedelta(days=warn)))]
            appointed_dom = [('ochre_dealer_state', '=', 'appointed')]
            lic = Partner.search(lic_dom)
            expired = lic.filtered(lambda p: p.ochre_fert_licence_valid < today)
            rows.append({'title': 'Dealer network', 'tiles': [
                tile('Prospects in pipeline', len(open_dealers), 'crm.lead', dealer_open),
                tile('Stuck at a gate', len(stuck), 'crm.lead', [('id', 'in', stuck.ids)], tone='bad' if stuck else ''),
                tile('Credit waiting approval', Lead.search_count(credit_wait), 'crm.lead', credit_wait, tone='warn'),
                tile('Deposits to confirm', Lead.search_count(dep_wait), 'crm.lead', dep_wait, tone='warn'),
                tile('Appointed dealers', Partner.search_count(appointed_dom), 'res.partner', appointed_dom),
                tile('Licences lapsing in %s days' % warn, len(lic), 'res.partner', lic_dom,
                     sub='%s already expired' % len(expired) if expired else '', tone='bad' if expired else ('warn' if lic else '')),
            ]})

            Season = env['ochre.phoenix.season']
            season = Season.search([('date_start', '<=', today), ('date_end', '>=', today)], limit=1, order='date_start desc')
            booking_tiles = []
            if season:
                won_dom = [('ochre_kind', '=', 'booking'), ('ochre_season_id', '=', season.id), ('won_status', '=', 'won')]
                open_dom = [('ochre_kind', '=', 'booking'), ('ochre_season_id', '=', season.id), ('won_status', '=', 'pending')]
                booked = sum(Lead.search(won_dom).mapped('ochre_booking_total'))
                pipe = sum(Lead.search(open_dom).mapped('ochre_booking_total'))
                if money:
                    pct = season.target_amount and booked * 100 / season.target_amount or 0
                    booking_tiles += [
                        tile('Booked, %s' % season.name, lakh(booked), 'crm.lead', won_dom,
                             sub='%.0f%% of %s target' % (pct, lakh(season.target_amount)) if season.target_amount else ''),
                        tile('Open offers', lakh(pipe), 'crm.lead', open_dom, sub='%s offers' % Lead.search_count(open_dom)),
                    ]
                else:
                    booking_tiles.append(tile('Open offers, %s' % season.name, Lead.search_count(open_dom), 'crm.lead', open_dom))
            pre = Season.search([('date_start', '>', today)], limit=1, order='date_start')
            if pre:
                pre_dom = [('ochre_kind', '=', 'booking'), ('ochre_season_id', '=', pre.id), ('active', '=', True)]
                pre_leads = Lead.search(pre_dom)
                booking_tiles.append(tile('Pre-season, %s' % pre.name, len(pre_leads), 'crm.lead', pre_dom,
                                          sub=lakh(sum(pre_leads.mapped('ochre_booking_total'))) if money else ''))
            disc_leads = Lead.search([('ochre_kind', '=', 'booking'), ('won_status', '=', 'pending')]).filtered(lambda l: l.ochre_discount_state == 'needed')
            adv_dom = [('ochre_kind', '=', 'booking'), ('ochre_advance_received', '>', 0), ('ochre_advance_confirmed_by', '=', False), ('won_status', '=', 'pending')]
            booking_tiles += [
                tile('Discount waiting Director', len(disc_leads), 'crm.lead', [('id', 'in', disc_leads.ids)], tone='warn' if disc_leads else ''),
                tile('Advances to confirm', Lead.search_count(adv_dom), 'crm.lead', adv_dom, tone='warn'),
            ]
            rows.append({'title': 'Season bookings', 'tiles': booking_tiles})

            week = now - timedelta(days=7)
            new_dom = [('ochre_kind', '=', 'farmer'), ('ochre_received_at', '>=', fields.Datetime.to_string(week))]
            breach_dom = [('ochre_sla_state', '=', 'breached'), ('won_status', '=', 'pending')]
            month = now - timedelta(days=30)
            linked_dom = [('ochre_kind', '=', 'farmer'), ('won_status', '=', 'won'), ('date_closed', '>=', fields.Datetime.to_string(month))]
            farmer30 = Lead.with_context(active_test=False).search([('ochre_kind', '=', 'farmer'), ('ochre_received_at', '>=', month)])
            channels = {}
            for l in farmer30:
                if l.ochre_channel:
                    channels[l.ochre_channel] = channels.get(l.ochre_channel, 0) + 1
            top = max(channels, key=channels.get) if channels else False
            short = {'youtube': 'YouTube bulletin', 'toll_free': 'Toll-free', 'whatsapp': 'WhatsApp', 'instagram': 'Instagram',
                     'website': 'Website', 'kisan_meeting': 'Kisan meetings', 'field_visit': 'Field visits', 'dealer_referral': 'Dealer referral'}
            label = short.get(top, 'None') if top else 'None'
            rows.append({'title': 'Kisan helpline', 'tiles': [
                tile('Enquiries, last 7 days', Lead.search_count(new_dom), 'crm.lead', new_dom),
                tile('Past call-back time', Lead.search_count(breach_dom), 'crm.lead', breach_dom, tone='bad',
                     sub='Not called within %s hours' % int(phoenix_param(env, 'helpline_sla_hours', 24))),
                tile('Linked to a dealer, 30 days', Lead.search_count(linked_dom), 'crm.lead', linked_dom, tone='good'),
                tile('Top channel, 30 days', label, 'crm.lead', [('ochre_kind', '=', 'farmer'), ('ochre_channel', '=', top or 'none'), ('ochre_received_at', '>=', fields.Datetime.to_string(month))],
                     sub='%s of %s enquiries' % (channels.get(top, 0), len(farmer30)) if top else ''),
            ]})

            stale = open_dealers.filtered(lambda l: not l.ochre_last_visit or l.ochre_last_visit < today - timedelta(days=stale_days))
            field_tiles = []
            if env['ochre.phoenix.visit'].has_access('read'):
                vdom = [('date', '>=', fields.Date.to_string(today - timedelta(days=7)))]
                field_tiles.append(tile('Visits, last 7 days', env['ochre.phoenix.visit'].search_count(vdom), 'ochre.phoenix.visit', vdom))
            field_tiles.append(tile('Prospects not visited in %s days' % stale_days, len(stale), 'crm.lead', [('id', 'in', stale.ids)], tone='warn' if stale else ''))
            Meeting = env['ochre.phoenix.meeting']
            if Meeting.has_access('read'):
                mdom = [('date', '>=', fields.Date.to_string(today - timedelta(days=60)))]
                meetings = Meeting.search(mdom)
                leads_n = sum(meetings.mapped('lead_count'))
                cost = sum(meetings.mapped('cost'))
                field_tiles.append(tile('Kisan meetings, 60 days', len(meetings), 'ochre.phoenix.meeting', mdom,
                                        sub=('%s enquiries, %s each' % (leads_n, lakh(cost / leads_n))) if (money and leads_n) else '%s enquiries' % leads_n))
            rows.append({'title': 'Field work', 'tiles': field_tiles})

        funnels = []
        overrides = 0
        if not can_lead:
            def is_stuck(l):
                return False
        worst = []
        if can_lead:
            for team in env['crm.team'].sudo().search([('ochre_kind', '!=', False)], order='sequence, id'):
                stages = env['crm.stage'].sudo().search([('team_ids', 'in', team.id)], order='sequence, id')
                steps = []
                for st in stages:
                    dom = [('team_id', '=', team.id), ('stage_id', '=', st.id)]
                    if st.is_won:
                        dom.append(('date_closed', '>=', fields.Datetime.to_string(now - timedelta(days=90))))
                    steps.append({'name': st.name + (' (90 days)' if st.is_won else ''), 'count': Lead.search_count(dom), 'domain': dom})
                funnels.append({'team': team.name, 'steps': steps})
            if env['ochre.phoenix.override'].has_access('read'):
                overrides = env['ochre.phoenix.override'].search_count([])
            blocked = Lead.search([('ochre_kind', 'in', ['dealer', 'booking']), ('won_status', '=', 'pending'), ('type', '=', 'opportunity')]).filtered(is_stuck)
            blocked = blocked.sorted(lambda l: -l.ochre_days_in_stage)[:10]
            for l in blocked:
                worst.append({'id': l.id, 'name': l.name, 'stage': l.stage_id.name, 'owner': l.user_id.name or '',
                              'days': l.ochre_days_in_stage, 'blocker': l.ochre_blocker,
                              'value': lakh(l.expected_revenue or l.ochre_annual_potential) if money else ''})
        return {
            'company': env.company.name, 'user': user.name, 'money': money,
            'today': today.strftime('%d %b %Y'), 'rows': rows, 'funnels': funnels,
            'overrides': overrides, 'worst': worst,
        }
