"""Kiểm thử không cần mạng: giả lập Coinbase bằng chuỗi giá tự tạo."""
import json,math,random,shutil,tempfile,unittest
from pathlib import Path
import bot
from engine import *
def walk(seed,a,b,px):
    r=random.Random(seed);p={}
    for i,t in enumerate(range(a,b,H)):
        o=px;px*=math.exp(.0009*math.sin(i/170)*3+r.gauss(0,.006));h=max(o,px)*(1+abs(r.gauss(0,.002)));l=min(o,px)*(1-abs(r.gauss(0,.002)));p[t]=(o,h,l,px)
    return p
A=stamp('2026-12-24');W={'BTC':walk(1,A-40*DAY,A+120*DAY,45000.),'ETH':walk(2,A-40*DAY,A+120*DAY,1500.)}
def fetch(hide=()):
    def f(u):
        k='BTC' if 'BTC-USD' in u else 'ETH';s=int(u.split('start=')[1].split('&')[0]);e=int(u.split('end=')[1])
        return [[t,W[k][t][2],W[k][t][1],W[k][t][0],W[k][t][3],1.] for t in range(e,s-1,-H) if t in W[k] and t not in hide]
    return f
class T(unittest.TestCase):
    def setUp(self):
        self.d=Path(tempfile.mkdtemp());(self.d/'data').mkdir();(self.d/'docs').mkdir();shutil.copy(Path(__file__).parent/'config.json',self.d);self.r=bot.ROOT;bot.ROOT=self.d
    def tearDown(self):bot.ROOT=self.r;shutil.rmtree(self.d)
    def conf(self,**k):
        f=self.d/'config.json';c=json.loads(f.read_text());c.update(k);f.write_text(json.dumps(c))
    def test_incremental_equals_full(self):
        "Chạy từng giờ, có lúc trễ 9 giờ, phải ra đúng như chạy một lần"
        t=A-5*H
        while t<A+45*DAY:x=bot.main(t+420,fetch());t+=random.Random(t).choice([1,1,1,2,9])*H
        x=bot.main(A+45*DAY+420,fetch());shutil.rmtree(self.d/'data');(self.d/'data').mkdir();y=bot.main(A+45*DAY+420,fetch())
        for k in('nav','trades','events','curve','days'):self.assertEqual(x[k],y[k])
        self.assertGreater(len(x['events']),2)
    def test_accounting(self):
        for n in(1,13,40,77,110):
            s=bot.main(A+n*DAY+5*H,fetch());self.assertLessEqual(abs(s['nav']-s['von']-s['realized']-s['running']),len(s['trades'])+4)
            self.assertAlmostEqual(sum(d['lai'] for d in s['days']),s['nav']-s['von'],delta=len(s['days'])+2)
    def test_waiting(self):
        s=bot.main(A-3*H+60,fetch());self.assertEqual(s['trang_thai'],'cho');self.assertEqual(set(s['signal']),{'BTC','ETH'});self.assertFalse((self.d/'canh_bao.md').exists())
    def test_gap(self):
        "Thiếu nến mới thì chờ, thiếu lâu thì lấp"
        g={A+30*H,A+31*H};s=bot.main(A+33*H+60,fetch(g));self.assertEqual(s['den'],iso(A+30*H))
        s=bot.main(A+40*H+60,fetch(g));self.assertEqual(s['den'],iso(A+40*H));self.assertEqual(s['lap_gio'],4)
    def test_emergency_stop(self):
        self.conf(dung_khan_cap_tu='2027-01-20T10:00');s=bot.main(A+60*DAY,fetch());self.assertEqual(s['trang_thai'],'dung');self.assertEqual(s['pos'],{});self.assertTrue(all(e['t']<='2027-01-20T10:00' for e in s['events']))
    def test_kill_switch(self):
        self.conf(dung=.01);s=bot.main(A+110*DAY,fetch());self.assertTrue(s['dead']);self.assertEqual(s['pos'],{});self.assertTrue(all(e['t']<=s['dead'] for e in s['events']))
    def test_alerts(self):
        n=0;seen=0
        for i in range(0,40*24,6):
            s=bot.main(A+i*H+60,fetch());f=self.d/'canh_bao.md'
            if f.exists():n+=1;seen+=f.read_text().count('\n- **')
        self.assertEqual(seen,len(s['events']));self.assertGreater(n,0)
    def test_bad_candle_rejected(self):
        with self.assertRaises(ValueError):bot.main(A+5*H,lambda u:[[int(u.split('start=')[1].split('&')[0]),9,5,6,7,1]])
if __name__=='__main__':unittest.main()
