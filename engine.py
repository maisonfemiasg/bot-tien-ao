"""Bộ luật D01 cho một tài khoản TIỀN ẢO, nhiều coin. Không có chức năng gửi lệnh thật.

Luật (chốt trước, giống nhau cho BTC và ETH):
  00:00 giờ VN mỗi ngày: mua nếu TB 5 ngày > TB 20 ngày, bán nếu không còn đúng.
  Cắt lỗ cách giá vào 2 ATR(14 ngày). Mỗi lệnh rủi ro 0,5% tài khoản (2 coin cùng mở là 1%), tối đa 20% tài khoản.
  Tài khoản giảm 15% từ đỉnh: bán hết, dừng hẳn."""
from datetime import datetime,timezone,timedelta
VN=timezone(timedelta(hours=7));H=3600;DAY=24*H
def stamp(s):return int(datetime.fromisoformat(s).replace(tzinfo=VN).timestamp())
def iso(t):return datetime.fromtimestamp(t,VN).strftime('%Y-%m-%dT%H:%M')
def day(t):return iso(t)[:10]
DEFAULT=dict(von=20_000_000,phi=.002,rui_ro=.005,tran=.20,dung=.15,fx=26_300,toi_thieu_usd=5,nhanh=5,cham=20,atr=14,k_atr=2)

def bar(p,k):                       # nến ngày kết thúc tại mốc k
    x=[p[t] for t in range(k-DAY,k,H)]
    return x[0][0],max(z[1] for z in x),min(z[2] for z in x),x[-1][3]

def simulate(P,a,b,cfg=None,stop_from=None):
    """P={'BTC':{giờ:(o,h,l,c)},...}; chạy các giờ [a,b). Trả dict trạng thái đầy đủ."""
    c={**DEFAULT,**(cfg or {})};fee=c['phi'];n=c['cham']+1
    hist={k:[bar(p,a-i*DAY) for i in range(n,0,-1)] for k,p in P.items()}
    cash=peak=nav=float(c['von']);dd=0.;pos={};trades=[];events=[];curve=[];days=[];skip=[];sig={}
    dead=None;realized=fees=0.;day0=nav;real0=0.
    def value(prices):return cash+sum(x['q']*prices[k]*(1-fee) for k,x in pos.items())
    def ev(t,k,what,price,vnd,note=''):events.append(dict(t=iso(t),coin=k,loai=what,gia=round(price,2),vnd=round(vnd),ghi_chu=note))
    def sell(k,t,x,why):
        nonlocal cash,realized,fees
        o=pos.pop(k);gross=o['q']*x;cash+=gross*(1-fee);fees+=gross*fee
        pl=gross*(1-fee)-o['cost'];realized+=pl
        trades.append(dict(coin=k,mua=o['t'],ban=iso(t),gia_mua=round(o['gia'],2),gia_ban=round(x,2),von=round(o['cost']),lai=round(pl),pct=round(100*pl/o['cost'],2),ly_do=why))
        ev(t,k,'BÁN',x,gross,why)
    for t in range(a,b,H):
        now={k:p[t] for k,p in P.items()}
        if (t-a)%DAY==0:
            day0=nav;real0=realized
            for k,p in P.items():
                if t>a:hist[k].append(bar(p,t));hist[k].pop(0)
                cl=[x[3] for x in hist[k]];f=sum(cl[-c['nhanh']:])/c['nhanh'];s=sum(cl[-c['cham']:])/c['cham'];h=hist[k][-c['atr']-1:]
                atr=sum(max(y[1],x[3])-min(y[2],x[3]) for x,y in zip(h,h[1:]))/c['atr']
                sig[k]=dict(ma_nhanh=round(f,2),ma_cham=round(s,2),atr=round(atr,2),mua=f>s)
        off=dead or (stop_from is not None and t>=stop_from)
        if off and pos:
            for k in list(pos):sell(k,t,now[k][0],'Dừng khẩn cấp')
        if (t-a)%DAY==0:
            for k in P:                     # bán trước, mua sau
                if k in pos and not sig[k]['mua']:sell(k,t,now[k][0],'Hết xu hướng')
            opens={k:v[0] for k,v in now.items()};base=value(opens)
            for k in P:
                if k in pos or off or not sig[k]['mua']:continue
                o=now[k][0];gap=c['k_atr']*sig[k]['atr']
                bud=min(c['tran']*base,c['rui_ro']*base/(gap/o+2*fee),cash)
                if bud/c['fx']<c['toi_thieu_usd']:skip.append(dict(t=iso(t),coin=k));continue
                cash-=bud;fees+=bud*fee
                pos[k]=dict(t=iso(t),gia=o,q=bud*(1-fee)/o,cost=bud,stop=o-gap);ev(t,k,'MUA',o,bud,f'Cắt lỗ {o-gap:,.0f}')
        for k in list(pos):
            if now[k][2]<=pos[k]['stop']:sell(k,t,min(now[k][0],pos[k]['stop']),'Cắt lỗ')
        close={k:v[3] for k,v in now.items()};nav=value(close);peak=max(peak,nav)
        if nav<=peak*(1-c['dung']) and not dead:
            dead=iso(t)
            for k in list(pos):sell(k,t,close[k],'Chạm mức dừng')
            nav=value(close)
        dd=max(dd,1-nav/peak);curve.append((t,nav))
        if (t-a)%DAY==23*H or t+H==b:days.append(dict(ngay=day(t),nav=round(nav),lai=round(nav-day0),chot=round(realized-real0)))
    held={}
    for k,x in pos.items():
        val=x['q']*close[k]*(1-fee)
        held[k]=dict(tu=x['t'],gia_mua=round(x['gia'],2),gia=close[k],gia_tri=round(val),von=round(x['cost']),lai=round(val-x['cost']),stop=round(x['stop'],2),
                     neu_dinh_stop=round(x['q']*x['stop']*(1-fee)-val))
    return dict(nav=round(nav),cash=round(cash),peak=round(peak),dd=round(100*dd,2),dd_now=round(100*(1-nav/peak),2),realized=round(realized),fees=round(fees),
                running=round(sum(x['lai'] for x in held.values())),at_risk=round(sum(x['neu_dinh_stop'] for x in held.values())),pos=held,trades=trades,
                events=events,days=days,skip=skip,signal=sig,dead=dead,curve=curve)
def hold(P,a,b,share,V,fee=.002):
    """Đối chứng: chia đều `share` vốn vào các coin một lần rồi giữ."""
    w=share/len(P);return [(t,V*(1-share+sum(w*(1-fee)**2*p[t][3]/p[a][0] for p in P.values()))) for t in range(a,b,H)]
