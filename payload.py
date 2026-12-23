"""Đóng gói kết quả cho dashboard. Dùng chung cho kỳ đang chạy và backtest."""
from engine import *
def curve_without_best(P,s,V,fee):
    """Đường vốn nếu bỏ lệnh thắng lớn nhất (giữ nguyên các lệnh khác, không tính lãi kép)."""
    w=[x for x in s['trades'] if x['lai']>0]
    if not w:return None,None
    b=max(w,key=lambda x:x['lai']);t0,t1=[int(datetime.strptime(b[k],'%Y-%m-%dT%H:%M').replace(tzinfo=VN).timestamp()) for k in('mua','ban')]
    q=b['von']*(1-fee)/b['gia_mua'];p=P[b['coin']]
    return b,[(t,v-(0 if t<t0 else b['lai'] if t>=t1 else q*p[t][3]*(1-fee)-b['von'])) for t,v in s['curve']]
def thin(cv,dense_days):
    if not cv:return []
    cut=cv[-1][0]-dense_days*DAY
    return [[t,round(v)] for i,(t,v) in enumerate(cv) if t>cut or (t+7*H)%DAY==23*H or i==0]
def build(P,a,b,cfg,stop_from=None,dense=45):
    c={**DEFAULT,**cfg};s=simulate(P,a,b,c,stop_from);best,cx=curve_without_best(P,s,c['von'],c['phi'])
    h=hold(P,a,b,.2,c['von'],c['phi']);wins=[x['lai'] for x in s['trades'] if x['lai']>0];loss=-sum(x['lai'] for x in s['trades'] if x['lai']<0)
    s['curve']=thin(s['curve'],dense);s['curve_ex']=thin(cx,dense) if cx else None;s['hold']=thin(h,dense)
    s.update(best=best,von=c['von'],hold_nav=round(h[-1][1]),n=len(s['trades']),n_win=len(wins),pf=round(sum(wins)/loss,2) if loss else None,
             tu=iso(a),den=iso(b),gia={k:p[b-H][3] for k,p in P.items()})
    return s
