![Ochre](static/src/img/ochre-logo.png)

# Agri Sales CRM by Ochre: Phoenix Plants Lifesaver demo (Odoo 20)

Module `ochre_phoenix`, version 20.0.1.0.0, licence OPL-1, author Ochre Tech and Marketing Pvt Ltd (ochre.digital).

## 1. What it is

A CRM-only Odoo 20 demo built for Phoenix Plants Lifesaver Pvt. Ltd. (phoenixplantslifesaverpvtltd.com), the Noida agri-input company founded in 2019 that sells primary fertilizers (Bharat N.P.K., Mono SSP, Bharat Potash), water soluble NPK grades, micro nutrients and advance fertilizers (Samundrika, Phino-Gold, Ultrador, Raiser-90) to farmers through distributors and retailers, with a toll-free Kisan helpline, WhatsApp, the Kisan Dharohar bulletin on YouTube and Kisan meetings in Haryana and western UP.

It runs three pipelines inside the standard CRM app:

- **Dealer Network**: retailer and distributor appointment, from first visit to KYC, fertilizer licence, credit approval, security deposit and appointment letter.
- **Season Bookings**: Rabi and Kharif pre-season bookings from appointed dealers, with product lines, scheme discount limits and booking advance.
- **Kisan Helpline**: farmer enquiries from every channel, call-back time, crop advice and referral to an appointed dealer in the farmer's district.

It depends only on `crm` and `product` (plus `mail`), so the customer licenses CRM alone. The same zip installs on Community and Enterprise. Reusable for any fertilizer, seed or crop protection company in India; client names and data live only in the demo loader.

## 2. The two questions the demo answers

1. Where is every dealer, booking and farmer enquiry, and who is sitting on it?
2. How much of the season is booked, and what is stopping the rest?

## 3. Pain points mapped

| Pain in an agri-input sales business | Where it lives |
|---|---|
| Dealers appointed without a valid fertilizer authorisation | KYC gate: licence number and validity required, expired licence blocks with no override; appointment gate checks again |
| Credit given on a phone call | Credit limit requested by the field executive, approved by the Sales Head up to ₹5 L and by a Director above; the requester cannot approve |
| Security deposit promised, never collected | Appointment needs the deposit confirmed by Accounts with a payment reference; only Accounts can confirm money |
| Two distributors fighting in one district | Appointment gate flags an existing distributor in the district; a Director can override with a written reason, logged and counted |
| Scheme discounts creep up season after season | Discount above 5% cannot go out as an offer until a Director approves it |
| Bookings taken from dealers whose licence lapsed | Booking gate checks the dealer licence on the day; no override |
| Booking without advance, stock planned on air | Booking needs 10% advance confirmed by Accounts |
| Farmer calls not returned | Call-back time of 24 hours on every enquiry, past-time list on the Sales Desk |
| Farmer advice given, sale never followed | Enquiry closes only when linked to an appointed dealer in the farmer's district; the dealer's field executive gets a follow-up task |
| Field executives not visiting prospects | Visit log on every prospect, stage cannot move without a visit, prospects not visited in 30 days on the Sales Desk |
| Kisan meetings with no measure of return | Every enquiry links to its meeting: cost per enquiry and conversions per meeting |
| Dealer licences expire unnoticed | Daily job opens a renewal task 30 days before expiry for the field executive |
| Owner has no single view | Sales Desk |

Process lines:
- Dealer: New prospect, Shop visited, KYC and licence, Credit approved, Appointed.
- Booking: Pre-season contact, Requirement taken, Offer sent, Booked.
- Helpline: New enquiry, Called back, Advice given, Linked to dealer.

## 4. Access levels and users

| Level | Who | What |
|---|---|---|
| L1 | `ochre` (Ochre Admin) | Odoo Settings and user management. Never given to the customer. |
| L2 | Director | Everything, credit above ₹5 L, discounts above 5%, gate overrides (not licence), Give Access, Settings, Demo Data. No Odoo admin rights. |
| L3 | Sales Head, Helpline Head, Accounts | Their area in full; Sales Head approves credit up to ₹5 L and appoints dealers; Accounts confirms deposits and advances |
| L4 | Field Executive, Helpline Executive, Marketing | Field executives see only their own prospects and bookings (server-side); helpline sees every farmer enquiry; marketing reads every lead and runs Kisan meetings |
| Support | View only | Reads every record, changes nothing. For IT, auditors, Ochre support. |

Password for every user: `1234`.

| Login | Name | Role | Level |
|---|---|---|---|
| ochre | Ochre Admin | Odoo administrator | L1 |
| anuj | Anuj Chaudhary | Director | L2 |
| sunil | Sunil Malik | Sales Head | L3 |
| amit | Amit Saini | Field Executive: Kurukshetra, Karnal, Kaithal | L4 |
| pradeep | Pradeep Yadav | Field Executive: Mahendragarh, Rewari | L4 |
| sandeep | Sandeep Hooda | Field Executive: Rohtak, Jhajjar, Sonipat | L4 |
| vivek | Vivek Tyagi | Field Executive: Meerut, Muzaffarnagar, Baghpat, Shamli | L4 |
| kavita | Kavita Sharma | Helpline Head | L3 |
| neha | Neha Rani | Helpline Executive | L4 |
| pooja | Pooja Gautam | Helpline Executive | L4 |
| rajeev | Rajeev Goel | Accounts | L3 |
| kirti | Kirti Bansal | Marketing Executive | L4 |
| manish | Manish Arora | Support, view only | |

Licensed users in the demo: 12 internal users for the customer, plus the Ochre admin. All names are invented; the website publishes no director names. This is a CRM-only build, so no employee records are created.

Give Access (CRM, Configuration, Agri Sales, Give Access): the Director picks an existing or new user, one role, and for field executives the districts they cover, with a live preview of what that covers. Directors and the Ochre admin cannot be changed here. Users and roles lists every user with a Change access button.

## 5. Install

1. Create the database with country India, or set the company country to India first.
2. Odoo.sh: put the `ochre_phoenix` folder (unzipped) at the root of the branch and push. Development builds run Odoo's tests; the module detects the test run and stays standard (`admin` / `admin`, no demo). Then open CRM, Configuration, Agri Sales, Demo Data, Load. For the client demo use a staging branch or a fresh database without Odoo demo data.
3. Self-hosted: copy `ochre_phoenix` into the addons path, restart, then `odoo-bin -c odoo.conf -d <db> -i ochre_phoenix --stop-after-init`.
4. Odoo Online cannot install a module with Python code. Use Odoo.sh or a self-hosted server.

On a normal install the module renames `admin` to `ochre` with password `1234`, sets the company identity and rupee currency, creates the users, districts, crops, seasons and the 23 products, removes the four generic CRM stages, opens the CRM app on the Sales Desk and loads the demo season.

## 6. Dummy identity, no outgoing mail

The company name and town are the prospect's. The address line, email, phone and GSTIN are placeholders (`info@example.com`, `+91 00000 00000`, a GSTIN with a valid check digit that belongs to no one). Every user, dealer and farmer email is on example.com and every phone is a `+91 00000` number. All users receive notifications inside Odoo only, and queued mail is deleted after install and after each load. Dealers and farmers are invented but regionally real (Haryana and western UP towns).

## 7. Demo data

CRM, Configuration, Agri Sales, Demo Data (Director and Ochre admin):

- Load: builds the season below in about 15 to 25 seconds.
- Reload: removes and loads again, dated from today. Use it the evening before or the morning of the demo, and after any module upgrade, so call-back times, licence dates and ageing read true.
- Remove: deletes every dealer, prospect, booking, enquiry, visit, meeting and override the demo created, plus records raised against demo dealers during the demo. Users, products, districts, seasons, stages and settings stay.

The season holds 26 appointed dealers in 12 districts, 15 open dealer prospects and 5 lost (3 to longer competitor credit), 35 won bookings (21 this Rabi worth ₹70 L against a ₹1.25 Cr target, 14 last Kharif worth ₹67 L), 6 open Rabi offers worth ₹32 L, 5 Kharif pre-season contacts, 94 farmer enquiries over 45 days (69 linked to dealers), 8 Kisan meetings and 62 field visits. Rates per pack are indicative.

| Record | Login | Stage | Shows |
|---|---|---|---|
| Kaushik Agri Centre, Siwan | amit, sunil | KYC and licence | ₹3 L credit waiting the Sales Head |
| Haryana Kisan Distributors, Taraori | sunil, anuj | KYC and licence | ₹8 L credit, above the Sales Head limit |
| Ateli Agro Traders, Ateli | rajeev, sunil | Credit approved | ₹25,000 deposit paid, not confirmed |
| Thanesar Agro Distributors, Shahabad | sunil, anuj | Credit approved | Second distributor in Kurukshetra |
| Maa Durga Agro, Bahadurgarh | sandeep, anuj | Shop visited | Licence expired 2 months ago, no override |
| Shivam Krishi Kendra, Kharkhoda | sandeep | Shop visited | Licence, GSTIN, PAN and photo not collected |
| Rewari Agri Inputs, Dharuhera | pradeep | Shop visited | GSTIN and photo missing (Director may override those) |
| Vivek's five prospects | vivek | New prospect | 35 to 59 days with no visit |
| Narnaul Agri Distributors, Rabi | pradeep, anuj | Requirement taken | 9% scheme discount waiting the Director |
| Meerut Agro Distributors, Rabi | rajeev, vivek | Offer sent | Advance paid, not confirmed |
| Hooda Krishi Seva Kendra, Rabi | sandeep | Offer sent | Dealer licence lapsed 6 days ago; booking blocked |
| Kurukshetra Agri Distributors, Rabi top-up | amit | Offer sent | 18 days, no advance |
| Beri Kisan Store, Sardar Agro | | Appointed | Licence expiring in 12 and 20 days, renewal tasks open |

Waiting for the presenter (each usable once; the list also shows on the Demo Data screen):

1. sunil: approve Kaushik's ₹3 L credit. amit cannot approve his own request.
2. sunil then anuj: Haryana Kisan's ₹8 L credit, refused for sunil, approved by anuj.
3. rajeev then sunil: confirm Ateli's deposit, Move to next stage, print the appointment letter.
4. sunil then anuj: Thanesar refused (territory), anuj overrides with a reason.
5. sandeep then anuj: Maa Durga refused at KYC, override refused too.
6. anuj then pradeep: approve Narnaul's 9% discount; pradeep sends the offer.
7. rajeev then vivek: confirm Meerut's advance, vivek books it; Booked value on the Sales Desk moves from ₹70.1 L to ₹81.2 L.
8. sandeep: Hooda booking refused, licence lapsed; no override.
9. neha: the YouTube bulletin enquiry from Ateli past call-back time. Farmer reached, advice, link to a dealer outside the district (refused), then in the district; pradeep gets the follow-up task.

Written into the history:

- The Kisan Dharohar bulletin on YouTube is the top helpline channel, about a third of enquiries.
- Kisan meetings at Ateli and Narnaul cost about ₹2,000 to ₹2,200 per enquiry; the Rohtak mela stall cost about ₹21,700 per enquiry and produced no dealer link.
- Pradeep's bookings carry 6 to 7.5% scheme discounts against 2 to 4% for the others, each one approved by the Director.
- Three of five lost dealer prospects went to competitors offering longer credit.
- Vivek has five prospects in western UP with no visit in over a month.

## 8. Sales Desk

The CRM app opens on the Sales Desk (also CRM, Sales Desk). Rows: Dealer network, Season bookings, Kisan helpline, Field work; then each pipeline by stage and the records stuck longest with what is stopping each one. Every number opens the records behind it. Money tiles show only to the Director, Sales Head and Accounts. Director overrides are counted. Amounts in lakh and crore. Phone width checked.

## 9. Settings worth knowing

CRM, Configuration, Agri Sales, Settings (Director). Stored as system parameters `ochre_phoenix.*`.

| Setting | Default |
|---|---|
| Sales Head can approve credit up to | ₹5,00,000 |
| Security deposit, distributor | ₹1,00,000 |
| Security deposit, retailer or FPO | ₹25,000 |
| Scheme discount without approval, up to | 5% |
| Booking advance | 10% of booking value |
| Call back a farmer within | 24 hours |
| Warn before dealer licence lapses | 30 days |
| Flag prospects not visited for | 30 days |

Districts with their field executive, seasons with targets, crops and products with pack and rate are editable under the same menu. Stages are editable in standard CRM; each carries its gate and the role allowed to move into it.

## 10. How the figures are worked out

- Booking value: packs x rate per pack x (1 minus scheme discount). Advance due: booking value x advance percent.
- Booked against target: won bookings of the season over the season target.
- Call-back time: enquiry received plus the call-back hours; met, late or past time.
- Cost per enquiry: meeting cost over enquiries captured at that meeting.
- Licence states: expired before today, expiring within the warning days.

Values to confirm with Phoenix:

1. Pack sizes and dealer rates per product (the website gives none).
2. Credit limits by dealer type and who approves them.
3. Security deposit amounts and whether FPOs pay one.
4. Scheme discount limits per season and product line.
5. Booking advance percent and whether it applies to every season.
6. Districts and field executive territories, and whether UP and Haryana are run separately.
7. Call-back time the helpline commits to.
8. Whether insecticide licences matter (if they sell crop protection, the KYC gate can require them).

## 11. Demo run sheet (about 45 minutes)

Use two browsers: one as `anuj` (Director), one switching between the other logins.

1. (anuj, 5 min) Sales Desk. Read the two questions. Stuck at a gate, Licences lapsing, Booked against target, Past call-back time. Click the pipeline strips.
2. (amit, sunil, anuj, 7 min) Dealer Network: Kaushik and Haryana Kisan. amit cannot approve his own credit; sunil approves ₹3 L, is refused on ₹8 L; anuj approves.
3. (rajeev, sunil, 5 min) Ateli: sunil cannot appoint before the deposit; rajeev confirms; sunil appoints; print the appointment letter.
4. (sunil, anuj, sandeep, 6 min) Thanesar: territory refused, anuj overrides with a reason (counted on the Sales Desk). Maa Durga: licence expired, anuj's override refused.
5. (pradeep, anuj, rajeev, vivek, 8 min) Season Bookings: Narnaul 9% discount, pradeep refused, anuj approves. Meerut advance: rajeev confirms, vivek books, print the booking confirmation. Hooda: lapsed licence, no booking. Back to the Sales Desk: Booked value has moved.
6. (neha, pradeep, 7 min) Kisan Helpline: past call-back list, the YouTube enquiry from Ateli, reached, advice, link to a dealer; pradeep's task appears. Kisan meetings: cost per enquiry, Narnaul against the Rohtak mela.
7. (anuj, 4 min) Appointed dealers with licence status, Field visits by executive (Vivek's gap). Give Access: make kirti Support view only and show the preview. Close on the Sales Desk.

## 12. Tested

Odoo 20.0 Community, source of 9 Dec 2026, Python 3.13, PostgreSQL 16.

- Fresh install on a database with country India: no errors or warnings from the module; demo loads in the install.
- 71 role checks as the real users: own-records scope, every gate both ways, maker and checker on credit, Accounts-only money confirmation, Sales Head limit, Director-only discounts and overrides, no override on licences, support view only, marketing read only on dealers, helpline scope, Give Access, Settings, Sales Desk money hidden from executives, no customer user with admin rights. All pass.
- Three PDF reports render: dealer appointment letter, season booking confirmation, dealer KYC sheet.
- Remove, Load and Reload as the Director: every demo record goes, counts identical after reload, no mail queued.
- Browser sweep of every menu and first record as Director, Ochre admin, Sales Head, field executive, helpline, Accounts, marketing and support: no errors on the menus each role sees. Sales Desk checked at phone width.

Not tested: Enterprise and Odoo.sh builds, multi-company, real mail server. The test box had no internet and an unpatched wkhtmltopdf, so reports showed no company header and footer there.

## 13. Checklist before a client demo

1. Staging database on the edition the client will buy, country India.
2. Install the module and check the log.
3. Upload the client's logo on the company.
4. Reload demo data the evening before or the morning of the demo.
5. Copy the database and rehearse on the copy.
6. Open the Sales Desk and print one appointment letter to check the header.
7. Two browsers, logged in as anuj and as the next user in the run sheet.

## 14. On Enterprise

The module stays inside CRM and feeds Enterprise apps without depending on them: WhatsApp for the helpline and dealer messages, Field Service or Planning for field executive visit plans, Sign for appointment letters and booking confirmations, Marketing Automation for Kisan Dharohar follow-ups, VoIP for helpline call logging, and Sales or Subscriptions if booking confirmations should become sale orders later.

## 15. Not in this version

- Sale orders, dispatch and invoicing (bookings stop at the confirmation; Sales and Inventory can follow).
- Dealer portal or mobile app for field executives (visits are logged in the CRM, which works on the phone browser).
- GPS check-in on visits.
- Scheme accounting and dealer target incentives.
- Automatic call logging from the toll-free number.

Made by Ochre Digital, ochre.digital.
