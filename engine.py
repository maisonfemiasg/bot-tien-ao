"""Engine nhiều chiến lược cho tài khoản TIỀN ẢO, chỉ mua Spot. Không có chức năng gửi lệnh thật.

Mỗi chiến lược: tín hiệu tính khi một nến (1, 4 hoặc 24 giờ, neo theo 00:00 giờ VN) vừa đóng, mua bán ở giá mở của giờ kế tiếp.
Cắt lỗ kiểm mỗi giờ theo giá thấp nhất. Khối lượng tính theo rủi ro tới điểm cắt lỗ."""
from datetime import datetime,timezone,timedelta
VN=timezone(timedelta(hours=7));H=3600;DAY=24*H
def stamp(s):return int(datetime.fromisoformat(s).replace(tzinfo=VN).timestamp())
def iso(t):return datetime.fromtimestamp(t,VN).strftime('%Y-%m-%dT%H:%M')
def day(t):return iso(t)[:10]
def midnight(t):return (t+7*H)//DAY*DAY-7*H
DEFAULT=dict(von=20_000_000,phi=.002,rui_ro=.005,tran=.20,tong=1.0,dung=.15,fx=26_300,toi_thieu_usd=5,atr=14,k_atr=2,tf=24,luat='ma',ts=(5,20),cho_reset=False)

# ---------- tín hiệu ----------
def bars(p,tf,a,b):
    """Nến tf giờ có mốc mở trong [a,b), chỉ lấy nến đủ giờ. Trả (mốc đóng, mở, cao, thấp, đóng)."""
    out=[];s=tf*H;t=midnight(a)
    while t<a:t+=s
    while t+s<=b:
        x=[p.get(u) for u in range(t,t+s,H)]
        if None in x:raise ValueError(f'Thiếu giá trong nến {iso(t)}')
        out.append((t+s,x[0][0],max(z[1] for z in x),min(z[2] for z in x),x[-1][3]));t+=s
    return out
def sma(c,n):
    o=[None]*len(c);s=0
    for i,v in enumerate(c):
        s+=v
        if i>=n:s-=c[i-n]
        if i>=n-1:o[i]=s/n
    return o
def ema(c,n):
    o=[];k=2/(n+1);e=None
    for v in c:e=v if e is None else e+k*(v-e);o.append(e)
    return o
def rsi(c,n):
    o=[None]*len(c);u=d=0.
    for i in range(1,len(c)):
        g=max(c[i]-c[i-1],0);l=max(c[i-1]-c[i],0)
        if i<=n:u+=g/n;d+=l/n
        else:u+=(g-u)/n;d+=(l-d)/n
        if i>=n:o[i]=100. if d==0 else 100-100/(1+u/d)
    return o
def band(c,n):
    m=sma(c,n);o=[None]*len(c)
    for i in range(n-1,len(c)):w=c[i-n+1:i+1];o[i]=(sum((x-m[i])**2 for x in w)/n)**.5
    return m,o
def signals(p,c,a,b):
    """{mốc đóng nến: dict(mua, atr, a, b)}; a và b là hai con số để giải thích tín hiệu trên dashboard."""
    B=bars(p,c['tf'],a,b);cl=[x[4] for x in B];hi=[x[2] for x in B];lo=[x[3] for x in B];n=len(B);L=c['luat'];z=c['ts'];w=[None]*n;st=False
    if L in('ma','ma_loc'):
        f,s=sma(cl,z[0]),sma(cl,z[1]);g=sma(cl,z[2]) if L=='ma_loc' else None
        for i in range(n):
            if s[i] is not None and (g is None or g[i] is not None):w[i]=(f[i]>s[i] and (g is None or cl[i]>g[i]),f[i],s[i])
    elif L in('macd','macd_loc'):
        m=[x-y for x,y in zip(ema(cl,z[0]),ema(cl,z[1]))];s=ema(m,z[2]);g=sma(cl,z[3]) if L=='macd_loc' else None
        for i in range(z[1]*4,n):
            if g is None or g[i] is not None:w[i]=(m[i]>s[i] and (g is None or cl[i]>g[i]),m[i],s[i])
    elif L=='kenh':                         # phá đỉnh n nến thì mua, thủng đáy m nến thì bán
        for i in range(max(z[0],z[1]),n):
            u=max(hi[i-z[0]:i]);d=min(lo[i-z[1]:i]);st=cl[i]>=d if st else cl[i]>u;w[i]=(st,cl[i],d if st else u)
    elif L in('rsi','rsi_loc'):             # mua khi quá bán, bán khi hồi
        r=rsi(cl,z[0]);g=sma(cl,z[3]) if L=='rsi_loc' else None
        for i in range(n):
            if r[i] is None or (g is not None and g[i] is None):continue
            st=r[i]<z[2] if st else r[i]<z[1] and (g is None or cl[i]>g[i]);w[i]=(st,r[i],z[2] if st else z[1])
    elif L in('bb_pha','bb_hoi'):
        m,s=band(cl,z[0])
        for i in range(z[0]-1,n):
            if L=='bb_pha':k=m[i]+z[1]*s[i];st=cl[i]>m[i] if st else cl[i]>k
            else:k=m[i]-z[1]*s[i];st=cl[i]<m[i] if st else cl[i]<k
            w[i]=(st,cl[i],m[i] if st else k)
    elif L=='da_khung':                     # bỏ phiếu: giá cao hơn n nến trước ở bao nhiêu khung
        for i in range(max(z),n):v=sum(cl[i]>cl[i-k] for k in z);w[i]=(v*2>len(z),v,len(z))
    else:raise ValueError(L)
    tr=[0]+[max(hi[i],cl[i-1])-min(lo[i],cl[i-1]) for i in range(1,n)];at=sma(tr,c['atr'])
    return {B[i][0]:dict(mua=bool(w[i][0]),atr=at[i],a=w[i][1],b=w[i][2]) for i in range(c['atr'],n) if w[i] is not None}

# ---------- mô phỏng ----------
def simulate(P,a,b,cfg=None,stop_from=None,sig=None,start=None):
    """P={'BTC':{giờ:(mở,cao,thấp,đóng)},...}; chạy các giờ [a,b). `start`: giờ đầu tiên có giá để khởi tạo chỉ báo."""
    c={**DEFAULT,**(cfg or {})};fee=c['phi'];step=c['tf']*H
    if sig is None:sig={k:signals(p,c,start or max(min(p),a-22*DAY),b) for k,p in P.items()}
    cash=peak=nav=float(c['von']);dd=0.;pos={};trades=[];events=[];curve=[];days=[];skip=[];cur={};locked=set()
    dead=None;realized=fees=0.;day0=nav;real0=0.;inmk=0;close={}
    def value(px):return cash+sum(x['q']*px[k]*(1-fee) for k,x in pos.items())
    def ev(t,k,what,x,vnd,note=''):events.append(dict(t=iso(t),coin=k,loai=what,gia=round(x,2),vnd=round(vnd),ghi_chu=note))
    def sell(k,t,x,why):
        nonlocal cash,realized,fees
        o=pos.pop(k);gross=o['q']*x;cash+=gross*(1-fee);fees+=gross*fee;pl=gross*(1-fee)-o['cost'];realized+=pl
        trades.append(dict(coin=k,mua=o['t'],ban=iso(t),gia_mua=round(o['gia'],2),gia_ban=round(x,2),von=round(o['cost']),lai=round(pl),pct=round(100*pl/o['cost'],2),ly_do=why))
        ev(t,k,'BÁN',x,gross,why)
        if c['cho_reset'] and why=='Cắt lỗ':locked.add(k)
    for t in range(a,b,H):
        now={k:p[t] for k,p in P.items()}
        if (t+7*H)%DAY==0 or t==a:day0=nav;real0=realized
        off=dead or (stop_from is not None and t>=stop_from)
        if off and pos:
            for k in list(pos):sell(k,t,now[k][0],'Dừng khẩn cấp')
        turn=False
        for k in P:
            if t in sig[k]:
                cur[k]=sig[k][t];turn=True
                if not cur[k]['mua']:locked.discard(k)
        if turn:
            for k in P:                     # bán trước, mua sau
                if k in pos and not cur[k]['mua']:sell(k,t,now[k][0],'Hết tín hiệu')
            opens={k:v[0] for k,v in now.items()};base=value(opens)
            for k in P:
                if k in pos or off or k in locked or t not in sig[k] or not cur[k]['mua']:continue
                o=now[k][0];gap=c['k_atr']*cur[k]['atr'];used=sum(y['q']*opens[z] for z,y in pos.items())
                bud=min(c['tran']*base,c['rui_ro']*base/(gap/o+2*fee),c['tong']*base-used,cash)
                if bud/c['fx']<c['toi_thieu_usd']:skip.append(dict(t=iso(t),coin=k));continue
                cash-=bud;fees+=bud*fee
                pos[k]=dict(t=iso(t),gia=o,q=bud*(1-fee)/o,cost=bud,stop=o-gap);ev(t,k,'MUA',o,bud,f'Cắt lỗ {o-gap:,.0f}')
        for k in list(pos):
            if now[k][2]<=pos[k]['stop']:sell(k,t,min(now[k][0],pos[k]['stop']),'Cắt lỗ')
        close={k:v[3] for k,v in now.items()};nav=value(close);peak=max(peak,nav);inmk+=sum(x['q']*close[k] for k,x in pos.items())/nav
        if nav<=peak*(1-c['dung']) and not dead:
            dead=iso(t)
            for k in list(pos):sell(k,t,close[k],'Chạm mức dừng')
            nav=value(close)
        dd=max(dd,1-nav/peak);curve.append((t,nav))
        if (t+7*H)%DAY==23*H or t+H==b:days.append(dict(ngay=day(t),nav=round(nav),lai=round(nav-day0),chot=round(realized-real0)))
    held={}
    for k,x in pos.items():
        val=x['q']*close[k]*(1-fee)
        held[k]=dict(tu=x['t'],gia_mua=round(x['gia'],2),gia=close[k],q=x['q'],gia_tri=round(val),von=round(x['cost']),lai=round(val-x['cost']),stop=round(x['stop'],2),neu_dinh_stop=round(x['q']*x['stop']*(1-fee)-val))
    r4=lambda v:v if isinstance(v,(bool,int)) else float(f'{v:.7g}')
    return dict(nav=round(nav),cash=round(cash),peak=round(peak),dd=round(100*dd,2),dd_now=round(100*(1-nav/peak),2),realized=round(realized),fees=round(fees),
                running=round(sum(x['lai'] for x in held.values())),at_risk=round(sum(x['neu_dinh_stop'] for x in held.values())),pos=held,trades=trades,events=events,
                days=days,skip=skip,signal={k:{n:r4(v) for n,v in s.items()} for k,s in cur.items()},dead=dead,curve=curve,ty_trong_tb=round(100*inmk/max(1,(b-a)//H),1),cho_reset=sorted(locked))
def hold(P,a,b,share,V,fee=.002):
    """Đối chứng: chia đều `share` vốn vào các coin một lần rồi giữ."""
    w=share/len(P);return [(t,V*(1-share+sum(w*(1-fee)**2*p[t][3]/p[a][0] for p in P.values()))) for t in range(a,b,H)]
