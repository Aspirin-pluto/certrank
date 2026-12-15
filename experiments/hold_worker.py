"""One worker owns exactly one solver object and makes exactly one solve() call."""
import ctypes,sys,struct,os
from pysat.formula import CNF
from pysat.solvers import Solver
dll,path,solver,c,h=sys.argv[1:]
timer=ctypes.CDLL(dll)
timer.begin_call.argtypes=[ctypes.c_int64]*2
timer.begin_call.restype=None
timer.finish_call.restype=ctypes.c_int64
clauses=CNF(from_file=path).clauses
with Solver(name=solver,bootstrap_with=clauses) as s:
    timer.begin_call(int(c),int(h))
    result=s.solve()
    elapsed=timer.finish_call()
    if elapsed>=int(h):
        label=b'H'
    elif result:
        model=set(s.get_model())
        if not all(any(x in model for x in cl) for cl in clauses):raise RuntimeError('Invalid model')
        label=b'S'
    elif result is False:label=b'U'
    else:raise RuntimeError('Invalid result')
    os.write(1,struct.pack('=cq',label,elapsed))
