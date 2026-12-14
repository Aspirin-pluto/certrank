"""Probe alternative SAT engines installed in this environment."""
import importlib

for mod in ("z3", "cvc5", "picosat", "satispy", "ortools", "cpmpy", "pulp", "mip", "glpk"):
    try:
        m = importlib.import_module(mod)
        print(f"{mod}: OK {getattr(m, '__version__', getattr(m, 'get_version_string', lambda: '')() if hasattr(m, 'get_version_string') else '')}")
    except Exception as exc:  # noqa: BLE001
        print(f"{mod}: MISSING ({type(exc).__name__})")
