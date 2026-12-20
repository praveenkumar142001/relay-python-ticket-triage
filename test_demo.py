import unittest
from urllib.error import HTTPError
from demo import MCP, fixture_model, request_json, run_agent, start_api

class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.api = start_api("test-token")

    @classmethod
    def tearDownClass(cls):
        cls.api.shutdown()
        cls.api.server_close()

    def test_rest_auth(self):
        with self.assertRaises(HTTPError) as e:
            request_json(f"http://127.0.0.1:{self.api.server_port}/tickets/T-101")
        self.assertEqual(e.exception.code, 401)

    def test_mcp_validation(self):
        with MCP(self.api.server_port, "test-token") as client:
            result = client.call("tools/call", {"name": "get_ticket", "arguments": {"ticket_id": ["bad"]}})
        self.assertTrue(result["isError"])

    def test_end_to_end(self):
        with MCP(self.api.server_port, "test-token") as client:
            for ticket, priority in (("T-101", "high"), ("T-102", "low")):
                with self.subTest(ticket=ticket):
                    self.assertIn(f"Priority: {priority}", run_agent(client, fixture_model, ticket))

    def test_no_unrequested_lookup(self):
        def wrong_ticket(messages, tools):
            return {"content": [{"type": "tool_use", "name": "get_ticket", "id": "x",
                                  "input": {"ticket_id": "T-102"}}]}
        with MCP(self.api.server_port, "test-token") as client:
            with self.assertRaisesRegex(RuntimeError, "Unexpected tool call"):
                run_agent(client, wrong_ticket, "T-101")

if __name__ == "__main__":
    unittest.main()
