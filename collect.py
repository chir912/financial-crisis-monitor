import os,json,time,datetime,urllib.request,urllib.parse,pathlib,uuid
from analytics import evaluate
from diagnostics import diagnostics
from concurrent.futures import ThreadPoolExecutor
SERIES={"DGS2":7,"DGS10":7,"DGS30":7,"DEXJPUS":7,"BAMLH0A0HYM2":7,"BAMLC0A0CM":7,"BAMLH0A3HYC":7,"SOFR":7,"IORB":7,"RRPONTSYD":7,"WRESBAL":14,"WALCL":14,"TREAST":14,"WREPO":14,"WPC":14,"VIXCLS":7,"DCOILWTICO":10,"DCOILBRENTEU":10,"CPIAUCSL":45,"CPILFESL":45,"T10YIE":7,"STLFSI4":14,"NFCI":14,"ANFCI":14,"DRTSCILM":120,"DRALACBN":120}
SERIES.update({"IRLTLT01JPM156N":75,"NFCICREDIT":14,"NFCILEVERAGE":14,"NFCIRISK":14,"BAMLC0A4CBBB":7,"DFF":7,"DPRIME":7,"T10Y2Y":7,"T5YIE":7,"DRSFRMACBS":180,"VXVCLS":7,"EFFR":7,"OBFR":7,"DTWEXBGS":14,"SP500":7,"NASDAQCOM":7})
SERIES.update({"CPIAUCSL":75,"CPILFESL":75,"DRALACBN":180,"DEXJPUS":14})
SERIES.update({"BAA10Y":7,"AAA10Y":7,"BAA":45,"AAA":45,"TEDRATE":7,"T10Y3M":7,"STLPPM":14})
# TEDRATE discontinued; exclude from live coverage.
SERIES.pop("TEDRATE")
# STLPPM is not a verified live source; do not collect.
SERIES.pop("STLPPM")
SERIES.update({"DPSACBW027SBOG":14,"DPSACBW027NBOG":14})
SERIES.update({"NFCINONFINLEVERAGE":14,"DRTSCIS":180,"DRTSCLCC":180,"CORCCACBS":180,"DRCCLACBS":180,"IRLTLT01JPM156N":75})
def collect(item):
    sid,limit=item
    for attempt in range(3):
        try:
            q=urllib.parse.urlencode(dict(series_id=sid,api_key=os.environ["FRED_API_KEY"],file_type="json",sort_order="desc",limit=40,observation_end=datetime.date.today().isoformat()))
            with urllib.request.urlopen("https://api.stlouisfed.org/fred/series/observations?"+q,timeout=30) as r:
                rows=json.load(r)["observations"]
            valid=[(x["date"],float(x["value"])) for x in rows if x["value"]!="." and x["date"]<=datetime.date.today().isoformat()]
            d,v=valid[0]; age=(datetime.date.today()-datetime.date.fromisoformat(d)).days
            extra={}
            if sid in ("CPIAUCSL","CPILFESL"):
                target=datetime.date.fromisoformat(d).replace(year=datetime.date.fromisoformat(d).year-1).isoformat()
                old=next((y for x,y in valid if x==target),None)
                if old: extra["yoy_pct"]=100*(v/old-1)
            return sid,dict(**extra,date=d,value=v,previous_date=valid[1][0],previous_value=valid[1][1],change=v-valid[1][1],age_days=age,status="stale" if age>limit else "ok",source="FRED")
        except Exception as e:
            error=type(e).__name__
            time.sleep(2**attempt)
    return sid,dict(status="error",error=error,source="FRED")
def main():
    with ThreadPoolExecutor(max_workers=4) as pool: data=dict(pool.map(collect,SERIES.items()))
    now=datetime.datetime.now(datetime.timezone.utc)
    missing=["JGB10","JGB30","MOVE","OFR_FSI","GOLD","TREASURY_AUCTIONS","MARKET_DEPTH","BASIS_TRADE","PRIVATE_CREDIT","GEOPOLITICS"]
    report=dict(run_id=str(uuid.uuid4()),observed_at=now.isoformat(),model="v2.0",baseline=6.3,baseline_date="2026-11-18",weights=[25,25,20,15,10,5],series=data,unimplemented=missing,score=None,score_status="not_calibrated",status="partial",coverage=sum(x["status"]=="ok" for x in data.values())/len(data))
    from external_sources import collect_external
    report["external_series"]=collect_external()
    from external_sources import structural_proxies
    report["structural_proxies"]=structural_proxies(data)
    report["external_coverage"]=sum(x["status"]=="ok" for x in report["external_series"].values())/len(report["external_series"])
    report["analytics"]=evaluate(data)
    from shadow_score import shadow
    report["shadow_score"]=shadow(data)
    from shadow_candidate import shadow as candidate
    report["shadow_candidate"]=candidate(data)
    dep=data.get("DPSACBW027SBOG",{})
    report["bank_deposit_monitor"]={"status":"unavailable","weekly_pct":None,"experimental":True}
    if dep.get("status")=="ok" and dep.get("previous_value") and (datetime.date.fromisoformat(dep["date"])-datetime.date.fromisoformat(dep["previous_date"])).days==7:
        report["bank_deposit_monitor"].update(status="ok",weekly_pct=100*dep["change"]/dep["previous_value"],date=dep["date"],source="FRED DPSACBW027SBOG")
    report["bank_deposit_monitor"]["limitation"]="Aggregate deposits only; not a bank-run detector; no score contribution"
    report["diagnostics"]=diagnostics(data)
    report["data_quality"]={"implemented_count":len(data),"fresh_count":sum(v["status"]=="ok" for v in data.values()),"missing_or_stale":[k for k,v in data.items() if v["status"]!="ok"],"not_implemented":["VIX9D","MOVE","OFR_FSI","GOLD","JGB30","TREASURY_AUCTIONS","PRIVATE_CREDIT","BASIS_TRADE","MARKET_DEPTH","GEOPOLITICS"]}
    external_map={"VIX9D":"VIX9D","OFR_FSI":"OFR_FSI","JGB30":"JGB30","GOLD":"GOLD","MOVE":"MOVE","TREASURY_AUCTIONS":"UST10Y_AUCTION_BTC","GEOPOLITICS":"GPR"}
    report["data_quality"]["external_fresh_count"]=sum(v["status"]=="ok" for v in report["external_series"].values())
    report["data_quality"]["not_implemented"]=[k for k in report["data_quality"]["not_implemented"] if k not in external_map]
    report["data_quality"]["external_unavailable"]=[k for k,v in report["external_series"].items() if v["status"]!="ok"]
    report["unimplemented"]=report["data_quality"]["not_implemented"]
    report["review_required"]=bool(report["analytics"]["alerts"] or report["diagnostics"]["signals"])
    from alert_policy import classify
    report["alert_policy"]=classify(report)
    p=pathlib.Path("results");p.mkdir(exist_ok=True)
    if (p/"latest.json").exists():
        prior=json.loads((p/"latest.json").read_text())
        report["previous_run_id"]=prior.get("run_id")
        report["last_known_good"]={k:v for k,v in prior.get("last_known_good",{}).items()}
        report["last_known_good"].update({k:v for k,v in prior.get("series",{}).items() if v.get("status")=="ok" and v.get("age_days",0)>=0})
    else: report["last_known_good"]={}
    report["last_known_good"].update({k:v for k,v in data.items() if v.get("status")=="ok"})
    (p/"latest.json").write_text(json.dumps(report,indent=2))
    h=p/"history";h.mkdir(exist_ok=True)
    (h/(now.strftime("%Y%m%dT%H%M%SZ")+".json")).write_text(json.dumps(report,indent=2))
if __name__=="__main__": main()
