from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import sys

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"

class Audit(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.duplicates = []
        self.local_refs = []
        self.views = set()
        self.nav_views = set()
        self.forms = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        element_id = attrs.get("id")
        if element_id:
            if element_id in self.ids:
                self.duplicates.append(element_id)
            self.ids.add(element_id)
        if element_id and element_id.startswith("view-"):
            self.views.add(element_id[5:])
        if "data-view" in attrs:
            self.nav_views.add(attrs["data-view"])
        if tag == "form":
            self.forms += 1
        for key in ("src", "href"):
            value = attrs.get(key, "")
            if not value or value.startswith(("#", "https://", "http://", "mailto:", "tel:", "data:", "javascript:")):
                continue
            path = unquote(urlsplit(value).path)
            if path:
                self.local_refs.append(path)

def main():
    if not INDEX.exists():
        raise SystemExit("index.html is missing")
    parser = Audit()
    parser.feed(INDEX.read_text(encoding="utf-8"))
    missing = []
    for ref in parser.local_refs:
        target = (ROOT / ref).resolve()
        if not target.is_relative_to(ROOT.resolve()) or not target.exists():
            missing.append(ref)
    errors = []
    if parser.duplicates:
        errors.append("Duplicate IDs: " + ", ".join(sorted(set(parser.duplicates))))
    if missing:
        errors.append("Missing local assets: " + ", ".join(sorted(set(missing))))
    expected = {"overview", "assets", "forms", "research", "county", "partners"}
    if not expected.issubset(parser.views):
        errors.append("Missing workspace views: " + ", ".join(sorted(expected - parser.views)))
    if not expected.issubset(parser.nav_views):
        errors.append("Missing navigation targets: " + ", ".join(sorted(expected - parser.nav_views)))
    if parser.forms != 0:
        errors.append("The demo wizard should generate its form dynamically; unexpected static forms found.")
    if errors:
        print("\n".join("FAIL: " + item for item in errors))
        raise SystemExit(1)
    print("FieldInsight frontend audit passed.")
    print(f"Unique IDs: {len(parser.ids)} | Views: {len(parser.views)} | Local references: {len(parser.local_refs)}")

if __name__ == "__main__":
    main()
