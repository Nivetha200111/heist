"""Download WordPress and its official SQLite add-on into sealed/app/wordpress.

Nothing here is committed. Both files are checked against fixed SHA-256 sums. The add-on's
sum is the one GitHub lists for its release. WordPress publishes only SHA-1: that matched on
2026-12-30, and all 4,080 files that are also in github.com/WordPress/WordPress at tag 7.2
were identical, so the SHA-256 of that file is fixed here.

Usage: python scripts/get_app.py (for PHP), then python scripts/get_wordpress.py
"""
import zipfile

from get_app import APP, fetch

WORDPRESS = ("https://wordpress.org/wordpress-7.2.zip", "1c2cc8b25bf47aedc0bf5efcdd3188280cadab326ef40f2f90f84940517889a7")
SQLITE = (
    "https://github.com/WordPress/sqlite-database-integration/releases/download/v3.2.1/plugin-sqlite-database-integration.zip",
    "945a66a5cab91a45c85941ed217e3b6780a00f3a64f513394f125dabaa4b1868",
)
SITE = APP / "wordpress"


def main():
    core, sqlite = fetch(*WORDPRESS), fetch(*SQLITE)
    if not (SITE / "index.php").exists():
        with zipfile.ZipFile(core) as z:  # Akismet is the one bundled add-on that isn't in the GitHub copy
            z.extractall(APP, [n for n in z.namelist() if "/plugins/akismet/" not in n])
    plugins = SITE / "wp-content" / "plugins"
    if not (plugins / "sqlite-database-integration").exists():
        with zipfile.ZipFile(sqlite) as z:
            z.extractall(plugins)
        (plugins / "plugin-sqlite-database-integration").rename(plugins / "sqlite-database-integration")
    print("ready:", SITE)


if __name__ == "__main__":
    main()
