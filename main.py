"""
Devpost Webscraper — demo entry-point.

Quick start:
    uv run main.py

Or use the CLI directly:
    uv run scraper.py --gallery-url https://gemini3.devpost.com/project-gallery \
                      --gallery-only --max-pages 1
"""

import asyncio
import json
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

DEMO_GALLERY = "https://gemini3.devpost.com/project-gallery"


async def main() -> None:
    from scraper import DevpostScraper

    print("=== Devpost Scraper Demo ===\n")
    print(f"Gallery: {DEMO_GALLERY}")
    print("Fetching page 1 listing only …\n")

    async with DevpostScraper(headless=True, verbose=False) as scraper:
        projects, has_next = await scraper.scrape_gallery_page(DEMO_GALLERY)

    print(f"Found {len(projects)} projects on page 1 (has_next={has_next})\n")
    for i, p in enumerate(projects[:5], 1):
        print(f"{i}. {p['title']}")
        print(f"   {p['tagline'][:80]}…" if len(p.get("tagline", "")) > 80 else f"   {p.get('tagline', '')}")
        print(f"   URL: {p['url']}")
        print()

    if projects:
        first_url = projects[0]["url"]
        print(f"--- Fetching full details for: {first_url} ---\n")
        async with DevpostScraper(headless=True, verbose=False) as scraper:
            detail = await scraper.scrape_project(first_url)

        print(json.dumps(detail, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
