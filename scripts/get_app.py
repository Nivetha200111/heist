"""Download the test app (MediaWiki) and a portable PHP into sealed/app/.

Nothing here is committed. Both files are checked against fixed SHA-256 sums:
the PHP sum is the one php.net publishes, and the MediaWiki sum was taken from a
file whose release signature I verified on 2026-12-30.

Usage: python scripts/get_app.py
"""
import hashlib
import tarfile
import urllib.request
import zipfile
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "sealed" / "app"
MEDIAWIKI = (
    "https://releases.wikimedia.org/mediawiki/1.47/mediawiki-1.47.2.tar.gz",
    "9fd4405e6bd85611dbf77c54863d5fe1c41980258a436ed1770b04c862ff8a87",
)
PHP = (
    "https://downloads.php.net/~windows/releases/php-8.3.38-nts-Win32-vs16-x64.zip",
    "609140c75d5a7af995ab350be3f5a0013940b9c36bfb5d7396ce11c94a50ca03",
)


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fetch(url, want):
    path = APP / "downloads" / url.rsplit("/", 1)[1]
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        print("downloading", path.name)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        part = path.with_name(path.name + ".part")
        with urllib.request.urlopen(req, timeout=60) as r, open(part, "wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
        part.rename(path)
    if sha256(path) != want:
        raise SystemExit(f"{path.name} does not match its checksum. Not unpacking it.")
    print("checksum ok:", path.name)
    return path


def wanted(name):
    """Skip parts the test doesn't use: add-ons, test suites and all but one skin."""
    p = name.split("/")
    if len(p) > 2 and p[1] in ("extensions", "tests", "docs"):
        return False
    return not (len(p) > 3 and p[1] == "skins" and p[2] != "Vector")


def main():
    php, wiki = fetch(*PHP), fetch(*MEDIAWIKI)
    if not (APP / "php" / "php.exe").exists():
        with zipfile.ZipFile(php) as z:
            z.extractall(APP / "php")
    if not (APP / "mediawiki" / "index.php").exists():
        with tarfile.open(wiki) as t:
            t.extractall(APP, members=(m for m in t if wanted(m.name)), filter="data")
        (APP / "mediawiki-1.47.2").rename(APP / "mediawiki")
    print("ready:", APP)


if __name__ == "__main__":
    main()
