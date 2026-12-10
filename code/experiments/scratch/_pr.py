import json,glob,os
p=r"F:\数模转论文\code\results\_cap_scan.json"
d=json.load(open(p,encoding="utf-8"))
print(type(d))
items = d.items() if isinstance(d,dict) else [(x.get("file"),x) for x in d]
for k,v in items:
    if isinstance(v,dict):
        print(k, {kk:v[kk] for kk in v if kk in ("sentinel","max_genuine","max","n_max","cap")})
