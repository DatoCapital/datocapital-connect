---
name: company-list-matching
description: Match a list of company names (from a spreadsheet, a supplier or customer list, or a pasted list) to official business register records of Dato Capital - normalize each name, split its legal form, find the register record, and mark each row as matched, ambiguous or not found. Use when the user gives several company names and asks to match, verify, clean or deduplicate them against company registers.
---

# Company list matching

This skill uses the tools of the Dato Capital connector. All of them are read-only.

## 1. Before you start

- Find the country of each row. If the list has no country column, ask the user. A
  name without a country cannot be matched safely.
- If the list has registration numbers, use them first: `resolve_company_number`
  with country and number. The number wins over the name.
- Tell the user how many rows you will look up. Each row is one or more tool calls,
  and the user's plan has a daily limit. For a long list, do the first 20 rows, show
  the result, and ask before you continue.

## 2. Each row

1. `normalize_company_name` with the name and the country. It gives the normalized
   name, the name without the legal form (canonical name) and the legal form.
2. `search_companies` with `q` set to the name as written in the list, and `country`.
   If there is no result, search again with the normalized name.
3. Accept a candidate only when the name and the legal form agree. If the list gives
   a town or an incorporation year, they must agree too. A branch and a company can
   have the same name: they are different records.

## 3. Result of each row

- **Matched:** one candidate agrees. Give the register name, registration number,
  legal form, status and the `uec`.
- **Ambiguous:** more than one candidate agrees. Give the candidates and do not
  choose one.
- **Not found:** no candidate agrees. Do not put a similar company in its place.

Put the results in a table with the original row first, so that the user can check
each match. Mark the companies whose status is closed, dissolved or struck off.

## Duplicates in the list

To find duplicates in the list itself, compare the canonical names and the legal
forms from `normalize_company_name`, in the same country. Two rows with the same
canonical name and a different legal form are different companies.
