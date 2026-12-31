import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import make_test_files


def test_writes_every_case_and_leaves_no_part_file(tmp_path):
    names = make_test_files.make(tmp_path, large_mib=1)

    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(names)
    assert (tmp_path / "empty.csv").stat().st_size == 0
    assert (tmp_path / "large.csv").stat().st_size > 1_000_000
    assert "bad*name.csv" in names
