import importlib.util
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location("build_anime", ROOT / "scripts" / "build-anime.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_skinshortcuts_auto_update_disabled(tmp_path):
    mod = _load()
    addons = tmp_path / "addons"
    (addons / "script.skinshortcuts").mkdir(parents=True)
    (addons / "script.skinshortcuts" / "addon.xml").write_text("<addon/>")
    userdata = tmp_path / "userdata"
    mod.write_addons_db(userdata, addons)
    rows = sqlite3.connect(userdata / "Database" / "Addons33.db").execute(
        "SELECT addonID, updateRule FROM update_rules").fetchall()
    assert ("script.skinshortcuts", 1) in rows


def test_fanimef_cgi_patched_for_python_314(tmp_path):
    mod = _load()
    f = tmp_path / "plugin.video.fanimef" / "resources" / "libs" / "common_addon.py"
    f.parent.mkdir(parents=True)
    f.write_text("import cgi\nimport re\nq = cgi.parse_qs(query)\n")
    mod.patch_py314_compat(tmp_path)
    out = f.read_text()
    assert "cgi" not in out and "_parse_qs(query)" in out
    mod.patch_py314_compat(tmp_path)  # idempotent
    assert f.read_text() == out


def _load_apply():
    spec = importlib.util.spec_from_file_location("apply_anime", ROOT / "scripts" / "apply-anime-bingie.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_genre_selector_patched_into_filter_rail_once(tmp_path):
    """Stock-shaped MyVideoNav.xml -> Search/Sort patch -> Genre patch; second run is a no-op."""
    stock = tmp_path / "addons" / "skin.bingie" / "1080i"
    stock.mkdir(parents=True)
    anchor = ('\t\t\t\t\t<usealttexture>Container.SortDirection(Ascending)</usealttexture>\n'
              '\t\t\t\t</control>\n')
    (stock / "MyVideoNav.xml").write_text("<window>\n<controls>\n\t\t\t\t<control type=\"button\" id=\"3\">\n" + anchor + "</controls>\n</window>\n")
    mod = _load_apply()
    assert mod.patch_category_search_sort_blade(tmp_path) is True
    assert mod.patch_category_genre_blade(tmp_path) is True
    text = (stock / "MyVideoNav.xml").read_text()
    assert text.index('id="8803"') < text.index('id="8804"')          # Genre sits after Sort by
    assert "action=catgenre" in text and "<label>Genre</label>" in text
    assert text.count('id="8804"') == 1
    assert mod.patch_category_genre_blade(tmp_path) is False            # idempotent
    import xml.etree.ElementTree as ET
    ET.fromstring(text)                                                 # still well-formed
