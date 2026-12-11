// Search companies with the Dato Capital API.
//
// Created: 2026-12-11 14:40 GMT
//
// Usage:
//   export DATOCAPITAL_API_KEY=dc_live_...
//   node search_companies.mjs "Banco Santander" ES
//
// The script needs Node.js 18 or later. It uses no packages.

const API_BASE = "https://api.datocapital.com";

async function searchCompanies(apiKey, query, country, pageSize = 10) {
  const params = new URLSearchParams({ q: query, page_size: String(pageSize) });
  if (country) params.set("country", country);
  const response = await fetch(`${API_BASE}/v3/companies?${params}`, {
    headers: { Authorization: `Bearer ${apiKey}`, Accept: "application/json" },
  });
  const body = await response.json();
  if (!response.ok) {
    // The API sends errors as JSON problem documents.
    throw new Error(`error ${response.status}: ${body.detail ?? body.title}`);
  }
  return body;
}

const [query, country] = process.argv.slice(2);
const apiKey = process.env.DATOCAPITAL_API_KEY;
if (!query) {
  console.error('usage: node search_companies.mjs "company name" [COUNTRY]');
  process.exit(1);
}
if (!apiKey) {
  console.error("error: set DATOCAPITAL_API_KEY");
  process.exit(1);
}

try {
  const result = await searchCompanies(apiKey, query, country);
  for (const company of result.data) {
    const status = company.status?.name_local ?? "-";
    console.log(`${company.name} | ${company.country} | ${company.company_number ?? "-"} | ${status} | uec ${company.uec}`);
  }
  if (result.has_more) console.log("More results: send next_cursor as the cursor parameter.");
} catch (error) {
  console.error(error.message);
  process.exit(1);
}
