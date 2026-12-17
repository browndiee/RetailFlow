from zipfile import ZipFile

import pytest

from scripts.package_powerbi import package
from src.data.loader import ROOT, digest


def test_delivery_is_self_contained(tmp_path):
    path = tmp_path / "RetailFlow.zip"
    info = package(ROOT / "powerbi", path)
    assert info["files_verified"] == 52
    with ZipFile(path) as archive:
        assert "RetailFlow.pbip" in archive.namelist()
        assert "RetailFlow.SemanticModel/model.bim" in archive.namelist()
        assert not any(
            s in n
            for n in archive.namelist()
            for s in ("logs/", ".pbi/", "cache.abf", "activity.jsonl")
        )
    with pytest.raises(FileExistsError):
        package(ROOT / "powerbi", path)
    assert info["sha256"] == digest(path)
