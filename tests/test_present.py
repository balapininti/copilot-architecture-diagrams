"""The ``present`` command: presentation.html, the estate as slides."""
from __future__ import annotations

import re
import shutil

from archdiag.cli import main
from archdiag.render.deck import deck_html, fit_svg
from conftest import ESTATE


def _estate(tmp_path):
    w = tmp_path / "estate"
    shutil.copytree(str(ESTATE), str(w))
    return w


def _deck(w):
    return (w / "architecture-diagrams" / "presentation.html").read_text(encoding="utf-8")


def test_present_writes_one_self_contained_file(tmp_path, capsys):
    w = _estate(tmp_path)
    rc = main(["present", "--workspace", str(w), "--flow", "CLMD100", "--title", "Claims <estate>"])
    out = capsys.readouterr().out
    assert rc == 0 and "Traceback" not in out
    html = _deck(w)
    assert html.startswith("<!DOCTYPE html>")
    assert "<title>Claims &lt;estate&gt;</title>" in html
    # nothing is fetched: no link, script source, import or URL apart from the SVG namespace
    assert "http://" not in html.replace("http://www.w3.org", "") and "https://" not in html
    assert "<link" not in html and "src=" not in html and "@import" not in html
    sections = len(re.findall(r"<section\b", html))
    assert "Slides: %d " % sections in out
    # landscape, six applications, one flow, repo link map: each the scan's own picture
    assert len(re.findall(r"<svg\b", html)) == 9
    for name in ("Landscape", "Flow CLMD100", "Repo link map", "Application claims-batch"):
        assert name in out
    assert "Open questions listed: " in out


def test_present_pictures_are_the_ones_draw_makes(tmp_path):
    w = _estate(tmp_path)
    assert main(["present", "--workspace", str(w), "--app", "claims-batch"]) == 0
    assert main(["draw", "--workspace", str(w), "--level", "application", "--scope", "claims-batch"]) == 0
    drawn = (w / "architecture-diagrams" / "application-claims-batch-a.svg").read_text(encoding="utf-8")
    body = drawn[drawn.index(">") + 1:]
    html = _deck(w)
    assert body in html
    assert len(re.findall(r"<svg\b", html)) == 3  # landscape, the one application, repo link map


def test_present_says_which_applications_have_no_slide(tmp_path, capsys):
    w = _estate(tmp_path)
    assert main(["present", "--workspace", str(w), "--max-apps", "2"]) == 0
    out = capsys.readouterr().out
    assert "Applications without a slide: " in out
    left = out.split("Applications without a slide: ")[1].splitlines()[0].split(", ")
    assert len(left) == 4
    html = _deck(w)
    assert "Applications without a slide" in html and all(name in html for name in left)


def test_present_unknown_flow_or_app_exits_2_with_choices(tmp_path, capsys):
    w = _estate(tmp_path)
    assert main(["present", "--workspace", str(w), "--flow", "CLMD10"]) == 2
    assert "Did you mean: CLMD100" in capsys.readouterr().out
    assert main(["present", "--workspace", str(w), "--app", "claims-batc"]) == 2
    assert "claims-batch" in capsys.readouterr().out
    assert not (w / "architecture-diagrams" / "presentation.html").exists()


def test_fit_svg_only_changes_the_root_tag():
    svg = '<svg xmlns="http://www.w3.org/2000/svg" width="300" height="200" viewBox="0 0 300 200"><rect width="10" height="5"/></svg>'
    fitted = fit_svg(svg)
    assert fitted.endswith('<rect width="10" height="5"/></svg>')
    root = fitted[:fitted.index(">") + 1]
    assert 'width="300"' not in root and 'viewBox="0 0 300 200"' in root
    no_box = fit_svg('<svg width="300" height="200"><g/></svg>')
    assert 'viewBox="0 0 300 200"' in no_box


def test_deck_escapes_text_and_keeps_notes():
    html = deck_html("T", [{"kind": "rows", "title": "<b>x</b>", "rows": [
        {"tag": "A", "title": "a & b", "text": "<script>"}], "notes": ["n <1>"]}])
    assert "<b>x</b>" not in html and "&lt;b&gt;x&lt;/b&gt;" in html
    assert "a &amp; b" in html and "&lt;script&gt;" in html
    assert "<aside>n &lt;1&gt;</aside>" in html
