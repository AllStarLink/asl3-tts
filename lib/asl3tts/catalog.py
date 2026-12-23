#
# Copyright 2024-2026 AllStarLink Inc., Jason McCormick N8EI
#
# Distributed under the MIT License
# https://opensource.org/license/mit
#
"""Piper voice catalog and voice installation.

Voices can come from:
  * the official piper voice catalog (voices.json on Hugging Face), by key
    such as en_US-lessac-medium; downloads are checked against its MD5 sums;
  * a piperhub.org model page URL; the page's .onnx download link is used;
  * any http(s) URL of a .onnx (or .onnx.json) file, e.g. a Hugging Face
    community voice; the .onnx.json is fetched from the same place;
  * a local .onnx file with its .onnx.json beside it.
"""

import hashlib
import html.parser
import json
import os
import re
import shutil
import tempfile
import time
import urllib.parse
import urllib.request

# Voices from Debian packages are here, linked from voice_dir
PACKAGE_VOICE_DIR = os.environ.get("ASL3TTS_PACKAGE_VOICES", "/usr/lib/piper-tts/voices")
USER_AGENT = "asl3-tts (+https://github.com/AllStarLink/asl3-tts)"
CATALOG_MAX_AGE = 24 * 3600


class CatalogError(Exception):
    pass


def _open(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        return urllib.request.urlopen(req, timeout=timeout)
    except Exception as e:  # urllib raises several unrelated types
        raise CatalogError(f"download failed: {url}: {e}") from e


def fetch_text(url):
    with _open(url) as r:
        return r.read().decode("utf-8", errors="replace")


def download(url, dest, md5=None, progress=None):
    """Download url to dest atomically, optionally verifying an MD5 sum."""
    directory = os.path.dirname(dest) or "."
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".dl-", dir=directory)
    digest = hashlib.md5()
    try:
        with _open(url, timeout=120) as r, os.fdopen(fd, "wb") as out:
            total = int(r.headers.get("Content-Length") or 0)
            done = 0
            while True:
                block = r.read(1 << 20)
                if not block:
                    break
                out.write(block)
                digest.update(block)
                done += len(block)
                if progress:
                    progress(done, total)
        if md5 and digest.hexdigest() != md5:
            raise CatalogError(f"checksum mismatch for {url}")
        os.chmod(tmp, 0o644)
        os.replace(tmp, dest)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def load_catalog(cfg, refresh=False):
    """Return the official voices.json, cached under cache_dir for a day."""
    cache_dir = cfg.get("voice", "cache_dir")
    cache = os.path.join(cache_dir, "voices.json")
    fresh = os.path.exists(cache) and time.time() - os.path.getmtime(cache) < CATALOG_MAX_AGE
    if fresh and not refresh:
        with open(cache, encoding="utf-8") as f:
            return json.load(f)
    text = fetch_text(cfg.get("voice", "catalog_url"))
    data = json.loads(text)
    try:
        os.makedirs(cache_dir, exist_ok=True)
        with open(cache + ".tmp", "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(cache + ".tmp", cache)
    except OSError:
        pass  # not root: use the catalog without caching it
    return data


def find_in_catalog(catalog, key):
    if key in catalog:
        return catalog[key]
    for entry in catalog.values():
        if key in entry.get("aliases", []):
            return entry
    return None


class _LinkParser(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)


def onnx_url_from_page(page_url):
    """Find the .onnx download link on a web page such as a piperhub model page."""
    parser = _LinkParser()
    parser.feed(fetch_text(page_url))
    for href in parser.links:
        full = urllib.parse.urljoin(page_url, href)
        if urllib.parse.urlparse(full).path.endswith(".onnx"):
            return full
    raise CatalogError(f"no .onnx download link found on {page_url}")


def normalize_url(url):
    """Turn a Hugging Face 'blob' page URL into a direct download URL."""
    p = urllib.parse.urlparse(url)
    path = p.path
    if p.netloc.endswith("huggingface.co") and "/blob/" in path:
        path = path.replace("/blob/", "/resolve/", 1)
    if path.endswith(".onnx.json"):
        path = path[: -len(".json")]
    return urllib.parse.urlunparse(p._replace(path=path, query="", fragment=""))


VOICE_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.+-]*$")


def check_name(name):
    if not VOICE_NAME_RE.match(name):
        raise CatalogError(f"bad voice name: {name!r} (use letters, digits, '_', '-', '.')")
    return name


def is_packaged(model):
    """True if a voice in voice_dir belongs to a Debian package."""
    root = os.path.realpath(PACKAGE_VOICE_DIR)
    return os.path.dirname(os.path.realpath(model)) == root


def plan_install(cfg, source, name=None, catalog=None):
    """Work out where a voice comes from.

    Returns (name, [(url_or_path, dest, md5), ...], entry_or_None).
    """
    voice_dir = cfg.get("voice", "voice_dir")
    if source.startswith(("http://", "https://")):
        path = urllib.parse.urlparse(source).path
        if not path.endswith((".onnx", ".onnx.json")):
            source = onnx_url_from_page(source)
        url = normalize_url(source)
        base = os.path.basename(urllib.parse.urlparse(url).path)[: -len(".onnx")]
        name = check_name(name or base)
        dest = os.path.join(voice_dir, name + ".onnx")
        return name, [(url, dest, None), (url + ".json", dest + ".json", None)], None

    if os.path.isfile(source) or source.endswith((".onnx", ".onnx.json")):
        src = source[: -len(".json")] if source.endswith(".onnx.json") else source
        if not src.endswith(".onnx"):
            raise CatalogError(f"not a .onnx voice file: {source}")
        if not os.path.isfile(src) or not os.path.isfile(src + ".json"):
            raise CatalogError(f"need both {src} and {src}.json")
        base = os.path.basename(src)[: -len(".onnx")]
        name = check_name(name or base)
        dest = os.path.join(voice_dir, name + ".onnx")
        return name, [(src, dest, None), (src + ".json", dest + ".json", None)], None

    catalog = catalog if catalog is not None else load_catalog(cfg)
    entry = find_in_catalog(catalog, source)
    if entry is None:
        raise CatalogError(f"voice '{source}' not in the piper catalog; "
                           "try: asl-tts-voice list --remote")
    name = check_name(name or entry["key"])
    base_url = cfg.get("voice", "download_base").rstrip("/")
    files = []
    for rel, meta in entry["files"].items():
        if rel.endswith(".onnx"):
            dest = os.path.join(voice_dir, name + ".onnx")
        elif rel.endswith(".onnx.json"):
            dest = os.path.join(voice_dir, name + ".onnx.json")
        else:
            continue  # MODEL_CARD etc.
        files.append((f"{base_url}/{rel}", dest, meta.get("md5_digest")))
    return name, files, entry


def fetch(src, dest, md5=None, progress=None):
    if src.startswith(("http://", "https://")):
        download(src, dest, md5=md5, progress=progress)
    else:
        os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
        tmp = dest + ".tmp"
        shutil.copyfile(src, tmp)
        os.chmod(tmp, 0o644)
        os.replace(tmp, dest)


def installed_voices(voice_dir):
    """List (name, model_path) for voices in voice_dir."""
    out = []
    if not os.path.isdir(voice_dir):
        return out
    for fn in sorted(os.listdir(voice_dir)):
        if fn.endswith(".onnx"):
            path = os.path.join(voice_dir, fn)
            if os.path.exists(path + ".json"):
                out.append((fn[: -len(".onnx")], path))
    return out
