"""Experimental chronological threshold selection; revised data, assumed lags."""
import datetime as dt,bisect,json,pathlib
from concurrent.futures import ThreadPoolExecutor
from backtest import fetch
from external_validation import EVENTS
from compound_validation import features
import external_sources as ext
IDS=["DGS10","DGS30","DEXJPUS","SP500","SOFR","EFFR","IORB","WPC","WREPO","DPSACBW027SBOG","BAA10Y","BAMLH0A0HYM2","NFCI","STLFSI4","DCOILBRENTEU","T10YIE"]
WEEKLY={"WPC","WREPO","DPSACBW027SBOG","NFCI","STLFSI4"}
GROUPS={"sovereign":["DGS10","DGS30","MOVE"],"bank":["DEPOSIT","WPC","BAA10Y"],"funding":["SOFR_EFFR","SOFR_IORB","WREPO"],"carry":["JPY","JGB10","EQUITY"],"system":["OFR","NFCI","STLFSI4","HY","VIX9D"],"geopolitics":["GPR","DCOILBRENTEU","T10YIE"],"leverage":["CFTC","MOVE","SOFR_EFFR"]}
def rank(rows,weekly=False,direction=1,relative=False,level=False):
    dates=sorted(rows); step=1 if weekly else 5; history=[]; out={}
    for i,d in enumerate(dates):
        if i<step:continue
        p=dates[i-step]
        if not level and not (5<= (d-p).days<=10 if weekly else 4<= (d-p).days<=12):continue
        x=rows[d]; old=rows[p]
        if relative and old<=0:continue
        v=direction*(x if level else (100*(x/old-1) if relative else x-old))
        if len(history)>=(52 if weekly else 252):
            past=sorted(history[-(260 if weekly else 1260):])
            out[d+dt.timedelta(days=7 if weekly else 2)]=bisect.bisect_left(past,v)/len(past)
        history.append(v)
    return out
def main():
    with ThreadPoolExecutor(max_workers=4) as pool: raw=dict(zip(IDS,pool.map(fetch,IDS)))
    raw={k:dict(v) for k,v in raw.items()}
    f={k:rank(v,k in WEEKLY) for k,v in raw.items()}
    for k,a,b in [("SOFR_EFFR","SOFR","EFFR"),("SOFR_IORB","SOFR","IORB")]:
        f[k]=rank({d:v-raw[b][d] for d,v in raw[a].items() if d in raw[b]},level=True)
    for k,s,w in [("JPY","DEXJPUS",False),("EQUITY","SP500",False),("DEPOSIT","DPSACBW027SBOG",True)]:
        f[k]=rank(raw[s],w,-1,True)
    f["HY"]=f["BAMLH0A0HYM2"]
    ext.CAPTURE_HISTORY=True; status=ext.collect_external()
    aliases={"MOVE":"Yahoo Finance MOVE index","JGB10":"Ministry of Finance Japan JGB 10Y","OFR":"OFR FSI","VIX9D":"Cboe VIX9D","GPR":"Caldara-Iacoviello daily GPR","CFTC":"CFTC TFF 10-year Treasury futures leveraged funds"}
    for k,s in aliases.items(): f[k]=features(s,ext.HISTORY.get(s,{}))
    def aligned(k,d):
        for i in range(10 if k in WEEKLY or k in ("DEPOSIT","CFTC") else 5):
            x=f.get(k,{}).get(d-dt.timedelta(days=i))
            if x is not None:return x
        return None
    events={k:dt.date.fromisoformat(v) for k,v in EVENTS.items()}
    records=[]; d=dt.date(2007,1,1)
    while d<=dt.date.today():
        if d.weekday()<5:
            vals={k:[aligned(s,d) for s in ss] for k,ss in GROUPS.items()}
            records.append((d,vals))
        d+=dt.timedelta(days=1)
    def classify(vals,t):
        eligible=[v for v in vals.values() if sum(x is not None for x in v)>=3]
        if len(eligible)<3:return None
        counts=[sum(x is not None and x>=t for x in v) for v in eligible]
        return 3 if sum(c>=2 for c in counts)>=2 else 2 if max(counts)>=2 else 1 if max(counts)>=1 else 0
    def metrics(rows,t):
        levels=[(d,classify(v,t)) for d,v in rows]; levels=[(d,v) for d,v in levels if v is not None]
        controls=[v for d,v in levels if all(abs((d-e).days)>60 for e in events.values())]
        return {"eligible":len(levels),"controls":len(controls),"control_rates":{str(l):sum(v>=l for v in controls)/len(controls) if controls else None for l in (1,2,3)},"events":{k:{str(w):{"eligible":len(a),"counts":{str(l):sum(v>=l for v in a) for l in (1,2,3)}} for w in (7,14,30,60) for a in [[v for d,v in levels if e-dt.timedelta(days=w)<=d<e]]} for k,e in events.items()}}
    thresholds=[.85,.90,.95,.975,.99]
    folds={}
    for year in range(2019,dt.date.today().year+1):
        train=[r for r in records if r[0].year<year and r[0]<dt.date(year,1,1)-dt.timedelta(days=60)]
        test=[r for r in records if r[0].year==year]
        candidates=[(t,metrics(train,t)) for t in thresholds]
        feasible=[(t,m) for t,m in candidates if m["controls"]>=252 and m["control_rates"]["2"]<=.05]
        chosen=min((t for t,m in feasible),default=None)
        folds[str(year)]={"threshold":chosen,"train":dict((str(t),m) for t,m in candidates),"test":metrics(test,chosen) if chosen is not None else None}
    p=pathlib.Path("results");p.mkdir(exist_ok=True)
    (p/"expanded_validation.json").write_text(json.dumps({"official":False,"method":"Expanding annual training, choose lowest threshold with <=5% level-2 comparison frequency; 60-day embargo; revised observations and assumed lags, event list previously inspected; not independent prospective validation","groups":GROUPS,"feature_counts":{k:len(v) for k,v in f.items()},"sensitivity":{str(t):metrics(records,t) for t in thresholds},"folds":folds},indent=2))
if __name__=="__main__":main()
