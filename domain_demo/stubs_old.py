"""Python 3.9 側（jaxon_demo/.venv）で使う代役。import しても呼ばれないものだけ。"""
import sys, types

class _Any:
    def __init__(self, *a, **k): pass
    def __getattr__(self, name): return _Any

class _Module(types.ModuleType):
    def __getattr__(self, name): return _Any

for name in ["voxbloxpy", "voxbloxpy.core",           # 視覚入力用
             "rpbench.two_dimensional.boxlib",        # 別の2次元問題用の C++
             "skmp.solver.ompl_solver"]:              # ompl-thin が必要。PR2 は plainmp で解く
    sys.modules[name] = _Module(name)
