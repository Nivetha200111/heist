"""Install a fresh private copy of MediaWiki in sealed/app/ (SQLite, no server).

Run scripts/get_app.py first. Then:
  python scripts/setup_app.py          install
  python scripts/setup_app.py load     load the test's rules, accounts and pages
  python scripts/setup_app.py serve    start it at http://127.0.0.1:4000
"""
import os
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

from rounds import SEALED_DIR

SEALED = Path(__file__).resolve().parent.parent / "sealed"
APP = SEALED / "app"
WIKI, PHP, DATA = APP / "mediawiki", APP / "php" / "php.exe", APP / "data"
SNAPSHOTS = APP / "snapshots"
URL = "http://127.0.0.1:4000"
EXTENSIONS = "curl fileinfo gd intl mbstring openssl pdo_sqlite sqlite3".split()


def php(*args, **kw):
    return subprocess.run([str(PHP), *map(str, args)], cwd=WIKI, **kw)


def write_ini():
    lines = [f'extension_dir = "{(APP / "php" / "ext").as_posix()}"']
    lines += [f"extension = {e}" for e in EXTENSIONS]
    lines += ["zend_extension = opcache", "opcache.enable = 1", "memory_limit = 512M", "date.timezone = UTC"]
    (APP / "php" / "php.ini").write_text("\n".join(lines) + "\n")


def install():
    if (WIKI / "LocalSettings.php").exists():
        raise SystemExit("Already installed. Nothing changed.")
    write_ini()
    if DATA.exists():  # left over from an install that never finished
        shutil.rmtree(DATA)
    DATA.mkdir()
    password = APP / "admin_password.txt"
    password.write_text(secrets.token_urlsafe(18))
    php("maintenance/run.php", "install", "--server", URL, "--scriptpath", "",
        "--dbtype", "sqlite", "--dbpath", DATA, "--dbname", "wiki", "--skins", "Vector",
        "--passfile", password, "Testpedia", "Admin", check=True)
    with open(WIKI / "LocalSettings.php", "a") as f:  # our settings live outside MediaWiki
        f.write("\nif ( is_file( __DIR__ . '/../settings.php' ) ) {\n\trequire __DIR__ . '/../settings.php';\n}\n")
    copy_data(DATA, SNAPSHOTS / "installed")


def copy_data(src, dst):
    """Copy the wiki's databases. Only safe while nothing is using them."""
    for wal in src.glob("*-wal"):
        assert wal.stat().st_size == 0, f"{wal.name} is still in use"
    dst.mkdir(parents=True, exist_ok=True)
    for f in [*dst.glob("*.sqlite-wal"), *dst.glob("*.sqlite-shm")]:
        f.unlink()  # left by an interrupted run; it must not be applied to the fresh copy
    for f in src.glob("*.sqlite"):
        shutil.copyfile(f, dst / f.name)


def load():
    """Start from the clean install, add the sealed settings and data, and save a snapshot."""
    copy_data(SNAPSHOTS / "installed", DATA)
    shutil.copyfile(SEALED / "settings.php", APP / "settings.php")
    shutil.copyfile(SEALED_DIR / "truth.json", APP / "truth.json")  # the round being recorded
    password = secrets.token_urlsafe(18)
    (APP / "test_password.txt").write_text(password)
    php("maintenance/run.php", "./../../seed.php", check=True, env={**os.environ, "HEIST_PASSWORD": password})
    copy_data(DATA, SNAPSHOTS / "test")


if __name__ == "__main__":
    if sys.argv[1:] == ["serve"]:
        php("-S", "127.0.0.1:4000", "-t", WIKI)
    elif sys.argv[1:] == ["load"]:
        load()
    elif not sys.argv[1:]:
        install()
    else:
        raise SystemExit(__doc__)
