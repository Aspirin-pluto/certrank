"""Emit the public information only for the two Satsuma examples."""
from profiles import load,H,S
from pathlib import Path
import json
keys,names,w=load(2026)
cols={}
for j in [9,10]:
    cols[names[j]]={k:('timeout' if v>H else 'late' if v>60*S else int(v)) for k,v in zip(keys,w[:,j])}
print(json.dumps(cols,indent=2,ensure_ascii=False))
