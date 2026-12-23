"""Danh sách bot thi đấu. Mỗi bot một tài khoản ảo riêng. Chốt 23/12/2026, không sửa giữa kỳ; luật mới thì thêm bot mới."""
from engine import *
BOTS={
 'D01':dict(ten='D01 Chậm mà chắc',vai='Bot chính',mo_ta='Mua khi giá trung bình 5 ngày cao hơn 20 ngày.',luat=[('ma',(5,20),24)]),
 'T10':dict(ten='T10 Bỏ phiếu 3 khung',vai='Đối thủ',mo_ta='Mua khi giá cao hơn ở ít nhất 2 trong 3 mốc: 10, 20, 40 ngày trước.',luat=[('da_khung',(10,20,40),24)]),
 'E06':dict(ten='E06 Đội hình 6 luật',vai='Đánh nhiều',mo_ta='Chia vốn cho 6 luật, trong đó 3 luật xét mỗi 4 giờ: trung bình giá, MACD, Bollinger, phá đỉnh.',
   luat=[('ma',(20,100),4),('ma_loc',(5,20,100),24),('macd_loc',(12,26,9,200),4),('kenh',(20,10),24),('da_khung',(10,20,40),24),('bb_pha',(20,2),4)]),
 'N01':dict(ten='N01 Đánh theo giờ',vai='Đối chứng đánh nhanh',mo_ta='Xét mỗi giờ: mua khi vượt đỉnh 100 giờ, bán khi thủng đáy 50 giờ.',luat=[('kenh',(100,50),1)]),
}
WARM=130*DAY
def spec(m,cfg,share=1.):return {**DEFAULT,**cfg,'luat':m[0],'ts':m[1],'tf':m[2],'von':cfg.get('von',DEFAULT['von'])*share}
def signal_book(P,start,b,ids=None):
    """Tính trước tín hiệu của mọi luật, dùng lại giữa các bot."""
    S={}
    for i in ids or BOTS:
        for m in BOTS[i]['luat']:
            if m not in S:S[m]={k:signals(p,spec(m,{}),start,b) for k,p in P.items()}
    return S
def run(i,P,a,b,cfg,book,stop_from=None):
    L=BOTS[i]['luat'];n=len(L);c={**DEFAULT,**cfg}
    if n==1:R=[simulate(P,a,b,spec(L[0],cfg),stop_from,sig=book[L[0]])]
    else:                                   # từng luật một ví con; mức dừng xét trên tổng
        go=lambda s:[simulate(P,a,b,{**spec(m,cfg,1/n),'dung':9.},s,sig=book[m]) for m in L]
        R=go(stop_from);pk=c['von'];hit=None
        for q in zip(*(r['curve'] for r in R)):
            v=sum(x[1] for x in q);pk=max(pk,v)
            if v<=pk*(1-c['dung']):hit=q[0][0]+H;break
        if hit and hit<b and not(stop_from and stop_from<=hit):
            R=go(hit)
            for r in R:r['dead']=iso(hit)
    cv=[(q[0][0],sum(x[1] for x in q)) for q in zip(*(r['curve'] for r in R))];pk=c['von'];dd=0
    for t,v in cv:pk=max(pk,v);dd=max(dd,1-v/pk)
    add=lambda k:sum(r[k] for r in R);days={}
    for r in R:
        for d in r['days']:
            x=days.setdefault(d['ngay'],dict(ngay=d['ngay'],nav=0,lai=0,chot=0))
            for k in('nav','lai','chot'):x[k]+=d[k]
    vt=[];tin=[];tr=[];ev=[]
    for m,r in zip(L,R):
        w=dict(luat=m[0],ts=m[1],tf=m[2])
        vt+=[dict(coin=k,**w,**x) for k,x in r['pos'].items()];tin+=[dict(coin=k,**w,**x) for k,x in r['signal'].items()]
        tr+=[dict(**x,luat=m[0],tf=m[2]) for x in r['trades']];ev+=[dict(**x,luat=m[0],tf=m[2]) for x in r['events']]
    tr.sort(key=lambda x:(x['ban'],x['mua']));ev.sort(key=lambda x:x['t'])
    return dict(nav=add('nav'),cash=add('cash'),von=c['von'],dd=round(100*dd,2),dd_now=round(100*(1-cv[-1][1]/pk),2),realized=add('realized'),fees=add('fees'),running=add('running'),
        at_risk=add('at_risk'),vt=vt,tin=tin,trades=tr,events=ev,days=[days[k] for k in sorted(days)],skip=sum(len(r['skip']) for r in R),dead=next((r['dead'] for r in R if r['dead']),None),
        curve=cv,ty_trong_tb=round(sum(r['ty_trong_tb'] for r in R)/n,1))
