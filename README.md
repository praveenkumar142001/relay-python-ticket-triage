# Relay: Python Ticket Triage

A support agent looks up one synthetic ticket and returns its impact and priority. No client records, production deployment, or write actions are involved.

```
Claude (or deterministic replay) -> Python agent -> MCP over stdio
    -> bearer-authenticated loopback REST API -> synthetic ticket
```

## Screenshot

![Relay triaging sample ticket T-102 in replay mode](relay-demo.png)


Python 3.10+; no third-party packages needed.

```sh
python3 app.py
```

Open http://127.0.0.1:8000, select a ticket, and click **Triage ticket**. The page shows the result and the completed workflow steps. For the command-line equivalent run `python3 demo.py --ticket T-101`. Run `python3 -m unittest -v` to exercise the MCP integration, REST auth, request validation, and browser-facing HTTP endpoints.

The replay uses a canned model response, deliberately labeled as such. The MCP handshake, tool discovery, validation, bearer authentication and live local HTTP request still run. The API binds to loopback on an ephemeral port and shuts down with the demo. The subprocess receives a short-lived demo token, not the Claude key.

## Optional live Claude verification

Set `ANTHROPIC_API_KEY` privately in your terminal and set `ANTHROPIC_MODEL` to a supported Claude API model ID from your account. Then run `python3 app.py --live`, open the same URL and click Triage ticket. This sends synthetic text to Anthropic and may incur API charges. No live Claude call is included in the verified evidence. Never commit credentials or paste them into a chat. Do not imply prior paid client delivery.

## Three-minute walkthrough

1. Run the demo. Point out that replay proves the plumbing, not Claude output quality.
2. Trace the discovered `get_ticket` schema to the single allowed call and the authenticated local GET. Select T-102 and run it again to show a different priority.
3. Run the tests. Explain that a wrong ticket ID or missing token is rejected, and the application does not allow writes.

References: [Claude Messages API](https://platform.claude.com/docs/en/api/messages/create) and [MCP lifecycle](https://modelcontextprotocol.io/specification/2025-06-18/basic/lifecycle).

Scope: minimal MCP tools subset, one tool and one lookup; this is not a general-purpose server or a production deployment. A client rollout would use approved authentication, secrets storage, logging and a test environment.

## Before publishing

This package contains only synthetic data. Keep any real API keys out of the repo. Put these project files in a new GitHub repository, choose visibility, and verify the README runs from a clean checkout. The browser interface is for a local walkthrough; do not expose it as a hosted service without adding user authentication and deployment controls.
