#!/usr/bin/env python3
"""Build the support, guide, credits and privacy pages (Chinese + English) from src/pages/ into src/home/ and the published copies.

  python3 scripts/build-pages.py          write the pages
  python3 scripts/build-pages.py --check  exit 1 when a written page is not what src/pages/ builds

Python standard library only. src/pages/<page>.<language>.html holds one page's words: a first line of JSON (title,
desc), then its HTML. src/pages/style.css and src/shared/ give it its look, bar and foot. Privacy is one page in both
languages; it shows the one the address, ?lang or the saved choice names.
"""
import argparse
import html
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "pages"
SHARED = ROOT / "src" / "shared"
N27 = "/home-assets/n27"
STORE = "https://apps.apple.com/app/id6831920036"
# page: its still (home-assets/n27/sub-<name>.webp, and -s for the small copy) and which part of it stays in view
ART = {"guides": ("wing-it", "60% 40%"), "guide-build-your-library": ("sprite-fright", "50% 30%"), "guide-connect-sources": ("coffee-run", "70% 60%"),
       "guide-organize-and-deduplicate": ("caminandes", "50% 45%"), "guide-watch-and-resume": ("charge", "50% 30%"), "guide-make-a-collection": ("sita", "50% 40%"),
       "guide-every-screen": ("warp", "50% 70%"), "guide-connect-ai-tools": ("hero", "60% 30%"), "guide-backup-and-move": ("nibelungen", "50% 20%"),
       "support": ("dweebs", "50% 60%"), "credits": ("metropolis", "50% 40%"), "privacy": ("desert", "60% 60%")}
WORDS = {
    "zh": {"home": "首页", "guides": "攻略", "support": "支持", "privacy": "隐私", "nav": "主要", "get": "下载", "skip": "跳到正文", "other": "English", "label": "EN",
           "homeHref": "/nsuve/", "guidesHref": "/guides/", "supportHref": "/support.html?lang=zh", "privacyHref": "/privacy.html?lang=zh#zh-hans", "creditsHref": "/credits.html?lang=zh"},
    "en": {"home": "Home", "guides": "Guides", "support": "Support", "privacy": "Privacy", "nav": "Main", "get": "Download", "skip": "Skip to content", "other": "中文", "label": "中",
           "homeHref": "/nsuve/en/", "guidesHref": "/guides/en/", "supportHref": "/en/support.html?lang=en", "privacyHref": "/privacy.html?lang=en#english", "creditsHref": "/en/credits.html?lang=en"}}
LANGUAGE = """(function(){var K='nsurator-site-lang',q=new URLSearchParams(location.search),want=q.get('lang');
if(want!=='zh'&&want!=='en'){want=null;try{var s=localStorage.getItem(K);if(s==='zh'||s==='en')want=s}catch(e){}}else{try{localStorage.setItem(K,want)}catch(e){}}
document.documentElement.dataset.lang="%s";
if(want&&want!=="%s")location.replace("%s"+location.search+location.hash);})();"""
PRIVACY_LANGUAGE = """(function(){var K='nsurator-site-lang',q=new URLSearchParams(location.search),want=q.get('lang'),e=document.documentElement;
if(want!=='zh'&&want!=='en'){want=null;try{var s=localStorage.getItem(K);if(s==='zh'||s==='en')want=s}catch(x){}}else{try{localStorage.setItem(K,want)}catch(x){}}
function at(){var h=location.hash;var l=/^#(english$|en-)/.test(h)?'en':/^#zh-/.test(h)?'zh':want||'zh';e.dataset.lang=l;e.lang=l==='en'?'en':'zh-CN'}
at();window.addEventListener('hashchange',function(){at();var t=document.getElementById(location.hash.slice(1));if(t)t.scrollIntoView()});})();"""
CONTENTS = """(function(){var l=[].slice.call(document.querySelectorAll('.toc a'));if(!l.length||!('IntersectionObserver' in window))return;
var m={};l.forEach(function(a){m[a.getAttribute('href').slice(1)]=a});var cur=null;
var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){if(cur)cur.removeAttribute('aria-current');cur=m[e.target.id];if(cur){cur.setAttribute('aria-current','true');
var o=cur.closest('ol');if(o.scrollWidth>o.clientWidth)o.scrollTo({left:cur.parentNode.offsetLeft-o.clientWidth/2+cur.offsetWidth/2})}}})},{rootMargin:'-20% 0px -70% 0px'});
l.forEach(function(a){var s=document.getElementById(a.getAttribute('href').slice(1));if(s)io.observe(s)});})();"""
ROUTER = """(function(){var DOCS=["support","terms","oss"],L="%s";
function route(scroll){var q=new URLSearchParams(location.search),h=location.hash.slice(1),d=q.get('doc');
 if(h==='privacy'||(d==='privacy'&&DOCS.indexOf(h)<0)){location.replace('/privacy.html'+location.search+(L==='en'?'#english':'#zh-hans'));return}
 if(h==='guide'||(d==='guide'&&DOCS.indexOf(h)<0)){location.replace("%s");return}
 var doc=DOCS.indexOf(h)>=0?h:(DOCS.indexOf(d)>=0?d:'support');
 [].forEach.call(document.querySelectorAll('[data-doc]'),function(e){e.hidden=e.getAttribute('data-doc')!==doc});
 [].forEach.call(document.querySelectorAll('[data-go]'),function(a){if(a.getAttribute('data-go')===doc)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')});
 var box=document.getElementById(doc);document.title=box.getAttribute('data-title');
 if(scroll!==false){var t=/^s\\d+$/.test(h)?document.getElementById(doc+'-'+h):(DOCS.indexOf(h)>=0&&h!=='support'?box:null);if(t)t.scrollIntoView();else if(scroll==='top')window.scrollTo(0,0)}}
document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('[data-go]');if(!a||e.metaKey||e.ctrlKey||e.shiftKey)return;e.preventDefault();
 var q=new URLSearchParams(location.search),g=a.getAttribute('data-go');q.set('doc',g);history.pushState(null,'','?'+q.toString()+'#'+g);route('top')});
window.addEventListener('popstate',function(){route()});window.addEventListener('hashchange',function(){route()});route();})();"""


def esc(value):
    return html.escape(value, quote=True)


def address(slug, lang):
    """The page's file below the site's root."""
    if slug == "guides" or slug.startswith("guide-"):
        return "guides/" + ("en/" if lang == "en" else "") + ("index" if slug == "guides" else slug[6:]) + ".html"
    return ("en/" if lang == "en" and slug != "privacy" else "") + slug + ".html"


def url(slug, lang):
    return "/" + re.sub(r"index\.html$", "", address(slug, lang))


def picture(slug, first):
    name, at = ART[slug]
    return (f'<img class="art" src="{N27}/sub-{name}.webp" srcset="{N27}/sub-{name}-s.webp 960w, {N27}/sub-{name}.webp 1920w" sizes="100vw" '
            f'style="--at:{at}" alt="" decoding="async"{" fetchpriority=high" if first else " loading=lazy"}>')


def dress(body, slug):
    """Add what every page of its kind has: the still behind each head, the still on each guide's card."""
    seen = []

    def head(match):
        seen.append(1)
        return match.group(0) + "\n  " + picture(slug, len(seen) == 1)

    def card(match):
        name, at = ART["guide-" + match.group(2)]
        return (f'{match.group(1)} class="gc"><img src="{N27}/sub-{name}-s.webp" style="object-position:{at}" width="960" height="540" alt="" loading="lazy" decoding="async">')

    def compare(match):
        names = re.findall(r"<th>(.*?)</th>", match.group(0))
        return re.sub(r"<tr>(<td>.*?)</tr>", lambda row: "<tr>" + "".join(
            f'<td data-th="{esc(name)}">{cell}</td>' for name, cell in zip(names, re.findall(r"<td>(.*?)</td>", row.group(1)))) + "</tr>", match.group(0))

    body = re.sub(r'<div class="ph">', head, body)
    body = re.sub(r'<div class="tbl cmp">.*?</table>', compare, body, flags=re.S)
    return re.sub(r'(<a href="/guides/(?:en/)?([a-z-]+)\.html")>(?=<(?:b|em)>)', card, body)


def sections(slug, lang, meta, body, words, heads):
    """One page's document."""
    here, there = url(slug, lang), url(slug, "en" if lang == "zh" else "zh")
    both = slug == "privacy"
    style = (SHARED / "base.css").read_text(encoding="utf-8") + (SRC / "style.css").read_text(encoding="utf-8")
    style = re.sub(r"/\*.*?\*/\n?", "", style, flags=re.S).strip()
    if lang == "en" and not both:
        style = re.sub(r"@font-face\{font-family:NsuveHead.*?\}\n", "", style)
    if both:
        script, hreflang = PRIVACY_LANGUAGE, ""
    else:
        other = "en" if lang == "zh" else "zh"
        script = LANGUAGE % (lang, lang, there)
        zh, en = url(slug, "zh"), url(slug, "en")
        hreflang = "".join(f'<link rel="alternate" hreflang="{code}" href="https://nsurator.com{to}">\n' for code, to in (("zh-Hans", zh), ("en", en), ("x-default", zh)))

    def bar(code, only=""):
        w = WORDS[code]
        current = "guides" if slug.startswith("guide") else slug
        links = "".join(f'<a href="{esc(w[k + "Href"])}"{" aria-current=page" if k == current else ""}>{w[k]}</a>' for k in ("home", "guides", "support", "privacy"))
        switch = ("#english" if code == "zh" else "#zh-hans") if both else url(slug, "en" if code == "zh" else "zh") + "?lang=" + ("en" if code == "zh" else "zh")
        to = "en" if code == "zh" else "zh-CN"
        return (f'<header class="nav{only}"><div class="bar"><a class="logo" href="{w["homeHref"]}" aria-label="Nsuve"><img src="/home-assets/brand/nsuve-cream.svg" width="97" height="30" alt=""></a>'
                f'<nav aria-label="{w["nav"]}">{links}</nav><a class="lang" href="{switch}" hreflang="{to}" lang="{to}" aria-label="{w["other"]}">{w["label"]}</a>'
                f'<a class="get" href="{STORE}">{w["get"]}</a></div></header>')

    def foot(code, only=""):
        values = {**heads[code], **WORDS[code], "amp": "&amp;", "credit": ""}
        text = re.sub(r"\{\{(\w+)\}\}", lambda m: values[m.group(1)], (SHARED / "footer.html").read_text(encoding="utf-8").strip())
        return text.replace("<footer>", f'<footer class="{only.strip()}">') if only else text

    scripts = (f"<script>{ROUTER % (lang, words['guidesHref'])}</script>" if slug == "support" else "") + (f"<script>{CONTENTS}</script>" if 'class="toc"' in body else "")
    name, _ = ART[slug]
    return f"""<!doctype html>
<html lang="{'en' if lang == 'en' else 'zh-CN'}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<script>{script}</script>
<title>{esc(meta['title'])}</title>
<meta name="description" content="{esc(meta['desc'])}">
<link rel="canonical" href="https://nsurator.com{here}">
{hreflang}<meta property="og:type" content="website">
<meta property="og:site_name" content="Nsurator">
<meta property="og:title" content="{esc(meta['title'])}">
<meta property="og:description" content="{esc(meta['desc'])}">
<meta property="og:url" content="https://nsurator.com{here}">
<meta property="og:image" content="https://nsurator.com{N27}/{lang}/og.jpg">
<meta name="theme-color" content="#14100E">
<link rel="icon" type="image/png" href="/home-assets/AppIcon-1024.png">
<link rel="apple-touch-icon" href="/home-assets/AppIcon-1024.png">
<style>
{style}
</style>
</head>
<body>
<a class="skip" href="#main">{words['skip']}</a>
{bar("zh", " only-zh") + bar("en", " only-en") if both else bar(lang)}
{dress(body, slug)}
{foot("zh", " only-zh") + foot("en", " only-en") if both else foot(lang)}
{scripts}
</body>
</html>
"""


def build():
    copy = json.loads((ROOT / "src" / "nsuve" / "copy.json").read_text(encoding="utf-8"))
    heads = {code: {k: esc(t[k]) for k in ("fSupport", "fGuides", "fPrivacy", "fTerms", "fOss", "fCredits", "tmdb")} for code, t in copy.items()}
    have, missing, pages = set((ROOT / "src" / "nsuve" / "head-chars.txt").read_text(encoding="utf-8")), set(), {}
    for source in sorted(SRC.glob("*.html")):
        slug, lang = source.stem.rsplit(".", 1)
        first, body = source.read_text(encoding="utf-8").split("\n", 1)
        if lang == "zh":
            missing |= {c for title in re.findall(r'<h1 class="t">(.*?)</h1>', body) for c in title if c not in have and c > " "}
        text = sections(slug, lang, json.loads(first), body.strip(), WORDS[lang], heads)
        for base in (ROOT / "src" / "home", ROOT):
            pages[base / address(slug, lang)] = text
    if missing:
        raise SystemExit("The heading font has no " + "".join(sorted(missing)) + " (see src/README.md)")
    return pages


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check
    pages, stale = build(), []
    for path, text in pages.items():
        if not check:
            path.write_text(text, encoding="utf-8")
        elif not path.exists() or path.read_text(encoding="utf-8") != text:
            stale.append(str(path.relative_to(ROOT)))
    if stale:
        sys.exit("Out of date, run scripts/build-pages.py: " + ", ".join(stale))
    print(len(pages) // 2, "pages")


if __name__ == "__main__":
    main()
