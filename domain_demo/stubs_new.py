"""Python 3.12 側で rpbench の Fetch の定義だけを読むための代役と、plainmp の差分の吸収。"""
import importlib.abc, importlib.machinery, sys, types, typing

class _Meta(type):
    def __getattr__(cls, name): return _Any
    def __getitem__(cls, key): return cls
    def __call__(cls, *a, **k):
        return a[0] if len(a) == 1 and callable(a[0]) and not k else super().__call__()

class _Any(metaclass=_Meta):
    pass

class _Module(types.ModuleType):
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        is_typevar = name.endswith("T") and name[0].isupper()
        value = typing.TypeVar(name) if is_typevar else type(name, (_Any,), {})
        setattr(self, name, value)
        return value

class _Finder(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    # 型の名前しか参照されないので中身は不要
    ROOTS = ("skmp", "voxbloxpy", "tinyfk", "disbmp")
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in self.ROOTS:
            return importlib.machinery.ModuleSpec(name, self, is_package=True)
    def create_module(self, spec): return _Module(spec.name)
    def exec_module(self, module): pass

sys.meta_path.insert(0, _Finder())

# rpbench（論文当時）が使う plainmp の API を、今の版に合わせる
import plainmp.psdf as psdf
import plainmp.utils
from skrobot.sdf import BoxSDF

def sksdf_to_cppsdf(sdf):
    pose = psdf.Pose(sdf.worldpos(), sdf.worldrot())
    if isinstance(sdf, BoxSDF):
        return psdf.BoxSDF(sdf._width, pose)
    return psdf.CylinderSDF(sdf._radius, sdf._height, pose)

plainmp.utils.sksdf_to_cppsdf = sksdf_to_cppsdf
_UnionSDF = psdf.UnionSDF
psdf.UnionSDF = lambda sdfs, create_bvh=None: _UnionSDF(sdfs)
