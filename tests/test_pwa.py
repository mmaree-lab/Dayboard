import json
from pathlib import Path
from dayboard import build_app


def test_html_gets_install_tags_and_service_worker():
    html = build_app.render_html("<html><head><title>x</title></head><body></body></html>", {"fuel": []})
    assert 'rel="manifest"' in html and 'apple-touch-icon' in html
    assert 'apple-mobile-web-app-capable' in html
    assert 'navigator.serviceWorker.register("./sw.js")' in html
    assert "window.DAYBOARD_DATA" in html


def test_bundle_has_manifest_worker_and_icons(tmp_path):
    html = build_app.render_html("<html><head></head><body></body></html>", {})
    site = build_app.write_site(html, tmp_path / "site")
    m = json.loads((site / "manifest.webmanifest").read_text(encoding="utf-8"))
    assert m["display"] == "standalone" and m["start_url"] == "./"
    for icon in m["icons"]:
        assert (site / icon["src"]).exists(), icon["src"]
    assert (site / "sw.js").exists() and (site / "index.html").exists()


def test_manifest_icons_are_declared_at_required_sizes():
    m = json.loads(Path("app/pwa/manifest.webmanifest").read_text(encoding="utf-8"))
    sizes = {i["sizes"] for i in m["icons"]}
    assert {"192x192", "512x512"} <= sizes
