import re, sys, pathlib

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")

# 1. the small kicker line above every heading comes off every page
kick = re.compile(r'^[ \t]*<p class="kicker"[^>]*>.*?</p>[ \t]*\n', re.M)
removed = 0
for f in sorted(list(root.glob("*.html")) + list(root.glob("ar/*.html"))):
    s = f.read_text(encoding="utf-8")
    s, n = kick.subn("", s)
    if n:
        f.write_text(s, encoding="utf-8")
        removed += n
print("kickers removed:", removed)

# 2. the homepage h1 becomes the sentence the about page already uses,
#    and the value line the hero carries now sits under it
hero = re.compile(
    r'(?P<ind>[ \t]*)<h1>\s*<span class="hero__brand"[^>]*>.*?</span>\s*'
    r'<span class="hero__line"(?P<attrs>[^>]*)>(?P<line>.*?)</span>\s*</h1>\n', re.S)
title = re.compile(r'<h1[^>]*data-i18n="about\.title"[^>]*>(?P<t>.*?)</h1>', re.S)
for rel in ("index.html", "ar/index.html"):
    page = root / rel
    about = root / rel.replace("index.html", "about.html")
    t = title.search(about.read_text(encoding="utf-8")).group("t").strip()
    s = page.read_text(encoding="utf-8")
    m = hero.search(s)
    assert m, rel
    ind = m.group("ind")
    new = (ind + '<h1 class="hero__title" data-i18n="hero.title">' + t + "</h1>\n"
           + ind + '<p class="hero__line"' + m.group("attrs") + ">"
           + m.group("line") + "</p>\n")
    page.write_text(s[:m.start()] + new + s[m.end():], encoding="utf-8")
    print("hero h1:", rel, "->", t)

# 3. one accent colour: orange stays, teal and mint come off the interface
css = root / "css" / "styles.css"
s = css.read_text(encoding="utf-8")
for old, new in [
    (".svc-card__num { font-family: var(--font-mono); font-size: 0.75rem; color: #2AA198; }",
     ".svc-card__num { font-family: var(--font-mono); font-size: 0.75rem; color: #64748B; }"),
    (".spot__card span { color: #20837A;", ".spot__card span { color: #64748B;"),
    ("  border-color: #1D8A8A;\n  box-shadow: 0 0 0 3px rgba(29, 138, 138, 0.22);",
     "  border-color: #0F172A;\n  box-shadow: 0 0 0 3px rgba(15, 23, 42, 0.16);"),
    ("    background: linear-gradient(180deg, var(--teal), var(--orange));",
     "    background: var(--orange);"),
]:
    assert old in s, old[:40]
    s = s.replace(old, new)
s += """
/* ---- preview: the reel changes, the hero heading as a sentence ---- */
.hero__copy h1.hero__title {
  margin: 0;
  font-family: var(--font-display);
  font-weight: 650;
  font-size: clamp(1.9rem, 3.1vw, 2.95rem);
  line-height: 1.12;
  letter-spacing: -0.025em;
  max-width: 20ch;
}
html[lang="ar"] .hero__copy h1.hero__title {
  font-family: "Alexandria", "IBM Plex Sans Arabic", sans-serif;
  letter-spacing: 0;
  line-height: 1.3;
  max-width: 24ch;
}
.hero__copy .hero__line {
  font-size: clamp(1.05rem, 1.45vw, 1.3rem);
  font-weight: 550;
  margin-top: 0.9rem;
  max-width: 22em;
}
html[lang="ar"] .hero__copy .hero__line { margin-top: 0.7rem; line-height: 1.65; }
@media (max-width: 700px) {
  .hero__copy h1.hero__title { font-size: 1.85rem; }
  html[lang="ar"] .hero__copy h1.hero__title { font-size: 1.95rem; }
  .hero__copy .hero__line { font-size: 1.05rem; margin-top: 0.55rem; }
}
"""
css.write_text(s, encoding="utf-8")
print("css patched")

# 3b. the About page's logo-story overlay carries the same accent
sv = root / "css" / "storyveil.css"
s = sv.read_text(encoding="utf-8")
s = s.replace("rgba(29, 138, 138, ", "rgba(15, 23, 42, ")
s = s.replace("#16736F", "#0F172A")
s = s.replace("background: #1D8A8A;", "background: #F07829;")
sv.write_text(s, encoding="utf-8")
print("storyveil patched")

# 4. the language dictionary keeps the same heading in both languages
i18n = root / "js" / "i18n.js"
s = i18n.read_text(encoding="utf-8")
vals = re.findall(r'"about\.title":\s*"((?:[^"\\]|\\.)*)"', s)
assert len(vals) >= 2, vals
state = {"i": 0}


def add_title(m):
    i = state["i"]
    state["i"] += 1
    if i >= 2:
        return m.group(0)
    return '"hero.title": "' + vals[i] + '",\n      ' + m.group(0)


s = re.sub(r'"hero\.brand": ', add_title, s)
i18n.write_text(s, encoding="utf-8")
print("i18n patched")

# 5. no custom domain: this copy is served from the preview host
cname = root / "CNAME"
if cname.exists():
    cname.unlink()
    print("CNAME removed")
