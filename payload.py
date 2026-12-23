"""Gom số liệu cho dashboard."""
from bots import *
import statistics as st
def ts(s):return int(datetime.strptime(s,'%Y-%m-%dT%H:%M').replace(tzinfo=VN).timestamp())
def without_best(P,s,n,fee):
    """Đường vốn nếu bỏ n lệnh thắng lớn nhất (giữ nguyên các lệnh khác)."""
    w=sorted((x for x in s['trades'] if x['lai']>0),key=lambda x:-x['lai'])[:n]
    if not w:return None,None
    cut={}
    for x in w:
        t0,t1=ts(x['mua']),ts(x['ban']);q=x['von']*(1-fee)/x['gia_mua'];p=P[x['coin']]
        for t,_ in s['curve']:
            if t>=t0:cut[t]=cut.get(t,0)+(x['lai'] if t>=t1 else q*p[t][3]*(1-fee)-x['von'])
    return w[0],[(t,v-cut.get(t,0)) for t,v in s['curve']]
def thin(cv,dense):
    if not cv:return []
    cut=cv[-1][0]-dense*DAY
    return [round(v) for i,(t,v) in enumerate(cv) if t>cut or (t+7*H)%DAY==23*H or i in(0,len(cv)-1)]
def times(cv,dense):
    if not cv:return []
    cut=cv[-1][0]-dense*DAY;return [t for i,(t,v) in enumerate(cv) if t>cut or (t+7*H)%DAY==23*H or i in(0,len(cv)-1)]
def finish(P,i,s,fee,dense,keep=60):
    best,cx=without_best(P,s,1,fee);w=[x['lai'] for x in s['trades'] if x['lai']>0];l=-sum(x['lai'] for x in s['trades'] if x['lai']<0)
    s.update(ten=BOTS[i]['ten'],vai=BOTS[i]['vai'],mo_ta=BOTS[i]['mo_ta'],best=best,n=len(s['trades']),n_win=len(w),pf=round(sum(w)/l,2) if l else None,
        curve_ex=thin(cx,dense) if cx else None);s['curve']=thin(s['curve'],dense);s['trades']=s['trades'][-keep:];s['events']=s['events'][-200:];return s
def market(P,b):
    """Bối cảnh thị trường, chỉ để đọc, không tham gia quyết định của bot."""
    o={}
    for k,p in P.items():
        now=p[b-H][3];e=midnight(b);d=[p[e-H-i*DAY][3] for i in range(100)];ago=lambda n:100*(now/p[b-H-n*H][3]-1)
        r=[abs(d[i]/d[i+1]-1) for i in range(99)];v=st.mean(r[:14]);o[k]=dict(gia=now,g24=round(ago(24),2),g7=round(ago(168),2),g30=round(ago(720),2),ma100=round(st.mean(d),2),dai_han=now>st.mean(d),
            bien_dong=round(100*v,2),muc='Cao' if v>1.3*st.mean(r) else 'Thấp' if v<.7*st.mean(r) else 'Trung bình')
    return o
