import csv, collections
p=r"F:\数模转论文\code\results\real_hetero_pairs.csv"
rows=list(csv.DictReader(open(p,encoding="utf-8-sig")))
g=collections.Counter()
for r in rows:
    if r["kind"]=="undecided": g[(r["year"],r["cloud"],r["n_cloud_censored"])]+=1
print("undecided by (year,cloud,censored):")
for k,v in sorted(g.items()): print("  ",k,v)
rev=[r for r in rows if r["kind"]=="sign_reversal"]
for r in rev: print("REVERSAL:", {k:r[k] for k in ("year","cloud","main","min_l","max_l","min_u","max_u","d_naive_5000","n_cloud_censored")})
d=[r for r in rows if r["kind"]=="undecided"]
import statistics
print("undecided min_l range:", min(float(r["min_l"]) for r in d), max(float(r["min_l"]) for r in d))
print("year split all pairs:", collections.Counter(r["year"] for r in rows))
