"""
Devpost Scraper
---------------
Scrapes hackathon project listings from a Devpost gallery and then
fetches detailed information from each project's individual page.

Usage (as a library):
    from scraper import DevpostScraper

    async with DevpostScraper() as scraper:
        projects = await scraper.scrape_gallery(
            "https://gemini3.devpost.com/project-gallery",
            max_pages=5,
        )
        for p in projects[:3]:
            detail = await scraper.scrape_project(p["url"])
            print(detail)

Usage (as a script):
    python scraper.py --gallery-url https://gemini3.devpost.com/project-gallery \
                      --max-pages 3 \
                      --output results.json
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import sys
from typing import Any
from urllib.parse import urlparse, urlunparse, urlencode, parse_qs

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _page_url(base_url: str, page: int) -> str:
    """Append / replace ?page=N on a gallery URL."""
    parsed = urlparse(base_url)
    qs = parse_qs(parsed.query)
    qs["page"] = [str(page)]
    new_query = urlencode({k: v[0] for k, v in qs.items()})
    return urlunparse(parsed._replace(query=new_query))


def _clean(text: str | None) -> str:
    """Strip excess whitespace from extracted text."""
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


# ---------------------------------------------------------------------------
# Scraper
# ---------------------------------------------------------------------------

class DevpostScraper:
    """
    Async context-manager around an AsyncWebCrawler that provides
    high-level methods for Devpost scraping.
    """

    def __init__(
        self,
        headless: bool = True,
        verbose: bool = False,
        delay_between_requests: float = 1.5,
    ) -> None:
        self._headless = headless
        self._verbose = verbose
        self._delay = delay_between_requests
        self._crawler = None

    # ------------------------------------------------------------------
    # Context-manager helpers
    # ------------------------------------------------------------------

    async def __aenter__(self) -> "DevpostScraper":
        from crawl4ai import AsyncWebCrawler, BrowserConfig

        browser_cfg = BrowserConfig(headless=self._headless, verbose=self._verbose)
        self._crawler = AsyncWebCrawler(config=browser_cfg)
        await self._crawler.__aenter__()
        return self

    async def __aexit__(self, *args: Any) -> None:
        if self._crawler:
            await self._crawler.__aexit__(*args)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _crawl(self, url: str, extraction_strategy=None):
        """Run the crawler and return the CrawlResult."""
        from crawl4ai import CrawlerRunConfig

        run_cfg = CrawlerRunConfig(
            extraction_strategy=extraction_strategy,
            wait_until="networkidle",
        )
        result = await self._crawler.arun(url=url, config=run_cfg)
        await asyncio.sleep(self._delay)
        return result

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def scrape_gallery_page(self, url: str) -> tuple[list[dict], bool]:
        """
        Scrape a single gallery page.

        Returns:
            (projects, has_next_page)
        """
        from crawl4ai.extraction_strategy import JsonCssExtractionStrategy
        from schemas import GALLERY_SCHEMA

        strategy = JsonCssExtractionStrategy(GALLERY_SCHEMA, verbose=self._verbose)
        result = await self._crawl(url, extraction_strategy=strategy)

        if not result.success:
            logger.warning("Failed to crawl gallery page %s: %s", url, result.error_message)
            return [], False

        projects: list[dict] = []
        if result.extracted_content:
            raw = json.loads(result.extracted_content)
            for item in raw:
                projects.append(
                    {
                        "url": item.get("url", ""),
                        "title": _clean(item.get("title")),
                        "tagline": _clean(item.get("tagline")),
                        "thumbnail_url": item.get("thumbnail_url", ""),
                    }
                )

        # Check if there is a "next page" link
        has_next = bool(
            result.html
            and re.search(r'class="[^"]*next_page[^"]*"', result.html)
            and 'class="next_page disabled"' not in result.html
        )

        logger.info("Gallery page %s → %d projects, has_next=%s", url, len(projects), has_next)
        return projects, has_next

    async def scrape_gallery(
        self,
        gallery_url: str,
        max_pages: int = 10,
    ) -> list[dict]:
        """
        Scrape all pages of a gallery, following pagination up to *max_pages*.

        Returns a flat list of project summary dicts with keys:
            url, title, tagline, thumbnail_url
        """
        all_projects: list[dict] = []

        for page in range(1, max_pages + 1):
            url = _page_url(gallery_url, page) if page > 1 else gallery_url
            logger.info("Scraping gallery page %d: %s", page, url)

            projects, has_next = await self.scrape_gallery_page(url)
            all_projects.extend(projects)

            if not has_next:
                logger.info("No more pages after page %d", page)
                break

        return all_projects

    async def scrape_project(self, project_url: str) -> dict:
        """
        Scrape a single project detail page.

        Returns a dict with keys:
            url, title, tagline, writeup_text, writeup_html,
            built_with, github_links, demo_links, video_embeds,
            gallery_images, team_members
        """
        from crawl4ai.extraction_strategy import JsonCssExtractionStrategy
        from schemas import DETAIL_SCHEMA

        strategy = JsonCssExtractionStrategy(DETAIL_SCHEMA, verbose=self._verbose)
        result = await self._crawl(project_url, extraction_strategy=strategy)

        if not result.success:
            logger.warning("Failed to crawl project %s: %s", project_url, result.error_message)
            return {"url": project_url, "error": result.error_message}

        detail: dict = {"url": project_url}

        if result.extracted_content:
            raw_list = json.loads(result.extracted_content)
            # The schema uses article#app-details as base; there should be one item.
            raw = raw_list[0] if raw_list else {}

            detail["title"] = _clean(raw.get("title"))
            detail["tagline"] = _clean(raw.get("tagline"))
            detail["writeup_text"] = _clean(raw.get("writeup_text"))
            detail["writeup_html"] = raw.get("writeup_html", "")

            # built_with comes back as a list of {"tech": "..."} dicts
            bw_raw = raw.get("built_with") or []
            detail["built_with"] = [
                _clean(t.get("tech") or t.get("error", ""))
                for t in bw_raw
                if t.get("tech") or t.get("error")
            ]

            # github_links
            gh_raw = raw.get("github_links") or []
            detail["github_links"] = [
                t.get("url", "") for t in gh_raw if t.get("url")
            ]

            # demo_links
            demo_raw = raw.get("demo_links") or []
            detail["demo_links"] = [
                {"url": t.get("url", ""), "label": _clean(t.get("label", ""))}
                for t in demo_raw
                if t.get("url")
            ]

            # video_embeds
            vid_raw = raw.get("video_embeds") or []
            detail["video_embeds"] = [
                t.get("src", "") for t in vid_raw if t.get("src")
            ]

            # gallery_images
            img_raw = raw.get("gallery_images") or []
            detail["gallery_images"] = [
                {"src": t.get("src", ""), "alt": t.get("alt", "")}
                for t in img_raw
                if t.get("src")
            ]

            # team_members
            team_raw = raw.get("team_members") or []
            detail["team_members"] = [
                {"name": _clean(t.get("name", "")), "profile_url": t.get("profile_url", "")}
                for t in team_raw
                if t.get("name") or t.get("profile_url")
            ]

        logger.info("Scraped project: %s", detail.get("title", project_url))
        return detail

    async def scrape_all(
        self,
        gallery_url: str,
        max_pages: int = 10,
        max_projects: int | None = None,
    ) -> list[dict]:
        """
        Convenience method: scrape gallery then enrich each project with details.

        Returns a list of fully-detailed project dicts.
        """
        summaries = await self.scrape_gallery(gallery_url, max_pages=max_pages)
        if max_projects:
            summaries = summaries[:max_projects]

        logger.info("Fetching details for %d projects …", len(summaries))
        results = []
        for summary in summaries:
            detail = await self.scrape_project(summary["url"])
            # Merge gallery summary fields (thumbnail_url) into detail
            detail.setdefault("thumbnail_url", summary.get("thumbnail_url", ""))
            results.append(detail)

        return results


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

async def _cli_main() -> None:
    import argparse

    parser = argparse.ArgumentParser(
        description="Scrape projects from a Devpost hackathon gallery."
    )
    parser.add_argument(
        "--gallery-url",
        required=True,
        help="URL of the hackathon project gallery, e.g. https://gemini3.devpost.com/project-gallery",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=10,
        help="Maximum gallery pages to scrape (default: 10).",
    )
    parser.add_argument(
        "--max-projects",
        type=int,
        default=None,
        help="Maximum number of projects to fetch details for (default: all).",
    )
    parser.add_argument(
        "--gallery-only",
        action="store_true",
        help="Only scrape gallery listings, do not fetch project details.",
    )
    parser.add_argument(
        "--output",
        default="-",
        help="Output file path (default: stdout).",
    )
    parser.add_argument("--verbose", action="store_true")

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    async with DevpostScraper(verbose=args.verbose) as scraper:
        if args.gallery_only:
            data = await scraper.scrape_gallery(
                args.gallery_url, max_pages=args.max_pages
            )
        else:
            data = await scraper.scrape_all(
                args.gallery_url,
                max_pages=args.max_pages,
                max_projects=args.max_projects,
            )

    output_json = json.dumps(data, indent=2, ensure_ascii=False)

    if args.output == "-":
        print(output_json)
    else:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(output_json)
        logger.info("Results written to %s (%d projects)", args.output, len(data))


if __name__ == "__main__":
    asyncio.run(_cli_main())
