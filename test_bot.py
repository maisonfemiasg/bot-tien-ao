"""Kiểm thử không cần mạng: giả lập Coinbase bằng chuỗi giá tự tạo."""
import json,math,random,shutil,tempfile,unittest
from pathlib import Path
import bot
from bots import *
def walk(seed,a,b,px):
    r=random.Random(seed);p={}
    for i,t in enumerate(range(a,b,H)):
        o=px;px*=math.exp(.0009*math.sin(i/170)*3+r.gauss(0,.006));h=max(o,px)*(1+abs(r.gauss(0,.002)));l=min(o,px)*(1-abs(r.gauss(0,.002)));p[t]=(o,h,l,px)
    return p
A=stamp('2026-12-24');W={'BTC':walk(1,A-140*DAY,A+120*DAY,45000.),'ETH':walk(2,A-140*DAY,A+120*DAY,1500.)};CFG=json.loads((Path(__file__).parent/'config.json').read_text())
def fetch(hide=()):
    def f(u):
        k='BTC' if 'BTC-USD' in u else 'ETH';s=int(u.split('start=')[1].split('&')[0]);e=int(u.split('end=')[1])
        return [[t,W[k][t][2],W[k][t][1],W[k][t][0],W[k][t][3],1.] for t in range(e,s-1,-H) if t in W[k] and t not in hide]
    return f
class T(unittest.TestCase):
    def setUp(self):
        self.d=Path(tempfile.mkdtemp());(self.d/'docs').mkdir();(self.d/'config.json').write_text(json.dumps({**CFG,'bat_dau':'2026-12-24','dung_khan_cap_tu':None}));self.r=bot.ROOT;bot.ROOT=self.d
    def tearDown(self):bot.ROOT=self.r;shutil.rmtree(self.d)
    def conf(self,**k):
        f=self.d/'config.json';c=json.loads(f.read_text());c.update(k);f.write_text(json.dumps(c))
    def test_incremental_equals_full(self):
        "Chạy nhiều lượt, có lúc trễ hàng giờ, phải ra đúng như chạy một lần; áp cho mọi bot"
        r=random.Random(3);t=A-5*H
        while t<A+20*DAY:bot.main(t+420,fetch());t+=r.choice([1,2,9,14,30])*H
        x=bot.main(A+20*DAY+420,fetch());shutil.rmtree(self.d/'data');y=bot.main(A+20*DAY+420,fetch());self.assertEqual(x['bots'],y['bots']);self.assertGreater(len(x['bots']['E06']['events']),5)
    def test_accounting(self):
        for n in(1,40,110):
            s=bot.main(A+n*DAY+5*H,fetch())
            for i,b in s['bots'].items():
                self.assertAlmostEqual(b['nav'],b['von']+b['realized']+b['running'],delta=b['n']+20,msg=i);self.assertAlmostEqual(sum(d['lai'] for d in b['days']),b['nav']-b['von'],delta=6*len(b['days'])+20)
                self.assertAlmostEqual(b['cash']+sum(v['gia_tri'] for v in b['vt']),b['nav'],delta=20);self.assertEqual(len(b['curve']),len(s['t']))
    def test_no_lookahead(self):
        cut=A+40*DAY;F={k:{t:(v if t<cut else tuple(x*2 for x in v)) for t,v in p.items()} for k,p in W.items()};s=A-WARM;e=A+80*DAY
        g,h=signal_book(W,s,e),signal_book(F,s,e)
        for i in BOTS:self.assertEqual([v for t,v in run(i,W,A,e,{},g)['curve'] if t<cut],[v for t,v in run(i,F,A,e,{},h)['curve'] if t<cut],i)
    def test_warmup_long_enough(self):
        "130 ngày khởi tạo phải cho cùng tín hiệu như khởi tạo dài hơn"
        g,h=signal_book(W,A-140*DAY,A+9*DAY),signal_book(W,A-WARM,A+9*DAY)
        for m in g:
            for k in W:self.assertEqual({t:v['mua'] for t,v in g[m][k].items() if t>=A},{t:v['mua'] for t,v in h[m][k].items() if t>=A},m)
    def test_waiting(self):
        s=bot.main(A-3*H+60,fetch());self.assertEqual(s['trang_thai'],'cho')
        for b in s['bots'].values():self.assertEqual({x['coin'] for x in b['tin']},{'BTC','ETH'})
        self.assertFalse((self.d/'canh_bao.md').exists())
    def test_gap(self):
        g={A+30*H,A+31*H};s=bot.main(A+33*H+60,fetch(g));self.assertEqual(s['den'],iso(A+30*H));self.assertEqual(s['gia_den'],A+30*H)
        s=bot.main(A+40*H+60,fetch(g));self.assertEqual((s['den'],s['lap_gio']),(iso(A+40*H),4))
    def test_gap_recovers(self):
        g={A+i*H for i in range(12*24+3,12*24+20)};x=bot.main(A+16*DAY,fetch(g));self.assertGreater(x['lap_gio'],0);y=bot.main(A+16*DAY+H,fetch());self.assertEqual(y['lap_gio'],0)
        shutil.rmtree(self.d/'data');self.assertEqual(y['bots'],bot.main(A+16*DAY+H,fetch())['bots'])
    def test_first_day_uses_yesterday(self):
        p={t:(100.,)*4 for t in range(A-40*DAY,A-DAY,H)};p.update({t:(200.,)*4 for t in range(A-DAY,A+3*DAY,H)});g=signals(p,DEFAULT,A-40*DAY,A+H)[A];self.assertEqual((g['a'],g['b'],g['mua']),(120,105,True))
    def test_emergency_stop(self):
        self.conf(dung_khan_cap_tu='2027-01-20T10:00');s=bot.main(A+60*DAY,fetch());self.assertEqual(s['trang_thai'],'dung')
        for b in s['bots'].values():self.assertEqual(b['vt'],[]);self.assertTrue(all(e['t']<='2027-01-20T10:00' for e in b['events']))
    def test_kill_switch(self):
        self.conf(dung=.01);s=bot.main(A+110*DAY,fetch())
        for i,b in s['bots'].items():
            if b['dd']>=1.2:self.assertTrue(b['dead'],i);self.assertEqual(b['vt'],[],i);self.assertTrue(all(e['t']<=b['dead'] for e in b['events']),i)
        self.assertTrue(s['bots']['E06']['dead'])
    def test_alerts_only_main_bot(self):
        seen=0
        for i in range(0,40*24,12):
            s=bot.main(A+i*H+60,fetch());f=self.d/'canh_bao.md'
            if f.exists():seen+=f.read_text().count('\n- **')
        self.assertEqual(seen,len(s['bots']['D01']['events']))
    def test_upgrade_from_old_version(self):
        "Nâng cấp từ bản một bot: file cũ có nến tạm và data.json kiểu cũ"
        (self.d/'data').mkdir();p={t:W['BTC'][t] for t in range(A-22*DAY,A-9*H,H)};g=A-3*DAY;p[g]=(p[g-H][3],)*4;bot.write('BTC',p);(self.d/'docs'/'data.json').write_text(json.dumps(dict(cap_nhat=A-9*H,events=[],lap_gio=2)))
        s=bot.main(A-8*H+60,fetch());self.assertEqual(s['lap_gio'],0);self.assertEqual(bot.read('BTC')[g],W['BTC'][g])
    def test_small_capital(self):self.conf(von=500000);s=bot.main(A+30*DAY,fetch());self.assertTrue(s['von_qua_nho']);self.assertEqual(sum(len(b['events']) for b in s['bots'].values()),0)
    def test_bad_candle_rejected(self):
        with self.assertRaises(ValueError):bot.main(A+5*H,lambda u:[[int(u.split('start=')[1].split('&')[0]),9,5,6,7,1]])
if __name__=='__main__':unittest.main()
