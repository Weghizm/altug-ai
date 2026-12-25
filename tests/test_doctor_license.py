import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

_test_data = tempfile.TemporaryDirectory()
os.environ.setdefault("ALTUG_DATA_DIR", _test_data.name)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from fastapi.testclient import TestClient

import app
import doctor_license


class DoctorLicenseTests(unittest.TestCase):
    def test_codes(self):
        with patch.dict(os.environ, {"DOCTOR_LICENSE_CODES": "ARZT-0001-AAAA, arzt-0002-bbbb,,kisa"}):
            self.assertEqual(doctor_license.active_count(), 2)
            self.assertTrue(doctor_license.is_valid(" arzt-0001-aaaa "))
            for bad in ("", "kisa", "ARZT-0001", "ğüş"):
                self.assertFalse(doctor_license.is_valid(bad))
        with patch.dict(os.environ, {"DOCTOR_LICENSE_CODES": ""}):
            self.assertEqual(doctor_license.active_count(), 0)
            self.assertFalse(doctor_license.is_valid(""))

    def test_endpoints(self):
        client = TestClient(app.app)
        app.app.dependency_overrides[app.get_current_user] = lambda: {"id": "license-test", "role": "guest"}
        self.addCleanup(app.app.dependency_overrides.clear)
        with patch.dict(os.environ, {"DOCTOR_LICENSE_CODES": "ARZT-0001-AAAA"}):
            self.assertEqual(client.get("/api/doctor/license").json(), {"active": 1})
            check = lambda code: client.post("/api/doctor/license", json={"code": code})
            self.assertEqual(check("ARZT-0001-AAAA").json(), {"ok": True})
            self.assertEqual(check("ARZT-9999-AAAA").json(), {"ok": False})
            self.assertEqual([check("x").status_code for _ in range(9)][-1], 429)
