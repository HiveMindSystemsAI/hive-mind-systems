import json, pathlib, tempfile, sys
sys.path.insert(0,str(pathlib.Path(__file__).parent))
from card_linter import lint
def mk(root,name,work="does work",extra=""):
    d=pathlib.Path(root)/name; d.mkdir(parents=True)
    (d/"card.json").write_text(json.dumps({"card":"grove-memory-card","version":1,"updated":"2026-12-16","subject":{"name":name,"role":"r","work":work},"links":{"universal":"https://example.com"}}))
    (d/"README.md").write_text(f"# {name}\nPublic-safe. {extra}\n")
    (pathlib.Path(root)/"README.md").write_text(name)
with tempfile.TemporaryDirectory() as t:
    mk(t,"good"); assert lint(t)==[], lint(t)
with tempfile.TemporaryDirectory() as t:
    mk(t,"bad",extra="contact a"+"@gmail.com"); assert lint(t), "personal not caught"
with tempfile.TemporaryDirectory() as t:
    mk(t,"bad2",work="api_key=abcdef123456"); assert lint(t), "secret not caught"
with tempfile.TemporaryDirectory() as t:
    d=pathlib.Path(t)/"broken"; d.mkdir(); (d/"card.json").write_text("{}"); (d/"README.md").write_text("x")
    assert lint(t), "schema not caught"
print("TESTS PASS")
