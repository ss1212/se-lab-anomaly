"""Small client for the tenant anomaly API. Standard library only."""

import getpass
import json
import os
import urllib.error
import urllib.parse
import urllib.request

ANOMALY_PATH = "/beacon/dq-ui/api/v1/anomaly"
ASSETS_PATH = "/beacon/api/v2/public/assets"


class TenantClient:
    def __init__(self, tenant_url, token):
        self.tenant_url = tenant_url.rstrip("/")
        self.token = token

    def call(self, method, url, body=None):
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(url, data=data, method=method)
        request.add_header("Authorization", "Bearer " + self.token)
        request.add_header("Content-Type", "application/json")
        request.add_header("Accept", "application/json")
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                text = response.read().decode()
        except urllib.error.HTTPError as error:
            if error.code in (401, 403):
                raise SystemExit("The token was refused. Make a new access token as an admin.")
            raise SystemExit(f"The tenant answered HTTP {error.code} for {url}")
        return json.loads(text) if text else None

    def anomaly(self, method, path, body=None):
        return self.call(method, self.tenant_url + ANOMALY_PATH + path, body)

    def checks(self, urn):
        return self.anomaly("GET", "/checks?urn=" + urllib.parse.quote(urn, safe=""))

    def events(self, urn):
        return self.anomaly("GET", "/events?urn=" + urllib.parse.quote(urn, safe=""))

    def send(self, observations):
        return self.anomaly("POST", "/observations/batch", observations)

    def check_access(self):
        if not (self.anomaly("GET", "/access") or {}).get("manage"):
            raise SystemExit("This token cannot manage monitors. Make a new access token as an admin.")


class DatasetFinder:
    """Turns a dataset name into one dataset URN."""

    def __init__(self, client):
        self.client = client

    def search(self, text):
        query = urllib.parse.urlencode({"q": text, "limit": 200})
        body = self.client.call("GET", f"{self.client.tenant_url}{ASSETS_PATH}?{query}")
        return [item["urn"] for item in (body or {}).get("items", []) if item.get("type") == "dataset"]

    @staticmethod
    def name_of(urn):
        parts = urn[urn.find("(") + 1 : urn.rfind(")")].split(",")
        return parts[1] if len(parts) >= 2 else urn

    def find(self, wanted):
        urns = self.search(wanted)
        exact = [urn for urn in urns if self.name_of(urn).lower() == wanted.lower()]
        matches = exact or [urn for urn in urns if wanted.lower() in urn.lower()]
        if not matches:
            raise SystemExit(f"No dataset matches '{wanted}'. Check the name in the Catalog.")
        if len(matches) == 1:
            return matches[0]
        for number, urn in enumerate(matches, 1):
            print(f"  {number}. {urn}")
        answer = input("More than one match. Type the number: ").strip()
        if not answer.isdigit() or not 1 <= int(answer) <= len(matches):
            raise SystemExit("That is not one of the numbers.")
        return matches[int(answer) - 1]


def ask_tenant_url(given):
    url = (given or os.environ.get("BEACON_TENANT_URL", "")).strip() or input("Tenant URL (from your handout): ").strip()
    if not url.startswith("https://"):
        raise SystemExit("The tenant URL must start with https://")
    return url.rstrip("/")


def ask_token():
    token = os.environ.get("ANOMALY_TOKEN", "").strip()
    token = token or getpass.getpass("Access token (nothing shows as you paste): ").strip()
    if not token:
        raise SystemExit("An access token is required.")
    return token


def open_session(tenant_url_argument):
    client = TenantClient(ask_tenant_url(tenant_url_argument), ask_token())
    client.check_access()
    return client
