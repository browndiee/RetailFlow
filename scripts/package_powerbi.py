"""Create a portable PBIP ZIP from an explicit allow-list. No caches or private logs."""

import argparse
import json
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from src.data.loader import ROOT, digest
from src.utils.journal import observed

FILES = (
    "README.md",
    "RetailFlow.pbip",
    "RetailFlow.Report/definition.pbir",
    "RetailFlow.Report/definition/report.json",
    "RetailFlow.Report/definition/version.json",
    "RetailFlow.Report/definition/pages/pages.json",
    "RetailFlow.SemanticModel/definition.pbism",
    "RetailFlow.SemanticModel/model.bim",
)


def project_files(folder):
    pages = folder / "RetailFlow.Report/definition/pages"
    paths = [folder / name for name in FILES]
    metadata = json.loads((pages / "pages.json").read_text(encoding="utf8"))
    for page in metadata["pageOrder"]:
        if len(page) != 20 or any(c not in "0123456789abcdef" for c in page):
            raise ValueError("invalid report page identifier")
        paths.append(pages / page / "page.json")
        visuals = sorted((pages / page / "visuals").glob("*/visual.json"))
        if not visuals:
            raise ValueError("missing visuals")
        paths.extend(visuals)
    if any(not path.resolve().is_relative_to(folder.resolve()) for path in paths):
        raise ValueError("report path outside project")
    return {p.relative_to(folder).as_posix(): digest(p) for p in paths}


def package(folder, destination):
    expected = project_files(folder)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise FileExistsError("choose another output ZIP, existing file is preserved")
    with tempfile.TemporaryDirectory(dir=destination.parent) as work:
        tmp = Path(work)
        archive = tmp / "RetailFlow.zip"
        with ZipFile(archive, "x", ZIP_DEFLATED, compresslevel=9) as bundle:
            for relative in expected:
                bundle.write(folder / relative, relative)
        with ZipFile(archive) as bundle:
            if bundle.testzip() is not None or set(bundle.namelist()) != set(expected):
                raise ValueError("invalid archive or unexpected files")
            bundle.extractall(tmp / "check")
        if project_files(tmp / "check") != expected:
            raise ValueError("extracted files differ from the source")
        archive.rename(destination)
    return {
        "file": destination.name,
        "files_verified": len(expected),
        "sha256": digest(destination),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "output/RetailFlow-PowerBI.zip")
    args = parser.parse_args()
    print(
        observed(
            "python -m scripts.package_powerbi --out " + str(args.out),
            lambda: package(ROOT / "powerbi", args.out),
        )
    )
