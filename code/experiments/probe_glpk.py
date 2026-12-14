# -*- coding: utf-8 -*-
"""Probe: GLPK (swiglpk) vs HiGHS on maximum independent set, same ILP."""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import os
import sys
import time

SITE = _CR_ROOT + "/_site"
sys.path.insert(0, SITE)
os.environ["PATH"] = SITE + os.pathsep + os.environ.get("PATH", "")

import numpy as np
import highspy
import swiglpk as glp


def graph(seed, n):
    rng = np.random.default_rng(seed)
    a = rng.random((n, n)) < 0.5
    return (np.triu(a, 1) | np.triu(a, 1).T)


def edges(a):
    u, v = np.nonzero(np.triu(a, 1))
    return u, v


def solve_glpk(a, tm_lim):
    n = a.shape[0]
    u, v = edges(a)
    m = len(u)
    glp.glp_term_out(glp.GLP_OFF)
    lp = glp.glp_create_prob()
    glp.glp_set_obj_dir(lp, glp.GLP_MAX)
    glp.glp_add_cols(lp, n)
    for i in range(n):
        glp.glp_set_col_kind(lp, i + 1, glp.GLP_BV)
        glp.glp_set_obj_coef(lp, i + 1, 1.0)
    glp.glp_add_rows(lp, m)
    ind = glp.intArray(3)
    val = glp.doubleArray(3)
    for r in range(m):
        glp.glp_set_row_bnds(lp, r + 1, glp.GLP_UP, 0.0, 1.0)
        ind[1], ind[2] = int(u[r]) + 1, int(v[r]) + 1
        val[1], val[2] = 1.0, 1.0
        glp.glp_set_mat_row(lp, r + 1, 2, ind, val)
    parm = glp.glp_iocp()
    glp.glp_init_iocp(parm)
    parm.tm_lim = int(tm_lim * 1000)
    parm.presolve = glp.GLP_ON
    t0 = time.perf_counter()
    ret = glp.glp_intopt(lp, parm)
    dt = time.perf_counter() - t0
    ok = ret == 0
    glp.glp_delete_prob(lp)
    return dt, ok


def solve_highs(a, tm_lim):
    n = a.shape[0]
    u, v = edges(a)
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("time_limit", float(tm_lim))
    h.addVars(n, np.zeros(n), np.ones(n))
    h.changeColsCost(n, np.arange(n, dtype=np.int32), -np.ones(n))
    h.changeColsIntegrality(n, np.arange(n, dtype=np.int32),
                            np.array([highspy.HighsVarType.kInteger] * n))
    inf = highspy.kHighsInf
    for k in range(len(u)):
        h.addRow(-inf, 1.0, 2, np.array([u[k], v[k]], dtype=np.int32),
                 np.array([1.0, 1.0]))
    t0 = time.perf_counter()
    h.run()
    dt = time.perf_counter() - t0
    ok = h.getModelStatus() == highspy.HighsModelStatus.kOptimal
    return dt, ok


if __name__ == "__main__":
    for n in (40, 60, 80, 100, 120):
        a = graph(7, n)
        tg, okg = solve_glpk(a, tm_lim=20.0)
        th, okh = solve_highs(a, tm_lim=20.0)
        print(f"n={n:4d} edges={len(edges(a)[0]):6d}  GLPK {tg:6.2f}s ok={okg}  "
              f"HiGHS {th:6.2f}s ok={okh}")
