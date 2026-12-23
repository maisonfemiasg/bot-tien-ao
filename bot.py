"""Bot tiền ảo: tải nến Coinbase còn thiếu, tính lại từ đầu kỳ, ghi docs/data.json và cảnh báo.
Chỉ dùng dữ liệu công khai. Không có khóa API, không gửi lệnh."""
import csv,json,sys,time,urllib.request
from pathlib import Path
from engine import *
import payload
ROOT=Path(__file__).parent;COINS={'BTC':'BTC-USD','ETH':'ETH-USD'};WARM=22*DAY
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
    with open(f,newline='') as g:return {int(r[0]):tuple(map(float,r[1:5])) for r in list(csv.reader(g))[1:]}
def write(k,p):
    (ROOT/'data').mkdir(exist_ok=True)
    with open(ROOT/'data'/f'{k}.csv','w',newline='') as g:
        w=csv.writer(g);w.writerow(['gio_utc','mo','cao','thap','dong']);w.writerows([t,*p[t]] for t in sorted(p))
def update(k,p,a,b,now,fetch=get):
    """Bổ sung nến đã đóng trong [a,b). Nến cũ không bao giờ bị sửa. Trả (dữ liệu, số giờ lấp)."""
    t=a
    while t in p:t+=H
    while t<b:
        e=min(b-H,t+249*H)
        for r in fetch(f'https://api.exchange.coinbase.com/products/{COINS[k]}/candles?granularity=3600&start={t}&end={e}'):
            u,l,h,o,c=int(r[0]),*map(float,r[1:5])
            if a<=u<b and u not in p:
                if not 0<l<=min(o,c)<=max(o,c)<=h<float('inf'):raise ValueError(f'Nến lỗi {k} {iso(u)}')
                p[u]=(o,h,l,c)
        t=e+H;time.sleep(.15 if fetch is get else 0)
    filled=0
    if a not in p:raise ValueError(f'Thiếu nến đầu tiên của {k}')
    for t in range(a+H,b,H):            # sàn ngừng giao dịch: sau 6 giờ mới lấp bằng giá đóng trước đó
        if t not in p:
            if now-t<6*H:break
            c=p[t-H][3];p[t]=(c,c,c,c);filled+=1
    return p,filled
def main(now=None,fetch=get):
    now=int(now or time.time());cfg=json.loads((ROOT/'config.json').read_text());a=stamp(cfg['bat_dau']);end=now//H*H
    today=(end+7*H)//DAY*DAY-7*H;begin=min(a,today)-WARM;P={};filled=0
    for k in COINS:
        P[k],n=update(k,read(k),begin,end,now,fetch);filled+=n
        b=begin
        while b in P[k] and b<end:b+=H
        end=min(end,b);write(k,P[k])
    out=ROOT/'docs'/'data.json';old=json.loads(out.read_text()) if out.exists() else {}
    stop=stamp(cfg['dung_khan_cap_tu']) if cfg.get('dung_khan_cap_tu') else None
    if end>a:s=payload.build(P,a,end,cfg,stop);s['trang_thai']='dung' if s['dead'] or (stop and end>stop) else 'chay'
    else:                                # chưa tới ngày bắt đầu: chỉ xem trước tín hiệu
        x=simulate(P,today,end,cfg) if end>today else dict(signal={})
        V=cfg['von'];s=dict(trang_thai='cho',von=V,nav=V,cash=V,peak=V,dd=0,dd_now=0,realized=0,fees=0,running=0,at_risk=0,pos={},trades=[],events=[],days=[],
            skip=[],signal=x['signal'],dead=None,curve=[],curve_ex=None,hold=[],best=None,hold_nav=V,n=0,n_win=0,pf=None,tu=iso(a),den=iso(end),gia={k:p[end-H][3] for k,p in P.items()})
    s.update(cap_nhat=now,lap_gio=filled+old.get('lap_gio',0),cau_hinh=cfg)
    out.write_text(json.dumps(s,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    alert(old,s,now);print(iso(end),s['trang_thai'],f"{s['nav']:,}đ",len(s['events']),'sự kiện');return s
def alert(old,s,now):
    f=ROOT/'canh_bao.md';f.unlink(missing_ok=True);L=[]
    seen={(e['t'],e['coin'],e['loai']) for e in old.get('events',[])};new=[e for e in s['events'] if (e['t'],e['coin'],e['loai']) not in seen]
    vnd=lambda x:f'{x:+,.0f}đ'.replace(',','.')
    for e in new:L.append(f"- **{e['loai']} {e['coin']}** lúc {e['t'].replace('T',' ')}, giá ${e['gia']:,.2f}, giá trị {e['vnd']:,}đ. {e['ghi_chu']}")
    title=f"Lệnh ảo mới: {', '.join(e['loai']+' '+e['coin'] for e in new[-3:])}" if new else ''
    if s['dead'] and not old.get('dead'):title='BOT ĐÃ DỪNG: tài khoản giảm 15% từ đỉnh'
    wk=lambda t:datetime.fromtimestamp(t,VN).isocalendar()[:2]
    if old.get('cap_nhat') and s['trang_thai']!='cho' and wk(old['cap_nhat'])!=wk(now):
        title=title or 'Báo cáo tuần'
        L+=['',f"**Báo cáo tuần.** Tài khoản {s['nav']:,}đ ({vnd(s['nav']-s['von'])}), sụt giảm lớn nhất {s['dd']}%, đã đóng {s['n']} lệnh. Giữ 20% BTC+ETH: {vnd(s['hold_nav']-s['von'])}."]
    if title:f.write_text(title+'\n'+'\n'.join(L)+'\n\nTất cả là tiền ảo.',encoding='utf-8')
if __name__=='__main__':main()
