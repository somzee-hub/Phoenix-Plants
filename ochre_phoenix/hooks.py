import logging
from datetime import date

from odoo import tools

_logger = logging.getLogger(__name__)

PASSWORD = '1234'

# login, name, role group, districts (field executives)
USERS = [
    ('anuj', 'Anuj Chaudhary', 'group_director', []),
    ('sunil', 'Sunil Malik', 'group_sales_head', []),
    ('amit', 'Amit Saini', 'group_field_exec', ['Kurukshetra', 'Karnal', 'Kaithal']),
    ('pradeep', 'Pradeep Yadav', 'group_field_exec', ['Mahendragarh', 'Rewari']),
    ('sandeep', 'Sandeep Hooda', 'group_field_exec', ['Rohtak', 'Jhajjar', 'Sonipat']),
    ('vivek', 'Vivek Tyagi', 'group_field_exec', ['Meerut', 'Muzaffarnagar', 'Baghpat', 'Shamli']),
    ('kavita', 'Kavita Sharma', 'group_helpline_head', []),
    ('neha', 'Neha Rani', 'group_helpline', []),
    ('pooja', 'Pooja Gautam', 'group_helpline', []),
    ('rajeev', 'Rajeev Goel', 'group_accounts', []),
    ('kirti', 'Kirti Bansal', 'group_marketing', []),
    ('manish', 'Manish Arora', 'group_support', []),
]

DISTRICTS = [
    ('Kurukshetra', 'HR', 'Haryana North'), ('Karnal', 'HR', 'Haryana North'), ('Kaithal', 'HR', 'Haryana North'),
    ('Mahendragarh', 'HR', 'Haryana South'), ('Rewari', 'HR', 'Haryana South'),
    ('Rohtak', 'HR', 'Haryana Central'), ('Jhajjar', 'HR', 'Haryana Central'), ('Sonipat', 'HR', 'Haryana Central'),
    ('Meerut', 'UP', 'West UP'), ('Muzaffarnagar', 'UP', 'West UP'), ('Baghpat', 'UP', 'West UP'), ('Shamli', 'UP', 'West UP'),
]

CROPS = [('Wheat', 'rabi'), ('Mustard', 'rabi'), ('Potato', 'rabi'), ('Sugarcane', 'all'), ('Paddy', 'kharif'),
         ('Cotton', 'kharif'), ('Bajra', 'kharif'), ('Vegetables', 'all'), ('Moong', 'zaid'), ('Maize', 'kharif')]

# name, line, pack, price per pack (indicative, to confirm with the client)
PRODUCTS = [
    ('Bharat N.P.K.', 'primary', '50 kg bag', 1450), ('Mono SSP', 'primary', '50 kg bag', 520),
    ('Mono SSP+', 'primary', '50 kg bag', 640), ('Bharat Potash', 'primary', '50 kg bag', 1750),
    ('Phino-Potash', 'primary', '25 kg bag', 980),
    ('NPK 19:19:19', 'wsf', '25 kg bag', 3900), ('NPK 18:28:10', 'wsf', '25 kg bag', 3600),
    ('NPK 12:61:00', 'wsf', '25 kg bag', 4400), ('NPK 00:52:34', 'wsf', '25 kg bag', 4900),
    ('NPK 13:00:45', 'wsf', '25 kg bag', 3700), ('NPK 20:20:20', 'wsf', '25 kg bag', 3950),
    ('NPK 00:00:50', 'wsf', '25 kg bag', 3300),
    ('Zinc Sulphate Monohydrate', 'micro', '10 kg bag', 950), ('Boron 14.5%', 'micro', '5 kg pack', 1100),
    ('Sulphur 90%', 'micro', '10 kg bag', 820), ('Bentonite Sulphur', 'micro', '10 kg bag', 760),
    ('Magnesium Sulphate', 'micro', '25 kg bag', 600), ('Multi-Micronutrient Mixture', 'micro', '5 kg pack', 690),
    ('Samundrika', 'advance', '1 kg pack', 480), ('Complete Dose', 'advance', '1 kg pack', 520),
    ('Phino-Gold', 'advance', '1 kg pack', 560), ('Ultrador', 'advance', '1 kg pack', 740),
    ('Raiser-90', 'advance', '1 kg pack', 450),
]

GST_CHARS = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'


def gstin(state_code, pan):
    """Placeholder GSTIN with a valid check digit."""
    base = '%s%s1Z' % (state_code, pan)
    total = 0
    for i, ch in enumerate(base):
        v = GST_CHARS.index(ch) * (2 if i % 2 else 1)
        total += v // 36 + v % 36
    return base + GST_CHARS[(36 - total % 36) % 36]


def seasons_for(today):
    """Previous, current and next season, Rabi Oct-Mar and Kharif Apr-Sep."""
    def season_at(d):
        if d.month >= 10:
            return ('Rabi %s-%s' % (d.year, str(d.year + 1)[2:]), date(d.year, 10, 1), date(d.year + 1, 3, 31))
        if d.month <= 3:
            return ('Rabi %s-%s' % (d.year - 1, str(d.year)[2:]), date(d.year - 1, 10, 1), date(d.year, 3, 31))
        return ('Kharif %s' % d.year, date(d.year, 4, 1), date(d.year, 9, 30))
    cur = season_at(today)
    prev = season_at(date.fromordinal(cur[1].toordinal() - 1))
    nxt = season_at(date.fromordinal(cur[2].toordinal() + 1))
    return prev, cur, nxt


def _test_mode():
    return bool(tools.config.get('test_enable'))


def setup_company(env):
    company = env.ref('base.main_company')
    india = env.ref('base.in')
    up = env['res.country.state'].search([('country_id', '=', india.id), ('code', '=', 'UP')], limit=1)
    inr = env.ref('base.INR')
    if not inr.active:
        inr.active = True
    vals = {
        'name': 'Phoenix Plants Lifesaver Pvt. Ltd.',
        'street': 'Demo address line, Sector 00', 'street2': False,
        'city': 'Noida', 'zip': '201301', 'state_id': up.id, 'country_id': india.id,
        'phone': '+91 00000 00000', 'email': 'info@example.com', 'website': False,
        'vat': gstin('09', 'AAACP0000A'),
    }
    company.write(vals)
    if company.currency_id != inr:
        try:
            with env.cr.savepoint():
                company.currency_id = inr
        except Exception as e:  # noqa: BLE001
            _logger.warning('Could not switch company currency to INR: %s', e)


def setup_admin(env):
    admin = env.ref('base.user_admin')
    admin.write({'login': 'ochre', 'name': 'Ochre Admin', 'password': PASSWORD, 'email': 'ochre@example.com',
                 'notification_type': 'inbox'})
    admin.partner_id.write({'phone': False})


def setup_masters(env):
    india = env.ref('base.in')
    State = env['res.country.state']
    District = env['ochre.phoenix.district'].sudo().with_context(active_test=False)
    for name, st, zone in DISTRICTS:
        state = State.search([('country_id', '=', india.id), ('code', '=', st)], limit=1)
        if not District.search([('name', '=', name)]):
            District.create({'name': name, 'state_id': state.id, 'zone': zone})
    Crop = env['ochre.phoenix.crop'].sudo()
    for name, season in CROPS:
        if not Crop.search([('name', '=', name)]):
            Crop.create({'name': name, 'season': season})
    Product = env['product.template'].sudo().with_context(active_test=False)
    for name, line, pack, price in PRODUCTS:
        if not Product.search([('name', '=', name), ('ochre_line', '!=', False)]):
            Product.create({'name': name, 'ochre_line': line, 'ochre_pack': pack, 'list_price': price,
                            'sale_ok': True, 'purchase_ok': False, 'type': 'consu'})
    from odoo import fields
    today = fields.Date.context_today(env['res.users'])
    prev, cur, nxt = seasons_for(today)
    Season = env['ochre.phoenix.season'].sudo().with_context(active_test=False)
    targets = {prev[0]: 9000000, cur[0]: 12500000, nxt[0]: 15000000}
    for name, start, end in (prev, cur, nxt):
        if not Season.search([('name', '=', name)]):
            Season.create({'name': name, 'date_start': start, 'date_end': end, 'target_amount': targets[name]})
    # Standard CRM stages that belong to no team would show in every pipeline
    Stage = env['crm.stage'].sudo()
    for xid in ('crm.stage_lead1', 'crm.stage_lead2', 'crm.stage_lead3', 'crm.stage_lead4'):
        st = env.ref(xid, raise_if_not_found=False)
        if st and not env['crm.lead'].sudo().with_context(active_test=False).search_count([('stage_id', '=', st.id)]):
            try:
                with env.cr.savepoint():
                    st.unlink()
            except Exception:  # noqa: BLE001
                st.team_ids = [(6, 0, [env.ref('sales_team.team_sales_department').id])]
    default_team = env.ref('sales_team.team_sales_department', raise_if_not_found=False)
    if default_team and default_team.active:
        try:
            with env.cr.savepoint():
                default_team.active = False
        except Exception:  # noqa: BLE001
            pass


def setup_users(env):
    Users = env['res.users'].sudo().with_context(active_test=False, no_reset_password=True)
    District = env['ochre.phoenix.district'].sudo()
    users = {}
    clear = [env.ref('ochre_phoenix.%s' % g).id for g in (
        'group_director', 'group_sales_head', 'group_field_exec', 'group_helpline_head', 'group_helpline',
        'group_accounts', 'group_marketing', 'group_support')]
    lang = 'en_IN' if env['res.lang'].with_context(active_test=False).search([('code', '=', 'en_IN'), ('active', '=', True)]) else False
    for login, name, group, districts in USERS:
        user = Users.search([('login', '=', login)], limit=1)
        vals = {'name': name, 'email': '%s@example.com' % login, 'notification_type': 'inbox', 'active': True}
        if lang:
            vals['lang'] = lang
        if not user:
            user = Users.create(dict(vals, login=login, password=PASSWORD))
        else:
            user.write(vals)
        cmds = [(3, gid) for gid in clear] + [(4, env.ref('ochre_phoenix.%s' % group).id)]
        user.write({'group_ids': cmds})
        user.partner_id.write({'phone': False, 'email': '%s@example.com' % login})
        for d in districts:
            District.search([('name', '=', d)]).write({'tso_id': user.id})
        users[login] = user
    teams = {
        'ochre_phoenix.team_dealer': ('sunil', ['amit', 'pradeep', 'sandeep', 'vivek']),
        'ochre_phoenix.team_booking': ('sunil', ['amit', 'pradeep', 'sandeep', 'vivek']),
        'ochre_phoenix.team_helpline': ('kavita', ['neha', 'pooja']),
    }
    for xid, (leader, members) in teams.items():
        team = env.ref(xid)
        team.write({'user_id': users[leader].id})
        existing = team.crm_team_member_ids.mapped('user_id')
        for m in members:
            if users[m] not in existing:
                env['crm.team.member'].sudo().create({'crm_team_id': team.id, 'user_id': users[m].id})
    # inbox only, nothing leaves the server
    env['res.users'].sudo().search([('share', '=', False)]).write({'notification_type': 'inbox'})
    env['mail.mail'].sudo().search([('state', 'in', ('outgoing', 'exception'))]).unlink()
    return users


def setup_all(env):
    env = env(su=True)
    setup_company(env)
    setup_admin(env)
    setup_masters(env)
    return setup_users(env)


def post_init_hook(env):
    if _test_mode():
        _logger.info('ochre_phoenix: test run detected, leaving the database standard. Load demo data from Configuration, Demo Data.')
        return
    setup_all(env)
    from . import demo_loader
    try:
        with env.cr.savepoint():
            demo_loader.load(env)
            _logger.info('ochre_phoenix: demo data loaded')
    except Exception:  # noqa: BLE001
        _logger.exception('ochre_phoenix: demo data could not be loaded; use Configuration, Demo Data, Load')
