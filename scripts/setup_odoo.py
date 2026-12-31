"""Set up a private Odoo 20 for the expense demo: no admin rights, no Windows service.

Odoo's own installer is only unpacked, never run. Everything lives in sealed/app/,
which git ignores, and only this machine can reach it. Delete these to remove it all:
sealed/app/odoo, postgres, odoo-db, odoo-data and 7zip, and the heist-odoo link in Temp.

Usage: python scripts/setup_odoo.py get       download, check and unpack
       python scripts/setup_odoo.py install   create the database (a few minutes)
       python scripts/setup_odoo.py company   build the made-up company, from scratch each time
       python scripts/setup_odoo.py serve     run it on http://127.0.0.1:4020 until stopped
       python scripts/setup_odoo.py stop      stop the database, if serve was closed abruptly
"""
import os
import secrets
import subprocess
import sys
import tempfile
import time
import zipfile
from contextlib import contextmanager
from pathlib import Path

import get_app

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "sealed" / "app"
# The Odoo and 7-Zip files were checked on 2026-12-31 (see ODOO-DEMO.md). These sums pin those copies.
ODOO = ("https://nightly.odoo.com/20.0/nightly/windows/odoo_setup_20.0.20261230.exe", "7e9ac232c7999875a7efaa865e83045fe0168b6844ffeff8f0ff4c3041f23e82")
POSTGRES = ("https://get.enterprisedb.com/postgresql/postgresql-16.14-1-windows-x64-binaries.zip", "98af1417ba6a8dc30543e560e5407833a3b9e7cc7ed20e73b2006f3aa2f04663")
SEVENZIP = "https://github.com/ip7z/7zip/releases/download/26.07/"
SEVENZR = (SEVENZIP + "7zr.exe", "62eaefc9b69b9e9946438f552ba465521988c10611ed5e703e6bbb15747f2beb")
SEVENZ = (SEVENZIP + "7z2607-x64.exe", "8e060d5a418d7f546bfe731676c8eccf7955f529f17b15a33bf4059200c37e49")
PG, DATA, HOME = APP / "postgres" / "bin", APP / "odoo-db", APP / "odoo"
DB, CLEAN, PORT, DB_PORT = "heist", "heist_clean", 4020, 4021
CONF = APP / "odoo.conf"
QUIET = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}


def run(*cmd, **kw):
    return subprocess.run([str(c) for c in cmd], check=True, **QUIET, **kw)


def get():
    zr, z, odoo, pg = (get_app.fetch(*f) for f in (SEVENZR, SEVENZ, ODOO, POSTGRES))
    if not (APP / "7zip" / "7z.exe").exists():
        run(zr, "x", "-y", f"-o{APP / '7zip'}", z, stdout=subprocess.DEVNULL)
    if not (PG / "postgres.exe").exists():
        with zipfile.ZipFile(pg) as f:  # only the server: no pgAdmin, docs or symbols
            for m in f.infolist():
                part = m.filename.split("/")
                if len(part) > 2 and part[1] in ("bin", "lib", "share") and not m.is_dir():
                    to = APP / "postgres" / Path(*part[1:])
                    to.parent.mkdir(parents=True, exist_ok=True)
                    to.write_bytes(f.read(m))
    if not (HOME / "server" / "odoo-bin").exists():
        # Country packs, web shop and till add-ons aren't used by the demo.
        skip = [f"-x!server\\odoo\\addons\\{p}" for p in ("l10n_*", "website*", "pos_*", "point_of_sale", "test_*", "theme_*")]
        run(APP / "7zip" / "7z.exe", "x", "-y", f"-o{HOME}", odoo, "server", "python", *skip, stdout=subprocess.DEVNULL)
    print("ready:", HOME)


def short(path=HOME):
    """Windows can't load DLLs from very long paths, so run Odoo through a short link to the same folder."""
    link = Path(tempfile.gettempdir()) / "heist-odoo"
    if not (link / "server" / "odoo-bin").exists():
        if os.path.lexists(link):
            os.rmdir(link)  # an old link: this removes the link only, never what it points to
        run("cmd", "/c", "mklink", "/J", link, path, stdout=subprocess.DEVNULL)
    return link


def secret(name):
    path = APP / name
    if not path.exists():
        path.write_text(secrets.token_urlsafe(18), encoding="utf-8")
    return path.read_text(encoding="utf-8").strip()


def pg_env():
    return {**os.environ, "PGPASSWORD": secret("odoo_db_password.txt")}


def psql(sql):
    run(PG / "psql.exe", "-h", "127.0.0.1", "-p", DB_PORT, "-U", "odoo", "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-qc", sql, env=pg_env())


@contextmanager
def database():
    """Start the private database, and stop it again if this is what started it."""
    if not (DATA / "PG_VERSION").exists():
        pw = APP / "odoo_db_password.txt"
        secret(pw.name)
        run(PG / "initdb.exe", "-D", DATA, "-U", "odoo", "-A", "scram-sha-256", f"--pwfile={pw}", "-E", "UTF8", "--locale=C", stdout=subprocess.DEVNULL)
    up = subprocess.run([PG / "pg_isready.exe", "-h", "127.0.0.1", "-p", str(DB_PORT)], capture_output=True, **QUIET).returncode == 0
    if not up:
        opts = f"-p {DB_PORT} -c listen_addresses=127.0.0.1 -c shared_buffers=64MB -c max_connections=30"
        run(PG / "pg_ctl.exe", "-D", DATA, "-l", APP / "odoo-db.log", "-o", opts, "-w", "start",
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        yield
    finally:
        if not up:
            run(PG / "pg_ctl.exe", "-D", DATA, "-m", "fast", "-w", "stop", stdout=subprocess.DEVNULL)


def odoo(*args, **kw):
    """No timed jobs and no mail server, so it never contacts Odoo or emails anyone."""
    CONF.write_text(f"""[options]
http_interface = 127.0.0.1
http_port = {PORT}
db_host = 127.0.0.1
db_port = {DB_PORT}
db_user = odoo
db_password = {secret("odoo_db_password.txt")}
db_name = {DB}
dbfilter = ^{DB}$
list_db = False
admin_passwd = {secret("odoo_master_password.txt")}
data_dir = {APP / "odoo-data"}
max_cron_threads = 0
smtp_server = 127.0.0.1
smtp_port = 9
log_level = warn
""", encoding="utf-8")
    home = short()
    cmd = [home / "python" / "python.exe", home / "server" / "odoo-bin", *args, "-c", CONF]
    return [str(c) for c in cmd], {"cwd": home / "server", "stdout": open(APP / "odoo.log", "a", encoding="utf-8"), "stderr": subprocess.STDOUT, **QUIET, **kw}


def install():
    with database():
        t = time.time()
        for db in (DB, CLEAN):
            psql(f'DROP DATABASE IF EXISTS "{db}"')
        cmd, kw = odoo("server", "-d", DB, "-i", "hr_expense", "--without-demo=True", "--stop-after-init")
        subprocess.run(cmd, check=True, **kw)
        psql(f'ALTER DATABASE "{DB}" RENAME TO "{CLEAN}"')
        print(f"installed in {time.time() - t:.0f}s")


def company():
    with database():
        psql(f'DROP DATABASE IF EXISTS "{DB}"')
        psql(f'CREATE DATABASE "{DB}" TEMPLATE "{CLEAN}"')
        cmd, kw = odoo("shell", "-d", DB, "--no-http")
        code = (ROOT / "sealed" / "seed_odoo.py").read_text(encoding="utf-8")
        subprocess.run(cmd, check=True, input=code, text=True, encoding="utf-8", env={**os.environ, "HEIST_PW": secret("odoo_test_password.txt")}, **kw)


def serve():
    with database():
        cmd, kw = odoo("server", "-d", DB)
        p = subprocess.Popen(cmd, **kw)
        try:
            p.wait()
        finally:
            p.terminate()


def stop():
    run(PG / "pg_ctl.exe", "-D", DATA, "-m", "fast", "-w", "stop")


if __name__ == "__main__":
    step = {"get": get, "install": install, "company": company, "serve": serve, "stop": stop}.get((sys.argv[1:] or [""])[0])
    if not step:
        raise SystemExit(__doc__)
    step()
