#!/usr/bin/env python3
"""wdd: JSON repair + hard human-escalation rule. No network."""
import json,re,sys
HARD=("退款","赔偿","投诉","换货","曝光","律师","报警")
def repair(t):
 t=re.sub(r"^```(?:json)?\s*|\s*```$","",t.strip()); s,e=t.find("{"),t.rfind("}")
 return json.loads(re.sub(r",\s*([}\]])",r"\1",t[s:e+1]))
def enforce(obj,raw=""):
 text=raw+" "+str(obj.get("summary",""))+" "+str(obj.get("category",""))
 if any(k in text for k in HARD): obj["need_human"]=True; obj["priority"]="高"
 obj.setdefault("queue","售后" if obj.get("need_human") else "售前"); obj.setdefault("sla_hours",4 if obj.get("priority")=="高" else 24); obj.setdefault("confidence",0.7)
 return obj
if __name__=="__main__":
 raw=sys.stdin.read(); print(json.dumps(enforce(repair(raw),raw),ensure_ascii=False,indent=2))
