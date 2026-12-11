#!/usr/bin/env python3
"""3 ページを 1 ファイルにまとめた standalone.html を組み立て直す。

    python3 tools/build_standalone.py <slug> [<slug> ...]

引数がなければ docs/ 配下で standalone.html を持つ回をすべて作り直す。
中身はそのまま docs/<slug>/ の 3 ページから取り直すので、
まとめや全文を直したら必ずこれを流す。
"""

import base64
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
CSS = (DOCS / "assets" / "style.css").read_text().strip()
# 図をタップで拡大する処理。通常のまとめページは ../assets/fig-zoom.js を読み込むが、
# standalone.html は 1 ファイルで完結させるので中身を埋め込む。
FIG_ZOOM = (DOCS / "assets" / "fig-zoom.js").read_text().strip()

# standalone.html にだけ要るスタイル。通常の 3 ページでは使わないので
# style.css には入れず、ここで足す。
EXTRA_CSS = """/* ===== 単一ページ版（1 ファイル完結）用の追加 ===== */
.part { scroll-margin-top: 1.5rem; }
.part + .part { margin-top: 5rem; }
.part-head {
  display: flex; align-items: baseline; gap: .8rem; flex-wrap: wrap;
  margin: 0 0 2rem; padding: .9rem 0 .8rem;
  border-top: 2px solid var(--accent); border-bottom: 1px solid var(--border);
}
.part-head h2 { border: none; padding: 0; margin: 0; font-size: 1.35rem; color: var(--text); }
.part-head h2::before { display: none; }
.part-head span { font-size: .8125rem; color: var(--text-muted); }
.part > .l-ja > .thesis:first-child, .part > .l-en > .thesis:first-child { margin-top: 0; }

/* 全文は畳んでおく。開くまでは、このページはまとめだけの長さで開く。 */
details.part { display: block; }
details.part > summary.part-head { cursor: pointer; list-style: none; margin: 0; }
details.part > summary.part-head::-webkit-details-marker { display: none; }
details.part[open] > summary.part-head { margin-bottom: 2rem; }
details.part > summary.part-head::after {
  content: "開く"; margin-left: auto; white-space: nowrap;
  font-size: .75rem; color: var(--accent);
  border: 1px solid var(--accent); border-radius: 999px; padding: .15rem .75rem;
}
details.part[open] > summary.part-head::after { content: "閉じる"; }
:root[data-lang="en"] details.part > summary.part-head::after { content: "Open"; }
:root[data-lang="en"] details.part[open] > summary.part-head::after { content: "Close"; }
details.part > summary.part-head:hover { background: var(--surface-alt); }
details.part > summary.part-head:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.jump {
  display: flex; flex-wrap: wrap; align-items: baseline; gap: .3rem 1.1rem;
  margin: 3.5rem 0 0; padding-top: 1.3rem;
  border-top: 1px solid var(--border); font-size: .8125rem;
}
.jump-label { width: 100%; font-size: .75rem; color: var(--text-muted); margin-bottom: .45rem; }
.jump a { color: var(--text-muted); text-decoration: none; }
.jump a:hover, .jump a:focus-visible { color: var(--accent); text-decoration: underline; }
.jump a:focus-visible { outline: 2px solid var(--accent); outline-offset: 3px; border-radius: 2px; }
@media (prefers-reduced-motion: no-preference) { html { scroll-behavior: smooth; } }"""


def content(path):
    t = path.read_text()
    body = t.split("<!--content-->")[1].split("<!--/content-->")[0].strip()
    body = body.replace('href="./transcript-en.html"', 'href="#en"')
    body = body.replace('href="./transcript-ja.html"', 'href="#ja"')
    return body.replace('href="./"', 'href="#summary"')


def between(text, start, end):
    return text[text.index(start):text.index(end)].strip()


MIME = {".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg", ".svg": "image/svg+xml"}


def inline_images(html, d):
    """まとめページの画像（相対パス）を data URI にして埋め込む。standalone.html を 1 ファイルで完結させるため。"""
    def rep(m):
        src = m.group(1)
        if src.startswith(("http", "data:", "/")):
            return m.group(0)
        f = (d / src).resolve()
        data = base64.b64encode(f.read_bytes()).decode()
        return '<img src="data:%s;base64,%s"' % (MIME[f.suffix.lower()], data)
    return re.sub(r'<img src="([^"]+)"', rep, html)


def build(d):
    idx = d.joinpath("index.html").read_text()
    title = re.search(r"<title>(.*?)</title>", idx, re.S).group(1)
    script = re.search(r"<script>.*?</script>", idx, re.S).group(0)
    tools = between(idx, '<div class="page-tools">', '<p class="eyebrow">')
    head = between(idx, '<p class="eyebrow">', "<!--content-->")
    # meta の <span> を 1 行に詰める
    head = re.sub(r">\s*\n\s*<span", "><span", head)

    meta = ROOT / "episodes" / d.name / "meta.yml"
    meta_text = meta.read_text() if meta.exists() else ""
    chatham = "chatham_house_rule: true" in meta_text
    m = re.search(r"^\s*video:\s*(https?://\S+)", meta_text, re.M)
    source_link = ""
    if m:
        source_link = ('\n  <a href="%s"><span class="l-ja">元の録画</span>'
                       '<span class="l-en">Original recording</span></a>' % m.group(1))
    if chatham and "product_names_corrected: true" in meta_text:
        # 匿名化に加えてプロダクト名の誤変換を直している回
        en_label = "匿名化とプロダクト名の修正以外は未編集"
        en_label_en = "Unedited apart from anonymisation and product-name fixes"
    elif chatham:
        en_label, en_label_en = "匿名化以外は未編集", "Unedited apart from anonymisation"
    else:
        en_label = "固有名詞の誤変換を修正済み"
        en_label_en = "Obvious proper-noun misrecognitions corrected"

    # standalone は 1 ファイルで配られるので、扱いの断りをフッターにも入れる
    if chatham:
        note_ja = "このコールはチャタムハウスルールで運用されています。発言者の氏名は記載していません。"
        note_en = "These calls run under the Chatham House Rule, so no speaker is named."
    else:
        note_ja = ("この回は公開されている録画にもとづくため、チャタムハウスルールの対象ではなく、"
                   "発言者は実名のまま扱っています。")
        note_en = ("This session is based on a publicly published recording, so it is not covered "
                   "by the Chatham House Rule and the speakers are named.")

    foot = re.search(r"<footer>(.*?)</footer>", idx, re.S).group(1).strip()
    foot = foot.replace('</span><span class="l-en">', '<br>%s</span><span class="l-en">' % note_ja, 1)
    foot = foot.replace("</span></p>", "<br>%s</span></p>" % note_en, 1)

    # スマホで開いたときにパソコン用の幅のまま縮まないよう、表示幅を端末に合わせる
    page = f"""<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{title and f"<title>{title}</title>"}
<style>
{CSS}

{EXTRA_CSS}
</style>

<div class="wrap" id="top">

{script}

<script>
// 全文は畳んであるので、リンクや印刷で中に入るときは開いておく。
(function () {{
  function openTo(el) {{
    while (el) {{
      if (el.tagName === 'DETAILS') el.open = true;
      el = el.parentElement;
    }}
  }}
  function openHash() {{
    if (!location.hash) return;
    try {{ openTo(document.querySelector(location.hash)); }} catch (e) {{}}
  }}
  window.addEventListener('hashchange', openHash);
  window.addEventListener('DOMContentLoaded', openHash);
  window.addEventListener('beforeprint', function () {{
    var all = document.querySelectorAll('details');
    for (var i = 0; i < all.length; i++) all[i].open = true;
  }});
}})();
</script>

{tools}

{head}

<section class="part" id="summary">
{content(d / "index.html")}
</section>

<details class="part" id="ja">
<summary class="part-head"><h2><span class="l-ja">日本語全文</span><span class="l-en">Full transcript — Japanese</span></h2><span><span class="l-ja">英語全文を通しで訳したもの</span><span class="l-en">A translation of the English original</span></span></summary>
{content(d / "transcript-ja.html")}
</details>

<details class="part lang-en" id="en">
<summary class="part-head"><h2><span class="l-ja">英語全文（原文）</span><span class="l-en">Full transcript — English original</span></h2><span><span class="l-ja">{en_label}</span><span class="l-en">{en_label_en}</span></span></summary>
{content(d / "transcript-en.html")}
</details>

<nav class="jump" aria-label="Page navigation">
  <span class="jump-label"><span class="l-ja">このページ 1 枚に、まとめ・日本語全文・英語全文（原文）の 3 つが入っています。</span><span class="l-en">This single page holds all three: the summary, the Japanese transcript, and the English original.</span></span>
  <a href="#summary"><span class="l-ja">まとめ</span><span class="l-en">Summary</span></a>
  <a href="#ja"><span class="l-ja">日本語全文</span><span class="l-en">Full transcript (Japanese)</span></a>
  <a href="#en"><span class="l-ja">英語全文（原文）</span><span class="l-en">Full transcript (English original)</span></a>
  <a href="#top"><span class="l-ja">↑ 先頭へ</span><span class="l-en">↑ Back to top</span></a>{source_link}
</nav>

<footer>
{foot}
</footer>

</div>

<script>
{FIG_ZOOM}
</script>
"""
    page = inline_images(page, d)
    d.joinpath("standalone.html").write_text(page)
    print("%s/standalone.html — %d bytes" % (d.name, len(page)))


def main(argv):
    slugs = argv or [p.parent.name for p in sorted(DOCS.glob("*/standalone.html"))]
    for slug in slugs:
        build(DOCS / slug)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
