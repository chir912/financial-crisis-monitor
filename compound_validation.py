import datetime as dt,bisect,json,pathlib,math
import external_sources as ext
from external_validation import EVENTS,lag
def features(source,raw):
    dates=sorted(raw); weekly=source.startswith("CFTC")
    step=4 if weekly else 5
    out={}
    changes=[]
    for i in range(step,len(dates)):
        d=dt.date.fromisoformat(dates[i]); prev=dt.date.fromisoformat(dates[i-step])
        if not (14<= (d-prev).days<=42 if weekly else 4<= (d-prev).days<=12): continue
        v=raw[dates[i]]-raw[dates[i-step]]
        if source.startswith("CFTC"): v=abs(v)
        if "gold" in source.lower():
            if raw[dates[i-step]]<=0: continue
            v=100*v/raw[dates[i-step]]
        if len(changes)>= (52 if weekly else 252):
            past=sorted(changes[-(260 if weekly else 1260):])
            pct=bisect.bisect_left(past,v)/len(past)
            out[d+dt.timedelta(days=lag(source))]=pct
        changes.append(v)
    return out
def main():
    ext.CAPTURE_HISTORY=True
    status=ext.collect_external()
    f={k:features(k,v) for k,v in ext.HISTORY.items()}
    groups={"market":["Cboe VIX9D","Yahoo Finance MOVE index"],"system":["OFR FSI","Cboe VIX9D"],"japan":["Ministry of Finance Japan JGB 10Y","Ministry of Finance Japan JGB 30Y"],"leverage":["CFTC TFF 10-year Treasury futures leveraged funds","Yahoo Finance MOVE index"]}
    start=dt.date(2007,1,1); end=dt.date.today(); days=[]
    while start<=end:
        if start.weekday()<5: days.append(start)
        start+=dt.timedelta(days=1)
    def aligned(k,d):
        data=f.get(k,{})
        for i in range(10 if k.startswith("CFTC") else 5):
            x=data.get(d-dt.timedelta(days=i))
            if x is not None:return x
        return None
    output={}
    for name,keys in groups.items():
        records=[]
        for d in days:
            vals=[aligned(k,d) for k in keys]
            if any(v is None for v in vals):continue
            records.append((d,all(v>=.90 for v in vals)))
        events={}
        for e,date in EVENTS.items():
            t=dt.date.fromisoformat(date)
            events[e]={str(w):{"eligible":len(a),"signals":sum(a)} for w in (7,14,30,60) for a in [[v for d,v in records if t-dt.timedelta(days=w)<=d<t]]}
        yearly={}
        for d,v in records:
            if any(abs((d-dt.date.fromisoformat(t)).days)<=60 for t in EVENTS.values()):continue
            a=yearly.setdefault(str(d.year),{"eligible":0,"signals":0});a["eligible"]+=1;a["signals"]+=int(v)
        output[name]={"inputs":keys,"events":events,"annual_comparison":yearly}
    p=pathlib.Path("results");p.mkdir(exist_ok=True)
    (p/"compound_validation.json").write_text(json.dumps({"official":False,"method":"Fixed prior-only rolling change percentile, both >=90th; annual chronological evaluation, revised data and assumed lags; not independent walk-forward training","source_status":status,"feature_counts":{k:len(v) for k,v in f.items()},"groups":output},indent=2))
if __name__=="__main__":main()
