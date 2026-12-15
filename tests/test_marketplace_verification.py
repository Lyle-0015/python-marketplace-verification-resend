import json

from src.marketplace_verification import InfraiClient, resend_stuck_verification, sample_handoff


class Reply:
    def __init__(self, body):
        self.status = 200
        self.body = json.dumps(body).encode()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self):
        return self.body


def test_resend_then_delivery_state_for_stuck_order():
    calls = []

    def opener(request):
        calls.append((request.method, request.full_url, json.loads(request.data)))
        if len(calls) == 1:
            return Reply({"ok": True, "data": {"status": "queued"}, "metadata": {}})
        return Reply({"ok": True, "data": {"status": "delivered"}, "metadata": {}})

    result = resend_stuck_verification(InfraiClient(key="test-key", opener=opener), sample_handoff())

    assert result["delivery"]["status"] == "delivered"
    assert [call[0] for call in calls] == ["POST", "GET"]
    assert calls[0][1].endswith("/v1/sms/resend/verification-91")
