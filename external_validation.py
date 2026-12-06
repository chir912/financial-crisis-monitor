import datetime as dt,json,pathlib,bisect,collections
import external_sources as ext
EVENTS={"GFC":"2008-09-15","Repo":"2019-09-17","Covid":"2020-03-16","SVB":"2023-03-10","Carry":"2024-08-05"}
LAGS={"CFTC":7,"Caldara":14,"OFR":5}
def lag(source): return next((v for k,v in LAGS.items() if source.startswith(k)),2)
def evaluate(source,raw):
    dates=sorted(raw); values=[raw[d] for d in dates]; signals=[]; eligible=[]
    for i,d in enumerate(dates):
        if i<252: continue
        prior=sorted(values[max(0,i-1260):i])
        # High levels only; gold and yields are exploratory, not causal signals.
        pct=bisect.bisect_left(prior,values[i])/len(prior)
        available=dt.date.fromisoformat(d)+dt.timedelta(days=lag(source))
        eligible.append((available,pct>=.95))
    events={}
    for name,date in EVENTS.items():
        end=dt.date.fromisoformat(date)
        events[name]={}
        for days in (7,14,30,60):
            window=[flag for d,flag in eligible if end-dt.timedelta(days=days)<=d<end]
            events[name][str(days)]={"observations":len(window),"signals":sum(window),"detected":any(window) if window else None}
    comparison=[flag for d,flag in eligible if all(abs((d-dt.date.fromisoformat(e)).days)>60 for e in EVENTS.values())]
    holdout=[flag for d,flag in eligible if d.year>=2019 and all(abs((d-dt.date.fromisoformat(e)).days)>60 for e in EVENTS.values())]
    return {"count":len(dates),"first":dates[0],"last":dates[-1],"assumed_lag_days":lag(source),"events":events,"comparison_count":len(comparison),"comparison_signals":sum(comparison),"holdout_comparison_count":len(holdout),"holdout_comparison_signals":sum(holdout)}
def main():
    ext.CAPTURE_HISTORY=True
    status=ext.collect_external()
    results={k:evaluate(k,v) for k,v in ext.HISTORY.items() if v}
    p=pathlib.Path("results");p.mkdir(exist_ok=True)
    (p/"external_validation.json").write_text(json.dumps({"method":"Retrospective revised observations; prior-only rolling percentile; assumed publication lags; not independent predictive validation","official_score":None,"source_status":status,"series":results},indent=2))
if __name__=="__main__":main()
