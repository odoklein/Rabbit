# REST API

Base URL: `https://<host>/api` · Interactive docs: `/api/docs` (OpenAPI) ·
Schema: `/api/openapi.json`

## Authentication

JWT bearer tokens. Log in, then send `Authorization: Bearer <token>`.

```bash
# login (form-encoded, OAuth2 password flow)
curl -k -X POST https://HOST/api/auth/login \
  -d 'username=admin@rabbit.local&password=YOURPASS'
# → { "access_token": "...", "token_type": "bearer", "role": "admin" }

curl -k https://HOST/api/auth/me -H "Authorization: Bearer $TOKEN"
```

> Note: behind Caddy Basic Auth you must also pass the Basic Auth credentials
> (`curl -u user:pass`) for every path except `/api/health` and `/api/version`.

### Roles (RBAC)

| Role | Can |
|------|-----|
| `viewer` | read dashboards, results, search, stats, logs |
| `operator` | + create/control jobs, bulk-delete results |
| `admin` | + settings, user management |

## Endpoints

### Jobs
| Method | Path | Role | Notes |
|--------|------|------|-------|
| GET | `/api/jobs` | viewer | paginated; `?status=running` filter |
| POST | `/api/jobs` | operator | create + schedule on Scrapyd |
| GET | `/api/jobs/{id}` | viewer | |
| POST | `/api/jobs/{id}/start` | operator | (re)schedule |
| POST | `/api/jobs/{id}/pause` | operator | stop + mark paused |
| POST | `/api/jobs/{id}/resume` | operator | reschedule |
| POST | `/api/jobs/{id}/cancel` | operator | cancel run |
| POST | `/api/jobs/{id}/duplicate` | operator | clone + schedule |
| DELETE | `/api/jobs/{id}` | operator | |

`POST /api/jobs` body:
```json
{ "keyword": "coffee shops", "location": "Berlin", "language": "en",
  "country": "de", "max_results": 100, "proxy": null,
  "concurrency": 4, "timeout": 60 }
```

### Results / Companies
| Method | Path | Role | Notes |
|--------|------|------|-------|
| GET | `/api/results` | viewer | pagination, `sort`, `order`, and filters below |
| GET | `/api/results/{id}` | viewer | company detail |
| POST | `/api/results/bulk-delete` | operator | body: `[1,2,3]` |
| GET | `/api/companies/{id}` | viewer | full detail incl. raw JSON |
| GET | `/api/companies/{id}/history` | viewer | scrape history |

**Result filters** (query params): `search`, `country`, `city`, `keyword`,
`category`, `has_phone`, `has_website`, `has_email`, `rating_min`, `reviews_min`,
`date_from`, `date_to`, `sort`, `order`, `page`, `page_size`.

### Stats / Settings / Export
| Method | Path | Role | Notes |
|--------|------|------|-------|
| GET | `/api/stats` | viewer | dashboard + statistics payload |
| GET | `/api/settings` | viewer | |
| PUT | `/api/settings` | admin | partial update |
| POST | `/api/export` | viewer | body `{ "format": "csv\|xlsx\|json", "filters": {…} }` → file download |

### Users / Logs
| Method | Path | Role |
|--------|------|------|
| GET/POST | `/api/users` | admin |
| PUT/DELETE | `/api/users/{id}` | admin |
| GET | `/api/logs` | viewer (`?level=&source=&job_id=`) |

### Monitoring (no auth)
| Method | Path |
|--------|------|
| GET | `/api/health` |
| GET | `/api/version` |
| GET | `/api/status` |

## Example: create a job and export results

```bash
TOKEN=$(curl -sk -X POST https://HOST/api/auth/login \
  -d 'username=admin@rabbit.local&password=PASS' | jq -r .access_token)

curl -sk -X POST https://HOST/api/jobs -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"keyword":"dentists","location":"Munich","country":"de","max_results":50}'

curl -sk -X POST https://HOST/api/export -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"format":"csv","filters":{"city":"Munich","has_phone":true}}' -o leads.csv
```
