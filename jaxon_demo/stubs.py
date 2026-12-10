# vision-only dependencies of rpbench; HumanoidTableReachingTask2 never calls them
import sys, types, importlib.abc, importlib.machinery
class _Any:
    def __init__(self, *a, **k): pass
    def __getattr__(self, n): return _Any
class _Mod(types.ModuleType):
    def __getattr__(self, n): return _Any
for name in ["voxbloxpy", "voxbloxpy.core"]:
    sys.modules[name] = _Mod(name)
