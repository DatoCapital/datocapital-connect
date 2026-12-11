# Dato Capital API with curl

Put your key in a variable first:

```sh
export DATOCAPITAL_API_KEY=dc_live_...
```

## Your plan and its limits

```sh
curl -s https://api.datocapital.com/v3/whoami \
  -H "Authorization: Bearer $DATOCAPITAL_API_KEY"
```

## Search companies by name

```sh
curl -s -G https://api.datocapital.com/v3/companies \
  -H "Authorization: Bearer $DATOCAPITAL_API_KEY" \
  --data-urlencode "q=Banco Santander" \
  --data-urlencode "country=ES" \
  --data-urlencode "page_size=5"
```

Each company in `data` has a `uec`, the Dato Capital company id.
When `has_more` is `true`, send `next_cursor` as `cursor` to get the next page.

## One company by its national company number

The API redirects the request to the company id. The `-L` option follows the redirect.

```sh
curl -s -L https://api.datocapital.com/v3/es/A39000013 \
  -H "Authorization: Bearer $DATOCAPITAL_API_KEY"
```

## One company by its id

```sh
curl -s https://api.datocapital.com/v3/companies/4749209246543552 \
  -H "Authorization: Bearer $DATOCAPITAL_API_KEY"
```

## The officers and the filings of a company

```sh
curl -s https://api.datocapital.com/v3/companies/4749209246543552/representatives \
  -H "Authorization: Bearer $DATOCAPITAL_API_KEY"

curl -s https://api.datocapital.com/v3/companies/4749209246543552/filings \
  -H "Authorization: Bearer $DATOCAPITAL_API_KEY"
```

## Search directors and officers

```sh
curl -s -G https://api.datocapital.com/v3/individuals \
  -H "Authorization: Bearer $DATOCAPITAL_API_KEY" \
  --data-urlencode "q=Ana Botin"
```

## Errors and limits

An error is a JSON problem document with `type`, `title`, `status` and `detail`.
A request above a limit of your plan gets HTTP 429 and a `Retry-After` header
with the number of seconds to wait.
