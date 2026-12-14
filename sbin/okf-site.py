#!/usr/bin/env python3

"""Render the OKF knowledge base (okf/) as a static web site, or serve it locally.

    sbin/okf-site.py serve                 # build and serve on http://127.0.0.1:8000, rebuild on change
    sbin/okf-site.py build --out _site     # build only (GitHub Pages uses this, see .github/workflows/okf-pages.yml)

Every link is written relative to the page that contains it, so the output works at a site
root, under a GitHub Pages project prefix such as /uta/, and when opened as local files.

Link handling, matching the OKF bundle conventions:
  /workflow/uta-load.md   bundle-root link    -> relative link to workflow/uta-load.html
  uta-load.md#anchor      page-relative link  -> uta-load.html#anchor
  workflow/               section link        -> workflow/index.html
Heading anchors use GitHub's slug rules, so links written for GitHub keep working.
Footnotes whose id matches a frontmatter `sources` entry link to that source's resource.

Broken links and anchors are reported; with --strict they make the build fail.

Requires: markdown, pyyaml.
"""

import argparse
import html
import http.server
import posixpath
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import markdown
import yaml

REPO_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SRC = REPO_DIR / "okf"

FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n", re.S)
LINK_TARGET_RE = re.compile(r"\]\(([^)\s#]+)")
HREF_RE = re.compile(r'href="([^"]*)"')
ID_RE = re.compile(r'id="([^"]+)"')
FOOTNOTE_DEF_RE = re.compile(r"^\[\^([^\]]+)\]:[ \t]*(.+)$", re.M)
URL_RE = re.compile(r"^[a-z][a-z0-9+.-]*://", re.I)


def github_slug(value: str, separator: str = "-") -> str:
    """GitHub heading anchors: lowercase, drop punctuation, every space becomes a hyphen (no collapsing)."""
    value = re.sub(r"[^\w\- ]", "", value.strip().lower())
    return value.replace(" ", separator)


@dataclass
class Page:
    rel: str  # path of the .md file relative to the bundle root, e.g. workflow/uta-load.md
    meta: dict
    body: str
    title: str = ""
    html: str = ""
    ids: set = field(default_factory=set)

    @property
    def out_rel(self) -> str:
        return self.rel[:-3] + ".html"


def read_page(src: Path, path: Path) -> Page:
    text = path.read_text(encoding="utf-8")
    meta, body = {}, text
    m = FRONTMATTER_RE.match(text)
    if m:
        meta = yaml.safe_load(m.group(1)) or {}
        body = text[m.end():]
    rel = path.relative_to(src).as_posix()
    title = meta.get("title")
    if not title:
        h1 = re.search(r"^# (.+)$", body, re.M)
        title = h1.group(1).strip() if h1 else rel
    return Page(rel=rel, meta=meta, body=body, title=str(title))


def link_sources_in_footnotes(page: Page) -> str:
    """Turn `[^id]: text` into a link when `id` is in the frontmatter sources and has a resource."""
    # Only URLs become links; a resource that is a repo path or local file stays plain text.
    resources = {
        s.get("id"): s.get("resource")
        for s in page.meta.get("sources") or []
        if isinstance(s, dict) and URL_RE.match(str(s.get("resource") or ""))
    }

    def repl(m):
        fid, text = m.group(1), m.group(2)
        url = resources.get(fid)
        if url and "](" not in text:
            return f"[^{fid}]: [{text}]({url})"
        return m.group(0)

    return FOOTNOTE_DEF_RE.sub(repl, page.body)


def render(page: Page) -> None:
    md = markdown.Markdown(
        extensions=["extra", "toc", "sane_lists"],
        extension_configs={"toc": {"slugify": github_slug}},
    )
    page.html = md.convert(link_sources_in_footnotes(page))
    page.ids = set(ID_RE.findall(page.html))


class LinkRewriter:
    def __init__(self, src: Path, pages: dict):
        self.src = src
        self.pages = pages
        self.problems = []

    def rewrite(self, page: Page) -> str:
        page_dir = posixpath.dirname(page.rel)

        def repl(m):
            href = html.unescape(m.group(1))
            if re.match(r"^[a-z][a-z0-9+.-]*:", href, re.I) or href.startswith("#") or not href:
                return m.group(0)
            path, _, anchor = href.partition("#")
            target = path.lstrip("/") if path.startswith("/") else posixpath.join(page_dir, path)
            target = posixpath.normpath(target) if target else "."
            if path.endswith("/") or (self.src / target).is_dir():
                target = posixpath.join(target, "index.md") if target != "." else "index.md"
            if target.endswith(".md"):
                tp = self.pages.get(target)
                if tp is None:
                    self.problems.append(f"{page.rel}: broken link {href}")
                elif anchor and anchor not in tp.ids:
                    self.problems.append(f"{page.rel}: missing anchor #{anchor} in {target}")
                target = target[:-3] + ".html"
            elif not (self.src / target).exists():
                self.problems.append(f"{page.rel}: broken link {href}")
            new = posixpath.relpath(target, page_dir or ".")
            if anchor:
                new += "#" + anchor
            return f'href="{html.escape(new, quote=True)}"'

        return HREF_RE.sub(repl, page.html)


def nav_order(pages: dict) -> list:
    """Sections in the order the root index lists them; pages in the order their section index lists them."""

    def listed(index_rel):
        page = pages.get(index_rel)
        if not page:
            return []
        base = posixpath.dirname(index_rel)
        out = []
        for t in LINK_TARGET_RE.findall(page.body):
            if re.match(r"^[a-z]+:", t):
                continue
            t = t.lstrip("/") if t.startswith("/") else posixpath.normpath(posixpath.join(base, t))
            out.append(t)
        return out

    top_pages, sections = [], []
    for t in listed("index.md"):
        if t.endswith(".md") and "/" not in t:
            top_pages.append(t)
        elif not t.endswith(".md"):
            sections.append(t.rstrip("/"))
    for rel in sorted(pages):
        d = posixpath.dirname(rel)
        if not d and rel not in top_pages and rel != "index.md":
            top_pages.append(rel)
        elif d and d not in sections:
            sections.append(d)

    nav = [("", [p for p in top_pages if p in pages])]
    for sec in sections:
        order = [t for t in listed(f"{sec}/index.md") if t.startswith(sec + "/") and t in pages]
        rest = sorted(r for r in pages if posixpath.dirname(r) == sec and r not in order and not r.endswith("index.md"))
        nav.append((sec, order + rest))
    return nav


CSS = """
:root { --fg:#1f2328; --muted:#59636e; --bg:#fff; --side:#f6f8fa; --line:#d1d9e0; --link:#0969da; --code:#eff2f5; }
@media (prefers-color-scheme: dark) {
  :root { --fg:#e6edf3; --muted:#9198a1; --bg:#0d1117; --side:#151b23; --line:#3d444d; --link:#4493f8; --code:#1f2630; }
}
* { box-sizing: border-box; }
body { margin:0; font:16px/1.6 -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; color:var(--fg); background:var(--bg); }
a { color:var(--link); text-decoration:none; } a:hover { text-decoration:underline; }
.layout { display:flex; min-height:100vh; }
nav { width:280px; flex:none; background:var(--side); border-right:1px solid var(--line); padding:20px 16px; font-size:14px; position:sticky; top:0; height:100vh; overflow-y:auto; }
nav .home { display:block; font-weight:600; font-size:16px; margin-bottom:12px; color:var(--fg); }
nav h3 { font-size:12px; text-transform:uppercase; letter-spacing:.04em; color:var(--muted); margin:18px 0 4px; }
nav h3 a { color:inherit; }
nav ul { list-style:none; margin:0; padding:0; }
nav li a { display:block; padding:2px 8px; border-radius:6px; color:var(--fg); }
nav li a.current { background:var(--line); font-weight:600; }
main { flex:1; min-width:0; max-width:980px; padding:32px 48px 64px; }
header.page { border-bottom:1px solid var(--line); margin-bottom:24px; padding-bottom:12px; }
header.page h1 { margin:0 0 4px; font-size:30px; line-height:1.25; }
.desc { color:var(--muted); margin:4px 0 8px; }
.meta { font-size:13px; color:var(--muted); display:flex; flex-wrap:wrap; gap:6px 12px; align-items:center; }
.badge { border:1px solid var(--line); border-radius:999px; padding:0 8px; }
.content h1 { font-size:24px; border-bottom:1px solid var(--line); padding-bottom:4px; margin-top:32px; }
.content h2 { font-size:20px; margin-top:28px; }
.content h3 { font-size:17px; }
code { background:var(--code); border-radius:4px; padding:.1em .35em; font-size:85%; font-family:ui-monospace, SFMono-Regular, Menlo, monospace; }
pre { background:var(--code); border-radius:6px; padding:12px 16px; overflow-x:auto; line-height:1.45; }
pre code { padding:0; background:none; font-size:13px; }
table { border-collapse:collapse; margin:16px 0; display:block; overflow-x:auto; font-size:14px; }
th, td { border:1px solid var(--line); padding:5px 12px; text-align:left; vertical-align:top; }
th { background:var(--side); }
blockquote { margin:0; padding:0 16px; color:var(--muted); border-left:4px solid var(--line); }
.footnote { font-size:14px; color:var(--muted); }
.sources { margin-top:40px; font-size:14px; }
footer { margin-top:48px; font-size:12px; color:var(--muted); }
@media (max-width: 800px) { .layout { display:block; } nav { width:auto; height:auto; position:static; } main { padding:20px; } }
"""


def page_html(page: Page, body_html: str, nav: list, pages: dict, site_title: str) -> str:
    here = posixpath.dirname(page.rel) or "."

    def href(rel):
        return html.escape(posixpath.relpath(rel[:-3] + ".html", here), quote=True)

    def item(rel):
        cls = ' class="current"' if rel == page.rel else ""
        return f'<li><a{cls} href="{href(rel)}">{html.escape(pages[rel].title)}</a></li>'

    parts = [f'<a class="home" href="{href("index.md")}">{html.escape(site_title)}</a>']
    for sec, rels in nav:
        if sec:
            idx = f"{sec}/index.md"
            label = html.escape(pages[idx].title if idx in pages else sec)
            parts.append(f'<h3><a href="{href(idx)}">{label}</a></h3>' if idx in pages else f"<h3>{label}</h3>")
        parts.append("<ul>" + "".join(item(r) for r in rels) + "</ul>")

    meta = page.meta
    header = ""
    if meta.get("title") or meta.get("description"):
        bits = []
        if meta.get("type"):
            bits.append(f'<span class="badge">{html.escape(str(meta["type"]))}</span>')
        if meta.get("status"):
            bits.append(f'<span class="badge">status: {html.escape(str(meta["status"]))}</span>')
        for t in meta.get("tags") or []:
            bits.append(f"<span>#{html.escape(str(t))}</span>")
        if meta.get("resource") and URL_RE.match(str(meta["resource"])):
            r = html.escape(str(meta["resource"]), quote=True)
            bits.append(f'<a href="{r}">resource</a>')
        header = (
            '<header class="page">'
            f"<h1>{html.escape(page.title)}</h1>"
            + (f'<p class="desc">{html.escape(str(meta["description"]))}</p>' if meta.get("description") else "")
            + (f'<div class="meta">{"".join(bits)}</div>' if bits else "")
            + "</header>"
        )

    sources = [s for s in meta.get("sources") or [] if isinstance(s, dict) and s.get("resource")]
    sources_html = ""
    if sources:

        def source_li(s):
            res, title = str(s["resource"]), str(s.get("title") or s["resource"])
            if URL_RE.match(res):
                return f'<li><a href="{html.escape(res, quote=True)}">{html.escape(title)}</a></li>'
            extra = f" — <code>{html.escape(res)}</code>" if title != res else ""
            return f"<li>{html.escape(title)}{extra}</li>"

        lis = "".join(source_li(s) for s in sources)
        sources_html = f'<section class="sources"><h3>Sources</h3><ul>{lis}</ul></section>'

    gen = meta.get("generated")
    footer = ""
    if isinstance(gen, dict):
        footer = f'<footer>Generated by {html.escape(str(gen.get("by", "")))} at {html.escape(str(gen.get("at", "")))}</footer>'

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(page.title)} · {html.escape(site_title)}</title>
<style>{CSS}</style>
</head>
<body>
<div class="layout">
<nav>{"".join(parts)}</nav>
<main>{header}<div class="content">{body_html}</div>{sources_html}{footer}</main>
</div>
</body>
</html>
"""


def build(src: Path, out: Path) -> list:
    """Build the site into out (replacing its contents); return a list of link problems."""
    md_files = sorted(p for p in src.rglob("*.md") if p.is_file())
    pages = {}
    for p in md_files:
        page = read_page(src, p)
        render(page)
        pages[page.rel] = page
    if "index.md" not in pages:
        raise SystemExit(f"{src}/index.md not found")
    site_title = pages["index.md"].title
    nav = nav_order(pages)
    rewriter = LinkRewriter(src, pages)

    if out.exists():
        for child in out.iterdir():
            shutil.rmtree(child) if child.is_dir() else child.unlink()
    out.mkdir(parents=True, exist_ok=True)
    for page in pages.values():
        dest = out / page.out_rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(page_html(page, rewriter.rewrite(page), nav, pages, site_title), encoding="utf-8")
    for p in src.rglob("*"):
        if p.is_file() and p.suffix != ".md" and not p.name.startswith("."):
            dest = out / p.relative_to(src)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
    (out / ".nojekyll").touch()
    print(f"built {len(pages)} pages from {src} into {out}", file=sys.stderr)
    for problem in rewriter.problems:
        print(f"WARNING: {problem}", file=sys.stderr)
    return rewriter.problems


def source_state(src: Path):
    return sorted((str(p), p.stat().st_mtime_ns) for p in src.rglob("*") if p.is_file())


def serve(src: Path, out: Path, host: str, port: int) -> None:
    build(src, out)
    state = {"src": source_state(src)}

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(out), **kw)

        def do_GET(self):
            if self.path.split("?")[0].endswith((".html", "/")):
                current = source_state(src)
                if current != state["src"]:
                    state["src"] = current
                    build(src, out)
            super().do_GET()

        def log_message(self, format, *args):
            pass

    with http.server.HTTPServer((host, port), Handler) as httpd:
        print(f"serving {src} at http://{host}:{port}/  (Ctrl-C to stop; pages rebuild when files change)", file=sys.stderr)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, default=DEFAULT_SRC, help="bundle directory (default: okf/)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="render the site into a directory")
    b.add_argument("--out", type=Path, default=REPO_DIR / "_site")
    b.add_argument("--strict", action="store_true", help="fail on broken links or anchors")
    s = sub.add_parser("serve", help="build into a temporary directory and serve it locally")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8000)
    opts = ap.parse_args(argv)

    src = opts.src.resolve()
    if opts.cmd == "build":
        problems = build(src, opts.out.resolve())
        return 1 if problems and opts.strict else 0
    with tempfile.TemporaryDirectory(prefix="okf-site-") as tmp:
        serve(src, Path(tmp), opts.host, opts.port)
    return 0


if __name__ == "__main__":
    sys.exit(main())
