#!/usr/bin/env python3
# Search companies with the Dato Capital API.
#
# Created: 2026-12-11 14:40 GMT
#
# Usage:
#   export DATOCAPITAL_API_KEY=dc_live_...
#   python3 search_companies.py "Banco Santander" ES
#
# The script uses only the Python standard library (Python 3.9 or later).

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

API_BASE = "https://api.datocapital.com"


def search_companies(api_key, query, country=None, page_size=10):
    params = {"q": query, "page_size": str(page_size)}
    if country:
        params["country"] = country
    request = urllib.request.Request(
        f"{API_BASE}/v3/companies?{urllib.parse.urlencode(params)}",
        headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def main():
    if len(sys.argv) < 2:
        raise SystemExit('usage: search_companies.py "company name" [COUNTRY]')
    api_key = os.environ.get("DATOCAPITAL_API_KEY")
    if not api_key:
        raise SystemExit("error: set DATOCAPITAL_API_KEY")
    country = sys.argv[2] if len(sys.argv) > 2 else None

    try:
        result = search_companies(api_key, sys.argv[1], country)
    except urllib.error.HTTPError as error:
        # The API sends errors as JSON problem documents.
        problem = json.loads(error.read() or b"{}")
        raise SystemExit(f"error {error.code}: {problem.get('detail') or problem.get('title')}")

    for company in result["data"]:
        status = (company.get("status") or {}).get("name_local") or "-"
        print(f"{company['name']} | {company['country']} | "
              f"{company.get('company_number') or '-'} | {status} | uec {company['uec']}")
    if result.get("has_more"):
        print("More results: send next_cursor as the cursor parameter.")


if __name__ == "__main__":
    main()
