"""Unified CLI for downloading and processing USPTO ASU data."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Iterable

from .pipeline import (
    build_paths,
    collect_xml_files,
    dedupe_revision_uris,
    download_archives,
    extract_archives,
    extract_download_uris,
    fetch_bulk_metadata,
    get_api_key,
    parse_applications,
    parse_grants,
    run_product_pipeline,
)


def _add_common_pipeline_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("product", choices=["app", "ptgr", "both"], help="USPTO dataset to process")
    parser.add_argument("--work-dir", default="work", help="Working directory for downloads and outputs")
    parser.add_argument("--api-key", help="USPTO API key; defaults to USPTO_API_KEY")
    parser.add_argument("--from-date", default="1900-01-01", help="Start date for metadata search")
    parser.add_argument("--to-date", help="End date for metadata search")
    parser.add_argument("--jobs", type=int, default=4, help="Parallel download jobs")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose parser logging")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="asu-uspto-data", description="Download and process USPTO ASU patent data")
    subparsers = parser.add_subparsers(dest="command", required=True)

    download = subparsers.add_parser("download", help="Download USPTO bulk archives")
    _add_common_pipeline_args(download)

    unzip = subparsers.add_parser("unzip", help="Unzip downloaded archives")
    unzip.add_argument("product", choices=["app", "ptgr", "both"])
    unzip.add_argument("--work-dir", default="work")

    filter_cmd = subparsers.add_parser("filter", help="Filter XML into ASU JSON output")
    filter_cmd.add_argument("product", choices=["app", "ptgr", "both"])
    filter_cmd.add_argument("--work-dir", default="work")
    filter_cmd.add_argument("--save-all", action="store_true", help="Save non-ASU records too")
    filter_cmd.add_argument("--verbose", "-v", action="store_true")

    pipeline = subparsers.add_parser("pipeline", help="Run download, unzip, filter, cleanup")
    _add_common_pipeline_args(pipeline)
    pipeline.add_argument("--save-all", action="store_true", help="Save non-ASU records too")
    pipeline.add_argument("--keep-intermediates", action="store_true", help="Keep ZIP and XML files")

    return parser


def _products(value: str) -> list[str]:
    return ["app", "ptgr"] if value == "both" else [value]


def _download(product: str, work_dir: Path, api_key: str, from_date: str, to_date: str | None, jobs: int) -> None:
    paths = build_paths(work_dir, product)
    metadata = fetch_bulk_metadata(product, api_key, from_date=from_date, to_date=to_date)
    uris = dedupe_revision_uris(extract_download_uris(metadata))
    download_archives(uris, paths.downloads_dir, api_key, jobs=jobs)


def _unzip(product: str, work_dir: Path) -> None:
    paths = build_paths(work_dir, product)
    archives = sorted(paths.downloads_dir.glob("*.zip"))
    extract_archives(archives, paths.extracted_dir)


def _filter(product: str, work_dir: Path, save_all: bool, verbose: bool) -> None:
    paths = build_paths(work_dir, product)
    xml_files = collect_xml_files(paths.extracted_dir)
    if product == "app":
        parse_applications(xml_files, paths.output_dir, save_all=save_all, verbose=verbose)
    else:
        parse_grants(xml_files, paths.output_dir, verbose=verbose)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    work_dir = Path(args.work_dir)

    if args.command == "download":
        api_key = get_api_key(args.api_key)
        for product in _products(args.product):
            _download(product, work_dir, api_key, args.from_date, args.to_date, args.jobs)
        return 0

    if args.command == "unzip":
        for product in _products(args.product):
            _unzip(product, work_dir)
        return 0

    if args.command == "filter":
        for product in _products(args.product):
            _filter(product, work_dir, args.save_all, args.verbose)
        return 0

    if args.command == "pipeline":
        for product in _products(args.product):
            run_product_pipeline(
                product=product,
                work_dir=work_dir,
                api_key=args.api_key,
                from_date=args.from_date,
                to_date=args.to_date,
                jobs=args.jobs,
                save_all=args.save_all,
                cleanup=not args.keep_intermediates,
                verbose=args.verbose,
            )
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())

