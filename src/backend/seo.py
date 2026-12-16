"""
SEO / GEO / AEO layer for the MargSetu control room.

The dashboard is a JS map app, so crawlers and AI answer engines see almost no text.
This module injects meta tags, JSON-LD and a crawlable summary + FAQ into whichever
HTML source app.py serves, and builds robots.txt, sitemap.xml and llms.txt from the
request's own base URL (no hardcoded domain, works on any Vercel/preview host).
"""

import html
import json
import re

TITLE = "MargSetu — AI Landslide & Highway Blockage Prediction for North-East India"
DESCRIPTION = (
    "MargSetu predicts landslide and flood blockages on North-East India highways "
    "before they happen, then re-routes emergency convoys around high-risk road segments."
)
REPO_URL = "https://github.com/Kkushak16/MargSetu"

# Question/answer pairs feed both the visible-to-crawlers FAQ and FAQPage JSON-LD.
FAQ = [
    ("What is MargSetu?",
     "MargSetu is a GIS and route-optimization platform built for SIH26002 (Ministry of "
     "Development of North Eastern Region). It forecasts segment-level hazard probability "
     "on mountain highways and re-routes logistics convoys around road segments likely to be blocked."),
    ("How does MargSetu predict highway blockages?",
     "A CPU-only XGBoost model scores each road segment using 30 m SRTM terrain features "
     "(slope, aspect, curvature, Topographic Wetness Index, distance to fault lines) and a "
     "7-day decay-weighted Antecedent Rainfall Index from IMD rainfall data."),
    ("How accurate is the hazard model?",
     "The prototype is trained on a 1,000-segment synthetic dataset. With GroupKFold "
     "cross-validation by river basin it scores a mean PR-AUC of about 0.71 and 35% recall "
     "at 90% precision. Field validation on real NER landslide records is the next step."),
    ("What do the risk levels mean?",
     "SAFE means a hazard score below 0.35. WARNING_SLOW covers 0.35 to 0.70. "
     "CRITICAL_AVOID is 0.70 or higher, and the router avoids that segment."),
    ("Which regions does MargSetu cover?",
     "The demo covers the Siliguri–Gangtok NH10 corridor in Sikkim and West Bengal, plus "
     "the Guwahati–Shillong corridor in Assam and Meghalaya, and Darjeeling hill roads."),
    ("Does MargSetu work offline?",
     "Yes. The field app is offline-first: it queues hazard reports on the device and syncs "
     "them with idempotent sync-up and sync-down endpoints when connectivity returns."),
]


def _json_ld(base: str) -> str:
    graph = [
        {
            "@type": "SoftwareApplication",
            "@id": f"{base}/#app",
            "name": "MargSetu",
            "alternateName": "MargSetu Command GIS Control Room",
            "url": f"{base}/",
            "description": DESCRIPTION,
            "applicationCategory": "BusinessApplication",
            "applicationSubCategory": "Geographic Information System",
            "operatingSystem": "Web, Android, iOS",
            "isAccessibleForFree": True,
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "INR"},
            "image": f"{base}/static/og-image.png",
            "screenshot": f"{base}/static/og-image.png",
            "codeRepository": REPO_URL,
            "sameAs": [REPO_URL],
            "keywords": "landslide prediction, highway blockage, North East India, NH10, "
                        "hazard-aware routing, XGBoost, GIS, MDoNER, SIH26002",
            "spatialCoverage": {"@type": "Place", "name": "North Eastern Region, India"},
        },
        {
            "@type": "FAQPage",
            "@id": f"{base}/#faq",
            "mainEntity": [
                {"@type": "Question", "name": q,
                 "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in FAQ
            ],
        },
    ]
    # "</" escaped so answer text can never close the script tag.
    data = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
    return data.replace("</", "<\\/")


def head_tags(base: str) -> str:
    t, d = html.escape(TITLE), html.escape(DESCRIPTION)
    img = f"{base}/static/og-image.png"
    return f"""<title>{t}</title>
  <meta name="description" content="{d}"/>
  <link rel="canonical" href="{base}/"/>
  <meta name="robots" content="index, follow, max-image-preview:large"/>
  <meta name="theme-color" content="#09090b"/>
  <meta property="og:type" content="website"/>
  <meta property="og:site_name" content="MargSetu"/>
  <meta property="og:title" content="{t}"/>
  <meta property="og:description" content="{d}"/>
  <meta property="og:url" content="{base}/"/>
  <meta property="og:image" content="{img}"/>
  <meta property="og:image:width" content="1200"/>
  <meta property="og:image:height" content="630"/>
  <meta property="og:image:alt" content="MargSetu control room map showing hazard-scored NH10 road segments"/>
  <meta name="twitter:card" content="summary_large_image"/>
  <meta name="twitter:title" content="{t}"/>
  <meta name="twitter:description" content="{d}"/>
  <meta name="twitter:image" content="{img}"/>
  <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='8' fill='%2338bdf8'/><path d='M8 24 16 6l8 18-8-5z' fill='white'/></svg>"/>
  <link rel="preconnect" href="https://fonts.googleapis.com"/>
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>
  <link rel="preconnect" href="https://unpkg.com"/>
  <link rel="preconnect" href="https://basemaps.cartocdn.com" crossorigin/>
  <script type="application/ld+json">{_json_ld(base)}</script>"""


def about_section() -> str:
    """Crawlable summary + FAQ. Visually hidden (map fills the screen) but read by
    screen readers, search crawlers and AI crawlers that do not run JavaScript."""
    faq = "\n".join(
        f"    <h3>{html.escape(q)}</h3>\n    <p>{html.escape(a)}</p>" for q, a in FAQ
    )
    return f"""<section id="about-margsetu" class="sr-only" aria-labelledby="about-title">
  <h2 id="about-title">About MargSetu</h2>
  <p>{html.escape(DESCRIPTION)} Built for Smart India Hackathon problem SIH26002,
  Ministry of Development of North Eastern Region (MDoNER).</p>
  <h2>Frequently asked questions</h2>
{faq}
  <p>Source code: <a href="{REPO_URL}">{REPO_URL}</a></p>
</section>"""


_TITLE_RE = re.compile(r"<title>.*?</title>", re.S | re.I)
_DESC_RE = re.compile(r'<meta\s+name="description"[^>]*>\s*', re.I)


def inject(page: str, base: str) -> str:
    """Replace the page's own title/description and add SEO head + about section."""
    page = _DESC_RE.sub("", _TITLE_RE.sub("", page, count=1), count=1)
    page = page.replace("</head>", f"  {head_tags(base)}\n</head>", 1)
    return page.replace("</body>", f"{about_section()}\n</body>", 1)


def robots_txt(base: str) -> str:
    # AI answer-engine crawlers allowed on purpose: GEO wants citations.
    return f"""User-agent: *
Allow: /
Disallow: /api/
Disallow: /route-safe
Disallow: /ml/

User-agent: GPTBot
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: Google-Extended
Allow: /

Sitemap: {base}/sitemap.xml
"""


def sitemap_xml(base: str) -> str:
    urls = ["/"]  # single-page app; /docs and /llms.txt are linked, not indexable pages
    items = "".join(f"<url><loc>{base}{u}</loc></url>" for u in urls)
    return ('<?xml version="1.0" encoding="UTF-8"?>'
            f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{items}</urlset>')


def llms_txt(base: str) -> str:
    faq = "\n".join(f"- **{q}** {a}" for q, a in FAQ)
    return f"""# MargSetu

> {DESCRIPTION}

MargSetu is the SIH26002 project for India's Ministry of Development of North Eastern Region (MDoNER).
It joins a geospatial ML hazard model, hazard-aware routing and an offline-first field app.

## Key facts
{faq}

## Links
- [Live control room]({base}/): 3D MapLibre GIS dashboard
- [API docs]({base}/docs): OpenAPI reference for /ml/predict, /route-safe and /api/v1/sync endpoints
- [Source code]({REPO_URL}): Python (FastAPI, XGBoost), TypeScript dashboard, Flutter mobile app
- [Model card]({REPO_URL}/blob/main/docs/model_card.md): data, validation, limits
"""
