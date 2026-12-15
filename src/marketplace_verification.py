"""Marketplace verification handoff built around two Infrai SMS calls."""

from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, dataclass
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class SellerAsset:
    seller_id: str
    listing_id: str
    title: str


@dataclass(frozen=True)
class BuyerUpdate:
    buyer_id: str
    phone: str
    message: str


@dataclass(frozen=True)
class OrderHandoff:
    order_id: str
    seller: SellerAsset
    buyer: BuyerUpdate
    message_id: str


class InfraiClient:
    def __init__(self, key: str | None = None, opener: Callable[..., Any] = urlopen):
        self.key = key or os.environ.get("INFRAI_API_KEY")
        if not self.key:
            raise ValueError("INFRAI_API_KEY is required")
        self.opener = opener

    def _request(self, method: str, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        request = Request(
            f"https://api.infrai.cc{path}",
            data=json.dumps(payload).encode(),
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
            method=method,
        )
        for attempt in range(3):
            try:
                with self.opener(request) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode())
            except HTTPError as error:
                status = error.code
                envelope = json.loads(error.read().decode())
            except URLError:
                raise
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                if status == 429 and attempt < 2:
                    time.sleep(2**attempt)
                    continue
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return envelope
        raise InfraiError("REQUEST_REJECTED", {"status": status}, status)

    def resend(self, request: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/v1/sms/resend/{id}".format(id=request["message_id"]), request)

    def events(self, verification_id: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/sms/events/{verification_id}", {})


class _Sms:
    def __init__(self, client: InfraiClient):
        self._client = client

    def resend(self, request: dict[str, Any]) -> dict[str, Any]:
        return self._client.resend(request)

    def events(self, verification_id: str) -> dict[str, Any]:
        return self._client.events(verification_id)


class _Infrai:
    def __init__(self, client: InfraiClient):
        self.sms = _Sms(client)


def resend_stuck_verification(client: InfraiClient, handoff: OrderHandoff) -> dict[str, Any]:
    """Resend only a stuck verification and return its observed delivery state."""
    request = {
        "message_id": handoff.message_id,
    }
    infrai = _Infrai(client)
    resend_result = infrai.sms.resend(request)
    state = infrai.sms.events(handoff.message_id)
    return {"order_id": handoff.order_id, "resend": resend_result["data"], "delivery": state["data"]}


def sample_handoff() -> OrderHandoff:
    return OrderHandoff(
        order_id="order-2048",
        seller=SellerAsset(seller_id="seller-17", listing_id="listing-8", title="Handmade lamp"),
        buyer=BuyerUpdate(buyer_id="buyer-42", phone="+15550001000", message="Verification resent"),
        message_id="verification-91",
    )


__all__ = ["BuyerUpdate", "InfraiClient", "InfraiError", "OrderHandoff", "SellerAsset", "resend_stuck_verification", "sample_handoff"]
