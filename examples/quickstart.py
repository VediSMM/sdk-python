from __future__ import annotations

import os

from vedismm import VediSMM


def main() -> None:
    token = os.environ.get("VEDISMM_TOKEN")
    if token is None:
        print("Set VEDISMM_TOKEN to run the read-only quickstart.")
        return
    with VediSMM(access_token=token) as sdk:
        result = sdk.profile.get_me()
        profile = result.data["data"]
        print(f"Authenticated as user {profile['id']} (request {result.request_id}).")


if __name__ == "__main__":
    main()
