import sys; sys.path.insert(0,'.')
import pandas as pd, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from xml.sax.saxutils import escape
from pipeline import con, QUERIES
from experiment import *
from experiment import T as T_grp
from bonus import *

S=getSampleStyleSheet(); S['BodyText'].fontSize=9.5; S['BodyText'].leading=12.5
S['Code'].fontSize=6.5; S['Code'].leading=8; S['Code'].leftIndent=0
P=lambda t,s='BodyText':Paragraph(t,S[s]); H=lambda t:P(t,'Heading2')
def T(rows,w=None):
    t=Table([[P(str(c)) for c in r] for r in rows],colWidths=w,repeatRows=1)
    t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8eaf6')),('VALIGN',(0,0),(-1,-1),'TOP')]))
    return t
q=lambda s:con.sql(s).df()
def doc(name,story): SimpleDocTemplate(name,pagesize=A4,leftMargin=40,rightMargin=40,topMargin=36,bottomMargin=36).build(list(story))

# scenarios (8 weeks since launch, all 42,000 assigned users)
g=q("select grp,count(*) n,avg(cm+store_cost) pre from orders where night and since_launch group by 1").set_index('grp')
N=len(U)
nc,nf=effects.loc['Night orders per user','control'],effects.loc['Night orders per user','free']
pc,pf=g.pre['control'],g.pre['free_delivery']
share=q("select avg((city in ('Bengaluru','Mumbai'))::int) s from orders where night and since_launch").s[0]
cur=q("select sum(cm) s from orders where night and since_launch").s[0]
stores=16*56*2300
sc=[('Actual (half the users get free delivery)',cur),('Free night delivery for everyone',nf*N*pf-stores),
    ('Rs 25 night fee for everyone',nc*N*pc-stores),('Rs 25 fee; night only in Bengaluru and Mumbai',nc*N*pc*share-stores/2)]
sct=T([['Scenario','Night contribution, 8 weeks (Rs)']]+[[a,f'{b:,.0f}'] for a,b in sc],[310,190])

memo=[P('CFO memo: Zippto Night Owl','Title'),
 P('<b>Decision:</b> Do not roll out free night delivery. End it and restore the Rs 25 fee. Keep night delivery in Bengaluru and Mumbai, and pause it in Gurugram and Hyderabad unless a 4-week trial with fewer stores there reaches break-even.'),
 H('Evidence'),
 P(f"<b>1. Night orders lose money.</b> Contribution is Rs -21.52 per night order against Rs 97.17 by day. Before store cost a night order earns about Rs 48.7, but the Rs 2,300 store-night averages Rs 70.2 per order. Per night order: Bengaluru -1.77, Mumbai -9.41, Gurugram -50.65, Hyderabad -52.14."),
 P(f"<b>2. Free delivery does not pay.</b> It raised night orders per user {effects.loc['Night orders per user','lift_pct']:.1f}% but cut night margin per order by Rs {-effects.loc['Night margin per order (Rs)','diff']:.1f} and all-day variable margin per user by Rs {-effects.loc['All-day margin per user (Rs, excl. store)','diff']:.1f} (95% CI {-effects.loc['All-day margin per user (Rs, excl. store)','hi']:.1f} to {-effects.loc['All-day margin per user (Rs, excl. store)','lo']:.1f})."),
 P(f"<b>3. The lift fades.</b> It was {weekly.lift_pct.iloc[0]:.0f}% in week 9, {late_eff['lift_pct']:.1f}% on average in weeks 13-16 and about zero in week 16."),
 H('What the options are worth'),sct,
 H('Risks'),
 P('The city scenario is a projection, not a test. It assumes the Rs 25 control behaviour holds and lost cities do not damage day demand or brand. The profit in the last row is small relative to the store cost, so a modest fall in volume would erase it.'),
 P('The experiment covers only 8 weeks and one fee level. A higher fee, or a minimum basket, is untested. Night cost assumes Rs 2,300 is avoidable when a store closes; if leases or staff are committed, savings are smaller.'),
 P('Refunds are not deducted in these figures (per the definition). Night refunds are higher (2.72% vs 1.81% of GMV), so true night margin is worse.'),
 H('Next step'),P('Review weekly: night orders per store-night (break-even is about 37 at a Rs 25 fee) and contribution by city.')]
doc('report/cfo_memo.pdf',memo)

fig,ax=plt.subplots(figsize=(7,2.8)); ax.errorbar(weekly.index,weekly['diff'],yerr=weekly['hi']-weekly['diff'],marker='o',capsize=3)
ax.axhline(0,color='grey',lw=.8); ax.set_xlabel('Week'); ax.set_ylabel('Extra night orders per user'); ax.set_title('Free delivery effect by week (95% CI)'); plt.tight_layout(); plt.savefig('report/novelty.png',dpi=180)

story=[P('Zippto Night Owl: analysis report','Title'),H('1. Data quality')]
story+=[T([['Issue','Rows affected','Fix'],
 ['Duplicate rows (exact, or differing only in city spelling / time zone)','3,702 extra rows (only 1,133 are exact; includes 17 test-order copies)','Normalise city and time first, then SELECT DISTINCT'],
 ['City spellings (13 variants)','all rows outside the 4 canonical spellings','Lower-case, trim, map to 4 cities; matches store city'],
 ['UTC stamps (legacy_pos); app rows are IST','102,224 raw rows','Add 5h30m to rows ending in Z'],
 ['Refunds as negative rows (id suffix -R)','10,128 raw; 10,005 after cleaning','Join to original order; use original time and city'],
 ['Test orders (C_TEST_QA, GMV Re 1)','917 raw; 900 after de-duplication','Exclude'],
 ['Cancelled orders','8,793 raw; 8,691 after de-duplication','Exclude']],[180,140,185]),
 Spacer(1,6),T([['Stage','Rows'],['Raw','340,249'],['After de-duplication','336,547'],['Less refund rows (10,005)','326,542'],['Less cancelled (8,691)','317,851'],['Less delivered test orders (870)','316,981']],[250,100]),
 P('Time zones matter: reading UTC stamps as IST would move orders by 5.5 hours, across the midnight window.'),
 H('2. Unit economics (since launch)')]
e=q("""select band,count(*) n,avg(gmv) gmv,avg(net_revenue) nr,avg(rider_cost) r,7.0 p,avg(store_cost) s,avg(cm) cm from orders where since_launch group by 1 order by 1""")
story+=[T([['Hour band','Orders','GMV','Net revenue','Rider','Pack','Store','Margin']]+[[r.band,f'{r.n:,}']+[f'{v:.1f}' for v in (r.gmv,r.nr,r.r,r.p,r.s,r.cm)] for r in e.itertuples()])]
c=q("select city,band,round(avg(cm),1) cm from orders where since_launch group by 1,2").pivot(index='city',columns='band',values='cm')
story+=[Spacer(1,6),T([['City']+list(c.columns)]+[[i]+list(r) for i,r in c.iterrows()]),
 P('Rs per order. No. Night orders are not margin-positive overall (Rs -21.52), and only one Bengaluru store is above zero. No orders were placed 04:00-06:00. Every night order came from a night-enabled store and no store-night was empty.'),
 P('Night on-time (80.3%) beats day (66.6%) partly because the night promise is 15 minutes against 10 by day; actual night deliveries are slower (12.5 vs 9.1 minutes).'),
 H('3. The 12 questions')]
ans=['316,981','Bengaluru 32,123,771.74; Mumbai 29,164,027.49; Gurugram 17,017,372.66; Hyderabad 16,815,852.52 (Rs)','16.89%','Night Rs 475.08; day Rs 575.30','Night 80.31%; day 66.58%','Night Rs -21.52; day Rs 97.17','Hyderabad (Rs -52.14)','85.72% (7,687 of 8,968)','Night 2.719%; day 1.810%','3,702','102,224',f'Free 0.7467; control 0.6501; lift +14.85%']
story+=[T([['#','Answer']]+[[i+1,a] for i,a in enumerate(ans)],[30,475]),P('Q6 sensitivity: if the full refund is also deducted, night is Rs -34.44 and day Rs 86.76.'),P('Queries (run after sql/01_clean.sql):','Heading3')]
story+=[Preformatted(f'-- {k}\n{v}',S['Code'],maxLineLength=125,newLineChars='') for k,v in QUERIES.items()]
story+=[H('4. Experiment: free delivery vs control'),
 P(f"<b>Randomisation.</b> {len(C):,} control, {len(T_grp):,} free (sample-ratio p={srm_p:.2f}); city mix p={city_p:.2f}; pre-launch orders p={balance.loc['pre_orders','p']:.2f}, spend p={balance.loc['pre_gmv','p']:.2f}. One imbalance: free users signed up about 3 days later (p={balance.loc['tenure','p']:.3f}). Tenure barely correlates with night orders, and adjusting for pre-period orders leaves the lift at {cuped['lift_pct']:.1f}%.")]
story+=[T([['Metric','Control','Free','Difference (95% CI)','p']]+[[i,f'{r.control:.3f}',f'{r.free:.3f}',f"{r['diff']:.3f} ({r.lo:.3f} to {r.hi:.3f})",f'{r.p:.3g}'] for i,r in effects.iterrows()],[165,60,60,150,70]),
 P('* Repeat among converters is conditioned on a post-treatment outcome, so it is descriptive only. Per-order metrics use the delta method. Store-inclusive margin shares a fixed cost across both groups, so read the excl.-store rows as the causal ones. p-values are not corrected for multiple comparisons.'),
 Image('report/novelty.png',width=480,height=192),
 P(f"<b>Novelty:</b> the drop in effect from weeks 9-10 to 13-16 is {fade['diff']:.4f} orders per user per week (p={fade['p']:.1g}). The late effect is {late_eff['lift_pct']:.1f}% and week 16 alone is zero."),
 P('<b>Could it be wrong?</b> Assignment started with the launch, so launch excitement and the fee are entangled over time. Users may share accounts or households across groups, and both groups share riders and stores. One noisy week should not be read as a permanent zero.'),
 H('5. Bonus: do night users order more by day?'),
 P(f"No evidence. Weekly day orders for night adopters changed by {did['diff']:.4f} more than for other users (95% CI {did['lo']:.4f} to {did['hi']:.4f}), pre vs post launch. Adopters self-selected, so this is not causal."),
 H('6. Bonus: 4-week night demand forecast'),
 T([['Week starting','Night orders (all cities)']]+[[f'{i:%d %b %Y}',f'{v:,.0f}'] for i,v in forecast.resample('7D').sum().items()],[150,150]),
 P(f"Level from the last 14 days times a day-of-week profile. Backtest error (MAPE) on the last 14 days: {mape:.1f}%. Daily range about plus or minus {band:.0f} orders. It ignores holidays (including New Year's Eve) and any fee change."),
 H('7. AI judgment'),
 P('Claude (AI) wrote the SQL, Python, dashboard and this report. Checks built into the work: row counts reconciled stage by stage; every refund matched one delivered order and none exceeded it; no duplicates remain after normalisation; order city matched store city; UTC conversion confirmed by the two sources then agreeing row for row on duplicate pairs.'),
 P('<b>Where it was wrong:</b> the first experiment script failed because a filter was indexed by customer ID on one side and row number on the other. Its generic effect function also printed percentage lifts such as 683% for difference-in-differences results, where the baseline is near zero and the percentage means nothing. The dashboard drill-down also crashed at store level because it treated a date column as a timestamp. Both crashes were fixed and those percentages were dropped.'),
 PageBreak()]+memo
doc('report/report.pdf',story)
open('answers.md','w').write('# Answer table\n\nRun `sql/01_clean.sql` first.\n\n'+''.join(f'## {k}\n\n**Answer:** {a}\n\n```sql\n{v}\n```\n\n' for (k,v),a in zip(QUERIES.items(),ans)))
