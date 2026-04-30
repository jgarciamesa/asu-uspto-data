import unittest

import app_xmlparser
import ptgr_xmlparser
import asu_uspto_data


class PackageImportTest(unittest.TestCase):
    def test_versions_exist(self):
        self.assertTrue(hasattr(app_xmlparser, "__version__"))
        self.assertTrue(hasattr(ptgr_xmlparser, "__version__"))
        self.assertTrue(hasattr(asu_uspto_data, "__version__"))

