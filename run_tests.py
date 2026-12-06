"""Offline runner used when pytest is unavailable. Supports the subset used in tests/:
pytest.raises, the tmp_path fixture and the monkeypatch fixture. CI uses real pytest."""
import importlib, inspect, sys, tempfile, pathlib, traceback, types, contextlib

class _Raises:
    def __init__(self, exc): self.exc = exc; self.value = None
    def __enter__(self): return self
    def __exit__(self, t, v, tb):
        if t is None: raise AssertionError(f"expected {self.exc.__name__}")
        self.value = v
        return issubclass(t, self.exc)

class _Monkey:
    def __init__(self): self._undo = []
    def setattr(self, obj, name, value):
        self._undo.append((obj, name, getattr(obj, name))); setattr(obj, name, value)
    def delenv(self, name, raising=True):
        import os
        if name in os.environ: self.setattr(os.environ, "__dummy__", None) if False else None; self._env = (name, os.environ.pop(name))
        elif raising: raise KeyError(name)
    def undo(self):
        if getattr(self, "_env", None): import os; os.environ[self._env[0]] = self._env[1]
        for obj, name, old in reversed(self._undo): setattr(obj, name, old)

pytest_stub = types.ModuleType("pytest")
pytest_stub.raises = lambda exc: _Raises(exc)
if "pytest" not in sys.modules:
    try:
        import pytest  # noqa
    except ImportError:
        sys.modules["pytest"] = pytest_stub

failed = passed = 0
for path in sorted(pathlib.Path("tests").glob("test_*.py")):
    mod = importlib.import_module(f"tests.{path.stem}")
    for name, fn in inspect.getmembers(mod, inspect.isfunction):
        if not name.startswith("test_"): continue
        params = inspect.signature(fn).parameters
        mp, tmp = _Monkey(), pathlib.Path(tempfile.mkdtemp())
        kwargs = {}
        if "tmp_path" in params: kwargs["tmp_path"] = tmp
        if "monkeypatch" in params: kwargs["monkeypatch"] = mp
        try:
            fn(**kwargs); passed += 1; print(f"PASS {path.stem}::{name}")
        except Exception:
            failed += 1; print(f"FAIL {path.stem}::{name}"); traceback.print_exc()
        finally:
            mp.undo()
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
