import os

from dotenv import load_dotenv

from search import search

import requests

load_dotenv()
MODEL=os.getenv("LLM_MODEL")
URL=os.getenv("LLM_BASE_URL")

def chatWithAI(message):
    context = search(message)
    payload = {
        "model": MODEL,  # 替换为 `ollama list` 里的模型名
        "messages": [
            {
                "role": "system",
                "content": "你是严谨的助手。只能根据参考资料回答；资料没有就说不知道；如果有搜索到相关资料，回答的时候标注资料[来源]。"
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
    return resp.json()["choices"][0]['message']['content']