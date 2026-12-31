#!/usr/bin/env python3
"""Build the homepage (Chinese + English) from src/nsuve/ into src/home/nsuve/ and the published copies.

  python3 scripts/build-home.py          write the pages
  python3 scripts/build-home.py --check  exit 1 when a written page is not what src/nsuve/ builds

Python standard library only. Words live in copy.json, structure in page.html, looks in style.css, behaviour in
app.js; src/shared/ holds the bar, the foot and the base styles this page has in common with the others. The Chinese headings use a subset of Noto Sans CJK SC Bold; head-chars.txt lists what it holds, and the build
stops when a heading needs a character it does not have (how to make the subset again: src/README.md).
"""
import argparse
import html
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "nsuve"
SHARED = ROOT / "src" / "shared"
A = "/home-assets/n27"
STORE = "https://apps.apple.com/app/id6831920036"
SIZE = {"phone": (760, 1651), "pad": (1720, 1290), "duo": (1240, 872)}

# name on the format wall, what the film's file is called while it is lit
FORMATS = [("RMVB", ".rmvb"), ("MKV", ".mkv"), ("MP4", ".mp4"), ("AV1", ".2160p.AV1.mkv"), ("HEVC", ".HEVC.10bit.mkv"),
           ("AVI", ".avi"), ("BDMV", "/BDMV"), ("ISO", ".iso"), ("WMV", ".wmv"), ("H.264", ".1080p.H264.mov"), ("FLV", ".flv"),
           ("VC-1", ".VC-1.m2ts"), ("VP9", ".vp9.webm"), ("DVD", "/VIDEO_TS"), ("TrueHD", ".TrueHD.7.1.mkv"),
           ("DTS-HD", ".DTS-HD.MA.mkv"), ("FLAC", ".FLAC.mkv"), ("HDR10+", ".HDR10+.mkv"), ("ASS", ".ass"), ("PGS", ".pgs.mkv")]
MARKS = [("SourceGlyph-smb.svg", "SMB", "SMB"), ("SourceGlyph-webdav.svg", "WebDAV", "WebDAV"), ("SourceGlyph-sftp.svg", "SFTP", "SFTP"),
         ("SourceGlyph-emby.svg", "Emby", "Emby"), ("SourceGlyph-jellyfin.svg", "Jellyfin", "Jellyfin"), ("SourceGlyph-plex.svg", "Plex", "Plex"),
         ("CloudMark-baidu-netdisk.webp", "百度网盘", None), ("CloudMark-guangya.webp", "光鸭云盘", None),
         ("CloudMark-onedrive.svg", "OneDrive", "OneDrive"), ("CloudMark-google-drive.webp", "Google Drive", "Google Drive"),
         ("CloudMark-dropbox.svg", "Dropbox", "Dropbox"), ("CloudMark-koofr.webp", "Koofr", "Koofr"),
         ("CloudMark-hidrive.webp", None, "HiDrive"), ("CloudMark-kdrive.svg", None, "kDrive")]
# file name, poster, Chinese title, English title, year
FILES = [("Charge.2022.2160p.HEVC.mkv", "charge", "Charge", "Charge", 2022),
         ("metropolis_1927_restored.avi", "metropolis", "大都会", "Metropolis", 1927),
         ("SpriteFright-final-v2.mov", "sprite-fright", "Sprite Fright", "Sprite Fright", 2021),
         ("cosmos.laundromat.1080p.mp4", "cosmos-laundromat", "Cosmos Laundromat", "Cosmos Laundromat", 2015),
         ("phantom-opera.1925.rmvb", "phantom", "歌剧魅影", "The Phantom of the Opera", 1925),
         ("wing_it (1).mkv", "wing-it", "Wing It!", "Wing It!", 2023),
         ("Svanen.DVDRip.avi", "swan", "天鹅", "The Swan", 1925),
         ("Caminandes.E03.mkv", "caminandes-3", "Caminandes: Llamigos", "Caminandes: Llamigos", 2016),
         ("the.sea.hawk.1924.wmv", "sea-hawk", "海鹰", "The Sea Hawk", 1924),
         ("COFFEE RUN 4K.webm", "coffee-run", "Coffee Run", "Coffee Run", 2020),
         ("nibelungen_part1.mpg", "nibelungen", "尼伯龙根", "Die Nibelungen", 1924),
         ("daily-dweebs-60fps.mp4", "daily-dweebs", "The Daily Dweebs", "The Daily Dweebs", 2017),
         ("sita.sings.the.blues.mkv", "sita", "Sita Sings the Blues", "Sita Sings the Blues", 2008),
         ("HERO_2018.mov", "hero", "Hero", "Hero", 2018),
         ("letter1929.flv", "letter", "信", "The Letter", 1929),
         ("gertie-1914.ts", "gertie", "恐龙葛蒂", "Gertie the Dinosaur", 1914)]
PLACES = [("opera", "星穹歌剧院", "Celestial Opera"), ("maple", "枫庭月夜", "Maple Moon"), ("space", "深空", "Deep Space"),
          ("salon", "私享影厅", "Private Cinema"), ("seaside", "海边剧场", "Seaside Theater"), ("voxel", "方块营地", "Block Camp"),
          ("horizon", "地平线巨幕", "Horizon Grand Screen"), ("velvet", "丝绒暗厅", "Velvet Room"), ("midnight", "午夜玩家", "Midnight Den")]
SKIES = [("月升", "Moonrise"), ("暮云", "Dusk Clouds"), ("薄暮", "Twilight"), ("云海落日", "Sunset Sea"), ("落日", "Setting Sun"),
         ("金色海平线", "Golden Horizon"), ("云隙晨光", "Sunbreak"), ("晴海", "Clear Sea"), ("天光", "Skylight"), ("雾中破晓", "Misty Dawn"), ("拂晓", "Daybreak")]
WALL = ("metropolis charge nightclub sprite-fright phantom coffee-run swan cosmos-laundromat clown nibelungen caminandes-2 scandal wing-it "
        "sea-hawk hero letter glass-half gertie sita caminandes-3 daily-dweebs charge nightclub metropolis coffee-run swan sprite-fright").split()
HEADINGS = ("h1 playH transH relayH srcH matchH lookH detH calH repH mac1H mac2H mac3H mac4H tvH v1H v2H v3H v4H worldH priceH faqH endH").split()


def esc(value):
    return html.escape(value, quote=True)


def fill(text, values):
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values[m.group(1)], text)


def device(kind, pictures, alt="", extra="", later=(), only=""):
    """A device frame. `later` pictures wait in data-src until the page asks for them."""
    w, h = SIZE[kind]
    first = f'<img class="on" src="{pictures}" width="{w}" height="{h}" alt="{esc(alt)}" {extra}decoding="async">'
    rest = "".join(f'<img data-src="{p}" width="{w}" height="{h}" alt="" decoding="async">' for p in later)
    return f'<div class="dev {kind}{only}"><div class="scr">{first}{rest}</div></div>'


def tab(group, i, name):
    on = i == 1
    return (f'<button type="button" role="tab" id="{group}-t{i}" aria-controls="{group}-p{i}" aria-selected="{str(on).lower()}"'
            f'{"" if on else " tabindex=-1"}><span>{esc(name)}</span></button>')


def fragments(t):
    zh = t["code"] == "zh"
    pic = lambda name: f"{A}/{t['code']}/{name}.webp"
    lazy = 'loading="lazy" '
    out = {}
    out["heroPad"] = device("pad", pic("pad-cover"), extra='fetchpriority="high" ', later=(pic("pad-layer"), pic("pad-std-page")))
    out["heroPhone"] = device("phone", pic("phone-cover"), later=(pic("phone-cosmos"), pic("phone-std-page")))
    out["heroDuo"] = device("duo", pic("duo-cover"), later=(pic("duo-layer"), pic("duo-std")))
    out["formats"] = "".join(f'<li data-ext="{esc(ext)}">{esc(t["bdmv"] if name == "BDMV" else name)}</li>' for name, ext in FORMATS)
    out["relayPhone"] = device("phone", pic("phone-relay"), t["relayAlt"], lazy)
    out["marks"] = "".join(f'<li><i{" class=full" if "guangya" in f else ""}><img src="{A}/marks/{f}" width="40" height="40" alt="" loading="lazy"></i>{z if zh else e}</li>'
                           for f, z, e in MARKS if (z if zh else e))
    out["srcPad"] = device("pad", pic("pad-sources"), t["srcAlt"], lazy, only=" wide") + device("phone", pic("phone-sources"), t["srcAlt"], lazy, only=" narrow")
    cards = []
    for i, (name, poster, z, e, year) in enumerate(FILES):
        kind = name.rsplit(".", 1)[1].upper()
        cards.append(f'<div class="fc" style="--i:{(i % 8) + (i // 8) * 3}"><div><span>{esc(name)}<b>{kind}</b></span>'
                     f'<img src="{A}/p-{poster}.webp" width="420" height="630" alt="" loading="lazy" decoding="async"></div><p>{esc(z if zh else e)}<small>{year}</small></p></div>')
    out["shelf"] = "".join(cards)
    out["lookPhones"] = "".join(
        f'<button type="button" aria-pressed="{str(i == 0).lower()}">{device("phone", pic("phone-" + shot), "", lazy)}<em>{esc(t["look" + str(i + 1)])}</em></button>'
        for i, shot in enumerate(("cover", "std-page", "std-layer", "deck")))
    out["detPad"] = device("pad", pic("pad-detail"), t["detAlt"], lazy, only=" wide") + device("phone", pic("phone-detail"), t["detAlt"], lazy, only=" narrow")
    out["calDuo"] = device("duo", pic("duo-month"), t["calAlt"], lazy, only=" wide") + device("phone", pic("phone-month"), t["calAlt"], lazy, only=" narrow")
    out["repPages"] = "".join(f'<img src="{pic("phone-report" + n)}" width="760" height="1651" alt="" loading="lazy" decoding="async">' for n in "123")
    out["macTabs"] = "".join(tab("mac", i, t[f"mac{i}"]) for i in (1, 2, 3, 4))
    window = lambda name: f'<img src="{pic("mac-" + name)}" width="2200" height="1375" alt="" loading="lazy" decoding="async">'
    ask = (f'<div class="ask"><q>{esc(t["ask"])}</q><div><img src="{A}/still-charge.webp" width="900" height="472" alt="" loading="lazy" decoding="async">'
           f'<p><span><b>Charge</b>{esc(t["askMeta"])}</span><i>{esc(t["askDone"])}</i></p></div></div>')
    faces = "".join(f'<img src="{A}/face-{i}.webp" width="240" height="240" alt="" loading="lazy" decoding="async">' for i in range(10))
    body = {1: f'<div class="win">{window("stage")}</div>', 2: f'<div class="win">{window("list")}</div>', 3: f'<div class="win">{window("agent")}{ask}</div>',
            4: f'<div class="win wide"><div class="faces">{faces}</div><p class="who"><img src="{A}/face-3.webp" width="56" height="56" alt="" loading="lazy">Ellie</p></div>'}
    out["macPanels"] = "\n  ".join(
        f'<div class="panel{" on" if i == 1 else ""}" role="tabpanel" id="mac-p{i}" aria-labelledby="mac-t{i}"><div class="txt"><h2>{t[f"mac{i}H"]}</h2><p class="sub">{esc(t[f"mac{i}P"])}</p></div>{body[i]}</div>'
        for i in (1, 2, 3, 4))
    clips = ("home", "library", "series", "report" if zh else "sources")
    out["tvMedia"] = "".join(f'<video id="tv-p{i}" class="{"on" if i == 1 else ""}" data-src="{A}/{t["code"]}/tv-{c}.mp4" poster="{A}/{t["code"]}/tv-{c}.webp" muted playsinline preload="none" aria-label="{esc(t["tvAlt"])}"></video>'
                             for i, c in enumerate(clips, 1))
    out["tvTabs"] = (f'<div class="tabs"><div class="tabs" role="tablist" aria-label="{esc(t["tvAlt"])}">' + "".join(tab("tv", i, t[f"tv{i}"]) for i in (1, 2, 3, 4)) + "</div>"
                     f'<button type="button" class="stop" aria-pressed="false" aria-label="{esc(t["pause"])}" data-st="{esc(t["pause"])}" data-go="{esc(t["resume"])}">'
                     '<svg viewBox="0 0 18 18" aria-hidden="true"><path class="st" d="M3 2h4v14H3zM11 2h4v14h-4z"/><path class="go" d="M4 1.6v14.8L16 9z"/></svg></button></div>')
    halls = (("warp", "50% 50%"), ("arc", "30% 50%"), ("hundred", "34% 50%"), ("three", "78% 50%"))
    out["visPanels"] = "\n  ".join(
        f'<div class="hall{" on" if i == 1 else ""}" role="tabpanel" id="vis-p{i}" aria-labelledby="vis-t{i}"><img src="{A}/{t["code"] + "/" if f == "three" else ""}v-{f}.webp" style="--at:{at}" width="2560" height="1440" alt="" loading="lazy" decoding="async"><div class="txt"><h2>{t[f"v{i}H"]}</h2><p class="sub">{esc(t[f"v{i}P"])}</p></div></div>'
        for i, (f, at) in enumerate(halls, 1))
    out["visTabs"] = "".join(tab("vis", i, t[f"v{i}"]) for i in (1, 2, 3, 4))
    out["places"] = "".join(f'<li><img src="{A}/vs-{f}.webp" width="720" height="480" alt="" loading="lazy" decoding="async"><span>{esc(z if zh else e)}</span></li>' for f, z, e in PLACES)
    out["skies"] = "".join(f'<li style="--i:{i}">{esc(z if zh else e)}</li>' for i, (z, e) in enumerate(SKIES))
    out["faq"] = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in t["faq"])
    out["wall"] = "".join(f'<img src="{A}/p-{p}.webp" width="420" height="630" alt="" loading="lazy" decoding="async">' for p in WALL)
    return out


def heading_characters(copy):
    text = re.sub(r"<[^>]+>", "", "".join(copy["zh"][k] for k in HEADINGS))
    return {c for c in text if ord(c) > 0x20}


def build():
    copy = json.loads((SRC / "copy.json").read_text(encoding="utf-8"))
    page = (SRC / "page.html").read_text(encoding="utf-8")
    missing = heading_characters(copy) - set((SRC / "head-chars.txt").read_text(encoding="utf-8"))
    if missing:
        raise SystemExit("The heading font has no " + "".join(sorted(missing)) + " (see src/README.md)")
    pages = {}
    for code, t in copy.items():
        style = re.sub(r"/\*.*?\*/\n?", "", (SHARED / "base.css").read_text(encoding="utf-8") + (SRC / "style.css").read_text(encoding="utf-8"), flags=re.S).strip()
        if code == "en":
            style = re.sub(r"@font-face\{font-family:NsuveHead.*?\}\n", "", style)
        values = {k: (v if "<wbr>" in v else esc(v)) for k, v in t.items() if isinstance(v, str)}
        values.update(fragments(t))
        values.update(A=A, store=STORE, style=style, script=(SRC / "app.js").read_text(encoding="utf-8").strip(),
                      otherCode="en" if code == "zh" else "zh-CN",
                      headFont="/home-assets/fonts/" + ("NotoSansSC-head.woff2" if code == "zh" else "Caprasimo-Regular.ttf"),
                      headFontType="font/woff2" if code == "zh" else "font/ttf")
        values.update(supportHref="/support.html" + t["q"], creditsHref="/credits.html" + t["q"], amp="&amp;", credit=f"    <p>{esc(t['art'])}</p>\n")
        values["footer"] = fill((SHARED / "footer.html").read_text(encoding="utf-8").strip(), values)
        text = fill(page, values)
        for name in (t["path"].strip("/") + "/index.html",):
            pages[ROOT / "src" / "home" / name] = text
            pages[ROOT / name] = text
    return pages


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check
    stale = []
    for path, text in build().items():
        if check:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            print(path.relative_to(ROOT), len(text.encode()) // 1024, "KB")
    if stale:
        sys.exit("Out of date, run scripts/build-home.py: " + ", ".join(stale))


if __name__ == "__main__":
    main()
