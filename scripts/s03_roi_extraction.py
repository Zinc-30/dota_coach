#!/usr/bin/env python3
"""
S03 Execution Script - Anchor Localization and ROI Slicing

Usage:
    python scripts/s03_roi_extraction.py --input <image-or-dir> [--output-dir <dir>]
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import List

# Add project root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.data_pipeline.roi_locator import ROILocator

SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".ppm"}



def _collect_inputs(input_path: str) -> List[str]:
    if os.path.isfile(input_path):
        return [input_path]

    if os.path.isdir(input_path):
        files = []
        for name in sorted(os.listdir(input_path)):
            full_path = os.path.join(input_path, name)
            ext = os.path.splitext(name)[1].lower()
            if os.path.isfile(full_path) and ext in SUPPORTED_EXTENSIONS:
                files.append(full_path)
        return files

    return []



def _write_json(file_path: str, payload: dict) -> None:
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)



def main() -> int:
    parser = argparse.ArgumentParser(description="S03: Anchor localization and ROI slicing")
    parser.add_argument("--input", required=True, help="Input image file or directory")
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Output directory for S03 results (default: data/recognition/s03)",
    )

    args = parser.parse_args()

    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    output_dir = args.output_dir or os.path.join(project_root, "data", "recognition", "s03")
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    inputs = _collect_inputs(args.input)
    if not inputs:
        print(f"✗ No valid input images found: {args.input}")
        return 1

    locator = ROILocator()
    summary = {
        "total": 0,
        "success": 0,
        "failed": 0,
        "files": [],
    }

    print("=" * 60)
    print("S03: Anchor Localization and ROI Slicing")
    print("=" * 60)

    for file_path in inputs:
        summary["total"] += 1
        result = locator.locate_from_file(file_path)
        result_dict = result.to_dict()

        stem = os.path.splitext(os.path.basename(file_path))[0]
        output_file = os.path.join(output_dir, f"{stem}.s03.json")
        _write_json(output_file, result_dict)

        file_status = "success" if result.success else "failed"
        summary["files"].append(
            {
                "input": file_path,
                "output": output_file,
                "status": file_status,
                "error_code": result.diagnostics.error_code,
            }
        )

        if result.success:
            summary["success"] += 1
            print(f"✓ {os.path.basename(file_path)} -> {output_file}")
        else:
            summary["failed"] += 1
            print(
                f"✗ {os.path.basename(file_path)} -> {result.diagnostics.error_code}: "
                f"{result.diagnostics.error_message}"
            )

    summary_file = os.path.join(output_dir, "s03_run_summary.json")
    _write_json(summary_file, summary)

    print("=" * 60)
    print(
        f"Done. total={summary['total']}, success={summary['success']}, "
        f"failed={summary['failed']}"
    )
    print(f"Summary: {summary_file}")
    print("=" * 60)

    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
