"""Extract numbered OMML equations and create editable files with local MathType 7.

The source DOCX is read only. MathType's actual OLE equation editor imports
MathML, serializes Equation Native, and its MT6 API writes EPS with MTEF.
"""
from __future__ import annotations

import argparse
import ctypes as C
import hashlib
import json
import re
import struct
import sys
import uuid
import zipfile
from pathlib import Path

from lxml import etree as ET

NS = {"m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
      "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
MML = "http://www.w3.org/1998/Math/MathML"


def local(node):
    return ET.QName(node).localname


def val(node, path, default=None):
    found = node.find(path, NS)
    return found.get("{" + NS["m"] + "}val", default) if found is not None else default


def element(tag, *children, text=None, **attrs):
    el = ET.Element("{" + MML + "}" + tag, attrib=attrs)
    if text is not None:
        el.text = text
    el.extend(children)
    return el


def row(children):
    children = [c for c in children if c is not None]
    if len(children) == 1:
        return children[0]
    return element("mrow", *children)


def variant(node):
    style = val(node, "m:rPr/m:sty", "i")
    script = val(node, "m:rPr/m:scr", "roman")
    if script == "script":
        return "bold-script" if "b" in style else "script"
    return {"p": "normal", "i": "italic", "b": "bold", "bi": "bold-italic"}[style]


def tokens(text, mathvariant):
    result = []
    for part in re.findall(r"\s+|[A-Za-z]+|[0-9]+(?:\.[0-9]+)?|.", text, re.DOTALL):
        if part.isspace():
            result.append(element("mspace", width=f"{len(part) * 0.25:g}em"))
        elif re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", part):
            result.append(element("mn", text=part))
        elif part.isalpha():
            result.append(element("mi", text=part, mathvariant=mathvariant))
        else:
            # Raw delimiters stay at their source size. OMML d nodes below
            # explicitly create scalable fences.
            result.append(element("mo", text=part, stretchy="false"))
    return result


def contents(node):
    if node is None:
        return element("mrow")
    result = []
    pending_text = ""
    pending_variant = None

    def flush():
        nonlocal pending_text, pending_variant
        if pending_text:
            result.extend(tokens(pending_text, pending_variant))
        pending_text, pending_variant = "", None

    for child in node:
        if ET.QName(child).namespace != NS["m"] or local(child).endswith("Pr"):
            continue
        if local(child) == "r":
            this_variant = variant(child)
            if pending_variant != this_variant:
                flush()
            pending_variant = this_variant
            pending_text += "".join(child.xpath("./m:t/text()", namespaces=NS))
        else:
            flush()
            result.append(convert(child))
    flush()
    return row(result)


def convert(node):
    tag = local(node)
    if tag in {"oMath", "e", "num", "den", "sub", "sup", "deg"}:
        return contents(node)
    if tag == "r":
        return row(tokens("".join(node.xpath("./m:t/text()", namespaces=NS)), variant(node)))
    if tag == "box":
        return contents(node.find("m:e", NS))
    if tag == "f":
        kind = val(node, "m:fPr/m:type", "bar")
        if kind != "bar":
            raise ValueError(f"Unsupported fraction type: {kind}")
        return element("mfrac", contents(node.find("m:num", NS)), contents(node.find("m:den", NS)))
    if tag in {"sSub", "sSup", "sSubSup"}:
        base = contents(node.find("m:e", NS))
        # Retain the source's side-script placement, including summations.
        if tag == "sSub":
            return element("msub", base, contents(node.find("m:sub", NS)))
        if tag == "sSup":
            return element("msup", base, contents(node.find("m:sup", NS)))
        return element("msubsup", base, contents(node.find("m:sub", NS)), contents(node.find("m:sup", NS)))
    if tag == "acc":
        accent = val(node, "m:accPr/m:chr", "\u0302")
        accent = {"\u0302": "^", "\u0307": "\u02d9", "\u0308": "\u00a8", "\u0304": "\u00af"}.get(accent, accent)
        return element("mover", contents(node.find("m:e", NS)), element("mo", text=accent), accent="true")
    if tag == "d":
        opening = val(node, "m:dPr/m:begChr", "(")
        closing = val(node, "m:dPr/m:endChr", ")")
        separator = val(node, "m:dPr/m:sepChr", "|")
        inner = []
        for i, child in enumerate(node.findall("m:e", NS)):
            if i:
                inner.append(element("mo", text=separator, stretchy="true"))
            inner.append(contents(child))
        return element("mfenced", row(inner), open=opening, close=closing, separators="")
    if tag == "eqArr":
        return element("mtable", *(element("mtr", element("mtd", contents(e))) for e in node.findall("m:e", NS)), columnalign="left")
    if tag == "m":
        return element("mtable", *(element("mtr", *(element("mtd", contents(e)) for e in mr.findall("m:e", NS))) for mr in node.findall("m:mr", NS)), columnalign="center")
    if tag == "rad":
        if val(node, "m:radPr/m:degHide", "0") == "1" or len(node.find("m:deg", NS)) == 0:
            return element("msqrt", contents(node.find("m:e", NS)))
        return element("mroot", contents(node.find("m:e", NS)), contents(node.find("m:deg", NS)))
    raise ValueError(f"Unsupported OMML structure: {tag}")


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class GUID(C.Structure):
    _fields_ = [("a", C.c_uint32), ("b", C.c_uint16), ("c", C.c_uint16), ("d", C.c_ubyte * 8)]


def guid(s):
    return GUID.from_buffer_copy(uuid.UUID(s).bytes_le)


def method(p, index, restype, *argtypes):
    table = C.cast(p, C.POINTER(C.POINTER(C.c_void_p))).contents
    return C.WINFUNCTYPE(restype, C.c_void_p, *argtypes)(table[index])


def release(p):
    if p.value:
        method(p, 2, C.c_uint32)(p)


class NativeMathType:
    def __init__(self):
        self.ole = C.OleDLL("ole32")
        self.ole.CoInitialize(None)
        self.ole.CLSIDFromProgID.argtypes = [C.c_wchar_p, C.POINTER(GUID)]
        self.ole.CoCreateInstance.argtypes = [C.POINTER(GUID), C.c_void_p, C.c_uint32, C.POINTER(GUID), C.POINTER(C.c_void_p)]
        self.ole.StgCreateDocfile.argtypes = [C.c_wchar_p, C.c_uint32, C.c_uint32, C.POINTER(C.c_void_p)]
        self.ole.OleSave.argtypes = [C.c_void_p, C.c_void_p, C.c_int]
        self.clsid = GUID()
        self.ole.CLSIDFromProgID("Equation.DSMT4", C.byref(self.clsid))
        self.iid_dispatch = guid("00020400-0000-0000-C000-000000000046")
        self.iid_persist = guid("0000010a-0000-0000-C000-000000000046")
        self.mt = C.WinDLL(r"E:\Mathtype\System\64\MT6.dll")
        self.mt.MTAPIConnect.argtypes = [C.c_short, C.c_short]
        self.mt.MTSetEqnFromLangStr.argtypes = [C.c_void_p, C.c_long, C.c_void_p, C.c_long]
        self.mt.MTXFormEqn.argtypes = [C.c_short, C.c_short, C.c_void_p, C.c_long, C.c_short, C.c_short, C.c_void_p, C.c_long, C.c_char_p, C.c_void_p]
        self.mt.MTXFormSetTranslator.argtypes = [C.c_ushort, C.c_char_p]
        self.mt.MTXFormGetStatus.argtypes = [C.c_short]
        self.check(self.mt.MTAPIConnect(0, 10), "MathType connection")

    @staticmethod
    def check(code, label):
        if code != 0:
            raise RuntimeError(f"{label} failed: {code}")

    def mtef(self, mathml, storage_path):
        p, persist, storage, stream = (C.c_void_p() for _ in range(4))
        try:
            self.ole.CoCreateInstance(C.byref(self.clsid), None, 4, C.byref(self.iid_dispatch), C.byref(p))
            self.check(method(p, 0, C.c_long, C.POINTER(GUID), C.POINTER(C.c_void_p))(p, C.byref(self.iid_persist), C.byref(persist)), "IPersistStorage")
            self.ole.StgCreateDocfile(str(storage_path), 0x1012, 0, C.byref(storage))
            self.check(method(persist, 5, C.c_long, C.c_void_p)(persist, storage), "New equation storage")
            text = C.create_unicode_buffer(mathml)
            self.check(self.mt.MTSetEqnFromLangStr(p, 2, text, len(mathml.encode("utf-16-le")) // 2), "MathML import")
            self.ole.OleSave(persist, storage, True)
            self.check(method(storage, 9, C.c_long, C.c_uint32)(storage, 0), "Storage commit")
            self.check(method(storage, 4, C.c_long, C.c_wchar_p, C.c_void_p, C.c_uint32, C.c_uint32, C.POINTER(C.c_void_p))(storage, "Equation Native", None, 0x10, 0, C.byref(stream)), "Equation Native stream")
            buf = C.create_string_buffer(1024 * 1024)
            count = C.c_uint32()
            self.check(method(stream, 3, C.c_long, C.c_void_p, C.c_uint32, C.POINTER(C.c_uint32))(stream, buf, len(buf), C.byref(count)), "Native equation read")
            data = buf.raw[:count.value]
            header_size = struct.unpack_from("<I", data)[0]
            native_size = struct.unpack_from("<I", data, 8)[0]
            native = data[header_size:header_size + native_size]
            if len(native) != native_size or native[:5] != b"\x05\x01\x00\x07\x08":
                raise ValueError("Unexpected MathType native stream")
            return native
        finally:
            for ptr in (stream, storage, persist, p):
                release(ptr)

    def export(self, native, path, fmt):
        self.check(self.mt.MTXFormReset(), "Export reset")
        buf = C.create_string_buffer(native)
        dims = C.create_string_buffer(128)
        self.check(self.mt.MTXFormEqn(-3, 4, buf, len(native), -4, fmt, None, 0, str(path).encode("mbcs"), dims), f"Export {path.name}")
        if not path.is_file() or path.stat().st_size == 0:
            raise RuntimeError(f"Export missing: {path}")

    def translate(self, native, translator, destination):
        self.check(self.mt.MTXFormReset(), "Translation reset")
        self.check(self.mt.MTXFormSetTranslator(0, translator.name.encode("mbcs")), "Translator selection")
        buf = C.create_string_buffer(native)
        dims = C.create_string_buffer(128)
        self.check(self.mt.MTXFormEqn(-3, 4, buf, len(native), -4, 7, None, 0, str(destination).encode("mbcs"), dims), "Native translation")
        # MathType's MathML translator outputs ASCII with character entities.
        return destination.read_text(encoding="utf-8")

    def close(self):
        self.mt.MTAPIDisconnect()
        self.ole.CoUninitialize()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--extract-only", action="store_true")
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    before = sha256(args.source)
    with zipfile.ZipFile(args.source) as z:
        document = ET.fromstring(z.read("word/document.xml"))
    equations = []
    for paragraph_index, paragraph in enumerate(document.xpath("//w:body//w:p", namespaces=NS)):
        text = "".join(paragraph.xpath(".//w:t/text()", namespaces=NS))
        match = re.fullmatch(r"[\uff08(](\d+)[\uff09)]", text.strip())
        if not match:
            continue
        found = paragraph.xpath(".//m:oMath", namespaces=NS)
        if len(found) != 1:
            raise ValueError(f"Equation {match[1]} has {len(found)} math objects")
        number = int(match[1])
        source_math = found[0]
        math = ET.Element("{" + MML + "}math", nsmap={None: MML}, display="block")
        math.append(convert(source_math))
        mathml = ET.tostring(math, encoding="unicode")
        (args.work / f"{number}.mml").write_text(mathml, encoding="utf-8")
        equations.append({"number": number, "paragraph_index": paragraph_index,
                          "source_text": "".join(source_math.xpath(".//m:t/text()", namespaces=NS)),
                          "mathml": mathml,
                          "structure": dict(__import__("collections").Counter(local(e) for e in source_math.iter() if ET.QName(e).namespace == NS["m"]))})
    if [e["number"] for e in equations] != list(range(1, 21)):
        raise ValueError("Expected consecutive source equation numbers 1 through 20")
    manifest = {"source_path": str(args.source), "source_sha256": before,
                "mathtype_path": r"E:\Mathtype\MathType.exe", "mathtype_version": "7.8.0.0",
                "equation_count": len(equations), "equations": equations}
    if not args.extract_only:
        args.output.mkdir(parents=True, exist_ok=True)
        previews = args.work / "previews"
        previews.mkdir(exist_ok=True)
        engine = NativeMathType()
        try:
            for record in equations:
                n = record["number"]
                native = engine.mtef(record["mathml"], args.work / f"{n}.ole")
                (args.work / f"{n}.mtef").write_bytes(native)
                path = args.output / f"{n}.eps"
                engine.export(native, path, 10)
                engine.export(native, previews / f"{n}.gif", 9)
                record.update({"file": str(path), "sha256": sha256(path), "native_bytes": len(native),
                               "export_bytes": path.stat().st_size, "mtef_embedded": b"MathType!MTEF!" in path.read_bytes()})
                if not record["mtef_embedded"]:
                    raise ValueError(f"Editable native data missing from equation {n}")
                print(f"Equation {n}: exported {path.stat().st_size} bytes", flush=True)
        finally:
            engine.close()
    if sha256(args.source) != before:
        raise ValueError("Source changed during extraction")
    (args.work / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Complete: {len(equations)} numbered equations. Source unchanged.", flush=True)


if __name__ == "__main__":
    main()
