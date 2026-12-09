#!/usr/bin/env python3
"""Tra cứu và trích xuất nguyên văn (verbatim quote) kèm số trang/vị trí từ PDF, DOCX, MD, TXT.

Chỉ dùng cho mục đích đối chiếu và truy xuất ngược bằng chứng (read-only).

Cách dùng:
    # Tìm từ khóa trong 1 file PDF hoặc 1 thư mục (tự động ghi số trang/dòng):
    py -3 scripts/pdf_quote.py search "D:/OPENCODE-VIBING/DƯỢC/01_Inbox/Classified_Files/..." -q "ertapenem" -q "seizure"

    # Trích nguyên văn nội dung các trang cụ thể của 1 file PDF để lấy câu gốc chính xác:
    py -3 scripts/pdf_quote.py pages "path/to/paper.pdf" --pages 1,4-6

    # Tìm nhanh tên file trong kho nội bộ DƯỢC theo từ khóa:
    py -3 scripts/pdf_quote.py find-files "D:/OPENCODE-VIBING/DƯỢC" -q "vancomycin" -q "TDM"
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree as ET

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
SUPPORTED = {".pdf", ".docx", ".md", ".txt"}


def file_uri(path: Path) -> str:
    resolved = path.resolve().as_posix()
    return "file:///" + quote(resolved, safe="/:")


def parse_page_spec(spec: str, total_pages: int) -> list[int]:
    pages: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            start, end = max(1, int(a)), min(total_pages, int(b))
            pages.extend(range(start, end + 1))
        else:
            p = int(part)
            if 1 <= p <= total_pages:
                pages.append(p)
    return sorted(set(pages))


def extract_docx_units(path: Path) -> list[tuple[str, str]]:
    units: list[tuple[str, str]] = []
    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    body = root.find(W + "body")
    if body is None:
        return units

    def p_text(node: ET.Element) -> str:
        parts = []
        for el in node.iter():
            if el.tag == W + "t":
                parts.append(el.text or "")
            elif el.tag == W + "tab":
                parts.append("\t")
            elif el.tag in (W + "br", W + "cr"):
                parts.append("\n")
        return "".join(parts)

    p_idx = 0
    t_idx = 0
    for child in body:
        if child.tag == W + "p":
            p_idx += 1
            txt = p_text(child).strip()
            if txt:
                units.append((f"P{p_idx}", txt))
        elif child.tag == W + "tbl":
            t_idx += 1
            for r_idx, row in enumerate(child.findall(W + "tr"), 1):
                cells = [" / ".join(p_text(p).strip() for p in tc.findall(W + "p") if p_text(p).strip())
                         for tc in row.findall(W + "tc")]
                row_txt = " | ".join(cells).strip()
                if row_txt:
                    units.append((f"T{t_idx}:R{r_idx}", row_txt))
    return units


def search_file(path: Path, queries: list[str], mode: str, context: int, max_hits: int) -> list[dict]:
    ext = path.suffix.lower()
    patterns = [re.compile(re.escape(q), re.IGNORECASE) for q in queries]
    hits: list[dict] = []

    def match_text(text: str) -> list[re.Match]:
        if mode == "all":
            if not all(p.search(text) for p in patterns):
                return []
            return [patterns[0].search(text)]  # type: ignore[list-item]
        found = []
        for p in patterns:
            m = p.search(text)
            if m:
                found.append(m)
                break
        return found

    if ext == ".pdf":
        import pymupdf
        with pymupdf.open(str(path)) as doc:
            for page_no, page in enumerate(doc, 1):
                text = page.get_text("text") or ""
                if not text.strip():
                    continue
                if mode == "all" and not all(p.search(text) for p in patterns):
                    continue
                for p in patterns:
                    for m in p.finditer(text):
                        a = max(0, m.start() - context)
                        b = min(len(text), m.end() + context)
                        snippet = re.sub(r"\s+", " ", text[a:b]).strip()
                        hits.append({
                            "file": str(path.resolve()),
                            "uri": file_uri(path),
                            "location": f"Trang {page_no}/{len(doc)}",
                            "page": page_no,
                            "matched": m.group(0),
                            "snippet": snippet,
                        })
                        if len(hits) >= max_hits:
                            return hits
                    if mode == "all":
                        break
    elif ext == ".docx":
        for loc, text in extract_docx_units(path):
            matches = match_text(text)
            if matches:
                m = matches[0]
                a = max(0, m.start() - context)
                b = min(len(text), m.end() + context)
                hits.append({
                    "file": str(path.resolve()),
                    "uri": file_uri(path),
                    "location": loc,
                    "matched": m.group(0),
                    "snippet": re.sub(r"\s+", " ", text[a:b]).strip(),
                })
                if len(hits) >= max_hits:
                    return hits
    elif ext in {".md", ".txt"}:
        try:
            raw = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            raw = path.read_text(encoding="utf-16", errors="replace")
        lines = raw.splitlines()
        if mode == "all":
            if all(p.search(raw) for p in patterns):
                for line_no, line in enumerate(lines, 1):
                    if any(p.search(line) for p in patterns):
                        hits.append({
                            "file": str(path.resolve()),
                            "uri": file_uri(path),
                            "location": f"Dòng {line_no}",
                            "line": line_no,
                            "matched": queries[0],
                            "snippet": line.strip()[: context * 2],
                        })
                        if len(hits) >= max_hits:
                            return hits
        else:
            for line_no, line in enumerate(lines, 1):
                for p in patterns:
                    m = p.search(line)
                    if m:
                        hits.append({
                            "file": str(path.resolve()),
                            "uri": file_uri(path),
                            "location": f"Dòng {line_no}",
                            "line": line_no,
                            "matched": m.group(0),
                            "snippet": line.strip()[: context * 2],
                        })
                        if len(hits) >= max_hits:
                            return hits
                        break
    return hits


def cmd_search(args: argparse.Namespace) -> int:
    target = Path(args.target)
    if not target.exists():
        print(f"Không tìm thấy đường dẫn: {target}", file=sys.stderr)
        return 2
    files = [target] if target.is_file() else sorted(
        p for p in target.rglob("*")
        if p.is_file() and p.suffix.lower() in SUPPORTED and not p.name.startswith((".", "~$"))
    )
    all_hits: list[dict] = []
    for f in files:
        if args.ext and f.suffix.lower() != args.ext.lower():
            continue
        try:
            hits = search_file(f, args.query, args.mode, args.context, args.max_per_file)
            all_hits.extend(hits)
            if len(all_hits) >= args.max_hits:
                all_hits = all_hits[: args.max_hits]
                break
        except Exception as exc:
            print(f"[WARN] Bỏ qua {f.name}: {exc}", file=sys.stderr)

    if args.json:
        print(json.dumps(all_hits, ensure_ascii=False, indent=2))
    else:
        print(f"Tìm thấy {len(all_hits)} kết quả cho {args.query} (mode={args.mode}):\n")
        for i, h in enumerate(all_hits, 1):
            print(f"{i}. [{Path(h['file']).name}]({h['uri']}) — **{h['location']}**")
            print(f"   > {h['snippet']}\n")
    return 0


def cmd_pages(args: argparse.Namespace) -> int:
    import pymupdf
    pdf_path = Path(args.pdf)
    if not pdf_path.is_file():
        print(f"Không tìm thấy file PDF: {pdf_path}", file=sys.stderr)
        return 2
    with pymupdf.open(str(pdf_path)) as doc:
        pages = parse_page_spec(args.pages, len(doc))
        print(f"# {pdf_path.name} ({len(doc)} trang)")
        print(f"URI: {file_uri(pdf_path)}\n")
        for pno in pages:
            text = doc[pno - 1].get_text("text", sort=True) or ""
            print(f"--- [TRANG {pno}/{len(doc)}] ---")
            print(text.strip() if text.strip() else "[Trang trống hoặc dạng ảnh scan – cần OCR/xem trực tiếp]")
            print()
    return 0


def cmd_find_files(args: argparse.Namespace) -> int:
    root = Path(args.root)
    if not root.is_dir():
        print(f"Không tìm thấy thư mục: {root}", file=sys.stderr)
        return 2
    terms = [q.lower() for q in args.query]
    matches = []
    for p in root.rglob("*"):
        if not p.is_file() or p.name.startswith((".", "~$")):
            continue
        if ".git" in p.parts or ".obsidian" in p.parts:
            continue
        rel = str(p.relative_to(root)).lower()
        ok = all(t in rel for t in terms) if args.mode == "all" else any(t in rel for t in terms)
        if ok:
            matches.append(p)
            if len(matches) >= args.max_hits:
                break
    for i, p in enumerate(sorted(matches), 1):
        print(f"{i}. [{p.name}]({file_uri(p)}) — `{p.relative_to(root)}`")
    if not matches:
        print("Không tìm thấy file nào khớp tên.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_search = sub.add_parser("search", help="Tìm từ khóa trong PDF/DOCX/MD/TXT kèm số trang và trích đoạn gốc")
    p_search.add_argument("target", help="Đường dẫn 1 file hoặc 1 thư mục")
    p_search.add_argument("-q", "--query", action="append", required=True, help="Từ khóa cần tìm (có thể lặp lại)")
    p_search.add_argument("--mode", choices=["any", "all"], default="all", help="Khớp tất cả từ khóa (all) hay bất kỳ (any)")
    p_search.add_argument("--context", type=int, default=220, help="Số ký tự ngữ cảnh mỗi phía")
    p_search.add_argument("--max-per-file", type=int, default=5, help="Số kết quả tối đa mỗi file")
    p_search.add_argument("--max-hits", type=int, default=25, help="Tổng số kết quả tối đa")
    p_search.add_argument("--ext", help="Lọc theo đuôi file, ví dụ .pdf hoặc .md")
    p_search.add_argument("--json", action="store_true", help="Xuất JSON")
    p_search.set_defaults(func=cmd_search)

    p_pages = sub.add_parser("pages", help="Trích toàn văn các trang cụ thể của file PDF")
    p_pages.add_argument("pdf", help="Đường dẫn file PDF")
    p_pages.add_argument("--pages", required=True, help="Danh sách trang, ví dụ: 1,4-6")
    p_pages.set_defaults(func=cmd_pages)

    p_find = sub.add_parser("find-files", help="Tìm nhanh tên file theo từ khóa trong kho nội bộ")
    p_find.add_argument("root", help="Thư mục gốc cần quét")
    p_find.add_argument("-q", "--query", action="append", required=True, help="Từ khóa trong tên file/đường dẫn")
    p_find.add_argument("--mode", choices=["any", "all"], default="any")
    p_find.add_argument("--max-hits", type=int, default=40)
    p_find.set_defaults(func=cmd_find_files)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
