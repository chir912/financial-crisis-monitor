"""V2.1 descriptive monitoring; never an official score or crisis probability."""
import json,pathlib,datetime as dt,math,statistics
P=pathlib.Path("results")
WEIGHTS={"sovereign":25,"credit":25,"funding":20,"leverage":15,"inflation":10,"observed_stress":5}
# Direction, minimum meaningful change in native units; provisional, not calibrated.
GROUPS={
"sovereign":{"DGS10":(1,.10),"DGS30":(1,.10),"JGB10_DAILY":(1,.10),"JGB30":(1,.10),"UST10Y_AUCTION_BTC":(-1,.10)},
"credit":{"BAMLH0A0HYM2":(1,.20),"BAMLH0A3HYC":(1,.50),"BAMLC0A4CBBB":(1,.10),"DPSACBW027SBOG":(-1,20000),"BAA10Y":(1,.15)},
"funding":{"SOFR_EFFR_BP":(1,5),"WPC":(1,5000),"WREPO":(1,10000),"WRESBAL":(-1,50000)},
"leverage":{"VIXCLS":(1,3),"VIX9D":(1,3),"MOVE":(1,10),"BASIS_PROXY":(1,100000),"DEXJPUS":(-1,2)},
"inflation":{"DCOILBRENTEU":(1,5),"T10YIE":(1,.10),"GPR":(1,20)},
"observed_stress":{"STLFSI4":(1,.15),"NFCI":(1,.10),"OFR_FSI":(1,.20)}}
STRUCTURAL={"DGS10","DGS30","JGB10_DAILY","JGB30","BAMLH0A0HYM2","BAMLH0A3HYC","BAMLC0A4CBBB","BAA10Y","DPSACBW027SBOG","WRESBAL","BASIS_PROXY","T10YIE"}
def snapshot(d):
    vals={}
    for k,v in {**d.get("series",{}),**d.get("external_series",{})}.items():
        x=v.get("value")
        if v.get("status")=="ok" and isinstance(x,(int,float)) and math.isfinite(x):
            vals[k]={"value":x,"date":v.get("date")}
    x=d.get("diagnostics",{}).get("sofr_effr_bp")
    if isinstance(x,(int,float)) and "SOFR" in vals and "EFFR" in vals and vals["SOFR"]["date"]==vals["EFFR"]["date"]:
        vals["SOFR_EFFR_BP"]={"value":x,"date":vals["SOFR"]["date"]}
    return {"observed_at":d["observed_at"],"run_id":d["run_id"],"values":vals,"quality":d.get("data_quality"),"shadow_candidate":d.get("shadow_candidate")}
def compare(now,old):
    out={}
    for g,items in GROUPS.items():
        rows={}
        for k,(direction,threshold) in items.items():
            a=now["values"].get(k); b=old["values"].get(k)
            if not a or not b or not a["date"] or not b["date"] or a["date"]<=b["date"]:continue
            change=a["value"]-b["value"]; z=direction*change/threshold
            rows[k]={"change":change,"direction":"increasing" if z>=1 else "easing" if z<=-1 else "stable","current":a,"previous":b}
        n=len(rows); up=sum(v["direction"]=="increasing" for v in rows.values()); down=sum(v["direction"]=="easing" for v in rows.values())
        out[g]={"matched":n,"configured":len(items),"up":up,"down":down,"direction":None if n<2 else "increasing" if up>down else "easing" if down>up else "stable","indicators":rows}
    valid=[v for v in out.values() if v["direction"] is not None]
    def breadth(rows):
        return {"matched":len(rows),"increasing":sum(v["direction"]=="increasing" for v in rows),"easing":sum(v["direction"]=="easing" for v in rows)}
    allrows={k:v for g in out.values() for k,v in g["indicators"].items()}
    return {"domains":out,"domain_breadth":breadth(valid),"structural_indicator_breadth":breadth([v for k,v in allrows.items() if k in STRUCTURAL]),"acute_indicator_breadth":breadth([v for k,v in allrows.items() if k not in STRUCTURAL]),"matched_weight":sum(WEIGHTS[k] for k,v in out.items() if v["direction"] is not None)}
def main():
    d=json.loads((P/"latest.json").read_text()); now=snapshot(d)
    path=P/"v21_history.json"; history=json.loads(path.read_text()) if path.exists() else []
    day=lambda x:dt.datetime.fromisoformat(x["observed_at"].replace("Z","+00:00")).date()
    # One UTC snapshot per day; never synthesize missing days.
    history=[x for x in history if day(x)<day(now)]+[now]
    history=history[-400:]
    trends={}
    for n in (7,14,30,90):
        target=day(now)-dt.timedelta(days=n)
        eligible=[x for x in history if target-dt.timedelta(days=3)<=day(x)<=target]
        trends[str(n)]={"status":"insufficient_history"} if not eligible else {"status":"available","reference":eligible[-1]["observed_at"],**compare(now,eligible[-1])}
    out={"version":"v2.1-monitoring-preview","observed_at":now["observed_at"],"run_id":now["run_id"],"official_score":None,"baseline":d["baseline"],"baseline_date":d["baseline_date"],"weights":WEIGHTS,"quality":now["quality"],"history_days":len(history),"trends":trends,"latest":now["values"],"experimental_alert":d.get("alert_policy"),"limitations":["Provisional native-unit change thresholds; not calibrated","Breadth is descriptive, not a probability or official score","Structural and acute indicator groups are proxies; not separate calibrated scores","No backfilled official scores; missing or unchanged observation dates excluded","Aggregate deposits and futures shorts are proxies; direct private credit and market depth missing"]}
    path.write_text(json.dumps(history,indent=2));(P/"v21_monitor.json").write_text(json.dumps(out,indent=2))
if __name__=="__main__":main()
