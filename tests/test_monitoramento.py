"""The Grafana prototype of the report: screenshots, dashboard and alert rules point to things that exist."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = (ROOT / "app" / "index.html").read_text(encoding="utf-8")
VIEWS = (ROOT / "grafana" / "views.sql").read_text(encoding="utf-8")
RULES = (ROOT / "grafana" / "provisioning" / "alerting" / "rules.yml").read_text(encoding="utf-8")
DASHBOARD = (ROOT / "grafana" / "dashboards" / "carga-sin.json").read_text(encoding="utf-8")


def webp_size(path):
    """Width and height from the header of a lossless WebP."""
    data = path.read_bytes()
    assert data[12:16] == b"VP8L"
    bits = int.from_bytes(data[21:25], "little")
    return (bits & 0x3FFF) + 1, (bits >> 14 & 0x3FFF) + 1


def test_screenshots_exist_with_the_size_the_page_reserves():
    shown = re.findall(r'(?:srcset|src)="(img/painel-[a-z-]+\.webp)" width="(\d+)" height="(\d+)"', PAGE)
    assert len(shown) == 4
    for name, width, height in shown:
        assert webp_size(ROOT / "app" / name) == (2 * int(width), 2 * int(height))


def test_every_alert_of_the_view_has_a_rule():
    in_view = re.findall(r"SELECT \d(?: AS position)?, '(\w+)'", VIEWS)
    assert in_view and in_view == re.findall(r"WHERE rule = '(\w+)'", RULES)


def test_dashboard_reads_only_the_views():
    known = set(re.findall(r"VIEW (monitor\.\w+)", VIEWS)) | {"monitor.loads"}
    used = {t for p in json.loads(DASHBOARD)["panels"] for q in p["targets"] for t in re.findall(r"monitor\.\w+", q["rawSql"])}
    assert used and used <= known


def test_no_password_in_the_repository():
    example = (ROOT / "grafana" / ".env.example").read_text(encoding="utf-8")
    assert "grafana/.env" in (ROOT / ".gitignore").read_text(encoding="utf-8").split()
    assert not re.search(r"PASSWORD=.{12,}", example)
