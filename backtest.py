"""Exploratory retrospective backtest; not point-in-time or predictive validation."""
import os,json,urllib.request,urllib.parse,datetime,pathlib,time
from analytics import evaluate
from diagnostics import diagnostics
IDS=["DGS10","DGS30","BAMLH0A0HYM2","BAMLH0A3HYC","BAMLC0A0CM","SOFR","IORB","WPC","WREPO","DCOILBRENTEU","T10YIE","STLFSI4","NFCI","ANFCI","VIXCLS"]
IDS += ["EFFR","VXVCLS","DEXJPUS","SP500","NASDAQCOM","DTWEXBGS"]
IDS += ["BAA10Y","AAA10Y","T10Y3M","TEDRATE"]
def fetch(s):
    for i in range(3):
        try:
            q=urllib.parse.urlencode(dict(series_id=s,api_key=os.environ["FRED_API_KEY"],file_type="json",observation_start="2006-01-01"))
            with urllib.request.urlopen("https://api.stlouisfed.org/fred/series/observations?"+q,timeout=60) as r:
                return [(datetime.date.fromisoformat(x["date"]),float(x["value"])) for x in json.load(r)["observations"] if x["value"]!="."]
        except Exception: time.sleep(2**i)
    return []
def main():
    series={s:fetch(s) for s in IDS}
    events={"GFC":"2008-09-15","repo":"2019-09-17","covid":"2020-03-16","SVB":"2023-03-10","carry":"2024-08-05"}
    out={}
    for name,date in events.items():
        out[name]={}
        for offset in [-60,-30,-14,-7,0,7,30,60]:
            day=datetime.date.fromisoformat(date)+datetime.timedelta(days=offset)
            data={}
            for s,rows in series.items():
                eligible=[(d,v) for d,v in rows if d<=day]
                if eligible:
                    d,v=eligible[-1]; age=(day-d).days
                    prev=eligible[-2][1] if len(eligible)>1 else v
                    data[s]=dict(value=v,date=str(d),previous_value=prev,change=v-prev,status="ok" if age<= (7 if s not in ("WPC","WREPO","STLFSI4","NFCI","ANFCI") else 14) else "stale")
            out[name][str(offset)]=dict(date=str(day),analysis=evaluate(data),diagnostics=diagnostics(data))
    controls={}
    for year in range(2007,2027):
        for month in range(1,13):
            day=datetime.date(year,month,15)
            if day>datetime.date.today(): continue
            if any(abs((day-datetime.date.fromisoformat(x)).days)<=60 for x in events.values()): continue
            data={}
            for s,rows in series.items():
                eligible=[(d,v) for d,v in rows if d<=day]
                if len(eligible)<2: continue
                d,v=eligible[-1]; prev=eligible[-2][1]
                data[s]=dict(value=v,date=str(d),previous_value=prev,change=v-prev,status="ok" if (day-d).days<=14 else "stale")
            controls[str(day)]=dict(analysis=evaluate(data),diagnostics=diagnostics(data))
    p=pathlib.Path("results");p.mkdir(exist_ok=True)
    (p/"backtest.json").write_text(json.dumps(dict(method="revised historical observations; observation date is not release date; not out-of-sample",coverage={k:len(v) for k,v in series.items()},events=out,comparison_dates=controls,summary={"sample_count":len(controls),"legacy_alert_count":sum(bool(x["analysis"]["alerts"]) for x in controls.values()),"diagnostic_alert_count":sum(bool(x["diagnostics"]["signals"]) for x in controls.values()),"combined_alert_count":sum(bool(x["analysis"]["alerts"] or x["diagnostics"]["signals"]) for x in controls.values()),"event_day_combined_count":sum(bool(x["0"]["analysis"]["alerts"] or x["0"]["diagnostics"]["signals"]) for x in out.values())}),indent=2))
if __name__=="__main__":main()
