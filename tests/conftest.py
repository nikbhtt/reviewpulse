import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "examples" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="session")
def example(tmp_path_factory):
    """The synthetic six-week export and its ground truth, generated fresh."""
    out = tmp_path_factory.mktemp("example")
    reviews_csv, truth_csv = _load("build_example").write(out)
    return reviews_csv, truth_csv


@pytest.fixture(scope="session")
def evaluate():
    return _load("evaluate").evaluate
