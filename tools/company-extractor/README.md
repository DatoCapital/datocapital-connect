# Company extractor

Find the company names in a text, a file or a web page, and check each name
against the official business registers through the Dato Capital API.

```sh
export DATOCAPITAL_API_KEY=dc_live_...
python3 extract.py --url https://example.com/news/article
```

```
FOUND      Banco Santander, S.A.
           -> BANCO SANTANDER | ES | number A39000013 | Active | uec 4749209246543552
FOUND      Roche Holding AG
           -> ROCHE HOLDING | CH | number CHE-101.602.521 | - | uec 4372699226487019
NOT FOUND  Example Trading Ltd

3 candidate names, 2 found, 3 API requests.
```

The script uses only the Python standard library (Python 3.9 or later).
Get a free API key on the [dashboard](https://api.datocapital.com/dashboard).

## How it works

1. The script reads the text and splits it into words.
2. It finds each word group that ends in a legal form, for example `Ltd`,
   `GmbH`, `S.A.` or `S.A. de C.V.`. Each group is a candidate name.
3. It sends one search request to the API for each candidate. When the first
   word can be a word of the sentence ("Yesterday Acme Ltd"), it can send a
   second request without that word.
4. A candidate is **found** when a company in the search results has the same
   name. When many companies have the same name, the script prefers the
   company with the legal form of the text, then an open company.

A found company is a candidate match, not a proof. Different companies can
have the same name, in one country or in many. Before you use a result, check
the country, the company number and the address against your text.

The list of legal forms is in `extract.py`. It is not complete: add the legal
forms of your countries to `LEGAL_FORMS`.

## Options

| Option | What it does |
|---|---|
| `--url URL` | Read the text of a web page (HTML or plain text). |
| `--file PATH` | Read a text or HTML file. Without `--url` and `--file`, the script reads standard input. |
| `--country CC` | Search only in one country, for example `GB`. Use it when you know the country: the results are better. |
| `--max-lookups N` | The maximum number of API requests for one run. Default 10. |
| `--max-words N` | Read only the first N words of the text. Default 20000. |
| `--json` | Write one JSON object for each candidate. |
| `--dry-run` | Show the candidate names only. Send no requests to the API. |

PDF files are not supported. Convert them to text first, for example with
`pdftotext file.pdf file.txt`.

## Limits

Each search request counts against the limits of your plan. The free plan has
20 requests a minute, 20 a day and 100 a month. Use `--dry-run` first to see
how many candidates a text has. When the API answers 429 with a short wait,
the script waits and tries again. When a daily or monthly limit is reached,
the script stops.

Read only the pages that you have the right to read. This tool reads one page
for each run; it is not a crawler.

## Tests

The tests send no requests to the API. Run them from the repository root:

```sh
python3 -m unittest discover -s tools/company-extractor/tests
```
