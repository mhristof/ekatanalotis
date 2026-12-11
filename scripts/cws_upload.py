#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["google-auth", "requests"]
# ///
"""Upload the extension zip to the Chrome Web Store and submit it for
review, with the Chrome Web Store API v2 and a service account.

    scripts/cws_upload.py dist/ekatanalotis-1.2.0.zip 1.2.0 [--staged]

Reads, from the environment (never argv, so nothing shows in `ps`):
- CWS_SERVICE_ACCOUNT_KEY: the service account's JSON key; the account is
  added in the Developer Dashboard's Account page and needs no Cloud roles
- CWS_PUBLISHER_ID, CWS_ITEM_ID: from the dashboard's URLs

With --staged the version waits after review for a manual publish in the
dashboard; by default it is published as soon as it passes."""

import argparse
import json
import os
import sys
import time

import google.auth.transport.requests
import requests
from google.oauth2 import service_account

API = "https://chromewebstore.googleapis.com"
SCOPE = "https://www.googleapis.com/auth/chromewebstore"
# an upload is usually processed at once; IN_PROGRESS is polled this long
UPLOAD_TIMEOUT = 300
POLL = 10


def token():
    info = json.loads(os.environ["CWS_SERVICE_ACCOUNT_KEY"])
    credentials = service_account.Credentials.from_service_account_info(info, scopes=[SCOPE])
    credentials.refresh(google.auth.transport.requests.Request())

    return credentials.token


def call(session, method, url, **kwargs):
    response = session.request(method, url, timeout=120, **kwargs)

    if not response.ok:
        sys.exit(f"{method} {url}: {response.status_code} {response.text}")

    return response.json()


def upload(session, item, path):
    """Upload the zip; the version the store read from it."""
    with open(path, "rb") as f:
        result = call(session, "POST", f"{API}/upload/v2/{item}:upload", data=f)

    deadline = time.monotonic() + UPLOAD_TIMEOUT

    while result.get("uploadState") == "IN_PROGRESS" and time.monotonic() < deadline:
        time.sleep(POLL)
        status = call(session, "GET", f"{API}/v2/{item}:fetchStatus")
        result = {**result, "uploadState": status.get("lastAsyncUploadState")}

    if result.get("uploadState") != "SUCCEEDED":
        sys.exit(f"upload failed: {json.dumps(result)}")

    return result.get("crxVersion")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("zip")
    parser.add_argument("version", help="the manifest's version, checked against the upload")
    parser.add_argument("--staged", action="store_true")
    args = parser.parse_args()

    item = f"publishers/{os.environ['CWS_PUBLISHER_ID']}/items/{os.environ['CWS_ITEM_ID']}"
    session = requests.Session()
    session.headers["Authorization"] = f"Bearer {token()}"

    version = upload(session, item, args.zip)
    print(f"uploaded {args.zip}: version {version}")

    # an upload that is not a newer version would be submitted for nothing
    if version and version != args.version:
        sys.exit(f"the store read version {version} from the zip, expected {args.version}")

    body = {"publishType": "STAGED_PUBLISH" if args.staged else "DEFAULT_PUBLISH"}
    result = call(session, "POST", f"{API}/v2/{item}:publish", json=body)
    print(f"submitted {args.version}: {result.get('state')}")

    for warning in (result.get("warningInfo") or {}).get("warnings") or []:
        print(f"::warning::{warning.get('reason')}: {warning.get('description')}")


if __name__ == "__main__":
    main()
