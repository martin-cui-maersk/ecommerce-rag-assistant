import re
from pathlib import Path

def infer_doc_type(filename: str) -> str:
    name = filename.lower()
    if "refund" in name:
        return "退款制度"
    if "after_sale" in name:
        return "售后制度"
    if "shipping" in name:
        return "物流政策"
    if "promo" in name:
        return "促销规则"
    if "faq" in name:
        return "FAQ"
    if "product" in name:
        return "商品手册"
    return "其他"

def extract_effective_date(text: str):
    m = re.search(r"生效日期：(\d{4}-\d{2}-\d{2})", text)
    return m.group(1) if m else None

def chunk_markdown(path: Path):
    text = path.read_text(encoding="utf-8")
    source = path.name
    doc_type = infer_doc_type(source)
    effective_date = extract_effective_date(text)

    chunks = []
    current_section = "前言"
    buffer = []

    def flush():
        nonlocal buffer
        content = "\n".join(buffer).strip()
        if content:
            chunks.append({
                "content": content,
                "source": source,
                "section": current_section,
                "doc_type": doc_type,
                "effective_date": effective_date,
                "permission": "public",
            })
        buffer = []

    for line in text.splitlines():
        if line.startswith("## "):
            flush()
            current_section = line[3:].strip()
            buffer = [line]
        else:
            if current_section == "前言":
                continue
            buffer.append(line)
    flush()
    return chunks

def load_all_chunks(docs_dir: str):
    docs = Path(docs_dir)
    all_chunks = []
    for path in sorted(docs.glob("*.md")):
        all_chunks.extend(chunk_markdown(path))
    return all_chunks

if __name__ == "__main__":
    import json
    chunks = load_all_chunks("../docs")
    print(f"total chunks: {len(chunks)}")
    for c in chunks[:5]:
        print(json.dumps({
            "source": c["source"],
            "section": c["section"],
            "doc_type": c["doc_type"],
            "content_preview": c["content"][:80]
        }, ensure_ascii=False, indent=2))