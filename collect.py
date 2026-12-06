import os,json,time,datetime,urllib.request,urllib.parse,pathlib,uuid
from concurrent.futures import ThreadPoolExecutor
SERIES={"DGS2":7,"DGS10":7,"DGS30":7,"DEXJPUS":7,"BAMLH0A0HYM2":7,"BAMLC0A0CM":7,"BAMLH0A3HYC":7,"SOFR":7,"IORB":7,"RRPONTSYD":7,"WRESBAL":14,"WALCL":14,"TREAST":14,"WREPO":14,"WPC":14,"VIXCLS":7,"DCOILWTICO":10,"DCOILBRENTEU":10,"CPIAUCSL":45,"CPILFESL":45,"T10YIE":7,"STLFSI4":14,"NFCI":14,"ANFCI":14,"DRTSCILM":120,"DRALACBN":120}
def collect(item):
    sid,limit=item
    for attempt in range(3):
        try:
            q=urllib.parse.urlencode(dict(series_id=sid,api_key=os.environ["FRED_API_KEY"],file_type="json",sort_order="desc",limit=30))
            with urllib.request.urlopen("https://api.stlouisfed.org/fred/series/observations?"+q,timeout=30) as r:
                rows=json.load(r)["observations"]
            valid=[(x["date"],float(x["value"])) for x in rows if x["value"]!="."]
            d,v=valid[0]; age=(datetime.date.today()-datetime.date.fromisoformat(d)).days
            return sid,dict(date=d,value=v,previous_date=valid[1][0],previous_value=valid[1][1],change=v-valid[1][1],age_days=age,status="stale" if age>limit else "ok",source="FRED")
        except Exception as e:
            error=type(e).__name__
            time.sleep(2**attempt)
    return sid,dict(status="error",error=error,source="FRED")
def main():
    with ThreadPoolExecutor(max_workers=4) as pool: data=dict(pool.map(collect,SERIES.items()))
    now=datetime.datetime.now(datetime.timezone.utc)
    missing=["JGB10","JGB30","MOVE","OFR_FSI","GOLD","TREASURY_AUCTIONS","MARKET_DEPTH","BASIS_TRADE","PRIVATE_CREDIT","GEOPOLITICS"]
    report=dict(run_id=str(uuid.uuid4()),observed_at=now.isoformat(),model="v2.0",baseline=6.3,baseline_date="2026-11-18",weights=[25,25,20,15,10,5],series=data,unimplemented=missing,score=None,score_status="not_calibrated",status="partial",coverage=sum(x["status"]=="ok" for x in data.values())/len(data))
    p=pathlib.Path("results");p.mkdir(exist_ok=True)
    (p/"latest.json").write_text(json.dumps(report,indent=2))
    h=p/"history";h.mkdir(exist_ok=True)
    (h/(now.strftime("%Y%m%dT%H%M%SZ")+".json")).write_text(json.dumps(report,indent=2))
if __name__=="__main__": main()
