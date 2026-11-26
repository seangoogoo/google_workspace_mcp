# Google Search Console Tools Reference

Read-only MCP tools for Google Search Console (scope `webmasters.readonly`). `site_url` is the property exactly as returned by `list_search_console_sites`: a URL-prefix property ends with `/` (`https://www.example.com/`), a domain property starts with `sc-domain:` (`sc-domain:example.com`).

---

## Tools

### list_search_console_sites
Lists the Search Console properties the user can access, with permission levels.

| Parameter | Type | Required | Default | Notes |
|-----------|------|----------|---------|-------|
| user_google_email | string | yes | | |

### query_search_analytics
Performance data: clicks, impressions, CTR and average position, grouped by dimensions.

| Parameter | Type | Required | Default | Notes |
|-----------|------|----------|---------|-------|
| user_google_email | string | yes | | |
| site_url | string | yes | | Property |
| start_date | string | yes | | `YYYY-MM-DD` (Pacific time) |
| end_date | string | yes | | `YYYY-MM-DD`, inclusive |
| dimensions | array | no | | Any of `query`, `page`, `country`, `device`, `searchAppearance`, `date`; omit for totals |
| search_type | string | no | "web" | `web`, `image`, `video`, `news`, `discover`, `googleNews` |
| filters | array | no | | Objects `{dimension, operator, expression}`, combined with AND. Operators: `equals`, `notEquals`, `contains`, `notContains`, `includingRegex`, `excludingRegex` |
| aggregation_type | string | no | "auto" | `auto`, `byPage`, `byProperty` |
| data_state | string | no | "final" | `all` includes fresh, unfinalized data |
| row_limit | integer | no | 100 | 1-25000 |
| start_row | integer | no | 0 | Zero-based offset for paging |

### inspect_search_console_url
Google's index status for one URL (URL Inspection API; quota about 2000 calls per day per property).

| Parameter | Type | Required | Default | Notes |
|-----------|------|----------|---------|-------|
| user_google_email | string | yes | | |
| site_url | string | yes | | Property containing the URL |
| inspection_url | string | yes | | Fully-qualified URL |
| language_code | string | no | "en-US" | Language of messages, e.g. `fr-FR` |

### list_search_console_sitemaps
Submitted sitemaps with type, dates, errors, warnings and submitted counts.

| Parameter | Type | Required | Default | Notes |
|-----------|------|----------|---------|-------|
| user_google_email | string | yes | | |
| site_url | string | yes | | Property |
| sitemap_index | string | no | | Sitemap index URL, to list its children only |
