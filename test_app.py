import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from app import build_handler
from demo import request_json, start_api

class BrowserEndpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.api = start_api("web-tests")
        cls.web = ThreadingHTTPServer(("127.0.0.1", 0),
                                       build_handler(cls.api.server_port, "web-tests", False))
        threading.Thread(target=cls.web.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.web.server_port}"

    @classmethod
    def tearDownClass(cls):
        for server in (cls.web, cls.api):
            server.shutdown()
            server.server_close()

    def test_index_and_mode(self):
        with urlopen(self.base + "/", timeout=3) as response:
            self.assertIn(b"Ticket triage", response.read())
        self.assertIn("Replay mode", request_json(self.base + "/api/mode")["mode"])

    def test_real_http_workflow(self):
        output = request_json(self.base + "/api/triage",
                              headers={"Content-Type":"application/json"}, payload={"ticket_id":"T-101"})
        self.assertIn("Priority: high", output["summary"])
        self.assertEqual(len(output["steps"]), 3)

    def test_reject_bad_ticket(self):
        with self.assertRaises(HTTPError) as fail:
            request_json(self.base + "/api/triage",
                         headers={"Content-Type":"application/json"}, payload={"ticket_id": "other"})
        self.assertEqual(fail.exception.code, 400)

    def test_reject_cross_origin(self):
        with self.assertRaises(HTTPError) as fail:
            request_json(self.base + "/api/triage",
                         headers={"Content-Type":"application/json", "Origin":"https://example.com"},
                         payload={"ticket_id": "T-101"})
        self.assertEqual(fail.exception.code, 403)

if __name__ == "__main__":
    unittest.main()
