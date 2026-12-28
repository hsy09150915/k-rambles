#!/usr/bin/env python3
"""루트의 llms.txt 를 data/*.json 에서 만듭니다 (AI 가 사이트 구조를 한눈에 파악하는 안내 문서).
새 글을 등록한 뒤 prerender_hubs.py 와 함께 실행하세요:  python3 tools/build_llms_txt.py
"""
import json, os, re, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BASE = "https://k-rambles.com"
SECTIONS = [("trip-planner", "Trip planning"), ("getting-around", "Getting around Busan"),
            ("taste", "Food"), ("beauty", "K-beauty"), ("long-stay", "Long-stay living")]
LANGS = [("en", "English", ""), ("ko", "Korean (한국어)", "ko/"), ("vi", "Vietnamese (Tiếng Việt)", "vi/"), ("th", "Thai (ภาษาไทย)", "th/"),
         ("ja", "Japanese (日本語)", "ja/"), ("zh-tw", "Traditional Chinese (繁體中文)", "zh-tw/"),
         ("zh-cn", "Simplified Chinese (简体中文)", "zh-cn/")]
# 아직 페이지가 없는 언어는 건너뜀(일본어, 번체는 글을 차례로 옮기는 중)
LANGS = [l for l in LANGS if l[2] == "" or os.path.exists(os.path.join(ROOT, l[2], "index.html"))]

def clean(s): return re.sub(r"\s+", " ", s or "").strip()

out = ["""# K-Rambles

> Busan travel and long-stay information for visitors and foreign residents, checked against official sources (operator websites and official blogs, app-store listings tested by the author, Naver Map and Google Maps for transport, Busan local-government sites). Written by a Korean who has lived in Busan for decades. Available in English, Korean, Vietnamese and Thai, with a growing set of articles in Japanese and Traditional Chinese (Taiwan), and a first set in Simplified Chinese. Each article shows its date; fares, schedules and opening details can change.

- About and method: %s/about.html
- Sitemap: %s/sitemap.xml
- Contact for corrections: see the About page
""" % (BASE, BASE)]
total = 0
for code, label, prefix in LANGS:
    out.append("## %s\n" % label)
    def canon(rel):  # 각 페이지가 스스로 선언한 대표 주소(canonical)를 그대로 사용
        m = re.search(r'<link rel="canonical" href="([^"]+)"', open(os.path.join(ROOT, rel), encoding="utf-8").read())
        assert m, "canonical 없음: " + rel
        return m.group(1)
    secs = [(s, n) for s, n in SECTIONS if os.path.exists(os.path.join(ROOT, prefix, s, "index.html"))]  # 게시판이 없는 언어(ja, zh-tw의 장기체류)는 건너뜀
    out.append("- Category pages: " + ", ".join("[%s](%s)" % (n, canon("%s%s/index.html" % (prefix, s))) for s, n in secs) + "\n")
    for sec, name in secs:
        jp = os.path.join(ROOT, "data", "%s-%s.json" % (sec, code))
        items = json.load(open(jp, encoding="utf-8")) if os.path.exists(jp) else []
        items = sorted(items, key=lambda i: i.get("date") or "0000-00-00", reverse=True)
        out.append("### %s\n" % name)
        for i in items:
            rel = os.path.normpath("%s%s/%s" % (prefix, sec, i["url"])).replace(os.sep, "/")  # "../다른게시판/글" 처럼 다른 게시판에 있는 글도 허용
            assert os.path.exists(os.path.join(ROOT, rel)), "파일 없음: " + rel
            assert canon(rel) == "%s/%s" % (BASE, rel), "canonical 불일치: %s -> %s" % (rel, canon(rel))
            out.append("- [%s](%s/%s)%s" % (clean(i["title"]).replace("[", "(").replace("]", ")"), BASE, rel,
                                            " — " + i["date"] if i.get("date") else ""))
            total += 1
        out.append("")
open(os.path.join(ROOT, "llms.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(out).rstrip() + "\n")
print("llms.txt 작성: 글 링크 %d개" % total)
