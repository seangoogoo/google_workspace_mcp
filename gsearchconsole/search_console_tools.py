"""
Google Search Console MCP Tools (read-only)

Lists verified properties, queries search analytics, inspects URLs and lists
sitemaps through the Search Console API (searchconsole v1).
"""

import asyncio
import logging
from typing import List, Literal, Optional

from mcp.types import ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field

from auth.service_decorator import require_google_service
from core.server import server
from core.utils import handle_http_errors

logger = logging.getLogger(__name__)

READ_ONLY = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=True,
)

Dimension = Literal["query", "page", "country", "device", "searchAppearance", "date"]


class SearchAnalyticsFilter(BaseModel):
    """One dimension filter; all filters are combined with AND."""

    model_config = ConfigDict(extra="forbid")

    dimension: Literal["query", "page", "country", "device", "searchAppearance"] = (
        Field(description="Dimension to filter on.")
    )
    operator: Literal[
        "equals",
        "notEquals",
        "contains",
        "notContains",
        "includingRegex",
        "excludingRegex",
    ] = Field(default="equals", description="Comparison operator.")
    expression: str = Field(
        description="Value to compare: a URL, a query, a 3-letter country code "
        "(e.g. FRA), a device (DESKTOP, MOBILE, TABLET) or an RE2 regex."
    )


@server.tool(title="List Search Console Sites", annotations=READ_ONLY)
@handle_http_errors(
    "list_search_console_sites", is_read_only=True, service_type="searchconsole"
)
@require_google_service("searchconsole", "searchconsole_read")
async def list_search_console_sites(service, user_google_email: str) -> str:
    """
    Lists the Search Console properties the user can access.

    Args:
        user_google_email (str): The user's Google email address. Required.

    Returns:
        str: One line per property with its site URL and permission level.
    """
    logger.info(f"[list_search_console_sites] Email: '{user_google_email}'")
    result = await asyncio.to_thread(service.sites().list().execute)
    entries = result.get("siteEntry", [])
    if not entries:
        return f"No Search Console properties found for {user_google_email}."
    lines = [f"Search Console properties for {user_google_email}:"]
    for entry in sorted(entries, key=lambda e: e.get("siteUrl", "")):
        lines.append(
            f"- {entry.get('siteUrl')} ({entry.get('permissionLevel', 'unknown')})"
        )
    return "\n".join(lines)


@server.tool(title="Query Search Analytics", annotations=READ_ONLY)
@handle_http_errors(
    "query_search_analytics", is_read_only=True, service_type="searchconsole"
)
@require_google_service("searchconsole", "searchconsole_read")
async def query_search_analytics(
    service,
    user_google_email: str,
    site_url: str,
    start_date: str,
    end_date: str,
    dimensions: Optional[List[Dimension]] = None,
    search_type: Literal[
        "web", "image", "video", "news", "discover", "googleNews"
    ] = "web",
    filters: Optional[List[SearchAnalyticsFilter]] = None,
    aggregation_type: Literal["auto", "byPage", "byProperty"] = "auto",
    data_state: Literal["final", "all"] = "final",
    row_limit: int = 100,
    start_row: int = 0,
) -> str:
    """
    Queries Search Console performance data (clicks, impressions, CTR, position).

    Args:
        user_google_email (str): The user's Google email address. Required.
        site_url (str): Property as listed by list_search_console_sites, e.g. "https://www.example.com/" or "sc-domain:example.com". Required.
        start_date (str): First day, YYYY-MM-DD (Pacific time). Required.
        end_date (str): Last day, YYYY-MM-DD, inclusive. Required.
        dimensions (Optional[List[str]]): Grouping, any of query, page, country, device, searchAppearance, date. Omit for totals.
        search_type (str): web, image, video, news, discover or googleNews. Defaults to "web".
        filters (Optional[List[SearchAnalyticsFilter]]): Dimension filters combined with AND.
        aggregation_type (str): auto, byPage or byProperty. Defaults to "auto".
        data_state (str): "final" (default) or "all" to include fresh, unfinalized data.
        row_limit (int): Rows to return, 1-25000. Defaults to 100.
        start_row (int): Zero-based offset for paging. Defaults to 0.

    Returns:
        str: Tab-separated rows: dimension values, clicks, impressions, CTR (%), position.
    """
    body = {
        "startDate": start_date,
        "endDate": end_date,
        "type": search_type,
        "aggregationType": aggregation_type,
        "dataState": data_state,
        "rowLimit": max(1, min(row_limit, 25000)),
        "startRow": max(0, start_row),
    }
    if dimensions:
        body["dimensions"] = list(dimensions)
    if filters:
        body["dimensionFilterGroups"] = [
            {
                "groupType": "and",
                "filters": [f.model_dump() for f in filters],
            }
        ]
    logger.info(
        f"[query_search_analytics] Email: '{user_google_email}', site: '{site_url}', "
        f"{start_date}..{end_date}, dimensions={dimensions}"
    )
    result = await asyncio.to_thread(
        service.searchanalytics().query(siteUrl=site_url, body=body).execute
    )
    rows = result.get("rows", [])
    header = (
        f"Search analytics for {site_url} ({start_date} to {end_date}, {search_type})"
    )
    if not rows:
        return f"{header}: no data."
    columns = [*(dimensions or []), "clicks", "impressions", "ctr_pct", "position"]
    lines = [
        f"{header}, {len(rows)} rows from offset {body['startRow']}, "
        f"aggregation {result.get('responseAggregationType', aggregation_type)}:",
        "\t".join(columns),
    ]
    for row in rows:
        lines.append(
            "\t".join(
                [
                    *row.get("keys", []),
                    str(row.get("clicks", 0)),
                    str(row.get("impressions", 0)),
                    f"{row.get('ctr', 0) * 100:.2f}",
                    f"{row.get('position', 0):.1f}",
                ]
            )
        )
    return "\n".join(lines)


@server.tool(title="Inspect URL", annotations=READ_ONLY)
@handle_http_errors(
    "inspect_search_console_url", is_read_only=True, service_type="searchconsole"
)
@require_google_service("searchconsole", "searchconsole_read")
async def inspect_search_console_url(
    service,
    user_google_email: str,
    site_url: str,
    inspection_url: str,
    language_code: str = "en-US",
) -> str:
    """
    Returns Google's index status for one URL (URL Inspection API).

    Args:
        user_google_email (str): The user's Google email address. Required.
        site_url (str): Property containing the URL, as listed by list_search_console_sites. Required.
        inspection_url (str): Fully-qualified URL to inspect. Required.
        language_code (str): Language of translated messages, e.g. "fr-FR". Defaults to "en-US".

    Returns:
        str: Verdict, coverage, crawl, canonical, mobile and rich-result details.
    """
    logger.info(
        f"[inspect_search_console_url] Email: '{user_google_email}', site: '{site_url}', "
        f"url: '{inspection_url}'"
    )
    body = {
        "inspectionUrl": inspection_url,
        "siteUrl": site_url,
        "languageCode": language_code,
    }
    result = await asyncio.to_thread(
        service.urlInspection().index().inspect(body=body).execute
    )
    inspection = result.get("inspectionResult", {})
    index = inspection.get("indexStatusResult", {})
    lines = [f"URL inspection for {inspection_url}:"]
    if inspection.get("inspectionResultLink"):
        lines.append(f"- Report: {inspection['inspectionResultLink']}")
    for label, key in [
        ("Verdict", "verdict"),
        ("Coverage", "coverageState"),
        ("Robots.txt", "robotsTxtState"),
        ("Indexing allowed", "indexingState"),
        ("Page fetch", "pageFetchState"),
        ("Last crawl", "lastCrawlTime"),
        ("Crawled as", "crawledAs"),
        ("User canonical", "userCanonical"),
        ("Google canonical", "googleCanonical"),
    ]:
        if index.get(key):
            lines.append(f"- {label}: {index[key]}")
    for label, key in [("Sitemaps", "sitemap"), ("Referring URLs", "referringUrls")]:
        if index.get(key):
            lines.append(f"- {label}: {', '.join(index[key])}")
    mobile = inspection.get("mobileUsabilityResult", {})
    if mobile.get("verdict"):
        lines.append(f"- Mobile usability: {mobile['verdict']}")
    rich = inspection.get("richResultsResult", {})
    if rich.get("verdict"):
        types = [item.get("richResultType") for item in rich.get("detectedItems", [])]
        suffix = f" ({', '.join(t for t in types if t)})" if types else ""
        lines.append(f"- Rich results: {rich['verdict']}{suffix}")
    return "\n".join(lines)


@server.tool(title="List Sitemaps", annotations=READ_ONLY)
@handle_http_errors(
    "list_search_console_sitemaps", is_read_only=True, service_type="searchconsole"
)
@require_google_service("searchconsole", "searchconsole_read")
async def list_search_console_sitemaps(
    service,
    user_google_email: str,
    site_url: str,
    sitemap_index: Optional[str] = None,
) -> str:
    """
    Lists the sitemaps submitted for a property, with their processing status.

    Args:
        user_google_email (str): The user's Google email address. Required.
        site_url (str): Property as listed by list_search_console_sites. Required.
        sitemap_index (Optional[str]): URL of a sitemap index to list its children only.

    Returns:
        str: One block per sitemap with type, dates, errors, warnings and submitted counts.
    """
    logger.info(
        f"[list_search_console_sitemaps] Email: '{user_google_email}', site: '{site_url}'"
    )
    params = {"siteUrl": site_url}
    if sitemap_index:
        params["sitemapIndex"] = sitemap_index
    result = await asyncio.to_thread(service.sitemaps().list(**params).execute)
    sitemaps = result.get("sitemap", [])
    if not sitemaps:
        return f"No sitemaps found for {site_url}."
    lines = [f"Sitemaps for {site_url}:"]
    for sitemap in sitemaps:
        flags = [
            "index" if sitemap.get("isSitemapsIndex") else sitemap.get("type", ""),
            "pending" if sitemap.get("isPending") else "",
        ]
        lines.append(f"- {sitemap.get('path')} ({', '.join(f for f in flags if f)})")
        lines.append(
            f"  submitted {sitemap.get('lastSubmitted', '-')}, "
            f"downloaded {sitemap.get('lastDownloaded', '-')}, "
            f"errors {sitemap.get('errors', 0)}, warnings {sitemap.get('warnings', 0)}"
        )
        for content in sitemap.get("contents", []):
            lines.append(
                f"  {content.get('type')}: {content.get('submitted', 0)} submitted"
            )
    return "\n".join(lines)
