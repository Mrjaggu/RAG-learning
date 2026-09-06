#!/usr/bin/env python3
"""
Build script for The RAG Architect's Handbook reader.

Layout: this file lives in reader/, lesson markdown lives in chapters/,
both siblings of the repo root. Run from anywhere as:
    pip install markdown beautifulsoup4
    python3 reader/build_reader_v2.py
Output (index.html, RAG-Architects-Handbook-Reader.html) is written to the
repo root, since that's what GitHub Pages serves.

Adapted from the Agentic AI Architect reader (same shell: sidebar, search,
theme toggle, progress tracking, Mermaid infra) for a 27-lesson, 8-part book:
  - wraps "Interview Corner" sections in a styled callout card
  - renders ```mermaid fenced blocks as live diagrams
  - renders unlabeled ASCII-diagram fenced blocks (pipelines, architecture
    sketches with no ```lang tag) as clean diagram boxes instead of code
  - opens with a free-release announcement banner + author bio card
"""
import glob
import html
import json
import os
import re

import markdown
from bs4 import BeautifulSoup, NavigableString

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
CHAPTERS_DIR = os.path.join(REPO_ROOT, "chapters")

with open(os.path.join(SCRIPT_DIR, "manifest.json"), "r", encoding="utf-8") as f:
    _MANIFEST = json.load(f)  # [[fname, num, title, part_raw], ...]

PART_LABELS = {
    "FOUNDATIONS": "Part I — Foundations",
    "THE INDEXING PIPELINE": "Part II — The Indexing Pipeline",
    "THE RETRIEVAL PIPELINE": "Part III — The Retrieval Pipeline",
    "GENERATION": "Part IV — Generation",
    "ADVANCED RAG PATTERNS": "Part V — Advanced RAG Patterns",
    "EVALUATION": "Part VI — Evaluation",
    "PRODUCTION": "Part VII — Production",
    "INTERVIEW MASTERY": "Part VIII — Interview Mastery",
    "BONUS": "Bonus",
}

CHAPTER_ORDER = [("00-overview.md", "Overview", "Book Overview", "Start Here")]
for fname, num, title, part_raw in _MANIFEST:
    label = "Bonus" if part_raw == "BONUS" else f"Lesson {num}"
    module = PART_LABELS.get(part_raw, part_raw or "")
    CHAPTER_ORDER.append((fname, label, title, module))

# (keyword-in-h2-text, css-class-suffix, icon, card-title-override-or-None)
SECTION_RULES = [
    (r"interview corner", "interview", "🎤", "Interview Corner"),
]

FREE_BANNER = """<div class="free-banner">
  <div class="free-banner-badge">FREE RELEASE</div>
  <p style="margin:0;font-size:1rem;line-height:1.6;">
    🎉 After a lot of demand and DMs asking for this book, I've decided to make
    <strong>The RAG Architect's Handbook</strong> free to read, right here, in full.
    All 27 lessons plus a bonus capstone, no paywall. If it helps you, sharing it
    with someone who's prepping RAG interviews is the best thanks I could ask for.
  </p>
</div>"""

BIO_CARD = """<div class="bio-card" style="background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:20px 24px;margin-bottom:28px;box-shadow:0 2px 8px rgba(0,0,0,0.04);">
  <h2 style="margin-top:0;font-size:1.6em;margin-bottom:4px;">Hi there 👋 I'm Ajay Jangid</h2>
  <div style="color:var(--accent);font-weight:600;font-size:1.05em;margin-bottom:12px;">🚀 AI Architect | GenAI | Agentic AI | Enterprise RAG Systems</div>
  <p style="margin:0 0 12px;font-size:0.96em;line-height:1.65;">
    An <strong>AI Architect</strong> with <strong>7+ years of experience</strong> across AI/ML, NLP, Search, and Information Retrieval, specializing in designing production-grade <strong>Retrieval-Augmented Generation, Agentic Workflows, and Enterprise AI Platforms</strong>. This handbook is the book I wish existed when I was prepping for architect-level RAG interviews.
  </p>
  <div style="font-size:0.9em;display:flex;gap:14px;flex-wrap:wrap;align-items:center;">
    <a href="https://www.linkedin.com/in/ajayjangid21/" target="_blank" style="color:var(--accent);font-weight:600;text-decoration:none;">🔗 LinkedIn</a>
    <span style="color:var(--muted)">•</span>
    <a href="https://medium.com/@jangidajay271" target="_blank" style="color:var(--accent);font-weight:600;text-decoration:none;">✍️ Medium</a>
    <span style="color:var(--muted)">•</span>
    <a href="mailto:jangidajay271@gmail.com" style="color:var(--accent);font-weight:600;text-decoration:none;">✉️ Contact</a>
  </div>
</div>"""


def find_chapter_file(pattern_name):
    p = os.path.join(CHAPTERS_DIR, pattern_name)
    if os.path.exists(p):
        return p
    matches = glob.glob(p)
    return matches[0] if matches else None


def md_to_soup(md_text):
    html_out = markdown.markdown(
        md_text,
        extensions=["fenced_code", "tables", "sane_lists"],
    )
    return BeautifulSoup(html_out, "html.parser")


def transform_mermaid_and_diagrams(soup):
    for pre in soup.find_all("pre"):
        code = pre.find("code")
        if not code:
            continue
        classes = code.get("class", [])
        is_mermaid = any(c == "language-mermaid" for c in classes)
        # Unlabeled fences (no ```lang tag) render with no class at all --
        # in this book those are always ASCII pipeline/architecture sketches.
        is_text = (not classes) or any(c == "language-text" for c in classes)
        if is_mermaid:
            raw = code.decode_contents()
            raw = html.unescape(raw)
            card = soup.new_tag("div", **{"class": "visual-diagram-card"})
            badge = soup.new_tag("span", **{"class": "diagram-badge"})
            badge.string = "DIAGRAM"
            mm = soup.new_tag("div", **{"class": "mermaid"})
            mm.append(NavigableString(raw))
            card.append(badge)
            card.append(mm)
            pre.replace_with(card)
        elif is_text:
            raw = code.decode_contents()
            raw = html.unescape(raw)
            box = soup.new_tag("div", **{"class": "diagram-box"})
            newpre = soup.new_tag("pre")
            newpre.append(NavigableString(raw))
            box.append(newpre)
            pre.replace_with(box)
    return soup


def classify_h2(text):
    t = text.lower()
    for pattern, cls, icon, title_override in SECTION_RULES:
        if re.search(pattern, t):
            return cls, icon, title_override
    return None, None, None


def wrap_section_cards(soup):
    """Wrap each classified H2 (and its following siblings up to the next
    H1/H2/HR) into a styled callout <div>."""
    body_children = list(soup.contents)
    h2s = [el for el in body_children if getattr(el, "name", None) == "h2"]

    for h2 in h2s:
        cls, icon, title_override = classify_h2(h2.get_text())
        if not cls:
            continue

        siblings = []
        node = h2.next_sibling
        while node is not None:
            nxt = node.next_sibling
            if getattr(node, "name", None) in ("h1", "h2", "hr"):
                break
            siblings.append(node)
            node = nxt

        wrapper = soup.new_tag("div", **{"class": f"section-card section-{cls}"})
        h2.insert_before(wrapper)
        h2.extract()

        header = soup.new_tag("div", **{"class": "section-card-header"})
        icon_span = soup.new_tag("span", **{"class": "section-card-icon"})
        icon_span.string = icon
        title_span = soup.new_tag("span", **{"class": "section-card-title"})
        title_span.string = title_override if title_override else h2.get_text()
        header.append(icon_span)
        header.append(title_span)
        wrapper.append(header)

        body = soup.new_tag("div", **{"class": "section-card-body"})
        for sib in siblings:
            body.append(sib.extract())
        wrapper.append(body)

    return soup


def chapter_to_html(md_path, extra_prefix_html=None):
    with open(md_path, "r", encoding="utf-8") as f:
        text = f.read()
    soup = md_to_soup(text)
    soup = transform_mermaid_and_diagrams(soup)
    soup = wrap_section_cards(soup)
    body_html = "".join(str(c) for c in soup.contents)
    if extra_prefix_html:
        body_html = extra_prefix_html + body_html
    return body_html


def build():
    with open(f"{SCRIPT_DIR}/reader-base.css", "r", encoding="utf-8") as f:
        orig_css = f.read()
    orig_css_body = orig_css.split("\n", 1)[1]
    orig_css_body = re.sub(r"</style>\s*$", "", orig_css_body.rstrip())

    with open(f"{SCRIPT_DIR}/reader-shell.js", "r", encoding="utf-8") as f:
        orig_script = f.read()

    orig_script = orig_script.replace(
        "if (pre.classList.contains('mermaid')) return;",
        "if (pre.classList.contains('mermaid')) return;\n    if (pre.closest('.diagram-box') || pre.closest('.visual-diagram-card')) return;",
    )
    orig_script = orig_script.replace(
        "const text = currentSec.innerText || '';\n  const wordCount = text.split(/\\s+/).length;",
        "const clone = currentSec.cloneNode(true);\n  clone.querySelectorAll('.visual-diagram-card, .diagram-box').forEach(n => n.remove());\n  const text = clone.innerText || '';\n  const wordCount = text.split(/\\s+/).filter(Boolean).length;",
    )
    orig_script = orig_script.replace(
        "mermaid.initialize({",
        "window.__mermaidReady = (typeof mermaid !== 'undefined');\nif (window.__mermaidReady) { try { mermaid.initialize({",
    )
    orig_script = orig_script.replace(
        "    tertiaryColor: '#171b26'\n  }\n});",
        "    tertiaryColor: '#171b26'\n  }\n}); } catch (e) { window.__mermaidReady = false; console.warn('Mermaid init failed:', e); } }",
    )
    orig_script = orig_script.replace(
        "  try {\n    mermaid.init(undefined, currentSec.querySelectorAll('.mermaid'));\n  } catch (err) {\n    console.log('Mermaid init:', err);\n  }",
        "  try {\n    if (window.__mermaidReady) mermaid.init(undefined, currentSec.querySelectorAll('.mermaid'));\n  } catch (err) {\n    console.log('Mermaid init:', err);\n  }",
    )

    extra_css = """
/* ============ v2 additions: section callout cards ============ */
.section-card {
  border: 1px solid var(--border);
  border-left: 4px solid var(--accent);
  background: var(--card-bg);
  border-radius: 10px;
  padding: 4px 20px 18px;
  margin: 26px 0;
}
.section-card-header {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 0 10px;
  font-family: 'Outfit', sans-serif;
}
.section-card-icon { font-size: 1.3rem; line-height: 1; }
.section-card-title {
  font-weight: 700;
  font-size: 1.05rem;
  color: var(--ink);
}
.section-card-body > *:first-child { margin-top: 0; }
.section-card-body > *:last-child { margin-bottom: 0; }

.section-interview {
  border-left-color: #0ea5e9;
  background: linear-gradient(135deg, var(--card-bg), rgba(14,165,233,0.05));
}
.section-interview .section-card-body strong { color: var(--ink); }

/* Plain ASCII diagram boxes (non-mermaid) */
.diagram-box {
  background: var(--pre-bg);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 18px 20px;
  margin: 22px 0;
  overflow-x: auto;
}
.diagram-box pre {
  margin: 0;
  background: transparent;
  color: var(--pre-ink);
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.82rem;
  line-height: 1.5;
}

/* Mermaid diagram cards */
.visual-diagram-card { overflow-x: auto; }
.visual-diagram-card svg { max-width: 100%; height: auto; }

/* Free-release announcement banner */
.free-banner {
  position: relative;
  background: linear-gradient(135deg, rgba(129,140,248,0.14), rgba(236,72,153,0.10));
  border: 1px solid var(--accent);
  border-radius: 12px;
  padding: 18px 22px 20px;
  margin-bottom: 24px;
}
.free-banner-badge {
  display: inline-block;
  background: linear-gradient(135deg, #6366f1, #ec4899);
  color: #fff;
  font-size: 0.72rem;
  font-weight: 800;
  letter-spacing: 0.6px;
  padding: 3px 10px;
  border-radius: 20px;
  margin-bottom: 10px;
}

.chapter hr {
  border: none;
  border-top: 1px solid var(--border);
  margin: 2em 0;
}

/* De-duplicated single meta bar spacing */
.chapter-meta-bar { margin-bottom: 20px; }
"""

    full_css = "<style>\n" + orig_css_body.rstrip() + "\n" + extra_css + "\n</style>"

    meta_entries = []
    sections_html_parts = []

    for i, (fname, label, title, module) in enumerate(CHAPTER_ORDER):
        path = find_chapter_file(fname)
        if not path:
            raise SystemExit(f"Missing chapter file: {fname}")
        prefix = None
        if i == 0:
            prefix = FREE_BANNER + BIO_CARD
        body_html = chapter_to_html(path, extra_prefix_html=prefix)
        sections_html_parts.append(
            f'<section class="chapter" id="c{i}" hidden>\n{body_html}\n</section>'
        )
        meta_entries.append(
            '  {"label": %s, "title": %s, "module": %s}'
            % (
                repr(label).replace("'", '"'),
                repr(title).replace("'", '"'),
                repr(module).replace("'", '"'),
            )
        )

    sections_html = "\n\n".join(sections_html_parts)
    meta_js = "const META = [\n" + ",\n".join(meta_entries) + "\n];\n\n"

    orig_script = re.sub(
        r"const META = \[.*?\];\n\n",
        meta_js,
        orig_script,
        count=1,
        flags=re.DOTALL,
    )

    n_lessons = len(CHAPTER_ORDER) - 1

    doc = f"""<!DOCTYPE html>
<html lang="en" class="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>The RAG Architect's Handbook — Free Interactive Reader</title>
<meta name="description" content="27 free lessons on Retrieval-Augmented Generation, from first principles to production architecture and interview mastery, by Ajay Jangid.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:ital,wght@0,400;0,600;1,400&family=Outfit:wght@500;600;700;800&display=swap" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
{full_css}
</head>
<body>

<div id="reading-progress"></div>

<header>
  <button class="mobile-toggle" id="sidebarToggle" aria-label="Toggle Sidebar">☰</button>
  <a href="#" class="brand">
    <span class="brand-text">📚 The RAG Architect's Handbook</span>
    <span class="brand-badge">FREE</span>
  </a>

  <button class="search-btn" id="openSearch">
    🔍 <span>Search lessons...</span>
    <kbd>/</kbd>
  </button>

  <div class="header-right">
    <button class="theme-toggle" id="themeToggle" title="Toggle Light/Dark Theme">🌙</button>
  </div>
</header>

<div class="app-container">
  <aside class="sidebar" id="sidebar">
    <div class="progress-card">
      <div class="progress-card-title">
        <span>Reading Progress</span>
        <span id="progressPercent">0%</span>
      </div>
      <div class="progress-meter">
        <div class="progress-meter-fill" id="progressMeterFill"></div>
      </div>
    </div>
    <div id="sidebarNav"></div>
  </aside>

  <main class="content-area">
    <div class="chapter-meta-bar" id="chapterMetaBar">
      <span id="readTime">⏱️ ~5 min read</span>
      <button id="toggleCompleteBtn">Mark as Completed</button>
    </div>
{sections_html}
  </main>
</div>

<div class="bottom-nav">
  <button id="prevBtn">← Previous <span class="nav-btn-extra">Lesson</span></button>
  <span id="posIndicator" style="font-size:0.88rem;color:var(--muted);font-weight:500;">Overview</span>
  <button id="nextBtn">Next <span class="nav-btn-extra">Lesson</span> →</button>
</div>

<div class="modal-overlay" id="searchModal">
  <div class="search-modal">
    <div class="search-modal-header">
      🔍 <input type="text" id="searchInput" placeholder="Search lessons, topics, tools (e.g. reranking, GraphRAG, blue/green)..." autofocus />
    </div>
    <div class="search-results" id="searchResults">
      <div style="padding:20px;text-align:center;color:var(--muted);font-size:0.9rem;">Type to start searching across all {n_lessons} lessons...</div>
    </div>
  </div>
</div>

{orig_script}
</body>
</html>
"""

    with open(f"{REPO_ROOT}/index.html", "w", encoding="utf-8") as f:
        f.write(doc)
    with open(f"{REPO_ROOT}/RAG-Architects-Handbook-Reader.html", "w", encoding="utf-8") as f:
        f.write(doc)

    print("Built", len(doc), "bytes;", len(CHAPTER_ORDER), "sections")


if __name__ == "__main__":
    build()
