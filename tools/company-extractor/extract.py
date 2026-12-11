#!/usr/bin/env python3
# Company extractor: find company names in a text, a file or a web page,
# and check each name against the Dato Capital API.
#
# Created: 2026-12-11 13:45 GMT
# Updated: 2026-12-11 19:10 GMT (Retry-After dates, network errors)
#
# Usage:
#   export DATOCAPITAL_API_KEY=dc_live_...
#   python3 extract.py --url https://example.com/news/article
#   python3 extract.py --file notes.txt --country GB
#   cat notes.txt | python3 extract.py --json
#
# The script uses only the Python standard library (Python 3.9 or later).
#
# How it works:
#   1. The script reads the text and splits it into words.
#   2. It finds each word group that ends in a legal form, for example
#      "Ltd", "GmbH" or "S.A. de C.V.". Each group is a candidate name.
#   3. It sends one search request to the API for each candidate.
#   4. It shows the candidates that match a company in a register.
#
# Each search request counts against the limits of your plan. The free plan
# has 20 requests a minute, 20 a day and 100 a month. The --max-lookups
# option sets the maximum number of requests for one run.

import argparse
import email.utils
import html.parser
import json
import socket
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

API_BASE = "https://api.datocapital.com"
USER_AGENT = "datocapital-company-extractor/0.1"
MAX_PAGE_BYTES = 5 * 1024 * 1024
MAX_NAME_WORDS = 8
MAX_RETRY_AFTER_SECONDS = 120

# Legal forms that end a company name. The list is not complete.
# Add the legal forms of your countries to the list.
LEGAL_FORMS = [
    # United Kingdom, Ireland, offshore centres, United States
    "Limited", "Ltd", "PLC", "LLP", "LP", "LLC", "Inc", "Incorporated",
    "Corp", "Corporation", "Unlimited", "IBC",
    # Spain and Latin America
    "S.L.", "S.L.U.", "S.L.L.", "S.A.", "S.A.U.", "S.Coop.",
    "S.A. de C.V.", "S.A.B. de C.V.", "S.A.P.I. de C.V.", "S. de R.L.",
    "S. de R.L. de C.V.", "S.A.S.", "S.A.C.",
    "S.R.L.", "E.I.R.L.", "C.A.", "Ltda",
    # France, Belgium, Luxembourg, Switzerland
    "SARL", "S.à r.l.", "SAS", "SASU", "SCI", "SCS", "SCA", "SNC", "SPRL", "SE",
    # Netherlands
    "B.V.", "N.V.", "V.O.F.",
    # Germany, Austria, Switzerland, Liechtenstein
    "GmbH", "AG", "KG", "UG", "GmbH & Co. KG", "Anstalt", "Stiftung",
    # Italy
    "S.p.A.", "S.a.s.", "S.n.c.",
    # Portugal
    "Lda", "Unipessoal",
    # Poland
    "Sp. z o.o.",
    # Nordic countries
    "AB", "AS", "ASA", "A/S", "ApS", "Oy", "Oyj",
]

# Lower-case words that can be part of a company name.
CONNECTOR_WORDS = {
    "and", "of", "the", "for", "de", "del", "la", "las", "los", "el", "y", "e",
    "et", "du", "des", "le", "van", "der", "den", "von", "und", "di", "da",
    "do", "dos", "das", "&", "+",
}

# Words with the same meaning in a register name and in a text.
EQUIVALENT_WORDS = {
    "LTD": "LIMITED",
    "INC": "INCORPORATED",
    "CORP": "CORPORATION",
    "CO": "COMPANY",
}

QUOTES = "\"'“”‘’«»()[]"
SENTENCE_END = (".", "!", "?", ";", ":", ",")
INITIALS = re.compile(r"^(?:[A-Z]\.)+$")


class QuotaReached(Exception):
    """The API stopped the requests because a daily or monthly limit is reached."""


class ApiError(Exception):
    """The API sent an error that the script cannot repair."""


def strip_accents(text):
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def form_key(text):
    """Return the comparison key of a legal form: letters and digits only, upper case."""
    return re.sub(r"[^0-9A-Z]", "", strip_accents(text).upper())


# For each legal form key, the numbers of words that the legal form can have.
FORM_WORD_COUNTS = {}
for _form in LEGAL_FORMS:
    FORM_WORD_COUNTS.setdefault(form_key(_form), set()).add(len(_form.split()))
MAX_FORM_WORDS = max(len(form.split()) for form in LEGAL_FORMS)

# Legal forms that are also common words or abbreviations, for example "as" or "SE".
# The script accepts them only when they contain a capital letter.
# 2026-12-11 14:05 GMT: "plc" and "ltd" in lower case are legal forms.
AMBIGUOUS_FORM_KEYS = {
    "AB", "AG", "AS", "BV", "CA", "KG", "LP", "NV", "OY", "SA", "SAS",
    "SCA", "SCI", "SCS", "SE", "SNC", "UG",
}


def norm_name(name):
    """Return a company name in a form that the script can compare."""
    text = strip_accents(name).upper().replace("&", " AND ").replace(".", "")
    words = re.sub(r"[^0-9A-Z]+", " ", text).split()
    words = [EQUIVALENT_WORDS.get(word, word) for word in words]
    if words and words[0] == "THE":
        words = words[1:]
    return " ".join(words)


# ---------------------------------------------------------------------------
# Read the input
# ---------------------------------------------------------------------------

class TextParser(html.parser.HTMLParser):
    """Collect the visible text of an HTML page."""

    SKIP_TAGS = {"script", "style", "noscript", "template", "svg"}
    BLOCK_TAGS = {"p", "div", "br", "li", "tr", "td", "th", "h1", "h2", "h3",
                  "h4", "h5", "h6", "section", "article", "header", "footer"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP_TAGS:
            self.skip_depth += 1
        elif tag in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP_TAGS and self.skip_depth > 0:
            self.skip_depth -= 1
        elif tag in self.BLOCK_TAGS:
            # A block end is also a sentence end. The dot stops a name there.
            self.parts.append(" .\n")

    def handle_data(self, data):
        if self.skip_depth == 0:
            self.parts.append(data)

    def text(self):
        return "".join(self.parts)


def html_to_text(markup):
    parser = TextParser()
    parser.feed(markup)
    parser.close()
    return parser.text()


def read_url(url):
    if not url.lower().startswith(("http://", "https://")):
        raise SystemExit("error: the URL must start with http:// or https://")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            content_type = response.headers.get_content_type()
            charset = response.headers.get_content_charset() or "utf-8"
            body = response.read(MAX_PAGE_BYTES)
    except urllib.error.HTTPError as error:
        raise SystemExit(f"error: the page answered HTTP {error.code}")
    except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError) as error:
        raise SystemExit(f"error: cannot read the page: {getattr(error, 'reason', error)}")
    try:
        text = body.decode(charset, errors="replace")
    except LookupError:
        # The page names a character set that Python does not know.
        text = body.decode("utf-8", errors="replace")
    if content_type in ("text/html", "application/xhtml+xml"):
        return html_to_text(text)
    if content_type.startswith("text/"):
        return text
    raise SystemExit(f"error: the page is {content_type}. Only HTML and text pages are supported.")


def read_file(path):
    lower = path.lower()
    if lower.endswith(".pdf"):
        raise SystemExit("error: PDF files are not supported. "
                         "Convert the file to text first, for example: pdftotext file.pdf file.txt")
    with open(path, encoding="utf-8", errors="replace") as handle:
        text = handle.read()
    if lower.endswith((".html", ".htm")):
        return html_to_text(text)
    return text


# ---------------------------------------------------------------------------
# Find the candidate names
# ---------------------------------------------------------------------------

def clean_word(word):
    return word.strip(QUOTES)


def tidy_name(text):
    """Remove quotes, brackets and sentence punctuation at the ends of a name."""
    previous = None
    while text != previous:
        previous = text
        # A dot after a closing quote or bracket is a sentence end: '"Acme S.A.".'
        if len(text) > 1 and text.endswith(".") and text[-2] in QUOTES:
            text = text[:-1]
        text = text.strip(QUOTES).rstrip(",;:!?")
    # A dot at the end is a sentence end when the last word has no other dot.
    # "Roche Holding AG." becomes "Roche Holding AG". "Inditex S.A." stays.
    last_word = text.rsplit(None, 1)[-1] if text else ""
    if last_word.endswith(".") and last_word.count(".") == 1:
        text = text[:-1]
    return text


def legal_form_at(words, end):
    """Return the number of words of the legal form that ends at words[end], or 0."""
    for count in range(MAX_FORM_WORDS, 0, -1):
        start = end - count + 1
        if start < 1:
            continue
        text = " ".join(clean_word(word) for word in words[start:end + 1]).rstrip(",;:")
        key = form_key(text)
        if count not in FORM_WORD_COUNTS.get(key, ()):
            continue
        if key in AMBIGUOUS_FORM_KEYS and text == text.lower():
            continue
        return count
    return 0


def can_be_name_word(word):
    clean = clean_word(word)
    if not clean:
        return False
    if clean.lower() in CONNECTOR_WORDS:
        return True
    return clean[0].isupper() or clean[0].isdigit()


def find_candidates(text, max_words):
    """Return the candidate names in the text, in the order of the text."""
    words = text.split()[:max_words]
    candidates = []
    last_end = -1
    for end in range(len(words)):
        form_words = legal_form_at(words, end)
        if form_words == 0:
            continue
        form_start = end - form_words + 1

        # The legal form continues the previous candidate. Make the previous
        # candidate longer. Example: "Acme GmbH" and then "Acme GmbH & Co. KG".
        if candidates and form_start <= last_end:
            previous = candidates[-1]
            previous["text"] = tidy_name(" ".join(words[previous["start"]:end + 1]))
            previous["form_key"] = form_key(" ".join(clean_word(word) for word in words[form_start:end + 1]))
            last_end = end
            continue

        # Go back from the legal form and collect the words of the name.
        # Do not go into the previous candidate.
        # 2026-12-11 14:05 GMT: a comma just before the legal form is part of
        # the name, for example "Banco Santander, S.A.".
        name_start = form_start
        while name_start > last_end + 1 and form_start - name_start < MAX_NAME_WORDS:
            word = words[name_start - 1]
            comma_before_form = name_start == form_start and word.endswith(",")
            ends_sentence = (word.endswith(SENTENCE_END) and not comma_before_form
                             and not INITIALS.match(clean_word(word)))
            if ends_sentence or not can_be_name_word(word):
                break
            name_start -= 1
            if word[0] in QUOTES:
                break

        # Remove connector words at the start of the name.
        while name_start < form_start and clean_word(words[name_start]).lower() in CONNECTOR_WORDS:
            name_start += 1
        if name_start == form_start:
            continue

        name = tidy_name(" ".join(words[name_start:end + 1]))
        form = " ".join(clean_word(word) for word in words[form_start:end + 1])
        candidates.append({"text": name, "name_words": form_start - name_start,
                           "start": name_start, "form_key": form_key(form)})
        last_end = end

    unique = []
    seen = set()
    for candidate in candidates:
        key = norm_name(candidate["text"])
        if key not in seen:
            seen.add(key)
            unique.append(candidate)
    return unique


# ---------------------------------------------------------------------------
# Check the candidates against the API
# ---------------------------------------------------------------------------

def retry_after_seconds(value, default=60):
    """Return the wait of a Retry-After header in seconds.

    2026-12-11 19:10 GMT: the header is a number of seconds or an HTTP date.
    An unknown value gives the default.
    """
    if not value:
        return default
    value = value.strip()
    if value.isdigit():
        return int(value)
    try:
        when = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return default
    if when is None:
        return default
    return max(0, int(when.timestamp() - time.time()))


def search_companies(api_key, query, country):
    params = {"q": query[:200], "page_size": "5"}
    if country:
        params["country"] = country
    url = f"{API_BASE}/v3/companies?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    })
    for _ in range(3):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.load(response).get("data", [])
        except urllib.error.HTTPError as error:
            if error.code == 429:
                wait = retry_after_seconds(error.headers.get("Retry-After"))
                if wait > MAX_RETRY_AFTER_SECONDS:
                    raise QuotaReached(f"the plan limit is reached; retry after {wait} seconds")
                time.sleep(wait)
                continue
            detail = error.read().decode("utf-8", errors="replace")
            try:
                detail = json.loads(detail).get("detail") or detail
            except ValueError:
                pass
            raise ApiError(f"HTTP {error.code}: {detail}")
        except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError) as error:
            # 2026-12-11 19:10 GMT: no answer from the API. Stop with a message, not a traceback.
            raise ApiError(f"no answer from {API_BASE}: {getattr(error, 'reason', error)}")
        except ValueError:
            raise ApiError("the API sent an answer that is not JSON")
    raise ApiError("too many 429 responses")


def find_match(candidate, companies):
    """Return the best company whose register name is the candidate, or the end of the candidate.

    2026-12-11 14:30 GMT: many countries can have a company with the same name.
    The script prefers a company with the legal form of the text, then an open company.
    The search order of the API decides between equal companies.
    """
    wanted = norm_name(candidate["text"])
    matches = []
    for position, company in enumerate(companies):
        for field in ("name", "name_original"):
            name = norm_name(company.get(field) or "")
            if name and (wanted == name or wanted.endswith(" " + name)):
                company_type = company.get("company_type") or {}
                status = company.get("status") or {}
                same_form = form_key(company_type.get("code") or "") == candidate["form_key"]
                closed = status.get("is_closed") is True
                matches.append((not same_form, closed, position, company))
                break
    if not matches:
        return None
    return min(matches, key=lambda match: match[:3])[3]


def drop_first_word(text):
    parts = text.split(None, 1)
    return parts[1] if len(parts) == 2 else text


def check_candidates(api_key, candidates, country, max_lookups):
    results = []
    lookups = 0
    for candidate in candidates:
        result = {"text": candidate["text"], "status": "skipped", "company": None}
        queries = [candidate["text"]]
        # The first word can be a word of the sentence, not of the name.
        # Example: "Yesterday Acme Holdings Ltd". Try again without it.
        if candidate["name_words"] >= 2:
            queries.append(drop_first_word(candidate["text"]))
        for query in queries:
            if lookups >= max_lookups:
                break
            lookups += 1
            company = find_match(candidate, search_companies(api_key, query, country))
            result["status"] = "not_found"
            if company:
                result["status"] = "found"
                result["company"] = company
                break
        results.append(result)
    return results, lookups


# ---------------------------------------------------------------------------
# Show the results
# ---------------------------------------------------------------------------

def company_summary(company):
    status = company.get("status") or {}
    company_type = company.get("company_type") or {}
    return {
        "name": company.get("name"),
        "country": company.get("country"),
        "company_number": company.get("company_number"),
        "company_type": company_type.get("code"),
        "status": status.get("name_local"),
        "uec": company.get("uec"),
    }


def print_table(results):
    for result in results:
        if result["status"] == "found":
            summary = company_summary(result["company"])
            print(f"FOUND      {result['text']}")
            print(f"           -> {summary['name']} | {summary['country']} | "
                  f"number {summary['company_number'] or '-'} | {summary['status'] or '-'} | "
                  f"uec {summary['uec']}")
        elif result["status"] == "not_found":
            print(f"NOT FOUND  {result['text']}")
        else:
            print(f"SKIPPED    {result['text']}  (the --max-lookups limit is reached)")


def main():
    parser = argparse.ArgumentParser(
        description="Find company names in a text and check them against the Dato Capital API.")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--url", help="Read the text of this web page.")
    source.add_argument("--file", help="Read this text or HTML file.")
    parser.add_argument("--country", help="Search only in this country (ISO code, for example GB).")
    parser.add_argument("--max-lookups", type=int, default=10,
                        help="The maximum number of API requests for this run. Default 10.")
    parser.add_argument("--max-words", type=int, default=20000,
                        help="Read only this number of words of the text. Default 20000.")
    parser.add_argument("--json", action="store_true", help="Write one JSON object for each candidate.")
    parser.add_argument("--dry-run", action="store_true",
                        help="Show the candidate names only. Send no requests to the API.")
    args = parser.parse_args()

    if args.country and not re.fullmatch(r"[A-Za-z]{2}", args.country):
        raise SystemExit("error: --country must be a 2-letter ISO code, for example GB")
    country = args.country.upper() if args.country else None

    if args.url:
        text = read_url(args.url)
    elif args.file:
        text = read_file(args.file)
    else:
        text = sys.stdin.read()

    candidates = find_candidates(text, args.max_words)
    if not candidates:
        print("No company names found in the text.", file=sys.stderr)
        return 0

    if args.dry_run:
        for candidate in candidates:
            print(candidate["text"])
        return 0

    api_key = os.environ.get("DATOCAPITAL_API_KEY")
    if not api_key:
        raise SystemExit("error: set DATOCAPITAL_API_KEY. "
                         "A free account gives a key at https://api.datocapital.com/dashboard")

    try:
        results, lookups = check_candidates(api_key, candidates, country, args.max_lookups)
    except QuotaReached as error:
        raise SystemExit(f"error: {error}")
    except ApiError as error:
        raise SystemExit(f"error: the API sent an error: {error}")

    if args.json:
        for result in results:
            row = {"text": result["text"], "status": result["status"]}
            if result["company"]:
                row["company"] = company_summary(result["company"])
            print(json.dumps(row, ensure_ascii=False))
    else:
        print_table(results)
    found = sum(1 for result in results if result["status"] == "found")
    print(f"\n{len(candidates)} candidate names, {found} found, {lookups} API requests.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
