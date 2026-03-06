"""
CSS extraction schemas for Devpost scraping.

These schemas are used with crawl4ai's JsonCssExtractionStrategy
to extract structured data from Devpost HTML pages.
"""

# ---------------------------------------------------------------------------
# Gallery page schema
# Each project card lives inside:
#   div.gallery-item > a.block-wrapper-link > div.software-entry
# ---------------------------------------------------------------------------
GALLERY_SCHEMA = {
    "name": "Devpost Gallery Projects",
    "baseSelector": "div.gallery-item",
    "fields": [
        {
            "name": "url",
            "selector": "a.block-wrapper-link",
            "type": "attribute",
            "attribute": "href",
        },
        {
            "name": "title",
            "selector": "h5",
            "type": "text",
        },
        {
            "name": "tagline",
            "selector": "p.small.tagline",
            "type": "text",
        },
        {
            "name": "thumbnail_url",
            "selector": "img.software_thumbnail_image",
            "type": "attribute",
            "attribute": "src",
        },
    ],
}

# ---------------------------------------------------------------------------
# Project detail page schema
# ---------------------------------------------------------------------------
DETAIL_SCHEMA = {
    "name": "Devpost Project Detail",
    "baseSelector": "article#app-details",
    "fields": [
        {
            "name": "title",
            "selector": "h1#app-title",
            "type": "text",
        },
        {
            "name": "tagline",
            "selector": "p.large",
            "type": "text",
        },
        {
            "name": "writeup_html",
            "selector": "#app-details-left > div",
            "type": "html",
        },
        {
            "name": "writeup_text",
            "selector": "#app-details-left > div",
            "type": "text",
        },
        {
            "name": "built_with",
            "selector": "#built-with ul li span.cp-tag",
            "type": "list",
            "fields": [
                {
                    "name": "tech",
                    "type": "text",
                }
            ],
        },
        {
            "name": "github_links",
            "selector": "nav.app-links a[href*='github.com']",
            "type": "list",
            "fields": [
                {
                    "name": "url",
                    "type": "attribute",
                    "attribute": "href",
                }
            ],
        },
        {
            "name": "demo_links",
            "selector": "nav.app-links ul[data-role='software-urls'] li a",
            "type": "list",
            "fields": [
                {
                    "name": "url",
                    "type": "attribute",
                    "attribute": "href",
                },
                {
                    "name": "label",
                    "selector": "span",
                    "type": "text",
                },
            ],
        },
        {
            "name": "video_embeds",
            "selector": "iframe.video-embed",
            "type": "list",
            "fields": [
                {
                    "name": "src",
                    "type": "attribute",
                    "attribute": "src",
                }
            ],
        },
        {
            "name": "gallery_images",
            "selector": "#gallery img.software_photo_image",
            "type": "list",
            "fields": [
                {
                    "name": "src",
                    "type": "attribute",
                    "attribute": "src",
                },
                {
                    "name": "alt",
                    "type": "attribute",
                    "attribute": "alt",
                },
            ],
        },
        {
            "name": "team_members",
            "selector": "#app-team li.software-team-member a.user-profile-link",
            "type": "list",
            "fields": [
                {
                    "name": "name",
                    "type": "text",
                },
                {
                    "name": "profile_url",
                    "type": "attribute",
                    "attribute": "href",
                },
            ],
        },
    ],
}
