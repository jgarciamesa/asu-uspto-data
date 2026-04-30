import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from asu_uspto_data.cli import main
from asu_uspto_data.pipeline import dedupe_revision_uris, extract_download_uris


class PipelineHelpersTest(unittest.TestCase):
    def test_extract_download_uris(self):
        payload = {
            "bulkDataProductBag": [
                {"productFileBag": {"fileDataBag": [{"fileDownloadURI": "https://a/x.zip"}]}},
                {"nested": [{"fileDownloadURI": "https://a/y.zip"}]},
            ]
        }
        self.assertEqual(
            extract_download_uris(payload),
            ["https://a/x.zip", "https://a/y.zip"],
        )

    def test_dedupe_revision_uris(self):
        uris = [
            "https://a/ipg240213.zip",
            "https://a/ipg240213_r1.zip",
            "https://a/ipg240213_r2.zip",
            "https://a/ipg240214.zip",
        ]
        self.assertEqual(
            dedupe_revision_uris(uris),
            ["https://a/ipg240213_r2.zip", "https://a/ipg240214.zip"],
        )


class CliDispatchTest(unittest.TestCase):
    def test_pipeline_dispatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("asu_uspto_data.cli.run_product_pipeline") as runner:
                exit_code = main(["pipeline", "app", "--work-dir", tmp, "--api-key", "abc"])
        self.assertEqual(exit_code, 0)
        runner.assert_called_once()

    def test_download_requires_api_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("asu_uspto_data.cli.fetch_bulk_metadata") as fetch:
                fetch.return_value = {"bulkDataProductBag": []}
                exit_code = main(["download", "app", "--work-dir", tmp, "--api-key", "abc"])
        self.assertEqual(exit_code, 0)

