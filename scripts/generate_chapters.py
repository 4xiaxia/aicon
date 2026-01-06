#!/usr/bin/env python3
"""批量生成小说章节"""

import requests
import time
import sys

TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIzZThhMmFlOC1iM2Q1LTQxYWEtOWI1Yi1jYWVhZGJkZTU5NTgiLCJ1c2VybmFtZSI6InRlc3QiLCJleHAiOjE3Njc2NjEwNTgsImlhdCI6MTc2NzY1OTI1OH0._7ZvlK0j451but0ihJfWw-hRscG6ph7Ef234JMX97HI"
PROJECT_ID = "86f77984-2b19-44f1-8ab8-020578a7ffd0"
API_KEY_ID = "f94bcc30-fd01-42bb-adc2-1f169aff24b6"

CHAPTERS = [
    ("f4b35425-297e-4e2e-a52c-a28630e1d199", "第5章"),
    ("8a2333ce-36c2-4193-bf26-2367ae9b14ac", "第6章"),
    ("abdfa575-4826-4143-9db3-d19ce6322d3b", "第7章"),
    ("f1fe804c-31c1-46d9-8312-134b78577aea", "第8章"),
    ("f30f4eb5-37ea-4cd1-bf0b-a172f5e4314d", "第9章"),
    ("6deb4ce2-78f5-4808-b2d1-b836c14ad995", "第10章"),
    ("9fa3b766-33d4-4fff-a50f-276d52b8a503", "第11章"),
    ("b1b3179d-3ac7-4dcc-a46e-eb86b13c3e39", "第12章"),
    ("912bb6d9-69ba-4638-bd5f-9f40fd0148ab", "第13章"),
    ("1024ca2c-345e-4abe-8113-9f3f91b66c98", "第14章"),
    ("035564e5-9fa6-4c54-a1ee-b73a531463d1", "第15章"),
    ("2aa3d690-01ea-4adc-bc99-bc8b390a587e", "第16章"),
    ("bf7a7156-501e-47ca-af8a-e917b10a14c0", "第17章"),
    ("0a633005-599c-40fd-90ed-fa2df88c5c04", "第18章"),
    ("82d572ab-6214-4357-a313-1afa2f92e1b5", "第19章"),
    ("49c35fb4-91bd-403b-9874-96355d945ef1", "第20章"),
]

def generate_chapter(chapter_id, chapter_name):
    url = "http://localhost:8000/api/v1/novel/tools/generate-chapter"
    headers = {
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json"
    }
    data = {
        "project_id": PROJECT_ID,
        "chapter_id": chapter_id,
        "api_key_id": API_KEY_ID,
        "model": "DeepSeek-V3",
        "word_count": 2000
    }
    
    try:
        resp = requests.post(url, json=data, headers=headers, timeout=180)
        result = resp.json()
        word_count = result.get("word_count", 0)
        valid = result.get("validation", {}).get("valid", False)
        print(f"{chapter_name}: {word_count}字 {'✓' if valid else '!'}")
        return word_count
    except Exception as e:
        print(f"{chapter_name}: 失败 - {e}")
        return 0

if __name__ == "__main__":
    total_words = 0
    for chapter_id, chapter_name in CHAPTERS:
        words = generate_chapter(chapter_id, chapter_name)
        total_words += words
        time.sleep(1)  # 避免请求过快
    
    print(f"\n总计生成: {total_words}字")
