---
name: company-check
description: Check one company in the official business register records of Dato Capital - find it by registration number or by name and country, then report its legal form, status, incorporation date, officers and recent filings with dates. Use when the user asks about a specific company, for example "who are the directors of X", "is X still active", "what did X file recently", or asks for a company check, due diligence or KYB on a named company.
---

# Company check

This skill uses the tools of the Dato Capital connector. All of them are read-only.
The data comes from public business registers and official gazettes.

## 1. Find the company

Find exactly one company before you report anything.

- **The user gives a registration number:** call `resolve_company_number` with the
  country (ISO code, for example ES, GB, GI) and the number. The number wins: if a
  name that the user also gave is different, report the company of the number and
  tell the user that the names are different.
- **The user gives a name:** call `search_companies` with `q` set to the full name
  as the user wrote it, legal form included (for example "Construcciones Garcia SL"),
  and with `country`. If the user gave no country, ask for it, or search without it
  and show the candidates with their countries.
- **Use more than the name to accept a match.** The legal form, the country and, when
  the user gave them, the town or the incorporation year must agree. A branch and a
  company can have the same name: they are different records.
- **More than one candidate:** show at most five, with name, country, registration
  number, legal form, status and incorporation date, and ask the user which one.
  Do not choose one yourself.
- **No result:** say that Dato Capital has no record that agrees. Do not report a
  similar company as if it were the same one. `list_countries` gives the covered
  countries.

## 2. Read the records

Use the `uec` (the Dato Capital company id) of the company that you found.

- `get_company`: name as the register prints it, registration number, legal form,
  status, incorporation date and registered town. Add `expand: "filings"` to get the
  newest filings in the same call.
- `get_company_officers`: use `status: "current"` for the present officers. Use
  `status: "all"` only when the user asks for former officers or for the history.
  An officer can be a person or a company.
- `get_company_filings`: register acts, accounts and gazette notices, newest first.
  Use `from_date` and `to_date` when the user asks about a period.

Call only the tools that the question needs. For "who are the directors", you do not
need the filings.

## 3. Report

- Give the facts with their dates, and say that they come from the public register
  records of Dato Capital.
- Copy names and numbers exactly as the tools give them.
- Say what the records do not show. A missing officer or filing in the records does
  not prove that it does not exist.
- A company marked as closed, dissolved or struck off is not active. Say so at the
  start of the answer.
- Do not add an opinion on the company (for example "this company is safe"). Give the
  facts and let the user decide.

## Official documents

Only when the user asks for official documents, certificates or reports about the
company, call `get_company_report_availability` and list what Dato Capital can
deliver, with the price and the delivery mode that the tool gives. This plugin does
not order or pay for anything. The user orders on the Dato Capital website.
