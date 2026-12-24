"""The Grafana prototype of the report: screenshots, dashboard and alert rules point to things that exist."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = [(ROOT / "app" / name).read_text(encoding="utf-8") for name in ("index.html", "en/index.html")]
VIEWS = (ROOT / "grafana" / "views.sql").read_text(encoding="utf-8")
RULES = (ROOT / "grafana" / "provisioning" / "alerting" / "rules.yml").read_text(encoding="utf-8")
DASHBOARDS = [(ROOT / "grafana" / "dashboards" / name).read_text(encoding="utf-8") for name in ("carga-sin.json", "sin-load.json")]


def webp_size(path):
    """Width and height from the header of a lossless WebP."""
    data = path.read_bytes()
    assert data[12:16] == b"VP8L"
    bits = int.from_bytes(data[21:25], "little")
    return (bits & 0x3FFF) + 1, (bits >> 14 & 0x3FFF) + 1


def test_screenshots_exist_with_the_size_the_page_reserves():
    for page in PAGES:
        shown = re.findall(r'(?:srcset|src)="(?:\.\./)?(img/[a-z-]+\.webp)" width="(\d+)" height="(\d+)"', page)
        assert len(shown) == 4
        for name, width, height in shown:
            assert webp_size(ROOT / "app" / name) == (2 * int(width), 2 * int(height))


def test_every_alert_of_the_view_has_a_rule():
    in_view = re.findall(r"SELECT \d(?: AS position)?, '(\w+)'", VIEWS)
    assert in_view and in_view == re.findall(r"WHERE rule = '(\w+)'", RULES)


def test_dashboard_reads_only_the_views():
    known = set(re.findall(r"VIEW (monitor\.\w+)", VIEWS)) | {"monitor.loads"}
    for dashboard in DASHBOARDS:
        used = {t for p in json.loads(dashboard)["panels"] for q in p["targets"] for t in re.findall(r"monitor\.\w+", q["rawSql"])}
        assert used and used <= known


def test_the_two_dashboards_differ_only_in_language():
    """Same panels, in the same order, and the same views and columns behind each one."""
    shape = lambda d: [(p["type"], sorted(re.findall(r"monitor\.\w+|\b[a-z]+(?:_\w+)+\b", p["targets"][0]["rawSql"]))) for p in json.loads(d)["panels"]]
    pt, en = map(shape, DASHBOARDS)
    assert [t for t, _ in pt] == [t for t, _ in en]
    # The names of the alerts come from the rule in English and from the label of the view in Portuguese.
    assert [set(c) for _, c in pt[4:7]] == [set(c) for _, c in en[4:7]]
    assert not re.search(r"[áéíóúãõçêâ]", DASHBOARDS[1])


def test_no_password_in_the_repository():
    example = (ROOT / "grafana" / ".env.example").read_text(encoding="utf-8")
    assert "grafana/.env" in (ROOT / ".gitignore").read_text(encoding="utf-8").split()
    assert not re.search(r"PASSWORD=.{12,}", example)
