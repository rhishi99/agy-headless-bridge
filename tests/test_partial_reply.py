"""A failed run keeps the reply AGY had already written."""
import json

import pytest

from agy_headless_bridge import bridge, mcp_server


def _error(error, response="half an answer\n"):
    return json.dumps({"status": "ERROR", "response": response, "error": error})


# Recorded from agy 1.6.7: --print-timeout ran out behind a background task.
PRINT_TIMEOUT = ("print timeout after 3m20s while the agent was waiting on 1 background "
                 "task(s); the response may be incomplete")
RESET = "read tcp 1.2.3.4:5->6.7.8.9:443: wsarecv: An existing connection was forcibly closed"


def test_agys_own_timeout_is_a_timeout_with_the_partial_reply():
    with pytest.raises(bridge.AgyTimeoutError, match="background task") as caught:
        bridge._finish(_error(PRINT_TIMEOUT), 3)
    assert caught.value.partial == "half an answer"


def test_other_errors_keep_the_reply():
    with pytest.raises(bridge.AgyExitError) as caught:
        bridge._finish(_error(RESET), 1)
    assert caught.value.output == RESET
    assert caught.value.partial == "half an answer"


def test_a_reply_about_quota_is_not_a_quota_error():
    with pytest.raises(bridge.AgyExitError) as caught:
        bridge._finish(_error(RESET, "Handle the 429 rate limit"), 1)
    assert not isinstance(caught.value, bridge.AgyQuotaError)


def test_mcp_error_shows_the_reply(monkeypatch):
    def fail(*args, **kwargs):
        return bridge._finish(_error(RESET), 1)

    monkeypatch.setattr(mcp_server, "run_result", fail)
    reply = mcp_server.handle_request({
        "jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": "agy_ask", "arguments": {"prompt": "hi"}},
    })
    assert reply["result"]["isError"]
    assert "half an answer" in reply["result"]["content"][0]["text"]
    assert "wsarecv" in reply["result"]["content"][0]["text"]
