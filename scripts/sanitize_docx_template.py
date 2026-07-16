#!/usr/bin/env python3
"""Remove content, links, custom data, and identifying metadata from DOCX templates."""
from __future__ import annotations

import argparse
import re
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
DC = "http://purl.org/dc/elements/1.1/"
EP = "http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"


def clear_children(xml: bytes, body_only: bool = False) -> bytes:
    root = ET.fromstring(xml)
    parent = root.find(f"{{{W}}}body") if body_only else root
    if parent is not None:
        for child in list(parent):
            if not (body_only and child.tag == f"{{{W}}}sectPr"):
                parent.remove(child)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def clean_relationships(xml: bytes) -> bytes:
    root = ET.fromstring(xml)
    for rel in list(root):
        kind = rel.attrib.get("Type", "").lower()
        target = rel.attrib.get("Target", "").lower()
        if any(token in kind for token in ("hyperlink", "customxml", "comments")) or target.startswith(("mailto:", "http:", "https:")):
            root.remove(rel)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def blank_fields(xml: bytes, fields: tuple[str, ...]) -> bytes:
    root = ET.fromstring(xml)
    for field in fields:
        node = root.find(field)
        if node is not None:
            node.text = ""
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def sanitize(path: Path):
    with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as tmp:
        temp_path = Path(tmp.name)
    with zipfile.ZipFile(path) as source, zipfile.ZipFile(temp_path, "w", zipfile.ZIP_DEFLATED) as target:
        for info in source.infolist():
            name = info.filename
            if name.startswith(("customXml/", "word/comments")):
                continue
            data = source.read(name)
            if name == "word/document.xml":
                data = clear_children(data, body_only=True)
            elif re.fullmatch(r"word/(?:header|footer)\d+\.xml", name):
                data = clear_children(data)
            elif name.endswith(".rels"):
                data = clean_relationships(data)
            elif name == "docProps/core.xml":
                data = blank_fields(data, (f"{{{DC}}}creator", f"{{{R}}}lastModifiedBy", f"{{{DC}}}title", f"{{{DC}}}subject", f"{{{R}}}keywords", f"{{{DC}}}description"))
            elif name == "docProps/app.xml":
                data = blank_fields(data, (f"{{{EP}}}Template", f"{{{EP}}}Company", f"{{{EP}}}Manager"))
            target.writestr(info, data)
    temp_path.replace(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args()
    for path in args.paths:
        sanitize(path)
        print(f"Sanitized {path}")


if __name__ == "__main__":
    main()
