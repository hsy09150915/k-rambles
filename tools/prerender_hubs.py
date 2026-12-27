#!/usr/bin/env python3
"""카테고리 목록(허브) 페이지 16개에 글 목록을 일반 HTML로 미리 채워 넣습니다.

왜 필요한가: 허브 페이지는 자바스크립트가 JSON을 읽어서 글 목록을 그립니다.
자바스크립트를 실행하지 않는 읽기 도구(일부 AI·검색 크롤러)에는 목록이 빈 페이지로 보입니다.
이 스크립트는 assets/js/krambles-render.js 의 tileHTML 과 같은 모양을 HTML 에 직접 써 둡니다.
맛(taste) 허브 4개에는 data/dishes.json 의 음식 띠(Pick a dish)도 <!-- dishes:start --> 자리에 채웁니다.
(음식 썸네일은 tools/build_dish_thumbs.py 로 먼저 만들어 두세요.)
(페이지가 열리면 자바스크립트가 JSON 으로 다시 그리므로 최신 상태는 항상 JSON 이 기준입니다.)

새 글을 data/*.json 에 등록한 뒤 이 스크립트를 한 번 실행하세요:
    python3 tools/prerender_hubs.py          # 적용
    python3 tools/prerender_hubs.py --check  # 바뀔 파일이 있으면 목록만 출력(수정 안 함)
"""
import glob, html, json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
START, END = "<!-- prerender:start -->", "<!-- prerender:end -->"
LIKE = {
    "ko": ("이 글 저장하기", "이 기기에만 저장돼요 — 다른 폰·브라우저로 바꾸면 사라져요. 인기 있는 글을 파악하는 데도 도움돼요."),
    "vi": ("Lưu bài này", "Chỉ lưu trên thiết bị này — đổi điện thoại hoặc trình duyệt khác sẽ mất. Cũng giúp chúng tôi biết bài nào được quan tâm nhiều."),
    "th": ("บันทึกบทความนี้", "บันทึกไว้ในอุปกรณ์นี้เท่านั้น — หากเปลี่ยนโทรศัพท์หรือเบราว์เซอร์ ข้อมูลจะหายไป นอกจากนี้ยังช่วยให้เรารู้ว่าบทความไหนได้รับความนิยม"),
    "ja": ("この記事を保存", "この端末にだけ保存されます。スマホやブラウザを変えると消えます。人気の記事を知る手がかりにもなります。"),
    "zh-tw": ("收藏這篇文章", "只會存在這台裝置上，換手機或瀏覽器就會消失。也能幫我們了解哪些文章比較受歡迎。"),
    "zh-cn": ("收藏这篇文章", "只会保存在这台设备上，换手机或浏览器就会消失。也能帮我们了解哪些文章比较受欢迎。"),
    "en": ("Save this piece", "Saved on this device only — switch phones or browsers and it’s gone. Also helps us see what’s popular."),
}

def esc(s):
    s = "" if s is None else str(s)
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;").replace("'", "&#39;"))

def lang_of(text, rel):
    m = re.search(r'<html\b[^>]*\blang="([^"]+)"', text, re.I)
    l = (m.group(1) if m else "").lower()
    if l.startswith(("zh-hans", "zh-cn", "zh-sg")): return "zh-cn"
    if l.startswith("zh"): return "zh-tw"
    for k in ("ko", "vi", "th", "ja", "en"):
        if l.startswith(k): return k
    first = rel.split("/")[0]
    return first if first in ("ko", "vi", "th", "ja", "zh-tw", "zh-cn") else "en"

def tile(item, asset_base, lang, article_base=""):
    label, title = LIKE[lang]
    badge = '<span class="tile-photo-badge">%s</span>' % esc(item["badge"]) if item.get("badge") else ""
    alt = item.get("alt") or item.get("title")
    return ('<div class="tile tile--photo reveal">'
            '<a class="tile-photo-link" href="%s"><div class="tile-photo-frame"><img src="%s" alt="%s" loading="lazy">%s</div>'
            '<div class="tile-photo-body"><span class="tile-photo-label">%s</span><h3 class="tile-photo-title">%s</h3></div></a>'
            '<button class="tile-like-btn" data-like-id="%s" data-goatcounter-click="like:%s" aria-label="%s" aria-pressed="false" title="%s">'
            '<svg><use href="#i-heart"/></svg></button></div>') % (
        esc(article_base + item["url"]), esc(asset_base + item["thumb"]), esc(alt), badge, esc(item.get("label") or ""),
        esc(item["title"]), esc(item["like_id"]), esc(item["like_id"]), esc(label), esc(title))

# ---- 음식 띠(Pick a dish): data/dishes.json → 맛 허브 4개 페이지 ----
DSTART, DEND = "<!-- dishes:start -->", "<!-- dishes:end -->"
DISH_TXT = {
    "en": ("Pick a dish", "Tap a photo to jump to that dish in its guide.", ["All", "Seafood", "Meat", "Others"], "Dishes covered on this board", "Filter by type", "Scroll left", "Scroll right"),
    "ko": ("음식으로 고르기", "사진을 누르면 그 음식을 다룬 글의 해당 부분으로 바로 가요.", ["전체", "해산물", "고기류", "기타"], "이 보드에서 다루는 음식", "종류별로 보기", "왼쪽으로", "오른쪽으로"),
    "vi": ("Chọn theo món", "Bấm vào ảnh để đến đúng phần nói về món đó trong bài.", ["Tất cả", "Hải sản", "Thịt", "Khác"], "Các món trong mục này", "Lọc theo loại", "Cuộn sang trái", "Cuộn sang phải"),
    "ja": ("料理から選ぶ", "写真を押すと、その料理を紹介している記事の該当部分に移動します。", ["すべて", "海鮮", "肉料理", "その他"], "このボードで紹介している料理", "種類で絞り込む", "左へスクロール", "右へスクロール"),
    "zh-tw": ("依料理挑選", "點照片就會跳到介紹這道料理的文章段落。", ["全部", "海鮮", "肉類", "其他"], "這個分類介紹的料理", "依類型篩選", "向左捲動", "向右捲動"),
    "zh-cn": ("按菜品挑选", "点击照片，即可跳转到文章中介绍这道菜的段落。", ["全部", "海鲜", "肉类", "其他"], "这个分类介绍的菜品", "按类型筛选", "向左滚动", "向右滚动"),
    "th": ("เลือกตามเมนู", "แตะรูปเพื่อไปยังส่วนของเมนูนั้นในบทความ", ["ทั้งหมด", "อาหารทะเล", "เนื้อสัตว์", "อื่น ๆ"], "เมนูที่มีในบอร์ดนี้", "กรองตามประเภท", "เลื่อนไปทางซ้าย", "เลื่อนไปทางขวา"),
}
CATS = ["all", "seafood", "meat", "other"]

def dish_strip(lang, items, article_base=""):
    """맛 허브 페이지용 음식 띠 HTML. items 는 그 언어의 taste JSON(글 url 찾기용)."""
    dishes = json.load(open(os.path.join(ROOT, "data/dishes.json"), encoding="utf-8"))
    title, sub, cats, aria, aria_f, aria_l, aria_r = DISH_TXT[lang]
    def url(stem):
        for i in items:
            if i["url"].startswith(stem): return i["url"]
        return None
    cards = []
    for d in dishes:
        if url(d["article"]) is None:
            continue  # 이 도시 허브에 없는 글의 음식은 띠에서 뺌
        href = article_base + url(d["article"]) + ("#" + d["anchor"] if d.get("anchor") else "")
        if lang not in d["name"]:
            continue  # 그 언어 이름이 아직 없는 음식은 띠에서 뺌(다른 언어 이름을 대신 쓰지 않음)
        name = d["name"][lang]
        ko = "" if lang == "ko" else '<span class="dish-ko">%s</span>' % esc(d["ko"])
        cards.append('<a class="dish" data-cat="%s" href="%s"><div class="dish-img"><img src="/assets/thumbs/dishes/%s.jpg" alt="%s" width="320" height="320" loading="lazy"></div><p class="dish-name">%s%s</p></a>'
                     % (esc(d["cat"]), esc(href), esc(d["slug"]), esc(name), esc(name), ko))
    chips = "".join('<button type="button" class="dish-cat%s" data-cat="%s">%s</button>' % (" is-on" if c == "all" else "", c, esc(l)) for c, l in zip(CATS, cats))
    return (DSTART + '\n<section class="dish-strip" aria-label="%s">\n  <div class="dish-head"><h2 class="dish-title">%s</h2><p class="dish-sub">%s</p></div>\n'
            '  <div class="dish-cats" role="group" aria-label="%s">%s</div>\n  <div class="dish-rail">\n'
            '    <button type="button" class="dish-arrow prev" aria-label="%s" disabled></button>\n    <div class="dish-track" id="dish-track">%s</div>\n'
            '    <button type="button" class="dish-arrow next" aria-label="%s"></button>\n  </div>\n</section>\n' + DEND) % (
        esc(aria), esc(title), esc(sub), esc(aria_f), chips, esc(aria_l), "".join(cards), esc(aria_r))

def fill(template, n):
    t = re.sub(r"\{n:([^|}]*)\|([^}]*)\}", lambda m: m.group(1) if n == 1 else m.group(2), template)
    return t.replace("{n}", str(n))

def process(path):
    rel = os.path.relpath(path, ROOT)
    text = open(path, encoding="utf-8", newline="").read()
    cfg = re.search(r"KR\.renderHub\(\{(.*?)\}\);", text, re.S)
    if not cfg: return None
    c = cfg.group(1)
    jurl = re.search(r"jsonUrl:\s*'([^']+)'", c).group(1)
    base = (re.search(r"assetBase:\s*'([^']*)'", c) or [None, ""])[1]
    tmpl = re.search(r"countTemplate:\s*'([^']*)'", c)
    lang = lang_of(text, rel)
    city = (re.search(r"city:\s*'([^']+)'", c) or [None, "busan"])[1]
    abase = (re.search(r"articleBase:\s*'([^']*)'", c) or [None, ""])[1]
    items = json.load(open(os.path.join(ROOT, jurl.lstrip("/")), encoding="utf-8"))
    # 도시 필터: 그 도시 글 + 한국 공통(korea) 글. city 가 없는 글은 부산(busan)으로 봄. (krambles-render.js cityFilter 와 같은 규칙)
    # city 는 문자열 하나 또는 도시 목록(예: ["busan", "gyeongju"]) 둘 다 될 수 있음
    def _cities(i):
        c = i.get("city") or "busan"
        return c if isinstance(c, list) else [c]
    items = [i for i in items if city in _cities(i) or "korea" in _cities(i)]
    items = sorted(items, key=lambda i: i.get("date") or "0000-00-00", reverse=True)
    inner = START + "\n" + "".join(tile(i, base, lang, abase) for i in items) + "\n" + END
    new = text
    if START in new:
        new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda m: inner, new, flags=re.S)
    else:
        pat = re.compile(r'(<div class="hub-grid">)\s*(</div>)')
        assert pat.search(new), rel + ": hub-grid 빈 상자를 찾지 못함"
        new = pat.sub(lambda m: m.group(1) + "\n" + inner + "\n" + m.group(2), new, count=1)
    if DSTART in new and DEND in new:
        new = re.sub(re.escape(DSTART) + r".*?" + re.escape(DEND), lambda m: dish_strip(lang, items, abase), new, flags=re.S)
    if tmpl:
        txt = fill(tmpl.group(1), len(items))
        new = re.sub(r'(<p class="hub-count">)[^<]*(</p>)', lambda m: m.group(1) + txt + m.group(2), new, count=1)
    # JS 가 꺼진 환경에서도 목록이 보이도록(글 카드는 평소 JS 가 켜져야 보이는 애니메이션 상태)
    ns = "<noscript><style>.tile.reveal{opacity:1!important;transform:none!important}</style></noscript>"
    if ns not in new:
        new = new.replace("</head>", ns + "\n</head>", 1) if "</head>" in new else \
              re.sub(r"(<style>)", lambda m: ns + "\n" + m.group(1), new, count=1)
    return rel, text, new, len(items)

def main():
    check = "--check" in sys.argv
    changed = 0
    for p in sorted(glob.glob(os.path.join(ROOT, "**", "index.html"), recursive=True)):
        if "1stock" in p: continue
        r = process(p)
        if not r: continue
        rel, old, new, n = r
        if old != new:
            changed += 1
            if not check: open(p, "w", encoding="utf-8", newline="").write(new)
        print("%-34s 글 %2d개 %s" % (rel, n, "변경" if old != new else "최신"))
    print("변경 %d개 파일%s" % (changed, " (미리보기)" if check else ""))
main()
