import json, re, os, datetime
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter
OUT='/tmp/bw-ledger/out'; os.makedirs(OUT, exist_ok=True)
orders=json.load(open('purchases.json'))
meta=json.load(open('meta-receipts.json'))
sales=json.load(open('sales.json')) if os.path.exists('sales.json') else []
campaigns=json.load(open('campaigns.json')) if os.path.exists('campaigns.json') else []
status=json.load(open('lot-status.json')) if os.path.exists('lot-status.json') else {}
def d(s):
    return datetime.datetime.strptime(s,'%B %d, %Y').strftime('%Y-%m-%d')
# ---------- Purchases ----------
P_COLS=['Order date','Order ID','Item','Winning bid','Buyer premium (15%)','Sales tax (allocated by bid)','Total paid','Pick up by','Picked up','Status / where it is now','Notes']
prow=[]
for o in sorted(orders,key=lambda o:d(o['order_date'])):
    for l in o['lots']:
        st=status.get(l['title'][:40],{})
        prow.append([d(o['order_date']),o['order_id'],l['title'],l['bid'],l['premium'],l['tax'],l['total'],l['pickup_by'],st.get('picked_up',''),st.get('status',''),st.get('notes','')])
# ---------- Sales ----------
S_COLS=['Sale date','Item','Platform','Buyer','Sale price','Shipping charged to buyer','Platform fees','Shipping label cost','Other costs','Net received','Cost basis (BuyWander total paid)','Profit','Margin on sale price','Payment / status','Source','Notes']
srow=[]
for s in sales:
    fees=s.get('fees',0) or 0; lab=s.get('label',0) or 0; oth=s.get('other',0) or 0; ship=s.get('shipping_charged',0) or 0
    net=round(s['price']+ship-fees-lab-oth,2); cost=s.get('cost'); profit=round(net-cost,2) if cost is not None else ''
    srow.append([s['date'],s['item'],s['platform'],s.get('buyer',''),s['price'],ship,fees,lab,oth,net,cost,profit,(round(profit/s['price'],3) if profit!='' and s['price'] else ''),s.get('status',''),s.get('source',''),s.get('notes','')])
# ---------- Ad spend ----------
A_COLS=['Receipt date','Amount','Billing period','Billing reason','Transaction ID','Reference','Payment method / status (Billing hub)']
arow=[]
for r in sorted(meta,key=lambda r:r['received']):
    if r['received']<'2026-10-01': continue
    arow.append([r['received'],r['amount'],r['range'],r['reason'],r['txn'],r['ref'],r.get('paid_for','Meta does not itemize receipts by campaign; see the Ad campaigns tab')])
C_COLS=['Campaign / boosted listing','Items or land','Status','Amount spent','Results','Dates','Notes']
crow=[[c.get('name'),c.get('kind'),c.get('status'),c.get('spent'),c.get('results'),c.get('dates'),c.get('notes','')] for c in campaigns]
# ---------- xlsx ----------
wb=Workbook(); hdr=Font(bold=True,color='FFFFFF'); fill=PatternFill('solid',fgColor='1F3A5F')
def sheet(title,cols,rows,money,widths,total_cols,total_label='Totals',extra=None):
    sh=wb.create_sheet(title); sh.append(cols)
    for c in sh[1]: c.font=hdr; c.fill=fill; c.alignment=Alignment(wrap_text=True,vertical='center')
    for r in rows: sh.append(r)
    for i in range(1,len(cols)+1): sh.column_dimensions[get_column_letter(i)].width=widths.get(i,14)
    for row in sh.iter_rows(min_row=2):
        for c in row:
            c.alignment=Alignment(vertical='top',wrap_text=c.column in widths and widths[c.column]>=40)
            if c.column in money and isinstance(c.value,(int,float)): c.number_format='$#,##0.00'
    if rows:
        t=len(rows)+2; sh.cell(row=t,column=1,value=total_label).font=Font(bold=True)
        for col in total_cols:
            L=get_column_letter(col); c=sh.cell(row=t,column=col,value=f'=SUM({L}2:{L}{t-1})'); c.number_format='$#,##0.00'; c.font=Font(bold=True)
    if extra:
        for line in extra: sh.append(line)
    sh.freeze_panes='B2'; return sh
wb.remove(wb.active)
sheet('Purchases',P_COLS,prow,{4,5,6,7},{2:38,3:60,8:24,10:30,11:50},[4,5,6,7],'Totals (10 orders, %d lots)'%len(prow))
sheet('Sales',S_COLS,srow,{5,6,7,8,9,10,11,12},{2:48,4:18,14:22,15:28,16:60},[5,6,7,8,9,10,11,12])
if srow:
    sh=wb['Sales']; t=len(srow)+2
    sh.cell(row=t,column=13,value=f'=IFERROR(L{t}/E{t},"")').number_format='0.0%'
sheet('Ad spend',A_COLS,arow,{2},{3:44,4:52,5:36,7:60},[2],'Total Meta ad spend since Oct 1, 2026')
if crow: sheet('Ad campaigns',C_COLS,crow,{4},{1:56,5:40,6:30,7:50},[4],'Total (items and land)')
# summary
sm=wb.create_sheet('Summary',0)
tp=round(sum(r[6] for r in prow),2); tb=round(sum(r[3] for r in prow),2); tpr=round(sum(r[4] for r in prow),2); tt=round(sum(r[5] for r in prow),2)
ts=round(sum(r[4] for r in srow),2); tn=round(sum(r[9] for r in srow),2); tfees=round(sum(r[6] for r in srow),2); tlab=round(sum(r[7] for r in srow),2); tsh=round(sum(r[5] for r in srow),2)
tcost=round(sum(r[10] for r in srow if isinstance(r[10],(int,float))),2); tprofit=round(sum(r[11] for r in srow if isinstance(r[11],(int,float))),2)
tad=round(sum(r[1] for r in arow),2)
item_ads=round(sum(c['spent'] for c in campaigns if c.get('kind')=='item'),2); land_ads=round(sum(c['spent'] for c in campaigns if c.get('kind')=='land'),2)
summary=[['BuyWander resale ledger','Built %s from the BuyWander order emails (Fastmail), eBay Seller Hub, Facebook Marketplace and Ads Manager, and KSL'%datetime.date.today()],[],
 ['PURCHASES (Oct 24 to Nov 22, 2026)',''],['Orders',len(orders)],['Lots',len(prow)],['Winning bids',tb],['Buyer premium (15%)',tpr],['Sales tax',tt],['Total paid to BuyWander',tp],[],
 ['SALES',''],['Items sold',len(srow)],['Sale price total',ts],['Shipping charged to buyers',tsh],['Platform fees',tfees],['Shipping labels',tlab],['Net received',tn],['Cost basis of items sold',tcost],['Profit on items sold',tprofit],[],
 ['AD SPEND',''],['Meta ad charges billed Nov 3 to Nov 21, 2026 (13 receipts)',tad],['Meta balance accrued but not yet billed (Billing hub, Nov 22)',30.90],['Marketplace boosts on BuyWander items, last 30 days (incl. eBay promoted fee)',item_ads],['Boosts on land listings, last 30 days',land_ads],[],
 ['OVERALL',''],['Cash out: BuyWander purchases plus item boosts',round(tp+item_ads,2)],['Cash in: net received from sales',tn],['Net position so far (item boosts counted, land boosts not)',round(tn-tp-item_ads,2)],['Inventory still unsold, at cost',round(tp-tcost,2)],[],['NOTES',''],['Headlight UPS label','Cost not found in email; enter it on the Sales tab'],['eBay SSD payout','$240.66 on hold until delivery, label $7.05 already charged'],['Missed BuyWander pickup Oct 29','BuyWander may have charged $2 per item restocking (3 items); not on any receipt'],['Sales tax on purchases','Allocated to lots by winning-bid share; the receipts show one tax line per order']]
for r in summary: sm.append(r)
sm.column_dimensions['A'].width=70; sm.column_dimensions['B'].width=70
for row in sm.iter_rows(min_row=1):
    for c in row:
        if c.column==2 and isinstance(c.value,float): c.number_format='$#,##0.00'
        if c.column==1 and isinstance(c.value,str) and c.value.isupper(): c.font=Font(bold=True)
sm['A1'].font=Font(bold=True,size=13)
wb.save(OUT+'/buywander-ledger.xlsx')
# ---------- TSVs for Google Sheets paste ----------
def cell(v):
    if v is None or v=='': return ''
    if isinstance(v,(int,float)): return repr(v) if isinstance(v,float) else str(v)
    s=str(v)
    if '\n' in s or '\t' in s: s=s.replace('\n',' ').replace('\t',' ')
    if s.startswith('=') or s.startswith('+'): s="'"+s
    return s
def tsv(name,cols,rows,total_cols=(),total_label='Totals',extra=()):
    lines=['\t'.join(cols)]
    for r in rows: lines.append('\t'.join(cell(v) for v in r))
    if total_cols and rows:
        t=len(rows)+2; tr=['']*len(cols); tr[0]=total_label
        for col in total_cols: L=get_column_letter(col); tr[col-1]=f'=SUM({L}2:{L}{t-1})'
        lines.append('\t'.join(tr))
    for e in extra: lines.append('\t'.join(cell(v) for v in e))
    open(f'{OUT}/{name}.tsv','w').write('\n'.join(lines)+'\n'); print(name,len(rows),'rows')
tsv('summary',['Metric','Value'],summary[1:],())
tsv('purchases',P_COLS,prow,[4,5,6,7],'Totals (10 orders, %d lots)'%len(prow))
tsv('sales',S_COLS,srow,[5,6,7,8,9,10,11,12])
tsv('adspend',A_COLS,arow,[2],'Total Meta ad spend since Oct 1, 2026')
if crow: tsv('campaigns',C_COLS,crow,[4],'Total (items and land)')
print('purchases total',tp,'| sales net',tn,'| ads',tad)
