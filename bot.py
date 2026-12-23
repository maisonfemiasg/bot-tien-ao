"""Bot tiền ảo: tải nến Coinbase còn thiếu, tính lại từ đầu kỳ, ghi docs/data.json và cảnh báo.
Chỉ dùng dữ liệu công khai. Không có khóa API, không gửi lệnh."""
import csv,json,sys,time,urllib.request
from pathlib import Path
from bots import *
import payload
ROOT=Path(__file__).parent;COINS={'BTC':'BTC-USD','ETH':'ETH-USD'}
def get(url):
    r=urllib.request.Request(url,headers={'User-Agent':'paper-bot/1.0','Accept':'application/json'})
    for n in range(4):
        try:
            with urllib.request.urlopen(r,timeout=30) as f:return json.load(f)
        except Exception:
            if n==3:raise
            time.sleep(3*(n+1))
def read(k):
    f=ROOT/'data'/f'{k}.csv'
    if not f.exists():return {}
    with open(f,newline='') as g:p={int(r[0]):tuple(map(float,r[1:5])) for r in list(csv.reader(g))[1:]}
    # bản cũ từng lưu nến tạm (4 giá đều bằng giá đóng giờ trước): bỏ ra để tải lại nến thật
    return {t:v for t,v in p.items() if not (len(set(v))==1 and t-H in p and p[t-H][3]==v[0])}
def write(k,p):
    (ROOT/'data').mkdir(exist_ok=True)
    with open(ROOT/'data'/f'{k}.csv','w',newline='') as g:
        w=csv.writer(g);w.writerow(['gio_utc','mo','cao','thap','dong']);w.writerows([t,*p[t]] for t in sorted(p))
def update(k,p,a,b,fetch=get):
    """Tải các giờ còn thiếu trong [a,b), kể cả giờ thiếu cũ. Nến thật đã lưu không bị sửa."""
    miss=[t for t in range(a,b,H) if t not in p]
    while miss:
        t=miss[0];e=min(b-H,t+249*H)
        for r in fetch(f'https://api.exchange.coinbase.com/products/{COINS[k]}/candles?granularity=3600&start={t}&end={e}'):
            u,l,h,o,c=int(r[0]),*map(float,r[1:5])
            if a<=u<b and u not in p:
                if not 0<l<=min(o,c)<=max(o,c)<=h<float('inf'):raise ValueError(f'Nến lỗi {k} {iso(u)}')
                p[u]=(o,h,l,c)
        miss=[t for t in miss if t>e];time.sleep(.15 if fetch is get else 0)
    if a not in p:raise ValueError(f'Thiếu nến đầu tiên của {k}')
    return p
def fill(p,a,b,now):
    """Bản dùng để tính: giờ thiếu quá 6 giờ thì tạm dùng giá đóng trước đó. KHÔNG lưu vào sổ giá.
    Khi sàn bổ sung nến thật, lần chạy sau tự thay và tính lại. Trả (giá, các giờ tạm lấp, mốc cuối)."""
    q=dict(p);gaps=[]
    for t in range(a,b,H):
        if t not in q:
            if now-t<6*H:return q,gaps,t
            c=q[t-H][3];q[t]=(c,)*4;gaps.append(t)
    return q,gaps,b
def main(now=None,fetch=get):
    now=int(now or time.time());cfg=json.loads((ROOT/'config.json').read_text());a=stamp(cfg['bat_dau']);end=now//H*H
    today=(end+7*H)//DAY*DAY-7*H;begin=min(a,today)-WARM;P={};gaps={}
    for k in COINS:
        real=update(k,read(k),begin,end,fetch);write(k,real);P[k],g,e=fill(real,begin,end,now);gaps[k]=g;end=min(end,e)
    gaps={k:[iso(t) for t in g if t<end] for k,g in gaps.items()}
    out=ROOT/'docs'/'data.json';old=json.loads(out.read_text()) if out.exists() else {}
    V=cfg['von'];fee=cfg['phi'];stop=stamp(cfg['dung_khan_cap_tu']) if cfg.get('dung_khan_cap_tu') else None
    c={k:v for k,v in cfg.items() if k in DEFAULT};book=signal_book(P,begin,end);on=end>a;B={};curve=[]
    for i in BOTS:
        if on:x=run(i,P,a,end,c,book,stop);curve=x['curve'];B[i]=payload.finish(P,i,x,fee,45)
        else:                                # chưa tới ngày bắt đầu: chỉ xem trước tín hiệu
            tin=[dict(coin=k,luat=m[0],ts=m[1],tf=m[2],**last(book[m][k],end)) for m in BOTS[i]['luat'] for k in P]
            B[i]=dict(ten=BOTS[i]['ten'],vai=BOTS[i]['vai'],mo_ta=BOTS[i]['mo_ta'],nav=V,cash=V,von=V,dd=0,dd_now=0,realized=0,fees=0,running=0,at_risk=0,vt=[],tin=tin,trades=[],events=[],days=[],skip=0,dead=None,
                curve=[],curve_ex=None,best=None,n=0,n_win=0,pf=None,ty_trong_tb=0)
    h=hold(P,a,end,.2,V,fee) if on else []
    s=dict(ban=4,trang_thai=('dung' if stop and end>stop else 'chay') if on else 'cho',tu=iso(a),den=iso(end),cap_nhat=now,gia_den=end,phi=fee,thieu=gaps,lap_gio=sum(map(len,gaps.values())),
        von_qua_nho=cfg['tran']*V/cfg['fx']<DEFAULT['toi_thieu_usd'],von=V,dung=cfg['dung'],rui_ro=cfg['rui_ro'],thi_truong=payload.market(P,end),t=payload.times(h,45),hold=payload.thin(h,45),
        hold_nav=round(h[-1][1]) if h else V,bots=B,cau_hinh=cfg)
    out.write_text(json.dumps(s,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    alert(old,s,now);print(iso(end),s['trang_thai'],' | '.join(f"{i} {x['nav']:,}đ" for i,x in B.items()));return s
def last(sg,end):
    t=max(x for x in sg if x<=end);r=lambda v:v if isinstance(v,(bool,int)) else float(f'{v:.7g}');return {k:r(v) for k,v in sg[t].items()}
def alert(old,s,now):
    """Báo ngay: lệnh của bot chính, bot nào tự dừng. Bot khác gom vào báo cáo tuần để khỏi ngập email."""
    f=ROOT/'canh_bao.md';f.unlink(missing_ok=True);L=[];O=old.get('bots',{});key=lambda e:(e['t'],e['coin'],e['loai'])
    seen={key(e) for e in O.get('D01',old).get('events',[])};new=[e for e in s['bots']['D01']['events'] if key(e) not in seen];vnd=lambda x:f'{x:+,.0f}đ'.replace(',','.')
    for e in new:L.append(f"- **{e['loai']} {e['coin']}** lúc {e['t'].replace('T',' ')}, giá ${e['gia']:,.2f}, giá trị {e['vnd']:,}đ. {e['ghi_chu']}")
    title=f"D01 có lệnh ảo mới: {', '.join(e['loai']+' '+e['coin'] for e in new[-3:])}" if new else ''
    for i,x in s['bots'].items():
        if x['dead'] and not O.get(i,{}).get('dead'):title=f'{i} ĐÃ DỪNG: giảm {s["dung"]:.0%} từ đỉnh';L.append(f'- **{i} tự dừng** lúc {x["dead"].replace("T"," ")}')
    wk=lambda t:datetime.fromtimestamp(t,VN).isocalendar()[:2]
    if old.get('cap_nhat') and s['trang_thai']!='cho' and wk(old['cap_nhat'])!=wk(now):
        title=title or 'Báo cáo tuần';L+=['','**Báo cáo tuần**','','| Bot | Lãi/lỗ | Sụt giảm lớn nhất | Lệnh đã đóng |','|---|---|---|---|']
        L+=[f"| {x['ten']} | {vnd(x['nav']-x['von'])} | {x['dd']}% | {x['n']} |" for x in s['bots'].values()]+[f"| Mua giữ 20% BTC+ETH | {vnd(s['hold_nav']-s['von'])} | | |"]
    if title:f.write_text(title+'\n'+'\n'.join(L)+'\n\nTất cả là tiền ảo.',encoding='utf-8')
if __name__=='__main__':main()
