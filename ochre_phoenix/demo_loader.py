"""Demo season for Phoenix Plants Lifesaver: dealers, bookings, Kisan helpline, meetings.

Every record moves through the real button methods, so the gates are proven while the data loads.
"""
import base64
import io
import logging
from datetime import datetime, time, timedelta

from odoo import fields

from .hooks import gstin, seasons_for

_logger = logging.getLogger(__name__)

TRACKED = ['res.partner', 'crm.lead', 'ochre.phoenix.visit', 'ochre.phoenix.booking.line',
           'ochre.phoenix.meeting', 'ochre.phoenix.override', 'mail.activity']

STATE_CODE = {'HR': '06', 'UP': '09'}
DIST_CODE = {'Kurukshetra': 'KKR', 'Karnal': 'KNL', 'Kaithal': 'KTL', 'Mahendragarh': 'MGH', 'Rewari': 'RWR',
             'Rohtak': 'RTK', 'Jhajjar': 'JJR', 'Sonipat': 'SNP', 'Meerut': 'MRT', 'Muzaffarnagar': 'MZN',
             'Baghpat': 'BGP', 'Shamli': 'SML'}

# name, town, district, type, credit, appointed days ago, licence state ('ok', 'expired', 'expiring')
DEALERS = [
    ('Kurukshetra Agri Distributors', 'Thanesar', 'Kurukshetra', 'distributor', 800000, 820, 'ok'),
    ('Saini Khad Bhandar', 'Pehowa', 'Kurukshetra', 'retailer', 200000, 610, 'ok'),
    ('Kisan Seva Kendra', 'Ladwa', 'Kurukshetra', 'retailer', 150000, 380, 'ok'),
    ('Karnal Krishi Distributors', 'Gharaunda', 'Karnal', 'distributor', 900000, 760, 'ok'),
    ('Gupta Beej Bhandar', 'Assandh', 'Karnal', 'retailer', 250000, 540, 'ok'),
    ('Mittal Agro Traders', 'Nilokheri', 'Karnal', 'retailer', 180000, 300, 'ok'),
    ('Kaithal Khad Beej Store', 'Pundri', 'Kaithal', 'retailer', 200000, 450, 'ok'),
    ('Jai Kisan Agro', 'Cheeka', 'Kaithal', 'retailer', 150000, 210, 'ok'),
    ('Narnaul Agri Distributors', 'Narnaul', 'Mahendragarh', 'distributor', 1000000, 900, 'ok'),
    ('Yadav Khad Bhandar', 'Ateli', 'Mahendragarh', 'retailer', 300000, 700, 'ok'),
    ('Shree Shyam Agro', 'Kanina', 'Mahendragarh', 'retailer', 200000, 480, 'ok'),
    ('Rao Krishi Kendra', 'Nangal Chaudhary', 'Mahendragarh', 'retailer', 150000, 260, 'ok'),
    ('Rewari Kisan Traders', 'Kosli', 'Rewari', 'retailer', 200000, 520, 'ok'),
    ('Bawal Agro Centre', 'Bawal', 'Rewari', 'retailer', 120000, 70, 'ok'),
    ('Rohtak Krishi Distributors', 'Rohtak', 'Rohtak', 'distributor', 700000, 680, 'ok'),
    ('Hooda Krishi Seva Kendra', 'Meham', 'Rohtak', 'retailer', 200000, 560, 'expired'),
    ('Kalanaur Khad Store', 'Kalanaur', 'Rohtak', 'retailer', 150000, 330, 'ok'),
    ('Bahadurgarh Agro', 'Bahadurgarh', 'Jhajjar', 'retailer', 200000, 400, 'ok'),
    ('Beri Kisan Store', 'Beri', 'Jhajjar', 'retailer', 120000, 290, 'expiring'),
    ('Gohana Agri Traders', 'Gohana', 'Sonipat', 'retailer', 180000, 350, 'ok'),
    ('Meerut Agro Distributors', 'Mawana', 'Meerut', 'distributor', 750000, 640, 'ok'),
    ('Tyagi Khad Bhandar', 'Sardhana', 'Meerut', 'retailer', 200000, 470, 'ok'),
    ('Sardar Agro', 'Kithore', 'Meerut', 'retailer', 150000, 230, 'expiring'),
    ('Budhana Kisan Kendra', 'Budhana', 'Muzaffarnagar', 'retailer', 150000, 410, 'ok'),
    ('Baraut Agri Store', 'Baraut', 'Baghpat', 'retailer', 150000, 365, 'ok'),
    ('Kairana Agro', 'Kairana', 'Shamli', 'retailer', 120000, 45, 'ok'),
]

FIRST = ['Ramesh', 'Suresh', 'Mahender', 'Rajbir', 'Jagdish', 'Satbir', 'Krishan', 'Om Prakash', 'Dharambir', 'Balwan',
         'Rakesh', 'Sunder', 'Naresh', 'Pawan', 'Ajit', 'Jitender', 'Rajpal', 'Hoshiyar', 'Devender', 'Ishwar',
         'Mukesh', 'Anil', 'Raj Kumar', 'Sanjay', 'Vijender', 'Bhupender', 'Sukhbir', 'Ranbir', 'Karan', 'Manjeet']
LAST = ['Saini', 'Yadav', 'Hooda', 'Malik', 'Dahiya', 'Sangwan', 'Rao', 'Tyagi', 'Chauhan', 'Rathi',
        'Kadian', 'Jakhar', 'Sheoran', 'Punia', 'Kundu', 'Dhull', 'Balyan', 'Tomar', 'Panwar', 'Ahlawat']

TOWNS = {
    'Kurukshetra': ['Pehowa', 'Ladwa', 'Shahabad', 'Babain', 'Ismailabad'],
    'Karnal': ['Assandh', 'Gharaunda', 'Nilokheri', 'Indri', 'Taraori'],
    'Kaithal': ['Pundri', 'Cheeka', 'Kalayat', 'Rajound', 'Siwan'],
    'Mahendragarh': ['Ateli', 'Kanina', 'Nangal Chaudhary', 'Narnaul', 'Satnali'],
    'Rewari': ['Kosli', 'Bawal', 'Dharuhera', 'Jatusana', 'Nahar'],
    'Rohtak': ['Meham', 'Kalanaur', 'Sampla', 'Lakhan Majra', 'Kiloi'],
    'Jhajjar': ['Beri', 'Bahadurgarh', 'Matanhail', 'Salhawas', 'Machhrauli'],
    'Sonipat': ['Gohana', 'Kharkhoda', 'Ganaur', 'Mundlana', 'Rai'],
    'Meerut': ['Sardhana', 'Mawana', 'Kithore', 'Hastinapur', 'Daurala'],
    'Muzaffarnagar': ['Budhana', 'Khatauli', 'Jansath', 'Purkazi', 'Charthawal'],
    'Baghpat': ['Baraut', 'Chhaprauli', 'Khekra', 'Binauli', 'Pilana'],
    'Shamli': ['Kairana', 'Thana Bhawan', 'Jhinjhana', 'Kandhla', 'Un'],
}

PROBLEMS = {
    'Wheat': ('Yellowing of wheat leaves after first irrigation', 'Spray NPK 19:19:19 at 1 kg per acre with Zinc Sulphate Monohydrate 500 g; top dress at second irrigation.'),
    'Mustard': ('Poor branching and flowering in mustard', 'Apply Sulphur 90% 3 kg per acre and Boron 14.5% 250 g per acre spray at flower initiation.'),
    'Potato': ('Tuber size small, crop at 60 days', 'NPK 00:52:34 spray 1 kg per acre twice at 10 day gap; keep irrigation light and regular.'),
    'Sugarcane': ('Ratoon crop weak, gaps in field', 'Bharat N.P.K. one bag per acre with Multi-Micronutrient Mixture; fill gaps early.'),
    'Paddy': ('Khaira symptoms in paddy nursery', 'Zinc Sulphate Monohydrate 10 kg per acre basal; foliar spray 0.5 percent if symptoms persist.'),
    'Cotton': ('Reddening of cotton leaves', 'Magnesium Sulphate spray 1 percent and NPK 13:00:45 at boll formation.'),
    'Bajra': ('Low tillering in bajra', 'Mono SSP basal and NPK 19:19:19 spray at 25 days.'),
    'Vegetables': ('Flower drop in tomato and chilli', 'Complete Dose spray with Boron 14.5%; avoid excess nitrogen.'),
    'Moong': ('Pod filling poor in moong', 'NPK 00:52:34 spray at pod formation, 1 kg per acre.'),
    'Maize': ('Purple leaves in young maize', 'Phosphorus shortage likely; NPK 12:61:00 spray 1 kg per acre.'),
}


def _shop_photo(seed):
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return False
    img = Image.new('RGB', (320, 220), (220, 228, 220))
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 60, 300, 200], fill=(160, 194, 111))
    draw.rectangle([40, 20, 280, 60], fill=(26, 42, 76))
    draw.rectangle([120, 110, 200, 200], fill=(26, 42, 76))
    draw.text((60, 32), 'KHAD BEEJ STORE %02d' % (seed % 100), fill=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    from odoo.tools.binary import BinaryBytes
    return BinaryBytes(buf.getvalue(), 'shop.png')


def is_loaded(env):
    return bool(env['ochre.phoenix.demo.record'].sudo().search_count([]))


class Demo:
    def __init__(self, env):
        self.root = env(su=True)
        self.today = fields.Date.context_today(self.root['res.users'])
        self.now = fields.Datetime.now()
        Users = self.root['res.users'].with_context(active_test=False)
        self.u = {login: Users.search([('login', '=', login)], limit=1) for login in (
            'anuj', 'sunil', 'amit', 'pradeep', 'sandeep', 'vivek', 'kavita', 'neha', 'pooja', 'rajeev', 'kirti')}
        self.district = {d.name: d for d in self.root['ochre.phoenix.district'].search([])}
        self.crop = {c.name: c for c in self.root['ochre.phoenix.crop'].search([])}
        prev, cur, nxt = seasons_for(self.today)
        Season = self.root['ochre.phoenix.season']
        self.season_prev = Season.search([('name', '=', prev[0])], limit=1)
        self.season_cur = Season.search([('name', '=', cur[0])], limit=1)
        self.season_next = Season.search([('name', '=', nxt[0])], limit=1)
        self.products = {p.name: p.product_variant_id for p in self.root['product.template'].search([('ochre_line', '!=', False)])}
        self.ref = self.root.ref
        self.team_dealer = self.ref('ochre_phoenix.team_dealer')
        self.team_booking = self.ref('ochre_phoenix.team_booking')
        self.team_helpline = self.ref('ochre_phoenix.team_helpline')
        self.st = {x: self.ref('ochre_phoenix.stage_%s' % x) for x in ('d1', 'd2', 'd3', 'd4', 'd5', 'b1', 'b2', 'b3', 'b4', 'k1', 'k2', 'k3', 'k4')}
        self.dealer_partner = {}
        self.backdate = []  # (lead, stage_days_ago, create_days_ago, closed_days_ago)
        self.serial = 0
        self.photo = _shop_photo(7)
        self.hero = {}
        self.licence_later = []

    # ---------------------------------------------------------------- helpers
    def env_of(self, login):
        return self.root(user=self.u[login].id, su=True)

    def L(self, login, rec):
        return rec.with_env(self.env_of(login))

    def next_serial(self):
        self.serial += 1
        return self.serial

    def phone(self):
        return '+91 00000 %05d' % self.next_serial()

    def tso(self, district):
        return self.district[district].tso_id.login

    def licence(self, district, n, year):
        return '%s/%s/FL/%s/%04d' % ('UP' if district in ('Meerut', 'Muzaffarnagar', 'Baghpat', 'Shamli') else 'HR', DIST_CODE[district], year, 300 + n)

    def gst_for(self, district, n):
        st = 'UP' if district in ('Meerut', 'Muzaffarnagar', 'Baghpat', 'Shamli') else 'HR'
        pan = 'AABF%s%04d%s' % ('KLMNP'[n % 5], 2000 + n, 'QRSTV'[n % 5])
        return gstin(STATE_CODE[st], pan), pan

    def visit(self, lead, login, days_ago, vtype='shop', notes='Met the owner, explained products and schemes'):
        return self.root['ochre.phoenix.visit'].create({
            'lead_id': lead.id, 'user_id': self.u[login].id, 'date': self.today - timedelta(days=days_ago),
            'visit_type': vtype, 'notes': notes})

    def lines(self, lead, items, login):
        vals = []
        for name, qty in items:
            prod = self.products[name]
            vals.append((0, 0, {'product_id': prod.id, 'quantity': qty, 'price_unit': prod.lst_price}))
        self.L(login, lead).write({'ochre_booking_line_ids': vals})

    # ---------------------------------------------------------------- dealers
    def new_dealer_lead(self, name, town, district, ptype, login, potential, channel='field_visit', meeting=False):
        n = self.next_serial()
        contact = '%s %s' % (FIRST[n % len(FIRST)], LAST[n % len(LAST)])
        return self.env_of(login)['crm.lead'].create({
            'name': '%s, %s' % (name, town), 'type': 'opportunity', 'team_id': self.team_dealer.id,
            'stage_id': self.st['d1'].id, 'partner_name': name, 'contact_name': contact,
            'phone': self.phone(), 'email_from': '%s@example.com' % ''.join(c for c in name.lower() if c.isalnum())[:24],
            'city': town, 'country_id': self.ref('base.in').id,
            'ochre_party_type': ptype, 'ochre_district_id': self.district[district].id, 'ochre_tehsil': town,
            'ochre_channel': channel, 'ochre_meeting_id': meeting and meeting.id or False,
            'ochre_annual_potential': potential, 'user_id': self.u[login].id,
            'expected_revenue': potential,
        })

    def fill_kyc(self, lead, district, valid_days=500, photo=True, gst=True, pan=True):
        n = self.next_serial()
        g, p = self.gst_for(district, n)
        lead.write({
            'ochre_fert_licence_no': self.licence(district, n, 2023 + n % 3),
            'ochre_fert_licence_valid': self.today + timedelta(days=valid_days),
            'ochre_gstin': g if gst else False, 'ochre_pan': p if pan else False,
            'ochre_shop_photo': self.photo if photo else False,
            'ochre_pest_licence_no': ('%s/INS/%04d' % (DIST_CODE[district], 500 + n)) if n % 3 == 0 else False,
        })

    def appoint_dealer(self, row):
        name, town, district, ptype, credit, days_ago, lic = row
        login = self.tso(district)
        potential = credit * 3
        lead = self.new_dealer_lead(name, town, district, ptype, login, potential)
        self.visit(lead, login, days_ago + 20)
        self.L(login, lead).action_ochre_next_stage()                      # shop visited
        self.fill_kyc(lead, district, valid_days=200 + (days_ago * 7) % 900)
        self.L(login, lead).action_ochre_next_stage()                      # KYC
        self.L(login, lead).write({'ochre_credit_requested': credit, 'ochre_credit_days': 45 if ptype == 'distributor' else 30})
        self.L(login, lead).action_ochre_request_credit()
        approver = 'anuj' if credit > 500000 else 'sunil'
        self.L(approver, lead).action_ochre_approve_credit()
        self.L(login, lead).action_ochre_next_stage()                      # credit approved
        dep = lead.ochre_deposit_required
        self.L(login, lead).write({'ochre_deposit_received': dep, 'ochre_deposit_utr': '%010d' % (4400000000 + self.next_serial())})
        self.L('rajeev', lead).action_ochre_confirm_deposit()
        self.L('sunil', lead).action_ochre_next_stage()                    # appointed
        partner = lead.partner_id
        partner.write({'email': lead.email_from, 'phone': lead.phone, 'city': town,
                       'state_id': self.district[district].state_id.id,
                       'ochre_appointed_on': self.today - timedelta(days=days_ago)})
        self.licence_later.append((lead, partner, lic, town))
        self.backdate.append((lead, days_ago, days_ago + 35, days_ago))
        self.dealer_partner[name] = partner
        # recent field visits after appointment
        if login != 'vivek' or days_ago < 300:
            self.visit(lead, login, 6 + days_ago % 23, 'followup', 'Stock check and scheme discussion')
        return lead

    def lapse_licences(self):
        for lead, partner, lic, town in self.licence_later:
            if lic == 'expired':
                partner.ochre_fert_licence_valid = self.today - timedelta(days=6)
            elif lic == 'expiring':
                partner.ochre_fert_licence_valid = self.today + timedelta(days=12 if 'Beri' in town else 20)
            else:
                continue
            lead.ochre_fert_licence_valid = partner.ochre_fert_licence_valid

    def dealer_pipeline(self):
        m = self.meetings
        # P1 new prospect from the dealer meet
        p1 = self.new_dealer_lead('Dhanda Agro', 'Kalayat', 'Kaithal', 'retailer', 'amit', 600000, 'kisan_meeting', m['dealer_meet'])
        self.backdate.append((p1, 3, 3, None))
        # P2 Sonipat prospect never visited
        p2 = self.new_dealer_lead('Chaudhary Fertilizers', 'Mundlana', 'Sonipat', 'retailer', 'sandeep', 450000, 'dealer_referral')
        self.backdate.append((p2, 41, 41, None))
        # P3 visited, licence not entered yet
        p3 = self.new_dealer_lead('Shivam Krishi Kendra', 'Kharkhoda', 'Sonipat', 'retailer', 'sandeep', 500000)
        self.visit(p3, 'sandeep', 8, notes='Owner keen, licence copy promised')
        self.L('sandeep', p3).action_ochre_next_stage()
        self.backdate.append((p3, 8, 15, None))
        # P4 visited, licence expired: no override at KYC
        p4 = self.new_dealer_lead('Maa Durga Agro', 'Bahadurgarh', 'Jhajjar', 'retailer', 'sandeep', 700000)
        self.visit(p4, 'sandeep', 5, notes='Big counter near mandi, licence copy collected')
        self.L('sandeep', p4).action_ochre_next_stage()
        self.fill_kyc(p4, 'Jhajjar')
        p4.ochre_fert_licence_valid = self.today - timedelta(days=62)
        self.backdate.append((p4, 5, 12, None))
        self.hero['licence'] = p4
        # P5 credit 3 L waiting Sales Head
        p5 = self.new_dealer_lead('Kaushik Agri Centre', 'Siwan', 'Kaithal', 'retailer', 'amit', 900000)
        self.visit(p5, 'amit', 16)
        self.L('amit', p5).action_ochre_next_stage()
        self.fill_kyc(p5, 'Kaithal')
        self.L('amit', p5).action_ochre_next_stage()
        self.L('amit', p5).write({'ochre_credit_requested': 300000, 'ochre_credit_days': 30})
        self.L('amit', p5).action_ochre_request_credit()
        self.backdate.append((p5, 4, 22, None))
        self.hero['credit_head'] = p5
        # P6 distributor credit 8 L needs Director
        p6 = self.new_dealer_lead('Haryana Kisan Distributors', 'Taraori', 'Karnal', 'distributor', 'amit', 2400000)
        self.visit(p6, 'amit', 14)
        self.visit(p6, 'amit', 9, 'followup', 'Met partners, wants 45 days credit')
        self.L('amit', p6).action_ochre_next_stage()
        self.fill_kyc(p6, 'Karnal')
        self.L('amit', p6).action_ochre_next_stage()
        self.L('amit', p6).write({'ochre_credit_requested': 800000, 'ochre_credit_days': 45})
        self.L('amit', p6).action_ochre_request_credit()
        self.backdate.append((p6, 6, 25, None))
        self.hero['credit_director'] = p6
        # P7 deposit paid, waiting Accounts
        p7 = self.new_dealer_lead('Ateli Agro Traders', 'Ateli', 'Mahendragarh', 'retailer', 'pradeep', 750000, 'kisan_meeting', m['ateli'])
        self.visit(p7, 'pradeep', 20)
        self.L('pradeep', p7).action_ochre_next_stage()
        self.fill_kyc(p7, 'Mahendragarh')
        self.L('pradeep', p7).action_ochre_next_stage()
        self.L('pradeep', p7).write({'ochre_credit_requested': 200000})
        self.L('pradeep', p7).action_ochre_request_credit()
        self.L('sunil', p7).action_ochre_approve_credit()
        self.L('pradeep', p7).action_ochre_next_stage()
        self.L('pradeep', p7).write({'ochre_deposit_received': 25000, 'ochre_deposit_utr': '4409118823'})
        self.backdate.append((p7, 3, 30, None))
        self.hero['deposit'] = p7
        # P8 second distributor in Kurukshetra: territory conflict
        p8 = self.new_dealer_lead('Thanesar Agro Distributors', 'Shahabad', 'Kurukshetra', 'distributor', 'amit', 3000000, 'kisan_meeting', m['dealer_meet'])
        self.visit(p8, 'amit', 25)
        self.L('amit', p8).action_ochre_next_stage()
        self.fill_kyc(p8, 'Kurukshetra')
        self.L('amit', p8).action_ochre_next_stage()
        self.L('amit', p8).write({'ochre_credit_requested': 600000, 'ochre_credit_days': 45})
        self.L('amit', p8).action_ochre_request_credit()
        self.L('anuj', p8).action_ochre_approve_credit()
        self.L('amit', p8).action_ochre_next_stage()
        self.L('amit', p8).write({'ochre_deposit_received': 100000, 'ochre_deposit_utr': '4409120071'})
        self.L('rajeev', p8).action_ochre_confirm_deposit()
        self.backdate.append((p8, 2, 34, None))
        self.hero['territory'] = p8
        # P9 to P12 Vivek's prospects not visited
        for i, (nm, town, dist) in enumerate([('Khatauli Khad Store', 'Khatauli', 'Muzaffarnagar'), ('Sardhana Beej Bhandar', 'Sardhana', 'Meerut'),
                                               ('Chhaprauli Agro', 'Chhaprauli', 'Baghpat'), ('Thana Bhawan Kisan Kendra', 'Thana Bhawan', 'Shamli'),
                                               ('Daurala Agri Inputs', 'Daurala', 'Meerut')]):
            p = self.new_dealer_lead(nm, town, dist, 'retailer', 'vivek', 400000 + i * 50000, 'dealer_referral' if i % 2 else 'website')
            self.backdate.append((p, 35 + i * 6, 35 + i * 6, None))
        # P13 visited, GSTIN and photo missing (Director may override those two)
        p13 = self.new_dealer_lead('Rewari Agri Inputs', 'Dharuhera', 'Rewari', 'retailer', 'pradeep', 550000)
        self.visit(p13, 'pradeep', 9)
        self.L('pradeep', p13).action_ochre_next_stage()
        self.fill_kyc(p13, 'Rewari', gst=False, photo=False)
        self.backdate.append((p13, 9, 18, None))
        # P14 new prospect, visited today in Karnal
        p14 = self.new_dealer_lead('Indri Krishi Bhandar', 'Indri', 'Karnal', 'retailer', 'amit', 350000)
        self.visit(p14, 'amit', 0, notes='First visit, shares counter with seeds')
        self.backdate.append((p14, 1, 1, None))
        # Lost prospects: the reason pattern
        lost = [('Lucky Agro', 'Kanina', 'Mahendragarh', 'pradeep', 'lost_credit'), ('Om Sai Khad Store', 'Sampla', 'Rohtak', 'sandeep', 'lost_credit'),
                ('Shri Balaji Traders', 'Ganaur', 'Sonipat', 'sandeep', 'lost_credit'), ('New Kisan Store', 'Jansath', 'Muzaffarnagar', 'vivek', 'lost_licence'),
                ('Malik Agri Centre', 'Gharaunda', 'Karnal', 'amit', 'lost_price')]
        for i, (nm, town, dist, login, reason) in enumerate(lost):
            p = self.new_dealer_lead(nm, town, dist, 'retailer', login, 300000)
            self.visit(p, login, 40 + i * 9)
            self.L(login, p).action_ochre_next_stage()
            self.L(login, p).action_set_lost(lost_reason_id=self.ref('ochre_phoenix.%s' % reason).id)
            self.backdate.append((p, 30 + i * 9, 50 + i * 9, 30 + i * 9))

    # ---------------------------------------------------------------- bookings
    BASKETS = {
        'distributor': [('Bharat N.P.K.', 400), ('NPK 19:19:19', 60), ('Zinc Sulphate Monohydrate', 150), ('Sulphur 90%', 120), ('Samundrika', 200)],
        'retailer': [('Bharat N.P.K.', 80), ('NPK 19:19:19', 12), ('Zinc Sulphate Monohydrate', 40), ('Phino-Gold', 60)],
    }
    KHARIF = {
        'distributor': [('Mono SSP', 600), ('Bharat Potash', 150), ('NPK 12:61:00', 40), ('Zinc Sulphate Monohydrate', 200), ('Raiser-90', 250)],
        'retailer': [('Mono SSP', 120), ('Bharat Potash', 30), ('Zinc Sulphate Monohydrate', 50), ('Complete Dose', 60)],
    }

    def booking(self, dealer_name, season, basket, scale, discount, final, days_ago, advance_paid=True, advance_confirm=True):
        partner = self.dealer_partner[dealer_name]
        dist = partner.ochre_district_id.name
        login = self.tso(dist)
        kind = partner.ochre_dealer_type
        lead = self.env_of(login)['crm.lead'].create({
            'name': '%s, %s' % (season.name, dealer_name), 'type': 'opportunity', 'team_id': self.team_booking.id,
            'stage_id': self.st['b1'].id, 'partner_id': partner.id, 'ochre_season_id': season.id,
            'ochre_district_id': partner.ochre_district_id.id, 'user_id': self.u[login].id,
            'ochre_party_type': kind,
        })
        if final == 'b1':
            self.backdate.append((lead, days_ago, days_ago, None))
            return lead
        items = [(n, max(1, round(q * scale))) for n, q in basket[kind]]
        self.lines(lead, items, login)
        self.L(login, lead).write({'ochre_discount_pct': discount})
        self.L(login, lead).action_ochre_next_stage()                      # requirement taken
        if final == 'b2':
            self.backdate.append((lead, days_ago, days_ago + 6, None))
            return lead
        if lead.ochre_discount_state == 'needed':
            self.L(login, lead).action_ochre_ask_discount()
            self.L('anuj', lead).action_ochre_approve_discount()
        self.L(login, lead).action_ochre_next_stage()                      # offer sent
        if advance_paid:
            self.L(login, lead).write({'ochre_advance_received': lead.ochre_advance_required,
                                       'ochre_advance_utr': '%010d' % (5500000000 + self.next_serial())})
            if advance_confirm:
                self.L('rajeev', lead).action_ochre_confirm_advance()
        if final == 'b3':
            self.backdate.append((lead, days_ago, days_ago + 12, None))
            return lead
        self.L(login, lead).action_ochre_next_stage()                      # booked
        self.backdate.append((lead, days_ago, days_ago + 15, days_ago))
        return lead

    def bookings(self):
        cur, prev, nxt = self.season_cur, self.season_prev, self.season_next
        disc = lambda name, base: (base + 3.0) if self.dealer_partner[name].ochre_tso_id.login == 'pradeep' else base  # noqa: E731
        won_cur = [
            ('Kurukshetra Agri Distributors', 1.0, 4.0, 52), ('Saini Khad Bhandar', 1.2, 3.0, 48), ('Kisan Seva Kendra', 0.9, 2.0, 40),
            ('Karnal Krishi Distributors', 1.1, 4.0, 55), ('Gupta Beej Bhandar', 1.3, 3.5, 44), ('Mittal Agro Traders', 0.8, 2.5, 30),
            ('Kaithal Khad Beej Store', 1.0, 3.0, 38), ('Jai Kisan Agro', 0.7, 2.0, 21),
            ('Yadav Khad Bhandar', 1.2, 4.0, 46), ('Shree Shyam Agro', 0.9, 4.5, 35), ('Rao Krishi Kendra', 0.8, 4.0, 18),
            ('Rewari Kisan Traders', 1.0, 4.5, 33), ('Bawal Agro Centre', 0.6, 3.5, 15),
            ('Rohtak Krishi Distributors', 0.9, 3.5, 50), ('Bahadurgarh Agro', 1.1, 3.0, 27), ('Beri Kisan Store', 0.7, 2.5, 24),
            ('Tyagi Khad Bhandar', 1.0, 3.0, 36), ('Sardar Agro', 0.8, 2.0, 29), ('Budhana Kisan Kendra', 0.9, 3.0, 20),
            ('Baraut Agri Store', 0.8, 2.5, 26), ('Kairana Agro', 0.7, 2.0, 12),
        ]
        for name, scale, d, days in won_cur:
            self.booking(name, cur, self.BASKETS, scale, disc(name, d), 'b4', days)
        # open, current season
        self.booking('Gohana Agri Traders', cur, self.BASKETS, 1.0, 3.0, 'b1', 9)
        self.booking('Kalanaur Khad Store', cur, self.BASKETS, 1.0, 3.0, 'b2', 6)
        o3 = self.booking('Narnaul Agri Distributors', cur, self.BASKETS, 1.3, 9.0, 'b2', 4)
        self.L('pradeep', o3).action_ochre_ask_discount()
        self.hero['discount'] = o3
        o4 = self.booking('Meerut Agro Distributors', cur, self.BASKETS, 1.0, 3.5, 'b3', 5, advance_paid=True, advance_confirm=False)
        self.hero['advance'] = o4
        # Hooda: booking offer made before the licence lapsed
        o5 = self.booking('Hooda Krishi Seva Kendra', cur, self.BASKETS, 1.0, 3.0, 'b3', 8)
        self.hero['expired_booking'] = o5
        self.booking('Kurukshetra Agri Distributors', cur, {'distributor': [('NPK 00:52:34', 40), ('Boron 14.5%', 80)], 'retailer': []},
                     1.0, 3.0, 'b3', 18, advance_paid=False)
        # lost bookings
        for name, days in (('Kalanaur Khad Store', 45), ('Bawal Agro Centre', 37)):
            lb = self.booking(name, cur, self.BASKETS, 0.6, 3.0, 'b2', days)
            self.L(self.tso(self.dealer_partner[name].ochre_district_id.name), lb).action_set_lost(lost_reason_id=self.ref('ochre_phoenix.lost_price').id)
        # previous season, all booked
        prev_days = (self.today - prev.date_end).days
        for i, name in enumerate(['Kurukshetra Agri Distributors', 'Karnal Krishi Distributors', 'Narnaul Agri Distributors', 'Rohtak Krishi Distributors',
                                  'Meerut Agro Distributors', 'Saini Khad Bhandar', 'Gupta Beej Bhandar', 'Yadav Khad Bhandar', 'Rewari Kisan Traders',
                                  'Hooda Krishi Seva Kendra', 'Bahadurgarh Agro', 'Tyagi Khad Bhandar', 'Gohana Agri Traders', 'Kaithal Khad Beej Store']):
            self.booking(name, prev, self.KHARIF, 0.8 + (i % 4) * 0.15, disc(name, 2.0 + i % 3), 'b4', prev_days + 120 - i * 6)
        # next season, pre-season contacts
        for i, (name, final) in enumerate([('Narnaul Agri Distributors', 'b2'), ('Karnal Krishi Distributors', 'b1'), ('Rohtak Krishi Distributors', 'b1'),
                                           ('Saini Khad Bhandar', 'b2'), ('Yadav Khad Bhandar', 'b1')]):
            self.booking(name, nxt, self.KHARIF, 1.0, disc(name, 3.0), final, 3 + i * 2)

    # ---------------------------------------------------------------- meetings
    def make_meetings(self):
        Meeting = self.root['ochre.phoenix.meeting']
        spec = [
            ('ateli', 'Kisan meeting, Ateli', 'kisan_meeting', 'Mahendragarh', 'Ateli', 'kirti', 120, 18000, 62),
            ('narnaul', 'Kisan meeting, Narnaul', 'kisan_meeting', 'Mahendragarh', 'Narnaul', 'kirti', 140, 20000, 34),
            ('rohtak', 'Kisan mela stall, Rohtak', 'mela', 'Rohtak', 'Rohtak', 'kirti', 85, 65000, 48),
            ('pehowa', 'Demo plot field day, Pehowa', 'demo_day', 'Kurukshetra', 'Pehowa', 'amit', 60, 22000, 27),
            ('dealer_meet', 'Dealer meet, Kurukshetra', 'dealer_meet', 'Kurukshetra', 'Thanesar', 'sunil', 35, 45000, 40),
            ('sardhana', 'Kisan meeting, Sardhana', 'kisan_meeting', 'Meerut', 'Sardhana', 'kirti', 70, 15000, 19),
            ('gohana', 'Demo plot field day, Gohana', 'demo_day', 'Sonipat', 'Gohana', 'sandeep', 45, 16000, 12),
            ('kosli', 'Kisan meeting, Kosli', 'kisan_meeting', 'Rewari', 'Kosli', 'kirti', 65, 14000, 7),
        ]
        self.meetings = {}
        for key, name, mtype, dist, village, login, farmers, cost, days in spec:
            self.meetings[key] = Meeting.with_env(self.env_of(login)).create({
                'name': name, 'meeting_type': mtype, 'district_id': self.district[dist].id, 'village': village,
                'user_id': self.u[login].id, 'farmers_attended': farmers, 'cost': cost,
                'date': self.today - timedelta(days=days),
                'notes': 'Shown: WSF for top dressing, micro nutrients, Samundrika. Enquiries entered the same evening.'})
        self.meeting_days = {k: s[8] for k, s in zip([s[0] for s in spec], spec)}

    # ---------------------------------------------------------------- helpline
    def farmer(self, i, days_ago, hours, channel, district, crop, login, final, meeting=None, late=False):
        n = self.next_serial()
        name = '%s %s' % (FIRST[(n * 7) % len(FIRST)], LAST[(n * 3) % len(LAST)])
        town = TOWNS[district][n % 5]
        problem, advice = PROBLEMS[crop]
        received = self.now - timedelta(days=days_ago, hours=hours)
        lead = self.env_of(login)['crm.lead'].create({
            'name': '%s, %s: %s' % (name, town, crop.lower()), 'type': 'opportunity', 'team_id': self.team_helpline.id,
            'stage_id': self.st['k1'].id, 'contact_name': name, 'phone': self.phone(),
            'ochre_party_type': 'farmer', 'ochre_channel': channel, 'ochre_district_id': self.district[district].id,
            'ochre_tehsil': town, 'ochre_problem': problem, 'ochre_received_at': received,
            'ochre_meeting_id': meeting and meeting.id or False, 'user_id': self.u[login].id,
            'ochre_acreage': 2 + (n % 9) * 1.5,
        })
        stage_days = days_ago
        if final == 'k1':
            self.backdate.append((lead, days_ago, days_ago, None))
            return lead
        call_time = received + timedelta(hours=30 if late else 2 + n % 9)
        if final == 'lost':
            self.L(login, lead).with_context(ochre_call_time=call_time).action_ochre_call_not_reached()
            self.L(login, lead).action_ochre_call_not_reached()
            self.L(login, lead).action_set_lost(lost_reason_id=self.ref('ochre_phoenix.lost_unreachable').id)
            self.backdate.append((lead, max(days_ago - 2, 0), days_ago, max(days_ago - 2, 0)))
            return lead
        self.L(login, lead).with_context(ochre_call_time=call_time).action_ochre_call_reached()
        self.L(login, lead).action_ochre_next_stage()                      # called back
        if final == 'k2':
            self.backdate.append((lead, max(days_ago - 1, 0), days_ago, None))
            return lead
        self.L(login, lead).write({'ochre_crop_ids': [(6, 0, [self.crop[crop].id])], 'ochre_advice': advice})
        self.L(login, lead).action_ochre_next_stage()                      # advice given
        if final == 'k3':
            self.backdate.append((lead, max(days_ago - 1, 0), days_ago, None))
            return lead
        dealers = [p for p in self.dealer_partner.values() if p.ochre_district_id.name == district and p.ochre_fert_licence_valid and p.ochre_fert_licence_valid >= self.today]
        dealer = dealers[n % len(dealers)] if dealers else list(self.dealer_partner.values())[0]
        self.L(login, lead).write({'ochre_dealer_partner_id': dealer.id})
        self.L(login, lead).action_ochre_next_stage()                      # linked
        closed = max(days_ago - 1, 0)
        self.backdate.append((lead, closed, days_ago, closed))
        return lead

    def helpline(self):
        dists = list(self.district)
        rabi = ['Wheat', 'Wheat', 'Mustard', 'Potato', 'Vegetables', 'Sugarcane']
        if self.season_cur.name.startswith('Kharif'):
            rabi = ['Paddy', 'Paddy', 'Cotton', 'Bajra', 'Vegetables', 'Maize']
        channels = ['youtube', 'youtube', 'toll_free', 'youtube', 'whatsapp', 'toll_free', 'youtube', 'whatsapp', 'toll_free', 'instagram', 'youtube', 'website']
        agents = ['neha', 'pooja']
        i = 0
        # 56 direct enquiries over 45 days
        for k in range(56):
            days = 45 - int(k * 45 / 56)
            if days <= 1:
                final = 'k1'
            elif days <= 3:
                final = ['k2', 'k3', 'k1'][k % 3]
            elif k % 9 == 4:
                final = 'lost'
            elif k % 11 == 7:
                final = 'k3'
            else:
                final = 'k4'
            self.farmer(i, days, (k * 5) % 20, channels[k % len(channels)], dists[(k * 5) % len(dists)], rabi[k % len(rabi)],
                        agents[k % 2], final, late=(k % 13 == 5))
            i += 1
        # past call-back time, not called
        for k, (days, hours, ch, dist) in enumerate([(2, 3, 'youtube', 'Mahendragarh'), (1, 9, 'toll_free', 'Rohtak'),
                                                      (3, 2, 'whatsapp', 'Meerut'), (1, 14, 'youtube', 'Karnal')]):
            lead = self.farmer(i, days, hours, ch, dist, rabi[k], agents[k % 2], 'k1')
            if k == 0:
                self.hero['sla'] = lead
            i += 1
        # meeting enquiries
        per = {'ateli': 8, 'narnaul': 9, 'rohtak': 3, 'pehowa': 5, 'sardhana': 3, 'gohana': 3, 'kosli': 3}
        won_share = {'rohtak': 0}
        for key, count in per.items():
            mt = self.meetings[key]
            md = self.meeting_days[key]
            for k in range(count):
                if key in won_share:
                    final = 'k3' if k == 0 else 'lost'
                else:
                    final = 'k4' if k % 4 != 3 else ('k3' if md < 15 else 'lost')
                self.farmer(i, md, 4 + k, 'kisan_meeting', mt.district_id.name, rabi[k % len(rabi)], agents[k % 2], final, meeting=mt)
                i += 1

    # ---------------------------------------------------------------- finish
    def apply_backdates(self):
        cr = self.root.cr
        self.root.flush_all()
        for lead, stage_days, create_days, closed_days in self.backdate:
            stage_dt = self.now - timedelta(days=stage_days)
            create_dt = self.now - timedelta(days=create_days)
            cr.execute('UPDATE crm_lead SET create_date=%s, date_open=%s, date_last_stage_update=%s WHERE id=%s',
                       (create_dt, create_dt, stage_dt, lead.id))
            if closed_days is not None:
                cr.execute('UPDATE crm_lead SET date_closed=%s WHERE id=%s', (self.now - timedelta(days=closed_days), lead.id))
        self.root.invalidate_all()

    def close_noise(self):
        Act = self.root['mail.activity']
        keep = {self.hero[k].id for k in ('credit_head', 'credit_director', 'discount') if k in self.hero}
        leads = self.root['crm.lead'].with_context(active_test=False).search([('ochre_kind', '!=', False)])
        acts = Act.search([('res_model', '=', 'crm.lead'), ('res_id', 'in', leads.ids)])
        old = acts.filtered(lambda a: a.res_id not in keep and (
            self.root['crm.lead'].browse(a.res_id).ochre_kind != 'farmer'
            or (self.root['crm.lead'].browse(a.res_id).date_closed or self.now) < self.now - timedelta(days=5)))
        old.unlink()

    def run(self):
        for login, user in self.u.items():
            if not user:
                raise ValueError('Demo user %s missing; run the setup first.' % login)
        self.make_meetings()
        for row in DEALERS:
            self.appoint_dealer(row)
        self.dealer_pipeline()
        self.bookings()
        self.lapse_licences()
        self.helpline()
        self.apply_backdates()
        self.close_noise()
        self.root['crm.lead']._cron_ochre_daily()
        self.root['ir.config_parameter'].set_str('ochre_phoenix.demo_loaded_at', fields.Datetime.to_string(self.now))
        self.root['ir.config_parameter'].set_str('ochre_phoenix.demo_heroes', ','.join('%s:%s' % (k, v.id) for k, v in self.hero.items()))


def load(env):
    env = env(su=True)
    if is_loaded(env):
        return False
    before = {m: env[m].with_context(active_test=False).search([], order='id desc', limit=1).id or 0 for m in TRACKED}
    Demo(env).run()
    rows = []
    for m in TRACKED:
        new = env[m].with_context(active_test=False).search([('id', '>', before[m])])
        rows += [{'res_model': m, 'res_id': i} for i in new.ids]
    env['ochre.phoenix.demo.record'].create(rows)
    env['mail.mail'].search([('state', 'in', ('outgoing', 'exception'))]).unlink()
    _logger.info('ochre_phoenix demo: %s records created', len(rows))
    return True


def unload(env):
    env = env(su=True)
    Rec = env['ochre.phoenix.demo.record']
    tracked = {}
    for r in Rec.search([]):
        tracked.setdefault(r.res_model, []).append(r.res_id)
    loaded_at = env['ir.config_parameter'].get_str('ochre_phoenix.demo_loaded_at', '')
    Lead = env['crm.lead'].with_context(active_test=False)
    Partner = env['res.partner'].with_context(active_test=False)
    partners = Partner.browse(tracked.get('res.partner', [])).exists()
    leads = Lead.browse(tracked.get('crm.lead', [])).exists()
    leads |= Lead.search([('partner_id', 'in', partners.ids)])
    meetings = env['ochre.phoenix.meeting'].browse(tracked.get('ochre.phoenix.meeting', [])).exists()
    if meetings:
        leads |= Lead.search([('ochre_meeting_id', 'in', meetings.ids)])
    if loaded_at:
        leads |= Lead.search([('ochre_kind', '!=', False), ('create_date', '>=', loaded_at)])
        partners |= Partner.search([('ochre_dealer_state', '!=', False), ('create_date', '>=', loaded_at)])
    env['mail.activity'].search(['|', '&', ('res_model', '=', 'crm.lead'), ('res_id', 'in', leads.ids),
                                 '&', ('res_model', '=', 'res.partner'), ('res_id', 'in', partners.ids)]).unlink()
    env['ochre.phoenix.override'].search([('lead_id', 'in', leads.ids)]).unlink()
    env['ochre.phoenix.booking.line'].search([('lead_id', 'in', leads.ids)]).unlink()
    env['ochre.phoenix.visit'].search([('lead_id', 'in', leads.ids)]).unlink()
    leads.with_context(ochre_skip_gate=True).unlink()
    meetings.unlink()
    for p in partners.filtered(lambda p: p.parent_id).exists() | partners.filtered(lambda p: not p.parent_id).exists():
        if not p.exists():
            continue
        try:
            with env.cr.savepoint():
                p.unlink()
        except Exception:  # noqa: BLE001
            p.write({'active': False, 'ochre_dealer_state': False})
    Rec.search([]).unlink()
    env['ir.config_parameter'].set_str('ochre_phoenix.demo_loaded_at', False)
    env['ir.config_parameter'].set_str('ochre_phoenix.demo_heroes', False)
    _logger.info('ochre_phoenix demo removed')
    return True


HERO_TEXT = [
    ('credit_head', 'sunil', 'Approve the ₹3 L credit on %s. amit cannot approve his own request.'),
    ('credit_director', 'anuj', 'Credit of ₹8 L on %s: sunil is refused above ₹5 L, anuj approves.'),
    ('deposit', 'rajeev, then sunil', 'Confirm the ₹25,000 deposit on %s, then Move to next stage: Appointed. Print the appointment letter.'),
    ('territory', 'anuj', '%s: Appointed is refused, another distributor in Kurukshetra. Director override with a reason.'),
    ('licence', 'sandeep, then anuj', '%s: KYC refused, licence expired. Director override is refused too.'),
    ('discount', 'anuj, then pradeep', '%s: 9%% scheme discount. pradeep cannot send the offer; anuj approves, pradeep moves to Offer sent.'),
    ('advance', 'rajeev, then vivek', 'Confirm the advance on %s, then vivek books it. Booked value on the Sales Desk moves.'),
    ('expired_booking', 'sandeep, then anuj', '%s: Booked is refused, dealer licence lapsed; no override.'),
    ('sla', 'neha', '%s came through the Kisan Dharohar bulletin and is past call-back time. Farmer reached, advice, link to a dealer.'),
]


def waiting_html(env):
    raw = env['ir.config_parameter'].sudo().get_str('ochre_phoenix.demo_heroes', '')
    ids = dict(x.split(':') for x in raw.split(',') if ':' in x)
    Lead = env['crm.lead'].sudo().with_context(active_test=False)
    rows = []
    for key, who, text in HERO_TEXT:
        if key not in ids:
            continue
        lead = Lead.browse(int(ids[key])).exists()
        if not lead:
            continue
        state = lead.stage_id.name + (' (done)' if lead.won_status == 'won' else '')
        rows.append('<tr><td style="padding:3px 10px 3px 0"><b>%s</b></td><td style="padding:3px 10px 3px 0">%s</td><td style="padding:3px 0;color:#5b6577">%s</td></tr>'
                    % (who, text % lead.name, state))
    if not rows:
        return ''
    return '<h3>Waiting for the presenter</h3><table>%s</table>' % ''.join(rows)
