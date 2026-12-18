---
name: officer-check
description: Check a named company officer (director, secretary, partner, shareholder or beneficial owner) in the official business register records of Dato Capital - whether the person is or was an officer of a given company, in which role and since when, and which officer records the registers hold under that name (country, number of companies and positions, first and last appointment dates). Use when the user asks whether a named person is a director or officer of a company, or asks to check the register records of a named officer. Not for contact details, home addresses or identity numbers - the records have none.
---

# Officer check

This skill uses the tools of the Dato Capital connector. All of them are read-only.
The records are the officers that public business registers publish for their
companies. Each officer record is one name in the register of one country.

## Is this person an officer of this company?

When the user names the person and the company:

1. Find the company first (see the company-check skill: registration number, or full
   name with country).
2. Call `get_company_officers` with the company's `uec` and `status: "all"`.
3. Look for the person in the list. Registers often print the surname first
   ("MURPHY KEN" for Ken Murphy), so compare the name parts, not the order.
4. Report each role of the person in that company, with the appointment date and,
   for a former role, the end date. If the person is not in the list, say that the
   register records of that company do not show the person. That does not prove that
   the person has no link to the company.

## Which officer records exist under this name?

1. Call `search_individuals` with `q` set to the name and, when known, `country`.
   Give `dob_year` when the user knows the year of birth: it tells apart people with
   the same name.
2. For each record, report the name as the register prints it, the country, the
   number of companies and positions, and the first and last appointment and
   resignation dates. `get_individual` gives one record, and on paid plans also the
   year of birth, nationality and country of residence where the register publishes
   them.
3. These tools give the number of companies of a record, not the list of the
   companies. To check one company, use the first part of this skill.

## Rules

- **Same name is not the same person.** Two records with the same name can be two
  people, and one person can have records in more than one country. Do not join
  records into one person unless the user tells you to. When there is more than one
  record, show them and ask the user which one.
- Say when a role has ended. A former director is not a current director.
- Some registers list a company as an officer (for example a corporate director or
  shareholder). Say that the officer is a company when the record shows it.
- Do not guess facts that the records do not give, such as an address, a phone
  number, an email address, a full date of birth or an identity number. The records
  have none of these. If the user asks for them, say that Dato Capital does not
  provide them.
- Do not draw conclusions about the person (for example about honesty or wealth)
  from the number or the kind of companies.
