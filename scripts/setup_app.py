"""Install a fresh private copy of MediaWiki in sealed/app/ (SQLite, no server).

Run scripts/get_app.py first. Usage: python scripts/setup_app.py
Then start it: python scripts/setup_app.py serve   (http://127.0.0.1:4000)
"""
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "sealed" / "app"
WIKI, PHP, DATA = APP / "mediawiki", APP / "php" / "php.exe", APP / "data"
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


if __name__ == "__main__":
    if sys.argv[1:] == ["serve"]:
        php("-S", "127.0.0.1:4000", "-t", WIKI)
    else:
        install()
