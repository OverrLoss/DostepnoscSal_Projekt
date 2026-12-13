"""Testy regresyjne bezpieczeństwa: fallback SPA nie może czytać plików poza build/web."""

import os
import shutil
import sys
import tempfile
import unittest

_tmp_db = tempfile.NamedTemporaryFile(prefix="security_test_", suffix=".db", delete=False)  # noqa: SIM115
_tmp_db.close()
os.environ["DB_PATH"] = _tmp_db.name

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fastapi.responses import FileResponse, JSONResponse

from server.routes import system as system_routes


class TestSpaFallbackTraversal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tempfile.mkdtemp(prefix="spa_root_")
        cls.web_dir = os.path.join(cls.root, "web")
        os.makedirs(cls.web_dir)
        with open(os.path.join(cls.web_dir, "index.html"), "w", encoding="utf-8") as f:
            f.write("<html>index</html>")
        with open(os.path.join(cls.web_dir, "main.dart.js"), "w", encoding="utf-8") as f:
            f.write("// bundle")
        cls.secret = os.path.join(cls.root, "secret.txt")
        with open(cls.secret, "w", encoding="utf-8") as f:
            f.write("tajne dane")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root, ignore_errors=True)
        try:
            os.unlink(_tmp_db.name)
        except OSError:
            pass

    def setUp(self):
        self._old_web_dir = system_routes.WEB_DIR
        system_routes.WEB_DIR = self.web_dir

    def tearDown(self):
        system_routes.WEB_DIR = self._old_web_dir

    def _served_path(self, response):
        self.assertIsInstance(response, FileResponse)
        return os.path.realpath(response.path)

    def test_01_relative_traversal_serves_index_not_secret(self):
        response = system_routes._spa_file_response("../secret.txt")
        self.assertNotEqual(self._served_path(response), os.path.realpath(self.secret))
        self.assertEqual(self._served_path(response), os.path.realpath(os.path.join(self.web_dir, "index.html")))

    def test_02_absolute_path_serves_index_not_secret(self):
        response = system_routes._spa_file_response("/etc/passwd")
        self.assertEqual(self._served_path(response), os.path.realpath(os.path.join(self.web_dir, "index.html")))

    def test_03_existing_asset_is_served(self):
        response = system_routes._spa_file_response("main.dart.js")
        self.assertEqual(self._served_path(response), os.path.realpath(os.path.join(self.web_dir, "main.dart.js")))

    def test_04_unknown_api_path_returns_json_404(self):
        response = system_routes._spa_file_response("api/v1/nieistnieje")
        self.assertIsInstance(response, JSONResponse)
        self.assertEqual(response.status_code, 404)

    def test_05_versioned_bundle_is_cacheable_long(self):
        response = system_routes._spa_file_response("main.dart.js", versioned=True)
        self.assertIn("immutable", response.headers["cache-control"])

    def test_06_index_and_unversioned_files_stay_no_store(self):
        index_response = system_routes._spa_file_response("index.html", versioned=True)
        self.assertIn("no-store", index_response.headers["cache-control"])
        unversioned = system_routes._spa_file_response("main.dart.js", versioned=False)
        self.assertIn("no-store", unversioned.headers["cache-control"])


if __name__ == "__main__":
    unittest.main()
