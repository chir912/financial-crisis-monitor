import json,pathlib
p=pathlib.Path("results")
d=json.loads((p/"latest.json").read_text())
out={"observed_at":d["observed_at"],"run_id":d["run_id"],"official_score":None,"baseline":d["baseline"],"baseline_date":d["baseline_date"],"quality":d["data_quality"],"candidate":d.get("shadow_candidate"),"alert":d["alert_policy"],"bank":d.get("bank_deposit_monitor"),"notification_enabled":False}
out["structural_proxies"]=d.get("structural_proxies",{})
out["external_series"]=d.get("external_series",{})
out["external_coverage"]=d.get("external_coverage")
(p/"report_payload.json").write_text(json.dumps(out,indent=2))
