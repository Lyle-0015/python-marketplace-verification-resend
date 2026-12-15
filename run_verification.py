import json

from src.marketplace_verification import InfraiClient, resend_stuck_verification, sample_handoff


if __name__ == "__main__":
    result = resend_stuck_verification(InfraiClient(), sample_handoff())
    print(json.dumps(result, indent=2))
