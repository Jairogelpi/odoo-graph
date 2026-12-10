"""Client for the authenticated Odoo JSON-2 laboratory projection."""

import json
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class CausalClient:
    def __init__(self, base_url, database, token):
        parsed = urlsplit(base_url)
        if (parsed.scheme not in {"http", "https"} or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}
                or parsed.path not in {"", "/"} or parsed.username or parsed.query or parsed.fragment):
            raise ValueError("Provide the URL of the local Odoo instance")
        self.base_url = base_url.rstrip("/")
        self.database = database
        self.token = token
        self.opener = build_opener(NoRedirect())

    def call(self, method, **arguments):
        request = Request(
            self.base_url + "/json/2/odoograph.causal.store/" + method,
            data=json.dumps(arguments).encode(),
            headers={"Authorization": "Bearer " + self.token, "Content-Type": "application/json",
                     "X-Odoo-Database": self.database},
        )
        with self.opener.open(request, timeout=10) as response:
            return json.load(response)

    def list(self):
        return self.call("recent")

    def query(self, execution_id):
        return self.call("execution", execution_id=execution_id)

    def resolve(self, reference):
        return self.call("resolve", reference=reference)
