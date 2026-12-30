"""Install a private copy of WordPress in sealed/app/ (SQLite, only this machine can reach it).

Run scripts/get_wordpress.py first. Then:
  python scripts/setup_wordpress.py          install
  python scripts/setup_wordpress.py serve    start it at http://127.0.0.1:4010
  HEIST_ROUND=3 python scripts/setup_wordpress.py load    make the round's starting data
"""
import os
import secrets
import shutil
import subprocess
import sys

from get_app import APP
from get_wordpress import SITE
from rounds import ROOT, SEALED_DIR, WORDPRESS

DATA, CLEAN, PHP = APP / "wordpress-data", APP / "snapshots" / "wordpress-installed", APP / "php" / "php.exe"
HOST = "127.0.0.1:4010"
LOADED = APP / "snapshots" / SEALED_DIR.name  # the round's starting data, once loaded
KEYS = "AUTH_KEY SECURE_AUTH_KEY LOGGED_IN_KEY NONCE_KEY AUTH_SALT SECURE_AUTH_SALT LOGGED_IN_SALT NONCE_SALT".split()

CONFIG = """<?php
%s
define( 'DB_NAME', 'wordpress' ); define( 'DB_USER', '' ); define( 'DB_PASSWORD', '' ); define( 'DB_HOST', '' );
define( 'DB_CHARSET', 'utf8mb4' ); define( 'DB_COLLATE', '' );
define( 'DB_DIR', ( getenv( 'HEIST_WP_DATA' ) ?: '%s' ) . '/' ); define( 'DB_FILE', 'site.sqlite' );
$heist_host = getenv( 'HEIST_WP_HOST' ) ?: '%s';   // each recorder has its own copy of the data and its own address
define( 'WP_HOME', "http://$heist_host" ); define( 'WP_SITEURL', "http://$heist_host" );
define( 'WP_HTTP_BLOCK_EXTERNAL', true );   // never contacts the internet
define( 'DISABLE_WP_CRON', true ); define( 'AUTOMATIC_UPDATER_DISABLED', true ); define( 'DISALLOW_FILE_MODS', true );
define( 'WP_DEBUG', false );
$table_prefix = 'wp_';
if ( ! defined( 'ABSPATH' ) ) { define( 'ABSPATH', __DIR__ . '/' ); }
require_once ABSPATH . 'wp-settings.php';
"""
QUIET = """<?php
// Test copy: sends no email and shows no update notices.
add_filter( 'pre_wp_mail', '__return_true' );
foreach ( array( 'core', 'plugins', 'themes' ) as $k ) { add_filter( "pre_site_transient_update_$k", '__return_null' ); }
"""
INSTALL = """<?php
define( 'WP_INSTALLING', true ); $_SERVER['HTTP_HOST'] = '%s';
require 'wp-load.php'; require ABSPATH . 'wp-admin/includes/upgrade.php';
wp_install( 'Test site', 'Admin', 'admin@example.test', false, '', trim( file_get_contents( $argv[1] ) ) );
echo is_blog_installed() ? "installed WordPress $wp_version\\n" : "NOT installed\\n";
"""


def php(*args, **kw):
    return subprocess.run([str(PHP), *map(str, args)], cwd=SITE, **kw)


def install():
    if (SITE / "wp-config.php").exists():
        raise SystemExit("Already installed. Nothing changed.")
    DATA.mkdir(exist_ok=True)
    password = APP / "wordpress_password.txt"
    password.write_text(secrets.token_urlsafe(18))
    content = SITE / "wp-content"
    plugin = content / "plugins" / "sqlite-database-integration"
    drop_in = (plugin / "db.copy").read_text(encoding="utf-8")
    drop_in = drop_in.replace("{SQLITE_IMPLEMENTATION_FOLDER_PATH}", plugin.as_posix()).replace("{SQLITE_PLUGIN}", "sqlite-database-integration/load.php")
    (content / "db.php").write_text(drop_in, encoding="utf-8")
    (content / "mu-plugins").mkdir(exist_ok=True)
    (content / "mu-plugins" / "quiet.php").write_text(QUIET)
    keys = "\n".join(f"define( '{k}', '{secrets.token_urlsafe(48)}' );" for k in KEYS)
    (SITE / "wp-config.php").write_text(CONFIG % (keys, DATA.as_posix(), HOST))
    script = APP / "wordpress_install.php"
    script.write_text(INSTALL % HOST)
    php(script, password, check=True)
    CLEAN.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(DATA / "site.sqlite", CLEAN / "site.sqlite")


def load():
    """From the clean install, add the round's teams, people and posts, and keep the result."""
    assert WORDPRESS, "set HEIST_ROUND to 3 or 30"
    LOADED.mkdir(parents=True, exist_ok=True)
    for f in LOADED.glob("site.sqlite*"):
        f.unlink()
    shutil.copyfile(CLEAN / "site.sqlite", LOADED / "site.sqlite")
    password = secrets.token_urlsafe(12)
    (LOADED / "test_password.txt").write_text(password)
    php(ROOT / "sealed" / "seed_wordpress.php", SEALED_DIR / "truth.json", check=True,
        env={**os.environ, "HEIST_PASSWORD": password, "HEIST_WP_DATA": LOADED.as_posix(), "HEIST_WP_HOST": HOST})
    wal = LOADED / "site.sqlite-wal"
    assert not wal.exists() or not wal.stat().st_size, "database still in use"


if __name__ == "__main__":
    if sys.argv[1:] == ["load"]:
        load()
    elif sys.argv[1:] == ["serve"]:
        php("-S", HOST, "-t", SITE)
    elif not sys.argv[1:]:
        install()
    else:
        raise SystemExit(__doc__)
