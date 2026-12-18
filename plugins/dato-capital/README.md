# Dato Capital

Official company records from public business registers in 38 countries, in Claude.

Dato Capital collects the records that business registers and official gazettes
publish: companies, their legal form and status, their officers and their filings.
This plugin connects Claude to those records and adds three skills that tell Claude
how to use them carefully.

![Dato Capital](logo.png)

## What it does

- **Company check:** find a company by its registration number, or by its name and
  country, and report its legal form, status, incorporation date, officers and
  recent filings, with dates.
- **Officer check:** check whether a named person is or was a director or other
  officer of a company, and which officer records the registers hold under a name.
- **Company list matching:** match a list of company names to register records,
  with the legal form split out, and mark each row as matched, ambiguous or not
  found.

Coverage includes Spain, the United Kingdom, Gibraltar, the Netherlands, Panama, the
British Virgin Islands, Switzerland and Luxembourg. Ask Claude for the list of
countries to see all of them.

## What it contains

| Part | What it is |
|---|---|
| `.mcp.json` | One remote MCP server: the Dato Capital connector at `https://mcp.datocapital.com/mcp` (Streamable HTTP). |
| `skills/company-check` | Instructions to find one company and report its records. |
| `skills/officer-check` | Instructions to check a named officer, with rules that protect the privacy of the people in the records. |
| `skills/company-list-matching` | Instructions to match a list of company names to register records. |

The plugin has no hooks, no scripts, no commands and no local code. It runs nothing
on your computer.

## What it connects to and what it sends

- **`https://mcp.datocapital.com/mcp`**, the Dato Capital connector, run by Dato
  Capital Ltd. Claude sends it the search terms of each tool call: company names,
  registration numbers, officer names, countries and dates. It answers with register
  records.
- **`https://auth.datocapital.com`**, the Dato Capital sign-in (OAuth 2.0). You sign
  in with your Dato Capital account the first time that Claude uses a tool.

The plugin sends nothing else. It does not read your files, your conversations or
your memory. All twelve tools of the connector are read-only: they change nothing in
your account or anywhere else, and they cannot order or pay for anything.

For each tool call, Dato Capital keeps the date and time, the tool, the record
requested (for example a company id), the result, and the IP address and software of
the calling service, for up to 12 months, for security and for the limits of your
plan. The text of a search is used to answer the call and is not stored. Dato Capital
does not receive your conversation with Claude. Netamo Systems SL, the parent company of
Dato Capital Ltd, is the controller of these records. See section 9A of the privacy
policy: https://en.datocapital.com/privacy-policy.html

## Set up

1. Add the plugin from the Claude directory. In Claude Code you can also add it from
   this repository:

   ```
   /plugin marketplace add DatoCapital/datocapital-connect
   /plugin install dato-capital@dato-capital
   ```

2. Ask a question about a company. Claude asks you to connect Dato Capital.
3. Sign in with your Dato Capital account, or create one at
   https://en.datocapital.com. A free account has a small daily number of requests;
   the API plans give more.

If you also added the Dato Capital connector on its own, Claude uses the same
server, so you see one set of tools.

## Examples

- "Who are the directors of COLEMAN ACQUISITIONS LIMITED in Gibraltar?"
- "Look up Gibraltar company number 122886 and show its five newest filings."
- "Is Ken Murphy a director of TESCO PLC (UK company 00445790), and since when?"
- "Match these Spanish companies to the register: Construcciones Garcia SL, Banco
  Santander SA, Telefonica SA."
- "Normalize the Spanish company name 'construcciones garcia sociedad limitada'."

## What it does not do

- It gives no contact details, home addresses, full dates of birth or identity
  numbers of people. The records have none of these.
- It does not judge a company or a person. It gives the register facts with their
  dates.
- It cannot order documents or take payments. Official documents are ordered on the
  Dato Capital website.

## Troubleshooting

- **"Sign in required" or 401:** connect Dato Capital again in the connector
  settings of Claude, and sign in.
- **429 or "limit reached":** your plan's number of requests for the minute, the
  day or the month is used up. The daily number resets at midnight UTC, the monthly
  number on the first day of the month.
- **No result for a company:** give the country, and the registration number if you
  have it. The full name with the legal form ("... SL", "... Limited") finds more
  than a short name.
- **Wrong company:** give the registration number. The number wins over the name.

## Support

- Email: service@datocapital.com
- Contact page: https://en.datocapital.com/contact-us.html
- Connector documentation: https://api.datocapital.com/docs/mcp
- Terms of service: https://en.datocapital.com/terms-of-service.html
- Privacy policy: https://en.datocapital.com/privacy-policy.html

## License

The files of this plugin are under the MIT License (see `LICENSE`). The company
records are not part of the plugin: their use is under the Dato Capital terms of
service.
