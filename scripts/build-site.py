#!/usr/bin/env python3
"""Extract the two bundled pages once, then build editable HTML with local assets.

Python standard library only. Never reads or writes CNAME. Since 2026-11-09 privacy.html is generated with the
other pages into src/home/ and published from there.
"""

import argparse
import base64
import gzip
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urljoin, urlsplit


ROOT = Path(__file__).resolve().parent.parent
BUNDLED_PAGES = ("index.html", "support.html")
# 2026-11-09: every page is now a static page generated from the design source into src/home/ (see src/README.md):
# the homepage, support (+ terms, open source), credits, privacy and the guides, in Chinese and English.
# The extracted DC export (src/support.html, src/credits.html) is gone, so no page is bundled any more.
PAGES = ()
# 2026-11-09: the homepage lives at /nsuve/ (zh) and /nsuve/en/ (en); / and /en/ are small redirect pages to them.
HOME_PAGES = ("nsuve/index.html", "nsuve/en/index.html", "index.html", "en/index.html",
              "support.html", "en/support.html", "credits.html", "en/credits.html", "privacy.html",
              "guides/index.html", "guides/en/index.html")
UUID = re.compile(r"\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b")
# Source/attribution links may contain their own /assets/ paths. Only collect
# root-relative local URLs, including those inside CSS and DC expressions.
ASSET_URL = re.compile(r"(?<![A-Za-z0-9_./:-])/assets/([A-Za-z0-9._-]+)")
EXTENSIONS = {
    "application/javascript": ".js",
    "text/javascript": ".js",
    "text/css": ".css",
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
    "image/svg+xml": ".svg",
    "font/woff2": ".woff2",
    "font/woff": ".woff",
}
MANIFEST = ROOT / "src" / "asset-manifest.json"
BOOT_START = "<!-- Local resource map: keep before the DC runtime. -->"
BOOT_END = "<!-- End local resource map. -->"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def json_text(value):
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


class BundleParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.active = None
        self.parts = {}

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            kind = dict(attrs).get("type", "")
            if kind.startswith("__bundler/"):
                if kind in self.parts:
                    raise ValueError("Duplicate bundle section: " + kind)
                self.active = kind
                self.parts[kind] = []

    def handle_endtag(self, tag):
        if tag == "script":
            self.active = None

    def handle_data(self, data):
        if self.active:
            self.parts[self.active].append(data)

    def section(self, kind):
        key = "__bundler/" + kind
        if key not in self.parts:
            raise ValueError("Missing bundle section: " + key)
        return json.loads("".join(self.parts[key]))


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts = []
        self.imports = []
        self.asset_refs = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script":
            self.scripts.append(attrs)
        if tag == "x-import":
            self.imports.append(attrs)
        for value in attrs.values():
            if value:
                self.asset_refs.update(ASSET_URL.findall(value))


def extract_bundles():
    """One-time import. Refuse to overwrite editable sources."""
    targets = [ROOT / "src" / name for name in BUNDLED_PAGES] + [MANIFEST]
    existing = [str(path.relative_to(ROOT)) for path in targets if path.exists()]
    if existing:
        raise ValueError("Extraction would overwrite editable sources: " + ", ".join(existing))

    sources = {}
    assets = {}
    metadata = {"schema_version": 1, "asset_url_prefix": "/assets/", "pages": {}, "assets": {}}
    for name in BUNDLED_PAGES:
        raw = (ROOT / name).read_bytes()
        parser = BundleParser()
        parser.feed(raw.decode("utf-8"))
        template = parser.section("template")
        manifest = parser.section("manifest")
        externals = parser.section("ext_resources")
        page_order = parser.section("page_order")
        if not isinstance(template, str) or not isinstance(manifest, dict):
            raise ValueError(name + ": unsupported bundle structure")
        if page_order:
            raise ValueError(name + ": nested bundled pages require a separate extraction strategy")

        resource_map = {}
        uuid_to_asset = {}
        for uid, entry in manifest.items():
            if not UUID.fullmatch(uid):
                raise ValueError(name + ": invalid asset UUID " + uid)
            mime = entry["mime"].split(";", 1)[0].strip().lower()
            if mime not in EXTENSIONS:
                raise ValueError(name + ": unsupported asset MIME " + mime)
            content = base64.b64decode(entry["data"], validate=True)
            if entry.get("compressed"):
                content = gzip.decompress(content)
            digest = sha256(content)
            filename = digest + EXTENSIONS[mime]
            # A hash names the original decoded bytes, without rewriting vendor code.
            if filename in assets and assets[filename] != content:
                raise ValueError("Asset hash collision: " + filename)
            assets[filename] = content
            asset = metadata["assets"].setdefault(filename, {
                "sha256": digest, "bytes": len(content), "mime_types": [], "origins": [],
            })
            if mime not in asset["mime_types"]:
                asset["mime_types"].append(mime)
            asset["origins"].append({"page": name, "uuid": uid})
            resource_map[uid] = "/assets/" + filename
            uuid_to_asset[uid] = filename

        unknown = set(UUID.findall(template)) - set(manifest)
        if unknown:
            raise ValueError(name + ": template references missing UUIDs: " + ", ".join(sorted(unknown)))
        # Current assets have no nested bundle UUID dependencies. Do not silently
        # preserve broken references if a future export changes that assumption.
        for uid, filename in uuid_to_asset.items():
            mime = manifest[uid]["mime"]
            if "javascript" in mime or mime.startswith("text/") or "svg" in mime:
                found = set(UUID.findall(assets[filename].decode("utf-8"))) & set(manifest)
                if found:
                    raise ValueError(name + ": nested UUID dependencies in " + uid)

        external_map = {}
        for external in externals:
            uid = external["uuid"]
            if uid not in resource_map:
                raise ValueError(name + ": missing external resource " + uid)
            external_map[external["id"]] = resource_map[uid]
        resource_map.update(external_map)
        normalized = UUID.sub(lambda match: resource_map[match.group()], template)
        first_script = re.search(r"<script\b", normalized, re.IGNORECASE)
        if not first_script:
            raise ValueError(name + ": missing DC runtime script")
        bootstrap = (
            BOOT_START + "\n<script data-local-resources>\nwindow.__resources = "
            + json.dumps(resource_map, ensure_ascii=False, indent=2, sort_keys=True).replace("<", "\\u003c")
            + ";\n</script>\n" + BOOT_END + "\n"
        )
        normalized = normalized[:first_script.start()] + bootstrap + normalized[first_script.start():]
        sources[name] = normalized
        metadata["pages"][name] = {
            "original_bundle_bytes": len(raw),
            "original_bundle_sha256": sha256(raw),
            "original_template_bytes": len(template.encode("utf-8")),
            "original_template_sha256": sha256(template.encode("utf-8")),
            "initial_source_sha256": sha256(normalized.encode("utf-8")),
            "uuid_to_asset": uuid_to_asset,
            "external_resources": external_map,
        }

    # Validate the entire import before creating any source files.
    for filename, content in assets.items():
        target = ROOT / "assets" / filename
        if target.exists() and target.read_bytes() != content:
            raise ValueError("Existing asset differs: " + str(target))
    (ROOT / "src").mkdir(parents=True, exist_ok=True)
    (ROOT / "assets").mkdir(parents=True, exist_ok=True)
    for filename, content in sorted(assets.items()):
        (ROOT / "assets" / filename).write_bytes(content)
    for name, content in sources.items():
        (ROOT / "src" / name).write_text(content, encoding="utf-8")
    MANIFEST.write_text(json_text(metadata), encoding="utf-8")


def validate_sources():
    metadata = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if metadata.get("schema_version") != 1:
        raise ValueError("Unsupported asset manifest version")
    generated_assets = {}
    generated_sources = {}
    motion_path = ROOT / "src" / "motion.js"
    motion_url = None
    if motion_path.is_file():
        motion = motion_path.read_bytes()
        motion_name = sha256(motion) + ".js"
        motion_url = "/assets/" + motion_name
        generated_assets[motion_name] = motion
        generated_sources[motion_name] = "src/motion.js"
    pages = {}
    needed = set()
    for name in PAGES:
        content = (ROOT / "src" / name).read_bytes()
        source = content.decode("utf-8")
        if "__SITE_MOTION__" in source:
            if motion_url is None:
                raise ValueError(name + ": __SITE_MOTION__ requires src/motion.js")
            for quote in ('"', "'"):
                source = source.replace("src=" + quote + "__SITE_MOTION__" + quote,
                                        "src=" + quote + motion_url + quote)
            if "__SITE_MOTION__" in source:
                raise ValueError(name + ": use the motion placeholder as src=\"__SITE_MOTION__\"")
            content = source.encode("utf-8")
        if "__bundler/" in source or "DecompressionStream" in source:
            raise ValueError(name + ": source still contains the outer bundle loader")
        parser = PageParser()
        parser.feed(source)
        if parser.imports:
            raise ValueError(name + ": x-import was not present in this export; bundle its dependencies explicitly")
        # The independent motion helper may precede the map, but the original
        # DC/React scripts must see it before they execute.
        runtime_scripts = [attrs for attrs in parser.scripts if not (motion_url and attrs.get("src") == motion_url)]
        if not runtime_scripts or "data-local-resources" not in runtime_scripts[0]:
            raise ValueError(name + ": local resource map must run before the DC runtime")
        for attrs in parser.scripts:
            src = attrs.get("src", "")
            if src and not src.startswith("/assets/"):
                raise ValueError(name + ": external script dependency: " + src)
        references = set(ASSET_URL.findall(source))
        for external_url, local_url in metadata["pages"][name]["external_resources"].items():
            if json.dumps(external_url) + ": " + json.dumps(local_url) not in source:
                raise ValueError(name + ": missing local runtime mapping for " + external_url)
        if set(UUID.findall(source)) - set(metadata["pages"][name]["uuid_to_asset"]):
            raise ValueError(name + ": unknown bundle UUID in source")
        for match in UUID.finditer(source):
            # UUID keys retained in the bootstrap are intentional; the body must
            # use deployable asset URLs rather than bundle-only references.
            if match.start() > source.find(BOOT_END):
                raise ValueError(name + ": unresolved bundle UUID in page content")
        needed.update(references)
        pages[name] = content

    assets = {}
    for filename in sorted(needed):
        if filename in generated_assets:
            assets[filename] = generated_assets[filename]
            continue
        path = ROOT / "assets" / filename
        if filename not in metadata["assets"]:
            raise ValueError("Asset not in source manifest: " + filename)
        content = path.read_bytes()
        expected = metadata["assets"][filename]
        if sha256(content) != expected["sha256"] or len(content) != expected["bytes"]:
            raise ValueError("Asset integrity check failed: " + filename)
        if not filename.startswith(expected["sha256"] + "."):
            raise ValueError("Asset filename must match its content hash: " + filename)
        assets[filename] = content

    original_bytes = sum(metadata["pages"][name]["original_bundle_bytes"] for name in PAGES)
    page_bytes = sum(len(data) for data in pages.values())
    asset_bytes = sum(len(data) for data in assets.values())
    original_asset_count = sum(len(metadata["pages"][name]["uuid_to_asset"]) for name in PAGES)
    per_page_assets = {
        name: set(ASSET_URL.findall(data.decode("utf-8"))) for name, data in pages.items()
    }
    repeated_asset_bytes = sum(sum(len(assets[n]) for n in refs) for refs in per_page_assets.values())
    report = {
        "original_bundles_bytes": original_bytes,
        "html_bytes": page_bytes,
        "unique_asset_bytes": asset_bytes,
        "output_bytes_excluding_report": page_bytes + asset_bytes,
        "raw_bytes_saved": original_bytes - page_bytes - asset_bytes,
        "raw_size_reduction_percent": round(100 * (original_bytes - page_bytes - asset_bytes) / original_bytes, 2) if original_bytes else 0,
        "original_asset_entries": original_asset_count,
        "unique_asset_files": len(assets),
        "generated_assets": {
            filename: {"source": generated_sources[filename], "sha256": sha256(data), "bytes": len(data)}
            for filename, data in assets.items() if filename in generated_sources
        },
        "shared_asset_bytes_saved_across_pages": repeated_asset_bytes - asset_bytes,
        "gzip_estimate_bytes": sum(len(gzip.compress(data, mtime=0)) for data in list(pages.values()) + list(assets.values())),
        "gzip_estimate_note": "Estimate only; the build does not produce precompressed files or configure the server.",
        "pages": {
            name: {
                "html_bytes": len(data),
                "assets": sorted(per_page_assets[name]),
                "standalone_bytes": len(data) + sum(len(assets[n]) for n in per_page_assets[name]),
                "sha256": sha256(data),
            }
            for name, data in pages.items()
        },
        "preserved_runtime": "Original DC runtime and vendor assets; no outer gzip/base64 loader.",
        "omitted_by_design": ["privacy.html", "CNAME", "server configuration"],
    }
    return pages, assets, report


def guide_sources():
    """Publish the self-contained guide center, including its attribution files."""
    source = ROOT / "src" / "guides"
    files = {}
    for path in sorted(source.rglob("*")):
        if path.is_symlink():
            raise ValueError("Guide sources must not be symlinks: " + str(path))
        if not path.is_file():
            continue
        if path.suffix not in {".html", ".css", ".js", ".png", ".woff2", ".json"}:
            raise ValueError("Unexpected guide file: " + str(path))
        files["guides/" + path.relative_to(source).as_posix()] = path.read_bytes()
    if "guides/index.html" not in files:
        raise ValueError("Missing guide center index")

    class Links(HTMLParser):
        def __init__(self):
            super().__init__()
            self.refs, self.ids = [], set()

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            self.refs.extend(attrs[key] for key in ("href", "src") if attrs.get(key))
            if attrs.get("id"):
                self.ids.add(attrs["id"])

    parsed = {}
    for name, data in files.items():
        if name.endswith(".html"):
            page = Links()
            page.feed(data.decode("utf-8"))
            parsed[name] = page
    for name, page in parsed.items():
        for ref in page.refs:
            url = urlsplit(urljoin("https://build.invalid/" + name, ref))
            if url.netloc != "build.invalid":
                continue
            target = unquote(url.path).lstrip("/")
            if not target or target.endswith("/"):
                target += "index.html"
            if target not in files and target not in (*PAGES, *HOME_PAGES, "privacy.html"):
                raise ValueError(name + ": missing local link " + ref)
            if url.fragment and target in parsed and unquote(url.fragment) not in parsed[target].ids:
                raise ValueError(name + ": missing anchor " + ref)
    for name, data in files.items():
        if name.endswith(".css"):
            for ref in re.findall(r"url\(['\"]?([^'\")]+)", data.decode("utf-8")):
                target = unquote(urlsplit(urljoin("https://build.invalid/" + name, ref)).path).lstrip("/")
                if target not in files:
                    raise ValueError(name + ": missing CSS asset " + ref)
    return files


def home_sources():
    """Publish the homepage: src/home/nsuve/index.html (zh), nsuve/en/index.html, the / and /en/ redirects and home-assets/**."""
    source = ROOT / "src" / "home"
    files = {}
    for path in sorted(source.rglob("*")):
        if path.is_symlink():
            raise ValueError("Home sources must not be symlinks: " + str(path))
        if not path.is_file():
            continue
        if path.suffix not in {".html", ".jpg", ".png", ".webp", ".svg", ".ttf", ".woff2", ".txt", ".mp4"}:
            raise ValueError("Unexpected home file: " + str(path))
        files[path.relative_to(source).as_posix()] = path.read_bytes()
    for name in HOME_PAGES:
        if name not in files:
            raise ValueError("Missing home page: src/home/" + name)

    class Refs(HTMLParser):
        def __init__(self):
            super().__init__()
            self.refs, self.scripts = [], []

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            self.refs.extend(attrs[key] for key in ("href", "src") if attrs.get(key))
            if tag == "script" and attrs.get("src"):
                self.scripts.append(attrs["src"])

    for name in HOME_PAGES:
        text = files[name].decode("utf-8")
        page = Refs()
        page.feed(text)
        if page.scripts:
            raise ValueError(name + ": the homepage must not load external scripts: " + ", ".join(page.scripts))
        refs = page.refs + re.findall(r"url\(['\"]?([^'\")]+)", text)
        for ref in refs:
            url = urlsplit(urljoin("https://build.invalid/" + name, ref))
            if url.netloc != "build.invalid":
                continue
            target = unquote(url.path).lstrip("/")
            if not target or target.endswith("/"):
                target += "index.html"
            if target in files or target in (*PAGES, "privacy.html"):
                continue
            if target.startswith("guides/") and (ROOT / "src" / target).is_file():
                continue
            raise ValueError(name + ": missing local link " + ref)
    return files


def build(out, pages, assets, report, guides, home):
    out = out.resolve()
    protected = [ROOT / "src", ROOT / "assets", ROOT / "scripts", ROOT / "guides"]
    if out == ROOT or any(out == path or path in out.parents or out in path.parents for path in protected):
        raise ValueError("Output must be a separate build directory, not the repository root or source directories")
    out.mkdir(parents=True, exist_ok=True)
    (out / "assets").mkdir(exist_ok=True)
    for name, data in pages.items():
        (out / name).write_bytes(data)
    for filename, data in assets.items():
        (out / "assets" / filename).write_bytes(data)
    for name, data in guides.items():
        destination = out / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
    for name, data in home.items():
        destination = out / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
    (out / "build-report.json").write_text(json_text(report), encoding="utf-8")
    # No directory removal, no glob copy from the repository root, and no access
    # to the independently maintained privacy page or domain/server settings.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract-bundles", action="store_true", help="One-time import of root index/support bundles; refuses to overwrite src")
    parser.add_argument("--out", type=Path, help="Output directory for HTML, assets and build-report.json")
    parser.add_argument("--check", action="store_true", help="Validate editable sources and asset integrity without writing build output")
    args = parser.parse_args()
    if not args.out and not args.check:
        parser.error("Specify --out DIRECTORY or --check")
    try:
        if args.extract_bundles:
            extract_bundles()
        pages, assets, report = validate_sources()
        # 2026-11-09: the guides are generated into src/home/guides/ with the other pages; the old src/guides/ is gone
        guides = guide_sources() if (ROOT / "src" / "guides").is_dir() else {}
        report["guides"] = {
            "pages": sorted(name for name in guides if name.endswith(".html")),
            "files": len(guides),
            "bytes": sum(len(data) for data in guides.values()),
            "sha256": {name: sha256(data) for name, data in guides.items()},
        }
        report["output_bytes_excluding_report"] += report["guides"]["bytes"]
        home = home_sources()
        report["home"] = {
            "pages": list(HOME_PAGES),
            "files": len(home),
            "bytes": sum(len(data) for data in home.values()),
            "sha256": {name: sha256(data) for name, data in home.items() if name.endswith(".html")},
        }
        report["output_bytes_excluding_report"] += report["home"]["bytes"]
        if args.out:
            build(args.out, pages, assets, report, guides, home)
        print(json_text({key: value for key, value in report.items() if key not in ("pages", "guides", "home")}), end="")
        print("Guides: " + str(report["guides"]["files"]) + " files; local links verified")
        print("Home: " + str(report["home"]["files"]) + " files (zh + en); local links verified")
        if args.out:
            print("Built: " + str(args.out.resolve()))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print("Build failed: " + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
