"""Tạo docs/backtest.json. Chỉ chạy lại khi thêm bot: python make_backtest.py btc.csv.gz eth.csv.gz"""
import csv,gzip,json,random,sys
from bots import *
import payload,statistics as st
def load(f):
    with gzip.open(f,'rt') as g:return {int(r['h']):tuple(float(r[k]) for k in('open','high','low','close')) for r in csv.DictReader(g)}
S,A,M,Z=map(stamp,('2017-11-02','2018-06-01','2023-01-01','2026-11-08'))
def daily(cv):return [cv[0][1]]+[v for t,v in cv if (t+7*H)%DAY==23*H]
def stat(cv):
    d=daily(cv);r=[y/x-1 for x,y in zip(d,d[1:])];pk=dd=0
    for t,v in cv:pk=max(pk,v);dd=max(dd,1-v/pk)
    return dict(nam=round((d[-1]/d[0])**(365.25/len(r))*100-100,1),dd=round(100*dd,1),sharpe=round(st.mean(r)/st.stdev(r)*365.25**.5,2) if st.stdev(r) else 0)
def monte(cv,n=3000,days=365,block=20):
    """Ghép ngẫu nhiên các khúc 20 ngày trong quá khứ thành 12 tháng giả định."""
    d=daily(cv);r=[y/x-1 for x,y in zip(d,d[1:])];g=random.Random(7);E=[];W=[]
    for _ in range(n):
        v=pk=1.;dd=0;q=[]
        while len(q)<days:i=g.randrange(len(r)-block);q+=r[i:i+block]
        for x in q[:days]:v*=1+x;pk=max(pk,v);dd=max(dd,1-v/pk)
        E.append(v-1);W.append(dd)
    E.sort();W.sort();p=lambda L,k:round(100*L[int(k*(n-1))],1)
    return dict(lo=round(100*sum(x<0 for x in E)/n),p5=p(E,.05),p50=p(E,.5),p95=p(E,.95),dd50=p(W,.5),dd95=p(W,.95),dung=round(100*sum(x>=.15 for x in W)/n,1))
if __name__=='__main__':
    P={'BTC':load(sys.argv[1]),'ETH':load(sys.argv[2])};cfg={k:v for k,v in json.load(open('config.json')).items() if k in DEFAULT};cfg['dung']=9.;book=signal_book(P,S,Z);B={};fee=cfg['phi']
    for i in BOTS:
        s=run(i,P,A,Z,cfg,book);cv=s['curve'];n=len(s['trades'])/((Z-A)/DAY/30.44)
        def alt(**k):x=run(i,P,A,Z,{**cfg,**k},book);return dict(**stat(x['curve']),lai=round(100*(x['nav']/x['von']-1),1),n=len(x['trades']))
        _,c5=payload.without_best(P,s,5,fee);kb=[('Như hiện tại',alt()),('Phí gấp đôi (0,4%)',alt(phi=.004)),('Phí thấp (0,05%)',alt(phi=.0005)),('Vốn 500 nghìn',alt(von=5e5)),('Vốn 5 triệu',alt(von=5e6)),('Rủi ro gấp đôi',alt(rui_ro=.01,tran=.4)),
            ('Cắt lỗ gần hơn (1 ATR)',alt(k_atr=1)),('Cắt lỗ xa hơn (3 ATR)',alt(k_atr=3)),('Bỏ 5 lệnh thắng lớn nhất',dict(**stat(c5),lai=round(100*(c5[-1][1]/s['von']-1),1),n=len(s['trades'])-5))]
        x=dict(chon=stat([q for q in cv if q[0]<M]),kiem=stat([q for q in cv if q[0]>=M]),tong=stat(cv),mc=monte(cv),kich_ban=[dict(ten=a,**b) for a,b in kb],lenh_thang=round(n,1))
        s=payload.finish(P,i,s,fee,0);s.update(x);s['days']=[];s['events']=[];s['tin']=[];B[i]=s;print(i,x['chon'],x['kiem'],x['mc'],round(n,1));print('  ',[(k['ten'],k['nam'],k['dd'],k['n']) for k in s['kich_ban']])
    h=hold(P,A,Z,.2,cfg['von'],fee);o=dict(ban=4,trang_thai='backtest',tu=iso(A),den=iso(Z),phi=fee,von=cfg['von'],dung=.15,t=payload.times(h,0),hold=payload.thin(h,0),hold_nav=round(h[-1][1]),bots=B,
        hold_tk=dict(chon=stat([q for q in h if q[0]<M]),kiem=stat([q for q in h if q[0]>=M]),tong=stat(h),mc=monte(h)))
    print('hold',o['hold_tk']);json.dump(o,open('docs/backtest.json','w'),ensure_ascii=False,separators=(',',':'))
