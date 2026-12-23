import sys, json, time, urllib.request, pandas as pd; from concurrent.futures import ThreadPoolExecutor as P; SP = sys.argv[1]
KS = dict(zip("005930 000660 005380 373220 207940 000270 012450 034020 105560 068270 329180 035420 055550 028260 042660 012330 402340 009150 006400 035720 005490 010140 015760 051910 011200 042700 064350 267260 010120 298040 003670 066570 096770 047810 272210 009540 018260 034730 000720 079550 005935 011070 006800 032830 086790 316140 017670 352820 259960 000150 071050 010130 011790 454910".split(), "삼성전자 SK하이닉스 현대차 LG엔솔 삼바 기아 한화에어로 두산에너빌 KB금융 셀트리온 HD현대중공업 네이버 신한 삼성물산 한화오션 모비스 SK스퀘어 삼성전기 삼성SDI 카카오 포스코홀딩스 삼성중공업 한전 LG화학 HMM 한미반도체 현대로템 HD현대일렉 LS일렉 효성중공업 포스코퓨처엠 LG전자 SK이노 한국항공우주 한화시스템 HD한국조선 삼성SDS SK 현대건설 LIG넥스원 삼성전자우 LG이노텍 미래에셋 삼성생명 하나금융 우리금융 SKT 하이브 크래프톤 두산 한국금융 고려아연 SKC 두산로보틱스".split())); KQ = dict(zip("196170 247540 086520 028300 277810 058470 240810 036930 039030 403870".split(), "알테오젠 에코프로비엠 에코프로 HLB 레인보우 리노공업 원익IPS 주성엔지 이오테크닉스 HPSP".split())); N = {f"{k}.KS": v for k, v in KS.items()} | {f"{k}.KQ": v for k, v in KQ.items()}; now = int(time.time())
def get(a):
    t, iv, q = a
    for host in ("query1", "query2"):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://{host}.finance.yahoo.com/v8/finance/chart/{t}?interval={iv}&{q}", headers={"User-Agent": "Mozilla/5.0"}), timeout=12))["chart"]["result"][0]; z = r["indicators"]["quote"][0]; d = pd.DataFrame({k[0]: z[k] for k in ("open", "high", "low", "close", "volume")}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("Asia/Seoul")); return t, iv, d.dropna(subset=["c"])
        except Exception as e: err = str(e)[:60]
    return t, iv, err
J = [(t, "5m", "range=60d") for t in N] + [(t, "1d", "range=6mo") for t in N] + [(t, "1m", f"period1={now - 86400 * (7 * k + 7) + 3600}&period2={now - 86400 * 7 * k}") for t in N for k in range(4)]; D, bad = {}, {}
with P(16) as p:
    for t, iv, d in p.map(get, J):
        if isinstance(d, str): bad.setdefault(iv, []).append((t, d))
        else: D.setdefault((t, iv), []).append(d)
D = {k: (lambda z: z[~z.index.duplicated()].sort_index())(pd.concat(v)) for k, v in D.items()}; pd.to_pickle((N, D), f"{SP}/koru/top3/data.pkl")
for iv in ("5m", "1m", "1d"): z = [d for (t, i), d in D.items() if i == iv]; print(iv, len(z), "종목", min(d.index[0] for d in z), max(d.index[-1] for d in z), "실패", len(bad.get(iv, [])), bad.get(iv, [])[:3])
for iv in ("5m", "1m"): d = D["005930.KS", iv]; print(iv, d[d.index.date == pd.Timestamp("2026-12-22").date()].head(6).to_string())
