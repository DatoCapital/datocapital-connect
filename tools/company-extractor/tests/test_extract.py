# Tests of the company extractor. The tests send no requests to the API:
# a fake urlopen gives the answers.
#
# Created: 2026-12-11 19:15 GMT
#
# Run from the repository root:
#   python3 -m unittest discover -s tools/company-extractor/tests

import email.utils
import io
import json
import os
import sys
import time
import unittest
import urllib.error
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import extract  # noqa: E402


def names(text):
    return [candidate["text"] for candidate in extract.find_candidates(text, 20000)]


class FindCandidatesTest(unittest.TestCase):

    def test_spanish_and_latin_american_forms(self):
        self.assertEqual(
            names("Banco Santander, S.A. and Grupo Bimbo S.A.B. de C.V. signed."),
            ["Banco Santander, S.A.", "Grupo Bimbo S.A.B. de C.V."],
        )

    def test_german_compound_form(self):
        self.assertEqual(names("The buyer, Müller Logistik GmbH & Co. KG, said."),
                         ["Müller Logistik GmbH & Co. KG"])

    def test_two_names_joined_by_and(self):
        self.assertEqual(names("Telefónica de España S.A.U. and J.P. Morgan Securities PLC were advisers."),
                         ["Telefónica de España S.A.U.", "J.P. Morgan Securities PLC"])

    def test_sentence_end_stops_the_name(self):
        self.assertEqual(names("We met him. Inditex S.A. owns Zara."), ["Inditex S.A."])

    def test_quoted_name(self):
        self.assertEqual(names('They sued "Acme Trading Ltd". Then nothing.'), ["Acme Trading Ltd"])

    def test_sentence_dot_after_a_form_without_dots(self):
        self.assertEqual(names("We bought shares of Roche Holding AG."), ["Roche Holding AG"])

    def test_lower_case_plc_is_a_form(self):
        self.assertEqual(names("Royal Dutch Shell plc reported."), ["Royal Dutch Shell plc"])

    def test_common_words_are_not_forms(self):
        self.assertEqual(names("We see the company as such and se habla."), [])

    def test_duplicate_names_are_given_once(self):
        self.assertEqual(names("Acme Ltd and ACME LTD again."), ["Acme Ltd"])

    def test_html_scripts_are_ignored(self):
        text = extract.html_to_text('<script>var x = "Bad Ltd";</script><p>Contact Foo Bar Limited</p><p>Ltd terms</p>')
        self.assertEqual([c["text"] for c in extract.find_candidates(text, 20000)], ["Contact Foo Bar Limited"])


class FindMatchTest(unittest.TestCase):

    def candidate(self, text):
        return extract.find_candidates(text, 20000)[0]

    def test_same_form_comes_first(self):
        companies = [
            {"name": "APPLE INC", "company_type": {"code": "LTD"}, "uec": "1"},
            {"name": "APPLE INC", "company_type": {"code": "INC"}, "uec": "2"},
        ]
        self.assertEqual(extract.find_match(self.candidate("Apple Inc."), companies)["uec"], "2")

    def test_open_company_comes_before_a_closed_one(self):
        companies = [
            {"name": "ACME LIMITED", "status": {"is_closed": True}, "uec": "1"},
            {"name": "ACME LIMITED", "status": {"is_closed": False}, "uec": "2"},
        ]
        self.assertEqual(extract.find_match(self.candidate("Acme Ltd"), companies)["uec"], "2")

    def test_sentence_word_before_the_name(self):
        companies = [{"name": "ACME HOLDINGS LIMITED", "uec": "1"}]
        self.assertEqual(extract.find_match(self.candidate("Yesterday Acme Holdings Ltd"), companies)["uec"], "1")

    def test_other_name_is_no_match(self):
        companies = [{"name": "ACME HOLDINGS INTERNATIONAL LIMITED", "uec": "1"}]
        self.assertIsNone(extract.find_match(self.candidate("Acme Holdings Ltd"), companies))


class RetryAfterTest(unittest.TestCase):

    def test_seconds(self):
        self.assertEqual(extract.retry_after_seconds("7"), 7)

    def test_http_date(self):
        value = email.utils.formatdate(time.time() + 30, usegmt=True)
        self.assertTrue(25 <= extract.retry_after_seconds(value) <= 30)

    def test_unknown_value_gives_the_default(self):
        self.assertEqual(extract.retry_after_seconds("soon"), 60)
        self.assertEqual(extract.retry_after_seconds(None), 60)


def http_error(code, headers=None, body=b"{}"):
    return urllib.error.HTTPError("https://api.datocapital.com/v3/companies", code, "error",
                                  headers or {}, io.BytesIO(body))


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


class SearchCompaniesTest(unittest.TestCase):

    def test_daily_limit_stops_the_run(self):
        with mock.patch("urllib.request.urlopen", side_effect=http_error(429, {"Retry-After": "3600"})):
            with self.assertRaises(extract.QuotaReached):
                extract.search_companies("key", "Acme Ltd", None)

    def test_short_wait_then_success(self):
        answer = FakeResponse(json.dumps({"data": [{"name": "ACME LIMITED"}]}).encode())
        side_effects = [http_error(429, {"Retry-After": "1"}), answer]
        with mock.patch("urllib.request.urlopen", side_effect=side_effects), \
                mock.patch("time.sleep") as sleep:
            self.assertEqual(extract.search_companies("key", "Acme Ltd", None), [{"name": "ACME LIMITED"}])
            sleep.assert_called_once_with(1)

    def test_problem_detail_is_in_the_error(self):
        body = json.dumps({"title": "Unauthorized", "detail": "Invalid API key."}).encode()
        with mock.patch("urllib.request.urlopen", side_effect=http_error(401, body=body)):
            with self.assertRaisesRegex(extract.ApiError, "Invalid API key"):
                extract.search_companies("key", "Acme Ltd", None)

    def test_network_error_gives_a_message(self):
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("timed out")):
            with self.assertRaisesRegex(extract.ApiError, "no answer"):
                extract.search_companies("key", "Acme Ltd", None)

    def test_max_lookups_is_kept(self):
        candidates = extract.find_candidates("Acme Ltd, Beta Ltd and Gamma Ltd.", 20000)
        with mock.patch.object(extract, "search_companies", return_value=[]) as search:
            results, lookups = extract.check_candidates("key", candidates, None, 2)
        self.assertEqual(lookups, 2)
        self.assertEqual(search.call_count, 2)
        self.assertEqual([r["status"] for r in results], ["not_found", "not_found", "skipped"])


if __name__ == "__main__":
    unittest.main()
