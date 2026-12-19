"""Check all prefix-restricted optima from raw PAR-2 data, independently.

Run after prefix_sweep.py. The C++ implementation does not call the list
generator. It optimises both first-solver choices in O(n^2 log n) time using
O(n) working storage per comparison. All costs are integer microseconds.
"""
import argparse
import csv
from ctypes import CDLL, c_int, c_int64, POINTER
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent


def build(tmp):
    dst=Path(tmp)/'classes.so'
    subprocess.run([os.getenv('CXX','g++'),'-std=c++17','-O3','-shared','-fPIC',
                    str(HERE/'prefix_classes.cpp'),'-o',str(dst)],check=True)
    lib=CDLL(str(dst))
    f=lib.ordered_cost
    ptr=POINTER(c_int64)
    f.argtypes=[c_int,ptr,c_int64,c_int64,c_int,c_int,ptr,c_int,ptr,ptr]
    f.restype=c_int
    return f


def flat(rows):
    return (c_int64*sum(map(len,rows)))(*(v for row in rows for v in row))


def verify(root,directory,tmp):
    sys.path.insert(0,str(root/'par2'))
    from check_witnesses import read,sweep,T,C,H
    ordered=build(tmp)
    with (directory/'prefix_sweep.csv').open() as f:
        table={(int(r['year']),int(r['i']),int(r['j'])):r for r in csv.DictReader(f)}
    assert len(table)==280
    sums=[0,0]
    for key,names,cols in read(root):
        if key not in table:
            continue
        row=table.pop(key)
        records=sorted((t,z) for z,col in enumerate(cols) for t in col if C<t<=H)
        curve=sweep(*cols)
        lists=[[(h,h-int(left),sign*v-T) for (h,left),v in curve.items()
                if sign*v>T] for sign in (1,-1)]
        assert max(map(len,cols))==400 and H==5000*10**6
        assert all(at>C for sites in lists for h,at,slack in sites)
        assert all(len(s)>0 for s in lists)
        results=[]
        for z,col in enumerate(('a','b')):
            first,second=lists[z],lists[1-z]
            out=(c_int64*3)()
            rc=ordered(len(records),flat(records),C+1,H,z,len(first),flat(first),
                       len(second),flat(second),out)
            assert rc==0,(key,z,rc)
            fields=['kpos' if z==0 else 'kneg','cheap_'+col,'sweep_'+col]
            assert list(out)==[int(row[s]) for s in fields],(key,z,list(out),fields)
            results.append(list(out))
        for i,label in enumerate(('cheap','sweep')):
            val=min(result[i+1] for result in results)
            assert val==int(row[label])
            sums[i]+=val
    assert not table
    print('PASS second implementation, 280 comparisons, both orders. Cheap, Sweep:',*sums)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',type=Path,default=HERE.parent)
    parser.add_argument('--results',type=Path)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        verify(args.root,args.results or args.root/'results',tmp)
