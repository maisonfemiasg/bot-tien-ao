"""Tạo docs/backtest.json. Chỉ cần chạy lại khi đổi luật: python make_backtest.py btc.csv.gz eth.csv.gz"""
import csv,gzip,json,sys
from engine import *
import payload
def load(f):
    with gzip.open(f,'rt') as g:return {int(r['h']):tuple(float(r[k]) for k in('open','high','low','close')) for r in csv.DictReader(g)}
P={'BTC':load(sys.argv[1]),'ETH':load(sys.argv[2])};cfg=json.load(open('config.json'))
s=payload.build(P,stamp('2018-01-01'),stamp('2026-11-08'),cfg,dense=0);s['trang_thai']='backtest';s['events']=[]
json.dump(s,open('docs/backtest.json','w'),ensure_ascii=False,separators=(',',':'));print(s['nav'],s['dd'],s['n'],s['hold_nav'],s['best'])
