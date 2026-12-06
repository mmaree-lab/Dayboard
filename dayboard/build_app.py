"""Builds the app page and the installable web bundle (data/site/).

    python -m dayboard.build_app   ->  data/site/  (index.html, manifest, service worker, icons)

The page reads window.DAYBOARD_DATA, injected here. The bundle is static: publish it to any HTTPS host.
"""
import json
import shutil
import sys
from pathlib import Path

from . import store, app_export

TEMPLATE = Path("app/template.html")
PWA_DIR = Path("app/pwa")
DATA_OUT = Path("data")
SITE_DIR = DATA_OUT / "site"

HEAD_EXTRA = """<link rel="manifest" href="./manifest.webmanifest">
<link rel="icon" type="image/png" sizes="192x192" href="./icons/icon-192.png">
<link rel="apple-touch-icon" href="./icons/apple-touch-icon.png">
<meta name="theme-color" content="#0b6e4f">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="apple-mobile-web-app-title" content="Dayboard">"""

SW_REGISTER = """<script>
if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost")) {
  navigator.serviceWorker.register("./sw.js");
}
</script>"""


def render_html(template_html: str, data: dict) -> str:
    if template_html.count("<body>") != 1 or template_html.count("</head>") != 1:
        raise RuntimeError("template must contain one <head>...</head> and one <body>")
    payload = json.dumps(data, ensure_ascii=False)
    html = template_html.replace("</head>", HEAD_EXTRA + "\n</head>", 1)
    html = html.replace("<body>", "<body>\n<script>window.DAYBOARD_DATA = " + payload + ";</script>", 1)
    html = html.replace("</body>", SW_REGISTER + "\n</body>", 1)
    return html


def write_site(html: str, site_dir: Path = SITE_DIR) -> Path:
    if site_dir.exists():
        shutil.rmtree(site_dir)
    (site_dir / "icons").mkdir(parents=True)
    (site_dir / "index.html").write_text(html, encoding="utf-8")
    shutil.copy(PWA_DIR / "manifest.webmanifest", site_dir / "manifest.webmanifest")
    shutil.copy(PWA_DIR / "sw.js", site_dir / "sw.js")
    for icon in (PWA_DIR / "icons").glob("*.png"):
        shutil.copy(icon, site_dir / "icons" / icon.name)
    return site_dir


def build(db="data/dayboard.db", status_path="data/status.json", site_dir: Path = SITE_DIR) -> Path:
    con = store.connect(db)
    status = json.loads(Path(status_path).read_text(encoding="utf-8")) if Path(status_path).exists() else {}
    data = app_export.build(con, status)
    html = render_html(TEMPLATE.read_text(encoding="utf-8"), data)
    DATA_OUT.mkdir(parents=True, exist_ok=True)
    (DATA_OUT / "app-data.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    (DATA_OUT / "dayboard-app.html").write_text(html, encoding="utf-8")  # single-file copy for the preview
    return write_site(html, site_dir)


if __name__ == "__main__":
    print(f"wrote {build()}")
    sys.exit(0)
