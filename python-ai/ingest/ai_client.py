import os
from dotenv import load_dotenv
from search import search
import requests

load_dotenv()
MODEL=os.getenv("LLM_MODEL")
URL=os.getenv("LLM_BASE_URL")

def chat_with_llm(message):
    rows = search(message)
    columns = ["content", "source", "section", "doc_type", "similarity"]
    items = [
        row
        for row in (dict(zip(columns, r)) for r in rows)
        if row["similarity"] is not None and row["similarity"] >= 0.5
    ]
    if not items:
        answer = "知识库中没有找到足够相关的资料。"
    else:
        blocks = []
        for i, item in enumerate(items, start=1):
            header = (
                f"[{i}] ({item['doc_type']} | {item['source']} | {item['section']})"
            )
            block = f"{header}\n{item['content']}"
            blocks.append(block)
        context = "\n\n".join(blocks)
        payload = {
            "model": MODEL,  # 替换为 `ollama list` 里的模型名
            "messages": [
                {
                    "role": "system",
                    "content": "你是严谨的助手。只能根据参考资料回答；资料没有就说不知道；如果有搜索到相关资料，回答的时候标注资料来源。参考资料只包含通用政策，不包含任何具体订单信息；问题涉及具体订单号或订单状态时，明确说明无法查询订单，不要根据政策推断订单进度。"
                },
                {
                    "role": "user",
                    "content": f"参考资料：\n{context}\n\n问题：{message}？"
                }
            ],
            "temperature": 0.2
        }
        resp = requests.post(f"{URL}/chat/completions", json=payload, timeout=120)
        resp.raise_for_status()
        answer = resp.json()["choices"][0]['message']['content']
    return answer