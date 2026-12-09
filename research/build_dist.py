"""Build the bilingual dashboard with the existing competition inputs."""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

SOURCE = Path(__file__).resolve().parent

DATA_FILES: dict[str, list[str]] = {
    "data/step4": [
        "analysis/step4/waste_trend_focus_category.csv",
        "analysis/step4/accessibility_by_building.csv",
        "analysis/step4/accessibility_by_building.geojson",
        "analysis/step4/district_diagnostics.csv",
        "analysis/step4/underserved_clusters.csv",
    ],
    "data/step4b": [
        "analysis/step4b/gap_by_housing_type.csv",
        "analysis/step4b/facility_network_mapping.csv",
        "analysis/step4b/smart_bin_upgrade_priority.csv",
        "analysis/step4b/network_summary_by_district.csv",
    ],
    "data/step5": [
        "analysis/step5/step5_site_optimization_top10.csv",
        "analysis/step5/step5_quant_impact_table.csv",
    ],
    "data/clean_data": [
        "clean_data/清洗_回收站与可回收收集点.geojson",
    ],
}

IMAGE_FILES = [
    "r_store_slideshow_009.webp",
    "r_station_slideshow_004.webp",
]

def build(project: Path, output: Path) -> None:
    sources = {
        Path(folder) / Path(name).name: project / name
        for folder, names in DATA_FILES.items() for name in names
    }
    for image in IMAGE_FILES:
        sources[Path("images") / image] = project / image
    for name in ("README.md", "run.sh", "requirements.txt", ".streamlit/config.toml"):
        sources[Path(name)] = SOURCE / "packaging" / name
    for lang, entry in [("", "app.py"), ("_tc", "app_tc.py")]:
        sources[Path(entry)] = SOURCE / "analysis" / "step6" / f"streamlit_app_v5{lang}.py"

    for path in sources.values():
        if not path.is_file():
            raise FileNotFoundError(path)
    if output in (project, SOURCE) or any(path.resolve().is_relative_to(output) for path in sources.values()):
        raise ValueError("Choose a distribution directory outside the input files.")
    if output.exists() and any(output.iterdir()) and not (output / "data/step4/accessibility_by_building.csv").is_file():
        raise ValueError(f"Choose an empty directory or an existing Green Loop distribution: {output}")
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        staging = Path(temp) / "new"
        backup = Path(temp) / "previous"
        installed = []
        for rel, source in sources.items():
            dest = output / rel
            if dest.resolve() != dest or (dest.exists() and not dest.is_file()):
                raise ValueError(f"Unexpected output path: {dest}")
            (staging / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, staging / rel)
            if dest.exists():
                (backup / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(dest, backup / rel)
        (staging / "run.sh").chmod(0o755)
        try:
            for rel in sources:
                dest = output / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                (staging / rel).replace(dest)
                installed.append(rel)
        except OSError:
            for rel in reversed(installed):
                if (backup / rel).exists():
                    (backup / rel).replace(output / rel)
                else:
                    (output / rel).unlink()
            raise
    print(f"Built {len(sources)} files in {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-dir", type=Path, default=SOURCE)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    project = args.project_dir.resolve()
    output = (args.output_dir or project / "dist/green_loop").resolve()
    build(project, output)
