import importlib.util
from pathlib import Path

import pytest


SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"


def load_script(filename: str, module_name: str):
    script_path = SCRIPTS_DIR / filename
    spec = importlib.util.spec_from_file_location(module_name, script_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load {script_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def check_activity():
    return load_script("check-activity.py", "check_activity")


@pytest.fixture(scope="module")
def star_badges():
    return load_script("generate-star-badges.py", "generate_star_badges")
