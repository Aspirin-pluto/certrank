p=r"F:\数模转论文\论文\_polished_20261213\00_Title.md"
t=open(p,encoding="utf-8").read()
i=t.find("The same ordering appears on 0-1")
print("ABSTRACT TAIL:", t[i:i+900])
print("----")
p2=r"F:\数模转论文\论文\_polished_20261213\08_Conclusion.md"
t2=open(p2,encoding="utf-8").read()
print(t2[-1200:])
