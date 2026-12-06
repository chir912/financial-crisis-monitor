"""Daily retrospective validation with conservative release-lag proxy, not ALFRED."""
import datetime as dt,json,pathlib,bisect
from backtest import IDS,fetch
from diagnostics import diagnostics
from analytics import evaluate
from shadow_score import shadow
from shadow_candidate import shadow as candidate
from collections import defaultdict
from statistics import mean
from bisect import bisect_left
from alert_policy import classify
from concurrent.futures import ThreadPoolExecutor
EVENTS=["2008-09-15","2019-09-17","2020-03-16","2023-03-10","2024-08-05"]
WEEKLY={"WPC","WREPO","STLFSI4","NFCI","ANFCI","NFCILEVERAGE"}
def main():
    ids=list(dict.fromkeys(IDS+["IRLTLT01JPM156N","NFCILEVERAGE"]))
    with ThreadPoolExecutor(max_workers=4) as p: raw=dict(zip(ids,p.map(fetch,ids)))
    dates={k:[d for d,v in rows] for k,rows in raw.items()}
    events=[dt.date.fromisoformat(x) for x in EVENTS]
    stats={}
    paired=defaultdict(list)
    yearly=defaultdict(list)
    signal_days=defaultdict(lambda: [0,0])
    history=[]
    forward=defaultdict(list)
    lead={str(e):{str(h):{"days":0,"legacy":0,"diagnostic":0,"combined":0,"signals":{}} for h in (7,14,30,60)} for e in events}
    day=dt.date(2007,1,1)
    while day<=dt.date.today():
        data={}
        for k,rows in raw.items():
            lag=45 if k=="IRLTLT01JPM156N" else (7 if k in WEEKLY else 2)
            i=bisect.bisect_right(dates[k],day-dt.timedelta(days=lag))-1
            if i<1: continue
            d,v=rows[i]; prev=rows[i-1][1]
            if (day-d).days>(75 if k=="IRLTLT01JPM156N" else (14 if k in WEEKLY else 7)): continue
            data[k]=dict(date=str(d),value=v,previous_value=prev,change=v-prev,status="ok")
        if day.weekday()<5:
            split="development" if day.year<=2018 else "retrospective_holdout"
            near=any(abs((day-e).days)<=60 for e in events)
            key=split+("_event_window" if near else "_comparison")
            a=stats.setdefault(key,dict(days=0,legacy=0,diagnostic=0,combined=0,signals={},coverage_sum=0))
            old=evaluate(data)["alerts"]; new=diagnostics(data)["signals"]
            for e in events:
                delta=(e-day).days
                for h in (7,14,30,60):
                    if 1<=delta<=h:
                        z=lead[str(e)][str(h)]
                        z["days"]+=1;z["legacy"]+=bool(old);z["diagnostic"]+=bool(new);z["combined"]+=bool(old or new)
                        for signal in set([x["series"] for x in old]+new): z["signals"][signal]=z["signals"].get(signal,0)+1
            sh=shadow(data)
            score=sh["score"]
            c=candidate(data)["score"]
            if c is not None:
                yearly[str(day.year)].append(c)
                a.setdefault("candidate_scores",[]).append(c)
                if score is not None: paired[key].append((score,c))
                if len(history)>=252:
                    ordered=sorted(history[-1260:])
                    percentile=100*bisect_left(ordered,c)/len(ordered)
                    forward[str(day.year)].append((percentile,near))
                history.append(c)
            for sig in set([x["series"] for x in old]+new): signal_days[sig][int(near)]+=1
            a.setdefault("shadow_scores",[])
            if score is not None: a["shadow_scores"].append(score)
            level=classify({"analytics":{"alerts":old},"diagnostics":{"signals":new},"coverage":len(data)/len(ids)})["level"]
            a.setdefault("policy_levels",{})
            a["policy_levels"][level]=a["policy_levels"].get(level,0)+1
            a["days"]+=1;a["legacy"]+=bool(old);a["diagnostic"]+=bool(new);a["combined"]+=bool(old or new);a["coverage_sum"]+=len(data)/len(ids)
            for s in set([x["series"] for x in old]+new): a["signals"][s]=a["signals"].get(s,0)+1
        day+=dt.timedelta(days=1)
    for a in stats.values():
        cs=a.pop("candidate_scores",[])
        a["candidate_summary"]={"count":len(cs),"mean":mean(cs) if cs else None,"min":min(cs) if cs else None,"max":max(cs) if cs else None}
        scores=a.pop("shadow_scores",[])
        a["shadow_summary"]={"count":len(scores),"mean":sum(scores)/len(scores) if scores else None,"min":min(scores) if scores else None,"max":max(scores) if scores else None}
        a["combined_frequency"]=a["combined"]/a["days"];a["mean_coverage"]=a.pop("coverage_sum")/a["days"]
    p=pathlib.Path("results");p.mkdir(exist_ok=True)
    (p/"daily_validation.json").write_text(json.dumps(dict(method="revised data with assumed release lags; thresholds previously examined on holdout events; not independent validation",stats=stats,paired={k:{"count":len(v),"v01_mean":mean(x[0] for x in v),"v02_mean":mean(x[1] for x in v)} for k,v in paired.items()},yearly={k:{"count":len(v),"mean":mean(v)} for k,v in yearly.items()},rolling_percentile={k:{"count":len(v),"event_high":sum(p>=90 and e for p,e in v),"event_days":sum(e for p,e in v),"comparison_high":sum(p>=90 and not e for p,e in v),"comparison_days":sum(not e for p,e in v)} for k,v in forward.items()},signal_counts={k:{"comparison":v[0],"event":v[1]} for k,v in signal_days.items()},pre_event_windows=lead,series_counts={k:len(v) for k,v in raw.items()}),indent=2))
if __name__=="__main__":main()
