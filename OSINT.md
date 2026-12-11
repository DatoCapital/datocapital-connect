# Dato Capital for investigators and OSINT research

This guide is for journalists, researchers, compliance analysts and other
investigators. It shows how to use the Dato Capital API, the MCP server and the
[company extractor](tools/company-extractor/) to read official business
register data about companies and their officers.

All examples use the REST API with curl. An AI assistant connected to the MCP
server can do the same steps with the tools in brackets.

**MCP clients.** The MCP server at `https://mcp.datocapital.com/mcp` has all
the tools of this guide. The Dato Capital app for ChatGPT uses a smaller set of
tools: it does not have the person search of workflow 5. The
[README](README.md#chatgpt) gives the tools of each endpoint.

Set the variables before you run the examples. Replace the example values with
your own:

```sh
export DATOCAPITAL_API_KEY=dc_live_...   # your key
export COUNTRY=pa                        # a two-letter country code
export COMPANY_NUMBER=123456             # a national company number, as registered
export NAME="Example Holdings"           # a company or person name
export UEC=1234567890123456              # a Dato Capital company id, from an earlier answer
```

The examples use `curl -sS`: `-s` hides the progress bar, and `-S` still shows
an error when the request fails.

## What the data has

- **Companies** from the official registers of 38 jurisdictions, including
  offshore centres: the British Virgin Islands, the Cayman Islands, Bermuda,
  Gibraltar, Panama, Curaçao, Malta, Cyprus, Luxembourg, Liechtenstein and
  others. The register of each jurisdiction is on the
  [coverage page](https://en.datocapital.com/coverage.html).
- **For each company:** the name as registered, the national company number,
  the legal form, the status, the dates of incorporation and dissolution, and
  the registered address (on the free plan: the city and the country).
- **Officers:** directors, secretaries, auditors, liquidators, representatives,
  resident agents and other roles, current and former, with the date of
  appointment and of departure. An officer is a person or a company.
- **Filings:** the acts and notices that the register or its gazette
  published for the company, with dates.
- **Former names:** a search finds a company by an old name. A record that a
  newer record replaced says which record replaced it, and why.

## What the data does not have

- **The list of all companies of a person is not in the API.** A person
  profile gives counts and dates: the number of companies and of positions,
  and the first and last appointment.
- **Personal data is kept to a minimum.** A person record never includes a
  home address, an identity number or a full date of birth. At most it gives
  the year of birth.
- **The data is what the register published, when it published it.** A
  register can be late, incomplete or wrong. Check the dates.
- **The fields depend on the country, the register and your plan.** Some
  registers do not publish a field. Some fields are only on a paid plan, and the
  answer then leaves them out. An absent field does not mean that the register
  has no such information.

## Workflow 1: find the companies named in a document

Use the [company extractor](tools/company-extractor/). It reads a web page, a
text or HTML file, or pasted text. It finds the names that end in a legal form
("Ltd", "S.A.", "GmbH", "S.A. de C.V." …) and checks each name against the
registers.

```sh
# See the candidate names first. This sends no requests to the API.
python3 tools/company-extractor/extract.py --file leaked-memo.txt --dry-run

# Check the names. Give the country when you know it: the results are better.
python3 tools/company-extractor/extract.py --file leaked-memo.txt --country PA --json
```

A found company is a candidate match, not a proof. Different companies can have
the same name.

## Workflow 2: from a company number to the register record

Documents often give a registration number. Look it up directly
(`resolve_company_number`):

```sh
curl -sS -L https://api.datocapital.com/v3/$COUNTRY/$COMPANY_NUMBER \
  -H "Authorization: Bearer $DATOCAPITAL_API_KEY"
```

`$COUNTRY` is the two-letter code, for example `pa`, `vg` or `gi`. Write the
number with letters, digits, dots and hyphens only; remove spaces. The API
redirects the request to the company record, and `-L` follows the redirect. The
`uec` of the record is the Dato Capital company id for the next steps. When no
current record has that number, the answer is 404.

## Workflow 3: trace corporate officers and appointments

List the officers (`get_company_officers`):

```sh
curl -sS "https://api.datocapital.com/v3/companies/$UEC/representatives?status=current" \
  -H "Authorization: Bearer $DATOCAPITAL_API_KEY"
```

Each item has the `holder` (the officer), the `role` and the dates:

- `holder.type` is `individual` or `company`.
- When the officer is a company with a record of its own, the item has
  `holder.uec`, its company id. Run the same request with that id to see the
  recorded officers of that company. This can show more layers of corporate
  appointments, in one register or in several. It does not by itself show who
  owns or controls a company, or that a company acts as a nominee.
- `status=current` gives the current officers, `status=former` the past
  officers, and `status=all` (the default) both. An officer is current when the
  register has no departure on record.

A large company can have hundreds of officers, most of them attorneys. The
answer comes in pages. When `has_more` is `true`, send the `next_cursor` value
as `cursor` to get the next page:

```sh
curl -sS -G "https://api.datocapital.com/v3/companies/$UEC/representatives" \
  -H "Authorization: Bearer $DATOCAPITAL_API_KEY" \
  --data-urlencode "status=current" --data-urlencode "cursor=$NEXT_CURSOR"
```

The filings and the searches use the same cursors.

## Workflow 4: the history of a company

Read the filings, newest first (`get_company_filings`). Limit them to a period
of publication with `from_date` and `to_date` (both days included):

```sh
curl -sS "https://api.datocapital.com/v3/companies/$UEC/filings?from_date=2015-01-01&to_date=2017-12-31" \
  -H "Authorization: Bearer $DATOCAPITAL_API_KEY"
```

Find the older records of a company. A search leaves out the records that a
newer record replaced, unless you ask for them with `superseded=true`:

```sh
curl -sS -G https://api.datocapital.com/v3/companies \
  -H "Authorization: Bearer $DATOCAPITAL_API_KEY" \
  --data-urlencode "q=$NAME" --data-urlencode "country=$COUNTRY" \
  --data-urlencode "superseded=true"
```

With `superseded=true` the search gives only the replaced records. In each of
them, `superseded_by` gives the `uec` of the current record and the reason, for
example `name_change`, `duplicate_name` or `dissolution`.

## Workflow 5: a person on the registers

Search the officer records by name (`search_individuals`; not in the ChatGPT
app):

```sh
curl -sS -G https://api.datocapital.com/v3/individuals \
  -H "Authorization: Bearer $DATOCAPITAL_API_KEY" \
  --data-urlencode "q=$NAME" --data-urlencode "country=$COUNTRY"
```

The answer gives, for each person record, the country, the number of companies
and of positions, and the first and last appointment. Many people have the same
name. A name alone does not identify a person: compare the dates, the country
and the companies of your other sources.

## Prompts for an AI assistant

With the MCP server connected (see the [README](README.md#mcp-server-ai-assistants)),
ask in plain language. For example:

- "Find the company with number … in Panama. List its current officers, and
  for each officer that is a company, list that company's officers too."
- "Read the filings of this company from 2015 to 2017 and tell me when it
  changed its name, its officers or its status."
- "These are the company names in my document: … Find each one in the British
  Virgin Islands register and give me the company number and the status."

The assistant uses your account and your plan. Each tool call counts as one
request.

## Good practice

- **Cite the source.** The data comes from the official register of each
  jurisdiction. Name that register in your work, and check important facts in
  the register itself.
- **Check the dates.** An officer can be "current" only because the register
  has no departure on record.
- **Plan your requests.** The free plan has 20 requests a minute, 20 a day and
  100 a month. Use `--dry-run` with the extractor, and `status=current` or a
  date range to keep the pages short.
- **Respect the people in the data.** Officer records are public register
  data, but they are about real people. Use them for a legitimate purpose and
  within the law that applies to you. The
  [privacy policy](https://en.datocapital.com/privacy-policy.html) tells how a
  person can object to the publication of their data or ask for its removal.
- **Read the terms.** Use of the data is subject to the
  [Terms of Service](https://en.datocapital.com/terms-of-service.html).
  Automated access is permitted through the API and the MCP server only.
