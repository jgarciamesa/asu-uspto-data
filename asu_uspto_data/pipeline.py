"""Pipeline helpers for downloading and processing USPTO bulk XML."""

from __future__ import annotations

import os
import re
import shutil
import zipfile
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Dict, Iterable, Literal, Optional
from urllib.parse import urlparse
from urllib.request import Request, urlopen

import json

from app_xmlparser.parser import ApplicationParser
from ptgr_xmlparser.parser import PatentParser

Product = Literal["app", "ptgr"]

PRODUCT_DATASET = {"app": "appxml", "ptgr": "ptgrxml"}
PRODUCT_OUTPUT = {"app": "asu_app", "ptgr": "asu_ptgr"}


@dataclass(frozen=True)
class PipelinePaths:
    work_dir: Path
    downloads_dir: Path
    extracted_dir: Path
    output_dir: Path


def get_api_key(explicit: Optional[str] = None) -> str:
    api_key = explicit or os.getenv("USPTO_API_KEY")
    if not api_key:
        raise ValueError(
            "An USPTO API key is required; set USPTO_API_KEY or pass --api-key."
        )
    return api_key


def build_paths(work_dir: Path, product: Product) -> PipelinePaths:
    product_name = PRODUCT_DATASET[product]
    return PipelinePaths(
        work_dir=work_dir,
        downloads_dir=work_dir / "downloads" / product_name,
        extracted_dir=work_dir / "extracted" / product_name,
        output_dir=work_dir / "output" / PRODUCT_OUTPUT[product],
    )


def _request_json(url: str, headers: Dict[str, str]) -> Dict[str, Any]:
    request = Request(url, headers=headers)
    with urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_bulk_metadata(
    product: Product,
    api_key: str,
    from_date: str = "1900-01-01",
    to_date: Optional[str] = None,
) -> Dict[str, Any]:
    to_date = to_date or date.today().isoformat()
    dataset = PRODUCT_DATASET[product]
    url = (
        "https://api.uspto.gov/api/v1/datasets/products/"
        f"{dataset}?fileDataFromDate={from_date}&fileDataToDate={to_date}&includeFiles=true"
    )
    return _request_json(
        url,
        {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "x-api-key": api_key,
        },
    )


def extract_download_uris(payload: Any) -> list[str]:
    uris: list[str] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "fileDownloadURI" and isinstance(value, str):
                    uris.append(value)
                else:
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(payload)
    return [uri for uri in uris if uri.lower().endswith(".zip")]


_REVISION_RE = re.compile(r"^(?P<stem>.+?)(?:_r(?P<rev>\d+))?\.zip$", re.IGNORECASE)


def dedupe_revision_uris(uris: Iterable[str]) -> list[str]:
    selected: OrderedDict[str, tuple[int, str]] = OrderedDict()
    for uri in uris:
        filename = Path(urlparse(uri).path).name
        match = _REVISION_RE.match(filename)
        if not match:
            key = filename
            rev = 0
        else:
            key = f"{match.group('stem')}.zip"
            rev = int(match.group("rev") or 0)

        current = selected.get(key)
        if current is None or rev > current[0]:
            selected[key] = (rev, uri)

    return [item[1] for item in selected.values()]


def _download_one(uri: str, destination: Path, api_key: str) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        return destination

    request = Request(
        uri,
        headers={
            "Accept": "application/xml",
            "Content-Type": "application/xml",
            "x-api-key": api_key,
        },
    )
    with urlopen(request, timeout=60) as response, destination.open("wb") as handle:
        shutil.copyfileobj(response, handle)
    return destination


def download_archives(
    uris: Iterable[str], destination_dir: Path, api_key: str, jobs: int = 4
) -> list[Path]:
    destination_dir.mkdir(parents=True, exist_ok=True)
    paths = [destination_dir / Path(urlparse(uri).path).name for uri in uris]
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        futures = {
            pool.submit(_download_one, uri, path, api_key): path
            for uri, path in zip(uris, paths)
        }
        for future in as_completed(futures):
            future.result()
    return paths


def extract_archives(
    archive_paths: Iterable[Path], destination_dir: Path
) -> list[Path]:
    destination_dir.mkdir(parents=True, exist_ok=True)
    extracted: list[Path] = []
    for archive_path in archive_paths:
        if archive_path.suffix.lower() != ".zip" or not zipfile.is_zipfile(
            archive_path
        ):
            continue
        with zipfile.ZipFile(archive_path) as archive:
            archive.extractall(destination_dir)
    extracted.extend(sorted(destination_dir.rglob("*.xml")))
    return extracted


def collect_xml_files(directory: Path) -> list[Path]:
    return sorted(directory.rglob("*.xml"))


def parse_applications(
    xml_files: Iterable[Path],
    output_dir: Path,
    save_all: bool = False,
    verbose: bool = False,
) -> Dict[str, int]:
    parser = ApplicationParser(verbose=verbose)
    output_dir.mkdir(parents=True, exist_ok=True)
    for xml_file in xml_files:
        parser.parse_file(str(xml_file), str(output_dir), save_all=save_all)
    return parser.get_statistics()


def parse_grants(
    xml_files: Iterable[Path], output_dir: Path, verbose: bool = False
) -> Dict[str, int]:
    parser = PatentParser(output_dir=str(output_dir))
    output_dir.mkdir(parents=True, exist_ok=True)
    totals = {
        "total_processed": 0,
        "asu_patents": 0,
        "non_asu_patents": 0,
        "parse_errors": 0,
        "version_unknown": 0,
        "non_patent_documents": 0,
    }
    for xml_file in xml_files:
        stats = parser.parse_bulk_file(str(xml_file))
        for key in totals:
            totals[key] += stats.get(key, 0)
    return totals


def cleanup_paths(archive_paths: Iterable[Path], xml_paths: Iterable[Path]) -> None:
    for path in archive_paths:
        if path.exists():
            path.unlink()
    for path in xml_paths:
        if path.exists():
            path.unlink()


def run_product_pipeline(
    product: Product,
    work_dir: Path,
    api_key: Optional[str] = None,
    from_date: str = "1900-01-01",
    to_date: Optional[str] = None,
    jobs: int = 4,
    save_all: bool = False,
    cleanup: bool = True,
    verbose: bool = False,
) -> Dict[str, Any]:
    key = get_api_key(api_key)
    paths = build_paths(work_dir, product)
    metadata = fetch_bulk_metadata(product, key, from_date=from_date, to_date=to_date)
    uris = dedupe_revision_uris(extract_download_uris(metadata))
    archives = download_archives(uris, paths.downloads_dir, key, jobs=jobs)
    xml_paths = extract_archives(archives, paths.extracted_dir)
    if product == "app":
        stats = parse_applications(
            xml_paths, paths.output_dir, save_all=save_all, verbose=verbose
        )
    else:
        stats = parse_grants(xml_paths, paths.output_dir, verbose=verbose)

    if cleanup:
        cleanup_paths(archives, xml_paths)

    return {
        "product": product,
        "downloaded": len(archives),
        "xml_files": len(xml_paths),
        "output_dir": str(paths.output_dir),
        "stats": stats,
    }
