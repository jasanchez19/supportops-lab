from pathlib import Path

import pytest

from supportops_lab.loader import load_workspace


@pytest.fixture
def data_dir() -> Path:
    return Path(__file__).resolve().parents[1] / "data"


@pytest.fixture
def workspace(data_dir: Path):
    return load_workspace(data_dir)

