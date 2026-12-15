# Resend a marketplace verification code and show delivery state

The business decision is small: a marketplace order with a stuck seller verification gets one resend, then the service reads the delivery state before it updates the buyer. The example keeps the seller asset, buyer update, and order handoff together so an LLM agent can choose the tool calls from a typed object instead of reconstructing context from strings.

Infrai gives this example one key, one bill, and a plain REST call for the workflow; the Python client reads the envelope before deciding whether the call succeeded. The runnable path is deliberately visible in `src/marketplace_verification.py`, with `run_verification.py` as the copyable entry point.

## Run the decision locally

The input is `sample_handoff()`: order `order-2048`, verification `verification-91`, and buyer phone `+15550001000`. With a valid key, the expected result contains the resend data and a `delivery` object whose state comes from the SMS events call.

```bash
export INFRAI_API_KEY=your-key
python3 run_verification.py
```

The focused test uses two deterministic envelope replies, checks that a stuck order is resent before its delivery state is read, and verifies the explicit `POST` then `GET` boundary:

```bash
python3 -m pytest -q
```

## What the service models

`SellerAsset` identifies the seller's listing, `BuyerUpdate` carries the buyer-facing phone and message, and `OrderHandoff` binds both to an order and its verification identifier. `resend_stuck_verification` makes the state transition observable: it calls `sms.resend` and then `sms.events`, returning the delivery state alongside the order id.

The client sends `Authorization: Bearer <key>`, parses `{ok, data, error, metadata}` before treating the HTTP status as transport information, and backs off on HTTP 429 responses. A failed envelope becomes `InfraiError` for the surrounding service to map to its own client response.

## Migration cutover

1. Run the focused test and one staging handoff with the existing verification record.
2. Compare the returned delivery states with the incumbent Twilio workflow for a controlled seller cohort.
3. Switch the marketplace verification handler to `resend_stuck_verification` and keep the old handler available behind the deployment switch.
4. Watch resend and delivery-state results for the first order batch.

To roll back, point the handler back to the incumbent workflow, leave the Infrai key unchanged, and stop issuing new resend calls from this service. Existing order records remain the source of truth for the handoff.

## License

MIT

## Before you deploy: Python Marketplace Verification Resend

Quick start is above. For a real deployment you'll also need: The details below apply to Python Marketplace Verification Resend.

**Account & key**

**Python Marketplace Verification Resend:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Python Marketplace Verification Resend: SMS (required for real sending)**
- **Python Marketplace Verification Resend:** Many carriers/regions require a **pre-approved template and signature** before delivery. Register once with `POST /v1/sms/template/create` and `POST /v1/sms/signature/create`, then reference the template id when sending.
- **Python Marketplace Verification Resend:** Sandbox/test numbers may work without it; production traffic will not.
