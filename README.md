# Dato Capital API and MCP server

Companies, directors and filings from the official business registers of
38 jurisdictions: more than 51 million companies in the United Kingdom and
Europe, offshore centres such as the British Virgin Islands, the Cayman
Islands, Bermuda, Gibraltar and Panama, and Latin America.
The register and the size of each country are on the
[coverage page](https://en.datocapital.com/coverage.html).

This repository has:

- the setup of the Dato Capital MCP server for AI assistants,
- short examples of the REST API in curl, Python and Node.js,
- [Company extractor](tools/company-extractor/), a tool that finds company
  names in a text, a file or a web page and checks them against the registers.
- [A guide for investigators and OSINT research](OSINT.md): five workflows
  from a document or a company number to the officers and the history of a
  company, with prompts for AI assistants.

This repository holds client setup and example code. Dato Capital hosts the
MCP server and the API; their source code is not in this repository.
All data access is read-only.

## Example: from a name to the register record

Search a company by name in one country:

```sh
curl -s -G https://api.datocapital.com/v3/companies \
  -H "Authorization: Bearer $DATOCAPITAL_API_KEY" \
  --data-urlencode "q=Banco Santander" --data-urlencode "country=ES"
```

```json
{
  "data": [
    {
      "uec": "4749209246543552",
      "name": "BANCO SANTANDER",
      "name_original": "BANCO SANTANDER, S.A.",
      "country": "ES",
      "company_number": "A39000013",
      "status": { "name_local": "Active", "is_closed": false },
      ...
    }
  ],
  "has_more": true,
  "next_cursor": "..."
}
```

The `uec` is the Dato Capital company id. Use it to get the officers and the
filings of the company:

```sh
curl -s https://api.datocapital.com/v3/companies/4749209246543552/representatives \
  -H "Authorization: Bearer $DATOCAPITAL_API_KEY"
curl -s https://api.datocapital.com/v3/companies/4749209246543552/filings \
  -H "Authorization: Bearer $DATOCAPITAL_API_KEY"
```

An AI assistant connected to the MCP server does the same steps with the
tools `search_companies`, `get_company_officers` and `get_company_filings`.

## For investigators and OSINT research

The [OSINT research guide](OSINT.md) gives practical workflows with official
company register data:

- find the company names in documents and articles,
- find companies by their registration numbers,
- trace recorded corporate officers and appointments,
- read the filing history and the former names of a company,
- search director and officer records.

Each workflow has a curl example and the matching MCP tool, with the limits of
the data and good practice for verification.

## Get an API key

Make a free account and copy your key from the
[dashboard](https://api.datocapital.com/dashboard). The free plan gives
20 requests a minute, 20 a day and 100 a month. The other plans are on the
[plans page](https://api.datocapital.com/docs/entitlements).

## MCP server (AI assistants)

| | |
|---|---|
| URL | `https://mcp.datocapital.com/mcp` |
| Transport | Streamable HTTP |
| Authentication | OAuth (sign in with your Dato Capital account), or `Authorization: Bearer <api_key>` |
| Registry | `com.datocapital/api` in the [official MCP registry](https://registry.modelcontextprotocol.io) |
| Documentation | https://api.datocapital.com/docs/mcp |

### Claude and other hosted clients (OAuth)

Add a custom connector with the URL `https://mcp.datocapital.com/mcp`.
Click **Connect**, sign in with your Dato Capital account and click **Allow**.
You do not copy a key.

### Claude plugin

The [Dato Capital plugin](https://github.com/DatoCapital/claude-plugin) adds the same server and three
skills: a company check, an officer check and the matching of a list of company
names to register records. The skills tell Claude which tools to use and how to
report the results. In Claude Code:

```
/plugin marketplace add DatoCapital/claude-plugin
/plugin install dato-capital@dato-capital
```

### ChatGPT

The Dato Capital app for ChatGPT uses a second endpoint,
`https://mcp.datocapital.com/chatgpt`. It has the same sign-in and the same
data, with a smaller set of tools: 8 of the 12 today. It does not have
`get_company_report_availability`, `search_individuals`, `get_individual`
and `whoami`. All other clients use `https://mcp.datocapital.com/mcp`.

### Claude Code

```sh
claude mcp add --transport http datocapital https://mcp.datocapital.com/mcp \
  --header "Authorization: Bearer dc_live_..."
```

### Cursor, VS Code and other clients with a JSON server list

```json
{
  "mcpServers": {
    "datocapital": {
      "type": "http",
      "url": "https://mcp.datocapital.com/mcp",
      "headers": { "Authorization": "Bearer dc_live_..." }
    }
  }
}
```

### Tools

| Tool | What it does |
|---|---|
| `search_companies` | Free-text and filtered company search. |
| `get_company` | One company by id, with its newest filings as an option. |
| `resolve_company_number` | One company by country and national company number. |
| `get_company_filings` | The filings of a company. |
| `get_company_officers` | The officers of a company, current and former, with roles and dates. |
| `get_company_report_availability` | The reports and certificates that Dato Capital can deliver for a company. |
| `normalize_company_name` | Clean a company name and find its legal form. |
| `search_individuals` | Search directors and officers. |
| `get_individual` | One person by id. |
| `suggest_names` | Name suggestions while you type. |
| `list_countries` | The countries with data. |
| `whoami` | The account and the plan of your key. |

MCP requests and REST requests count against the same limits of your plan.

## REST API

Base URL: `https://api.datocapital.com`.
Send your key in the header `Authorization: Bearer dc_live_...`.

- Reference: https://api.datocapital.com/docs/overview
- OpenAPI document: https://api.datocapital.com/openapi.yaml
- Errors are [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457) problem documents.

Examples:

- [curl](examples/curl.md)
- [Python](examples/python/search_companies.py) (standard library only)
- [Node.js](examples/node/search_companies.mjs) (Node 18 or later, no packages)

## Terms

Use of the data is subject to the
[Terms of Service](https://en.datocapital.com/terms-of-service.html).
Access through the API and the MCP server, with an account and within the
limits of its plan, is permitted. Scraping of the Dato Capital websites is not.

## Contact

This repository is maintained by Dato Capital.
For questions about your account or the data, use the
[contact page](https://en.datocapital.com/contact-us.html?topic=api).
For problems with the code in this repository, open an issue.

## Licence

The code in this repository is under the [MIT Licence](LICENSE).
The licence does not apply to the data that the API returns.
