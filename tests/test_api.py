import os
import tempfile
import unittest

from backend import create_app
from database.seed import build_database


class ApiTestCase(unittest.TestCase):
    def setUp(self):
        fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        build_database(self.db_path)
        self.app = create_app({"DATABASE": self.db_path, "PRINT_DELAY_SECONDS": 0, "TESTING": True})
        self.client = self.app.test_client()

    def tearDown(self):
        os.remove(self.db_path)

    # ---- frontend + health ----
    def test_home_and_pages_served(self):
        for page in ("/", "/passbook.html", "/statement.html", "/cheque.html", "/kyc.html", "/help.html"):
            self.assertEqual(self.client.get(page).status_code, 200, page)

    def test_health(self):
        self.assertEqual(self.client.get("/api/health").get_json(), {"status": "ok"})

    def test_unknown_api_is_json_404(self):
        r = self.client.get("/api/nothing")
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r.get_json()["error"], "not_found")

    # ---- statement / print ----
    def test_statement_shape(self):
        data = self.client.get("/api/statement").get_json()
        self.assertEqual(data["account"], "XXXX XXXX 4821")
        self.assertEqual(data["balance"], 12450.75)
        txns = data["transactions"]
        self.assertEqual(len(txns), 5)
        self.assertEqual(txns[0], {"date": "2026-11-10", "desc": "Salary credit", "type": "CR", "amount": 18000})
        self.assertEqual([t["date"] for t in txns], sorted([t["date"] for t in txns], reverse=True))
        self.assertTrue(all(t["type"] in ("CR", "DR") for t in txns))
        self.assertNotIn("123456784821", str(data))

    def test_prints_are_recorded(self):
        for url in ("/api/statement/print", "/api/passbook/print"):
            r = self.client.post(url)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.get_json(), {"status": "ok"})
        import sqlite3
        rows = sqlite3.connect(self.db_path).execute("SELECT job_type, status FROM print_jobs").fetchall()
        self.assertEqual(rows, [("statement", "printed"), ("passbook", "printed")])

    # ---- cheque deposit ----
    def test_cheque_deposit_ok(self):
        r = self.client.post("/api/cheque/deposit", json={"cheque_no": "004512", "amount": 25000, "date": "2026-11-12"})
        self.assertEqual(r.status_code, 200)
        body = r.get_json()
        self.assertEqual(body["status"], "ok")
        self.assertRegex(body["reference"], r"^CHQ\d{6}$")

    def test_cheque_duplicate(self):
        payload = {"cheque_no": "004512", "amount": 100, "date": "2026-11-12"}
        self.client.post("/api/cheque/deposit", json=payload)
        r = self.client.post("/api/cheque/deposit", json=payload)
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.get_json()["error"], "duplicate_cheque")

    def test_cheque_bad_input(self):
        good = {"cheque_no": "004512", "amount": 500, "date": "2026-11-12"}
        cases = [
            ({**good, "cheque_no": "12"}, "invalid_cheque_no"),
            ({**good, "amount": -5}, "invalid_amount"),
            ({**good, "amount": "abc"}, "invalid_amount"),
            ({**good, "date": "12-11-2026"}, "invalid_date"),
        ]
        for payload, code in cases:
            r = self.client.post("/api/cheque/deposit", json=payload)
            self.assertEqual(r.status_code, 422, payload)
            self.assertEqual(r.get_json()["error"], code)
        r = self.client.post("/api/cheque/deposit", data="not json", content_type="text/plain")
        self.assertEqual(r.status_code, 400)

    def test_sql_injection_is_just_text(self):
        r = self.client.post("/api/cheque/deposit",
                             json={"cheque_no": "1'; DROP TABLE accounts;--", "amount": 5, "date": "2026-11-12"})
        self.assertEqual(r.status_code, 422)
        self.assertEqual(self.client.get("/api/statement").status_code, 200)

    # ---- kyc verify ----
    def test_kyc_aadhaar_stores_only_last4(self):
        r = self.client.post("/api/kyc/verify", json={
            "doc_type": "aadhaar", "name": "RAMESH KUMAR", "id_number": "1234 5678 9012", "dob": "1958-03-14"})
        self.assertEqual(r.status_code, 200)
        self.assertRegex(r.get_json()["reference"], r"^KYC\d{6}$")
        import sqlite3
        stored = sqlite3.connect(self.db_path).execute("SELECT id_masked FROM kyc_records").fetchone()[0]
        self.assertEqual(stored, "XXXX XXXX 9012")

    def test_kyc_masked_aadhaar_and_pan(self):
        r = self.client.post("/api/kyc/verify", json={
            "doc_type": "aadhaar", "name": "A B", "id_number": "XXXX XXXX 9012", "dob": "1958-03-14"})
        self.assertEqual(r.status_code, 200)
        r = self.client.post("/api/kyc/verify", json={
            "doc_type": "pan", "name": "A B", "id_number": "abcde1234f", "dob": "1958-03-14"})
        self.assertEqual(r.status_code, 200)

    def test_kyc_bad_input(self):
        good = {"doc_type": "pan", "name": "A B", "id_number": "ABCDE1234F", "dob": "1958-03-14"}
        cases = [
            ({**good, "doc_type": "passport"}, "invalid_doc_type"),
            ({**good, "name": " "}, "invalid_name"),
            ({**good, "id_number": "ABC123"}, "invalid_id_number"),
            ({**good, "dob": "2999-01-01"}, "invalid_dob"),
            ({**good, "doc_type": "aadhaar", "id_number": "1234"}, "invalid_id_number"),
        ]
        for payload, code in cases:
            r = self.client.post("/api/kyc/verify", json=payload)
            self.assertEqual(r.status_code, 422, payload)
            self.assertEqual(r.get_json()["error"], code)


if __name__ == "__main__":
    unittest.main()
