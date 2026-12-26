from pathlib import Path
import sys
import pytest

ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT, ROOT / "src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from op_agent.executor import OperatorSystem  # noqa: E402


@pytest.fixture
def system(tmp_path):
    return OperatorSystem(
        root_dir=ROOT,
        db_path=tmp_path / "eval_state.db",
        trace_jsonl=tmp_path / "eval_traces.jsonl",
    )
