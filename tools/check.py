#!/usr/bin/env python3
"""生成した HTML の検証。コミット前に必ず流す。

    python3 tools/check.py

CLAUDE.md の「完成条件」のうち、機械的に判定できるものを全部見る。
"""

import html.parser
import pathlib
import re
import sys
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

# 匿名化の漏れ検出。**回ごとに持つ。**
#
# meta.yml の chatham_house_rule が true か partial の回だけが対象。
# 公開録画の回（false。実名を残す回）はここに書かない。
# **partial の回は「残してはいけない名前」だけを書く。**残してよい実名を書くと、
# その回のページが自分の名前で落ちてしまう。
# 名前は回をまたいで衝突する（別の回では普通の単語や別人の名前として出る）ため、
# 全体を一括で検索してはいけない。新しい回で新しい名前が出たらここに足す。
NAMES = {
    "2026-07-24-office-hours-engineering": [
        "Nathan", "Jan", "Peter", "Ben", "Clay", "Lewis", "Damien", "Scoot",
        "Chris", "Frog", "Fogg", "Sean", "Tom", "NEMO", "OYSTR", "TDSP",
        "NVStake", "Strait", "Straight", "K-Man", "Dotare", "Chick",
    ],
    "2026-07-31-data-and-insights": [
        "Liam", "Vlad", "Olivier", "Oliver", "Olivia", "Shiadome", "Shiodome",
        "Yoda", "Panda", "Msku", "Junaid", "Sonny", "Larry", "John",
        "OConnor", "Connor", "Oyster", "Fluid", "KTOP", "Namu", "Strap",
        "Hedge", "Meta",
    ],
    "2026-08-06-office-hours-gtm": [
        # 話者・言及された同僚・質問者
        "Sonny", "Sunny", "Sandy", "Senny", "Vlad", "John", "David", "Harry",
        "Bashir", "Mauricio", "Rich", "ECP",
        # 公式録音の話者ラベル・呼びかけられたハンドル名
        "Ben", "Doc", "Manesh", "NB", "Paul", "Scoot", "Stakepool",
        # 第三者の実名。この回は匿名化の対象なので、公開回の人物でも役割で書く
        "Charles", "Hoskinson",
        # 経歴から個人が特定できるため業種の記述に置き換えたもの
        "UBS", "Keyrock", "Lisk", "R3", "Brexit",
    ],
    # partial の回。**残してはいけない名前だけ**を書く。
    # 話者（ホストと CEO）の実名は依頼により残しているので、ここには書かない。
    "2026-08-14-ask-the-ceo": [
        # 読み上げられた質問者
        "Louis", "Sebastian", "Funky", "Chris", "Adolf",
        # ハンドル名 "Key" も置換したが、**一覧に入れられない**。
        # 英語版まとめの見出し "Key points" と衝突して、自分のページが落ちるため。
        # 置換は手作業で行い、shared/speakers.md に記録してある。
        # 社内の人物として名前が挙がった同僚
        "Danelle", "Rob",
    ],
    # partial の回。**残してはいけない名前だけ**を書く。
    # 話者 2 名（ホストとマーケティング責任者）の実名は残しているので、ここには書かない。
    "2026-08-24-office-hours-ticker": [
        # 聴衆として名前が挙がった人
        "Mehmet", "Sebastian", "Wangris", "Patrick", "Christopher",
        "Roger", "Shiodome", "Taichi",
        # ハンドル名 "Chris" と "State Pool" も置換したが、**一覧に入れられない**。
        # "Chris" は 2026-07-24 の回の別人と綴りが同じで、
        # "State Pool" は英語版の stake pool の記述と衝突する。
        # 置換は手作業で行い、shared/speakers.md に記録してある。
        # 社内・他社で名前が挙がった人物
        "Liam", "Rupert", "Benj",
    ],
    # partial の回。**残してはいけない名前だけ**を書く。
    # 発話した 4 名（進行役・投資チーム 2 名・CEO）の実名は残しているので、ここには書かない。
    "2026-08-28-office-hours-investment-framework": [
        # 聴衆として名前が挙がった質問者
        "Shiadome", "Shiodome", "Raja",
    ],
    # 全員を匿名化した回。話した 2 名も、チャットの質問者も、社内の人物も。
    "2026-09-21-office-hours-ambassador": [
        # 話した 2 名。進行役の名前は 2 通りで呼ばれている（片方は聞き取りミスと思われる）
        "Rob", "Ben", "Grant",
        # チャットの質問者・呼びかけられたハンドル名
        "Freeholan", "Ryan", "Chris", "Christopher", "Doc", "Shiodome",
        # "John" は質問者と CEO の両方を指すので、どちらも置換した
        "John",
        # 社内で名前が挙がった人物
        "Patrick", "Sunny",
        # 名前が挙がったステークプール
        "Straight", "Oyster",
    ],
    # partial の回。**残してはいけない名前だけ**を書く。
    # 発話した 2 名（進行役と Head of Product）の実名は残しているので、ここには書かない。
    "2026-10-09-office-hours-mainnet": [
        # チャットの質問者・ステージに上がった人・呼びかけられたハンドル名
        "Pegasus", "Thomas", "Wolfden", "CVDM", "Chris", "Louie",
        # 質問者の所属として挙がったステークプール
        "Mumpu",
        # 社内で名前が挙がった人物（法人構成の相談先、サービス・サファリに送った同僚）
        "Sahil", "Rob",
        # GIF の題材として挙がった人物名
        "Galleska",
        # ハンドル名 "Has" も置換したが、**一覧に入れられない**。
        # 英語の文頭の "Has" と衝突するため。置換は手作業で行い、shared/speakers.md に記録してある。
    ],
    # partial の回。**残してはいけない名前だけ**を書く。
    # 発話した 2 名（進行役とデータ責任者）の実名は残しているので、ここには書かない。
    # #10 の Head of Product への言及も実名のままなので書かない。
    "2026-11-06-office-hours-money-flows": [
        # 冒頭の点呼・チャット・ステージで名前が挙がった聴衆（ハンドル名を含む）
        "Wangris", "Christopher", "Pegasus", "Cipher", "Ryan", "Sandy", "RTTM",
        "Shadamay", "Louis", "Luis", "Sebastian", "Grim", "James", "Meidinger",
        "Blockjock", "Jock", "Jack", "Nuff", "nufnuf", "Panda", "Rosa", "Dotare",
        # 社内で名前が挙がった人物
        "Cindy", "Sunny",
        # 進行役が 1 か所だけ別の名前で呼んだ聞き取り（Liam に直した）
        "William",
    ],
    # partial の回。**残してはいけない名前だけ**を書く。
    # 発話した 2 名（進行役と GTM 責任者）の実名は残しているので、ここには書かない。
    "2026-12-11-office-hours-ethereum": [
        # 冒頭の挨拶とチャットで名前が挙がった聴衆（ハンドル名を含む）
        "Shiodome", "Ryan", "Pegasus", "Louis", "Cipher", "Wangus", "Bleeter",
        "Jinjo7", "Wangris",
        # 社内で名前が挙がった人物（CEO、投資チームの 2 人、同僚 2 人）
        "John", "David", "Harry", "Rob", "Patrick",
        # 登壇者の名前の聞き取り違い（告知の綴りに直した）。残っていたら直し漏れ
        "Sunny",
    ],
    "2026-08-11-masumi-ai-forum": [
        # 話者・チャットで発言した参加者
        "Patrick", "Sharan", "Scott", "Kelly", "Sandro",
        "Edgar", "Eris", "Jacob", "Umar", "Ken",
        # 第三者として名前が挙がった人物。役割に置き換えた
        "Hoskinson", "Dorsey",
        # 所属・役職から個人が特定できるため置き換えたもの
        "utxo AG", "Hydra team", "IEO",
    ],
}

# 回をまたぐファイル（shared/ や README）はどの回の名前も残っていてはいけない。
SHARED_NAMES = sorted({n for names in NAMES.values() for n in names})

# ただし、公開録画の回で名前が出ている第三者は、回をまたぐファイルにも書いてよい。
# 匿名化したファーストネームと綴りがぶつかるだけで、別人。
# 「この文字列そのもの」を除いてから検索する。フルネームだけを許可すること。
SHARED_ALLOW = [
    "Ben Lam",           # Ben Lamm（Colossal 創業者）— 誤変換表に載せている
    "Ben Lamm",
    "Peter Thiel",
    "Charles Hoskinson", # 2026-07-26 の回のゲスト。フルネームでのみ許可する
]

VOID = {"meta", "link", "br", "hr", "img", "input", "source"}
SELF = {"path", "rect", "line", "circle", "polygon", "use", "stop", "polyline", "ellipse"}

problems = []
notices = []


def fail(where, msg):
    problems.append("%s: %s" % (where, msg))


def warn(where, msg):
    """落としはしないが、読みにくさとして報告するもの。"""
    notices.append("%s: %s" % (where, msg))


class TagCheck(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.errors = []

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_starttag(self, tag, attrs):
        if tag in VOID or tag in SELF:
            return
        self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in SELF:
            return
        if not self.stack:
            self.errors.append("余分な </%s>" % tag)
        elif self.stack[-1] != tag:
            self.errors.append("</%s> が来るべき箇所に </%s>（%d 行目）"
                               % (self.stack[-1], tag, self.getpos()[0]))
        else:
            self.stack.pop()


def check_page(path):
    rel = path.relative_to(ROOT)
    text = path.read_text()

    parser = TagCheck()
    parser.feed(text)
    for err in parser.errors[:5]:
        fail(rel, "タグの対応が崩れている — " + err)
    if parser.stack:
        fail(rel, "閉じていないタグ: %s" % parser.stack)

    ids = re.findall(r'\sid="([^"]+)"', text)
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        fail(rel, "id が重複: %s" % ", ".join(dupes))

    markers = re.findall(r'<marker id="([^"]+)"', text)
    if len(markers) != len(set(markers)):
        fail(rel, "SVG の marker id が重複している（矢印が別の図に化ける）")

    # 画像（解説のイラスト）は、ファイルがあること・代わりの文（alt）があることを見る
    for tag in re.findall(r"<img\b[^>]*>", text):
        m = re.search(r'src="([^"]+)"', tag)
        if not m:
            fail(rel, "img に src がない")
            continue
        src = m.group(1)
        if not src.startswith(("http", "data:")) and not (path.parent / src).exists():
            fail(rel, "画像がない: %s" % src)
        if not re.search(r'alt="[^"]+"', tag):
            fail(rel, "画像に alt がない: %s" % src[:40])

    for href in re.findall(r'href="([^"]+)"', text):
        if href.startswith(("http", "mailto")):
            continue
        if href.startswith("#"):
            if href[1:] not in ids:
                fail(rel, "アンカー %s の飛び先がない" % href)
            continue
        # 別の回の節へ飛ぶリンク（../slug/#id）は、ファイルの存在と id の両方を見る
        base, _, frag = href.partition("#")
        target = (path.parent / base).resolve()
        if target.is_dir():
            target = target / "index.html"
        if not target.exists():
            fail(rel, "リンク切れ: %s" % href)
        elif frag and target.suffix == ".html" and \
                not re.search(r'\sid="%s"' % re.escape(frag), target.read_text()):
            fail(rel, "リンク先に id がない: %s" % href)

    for fig in re.findall(r'<div class="fig">.*?</div>', text, re.S):
        for svg in re.findall(r"<svg\b[^>]*>", fig):
            if "role=" not in svg or "aria-label=" not in svg:
                fail(rel, "図の SVG に role / aria-label がない")
                break

    # ナビは末尾に置く
    if 'class="docnav"' in text and text.index('class="docnav"') < len(text) * 0.5:
        fail(rel, "docnav がページ前半にある（末尾に置く）")

    # 配色と言語の切り替え手段
    if "theme-toggle" not in text:
        fail(rel, "配色トグルがない")
    if "lang-toggle" not in text:
        fail(rel, "言語トグルがない")

    # 図はタップで拡大できるようにする（スマホでは図の文字が本文の半分ほどに縮むため）
    if 'class="fig"' in text and "fig-zoom" not in text:
        fail(rel, "図があるのに拡大の仕組み（fig-zoom.js）を読み込んでいない")

    return text


# 図の文字が箱や viewBox からはみ出していないかを、字幅の概算で調べる。
# 実際のフォントで測るわけではないので厳密ではないが、
# 「文字が隠れる」ほどの食い違いは十分に拾える。
FONT = {"d-t": 14.0, "d-s": 11.5}


def text_width(text, size, bold):
    """全角は size、半角は size の約半分として概算する。"""
    w = 0.0
    for ch in text:
        if unicodedata.east_asian_width(ch) in ("W", "F", "A"):
            w += size
        else:
            w += size * (0.56 if bold else 0.5)
    return w


def check_svg_fit(path):
    rel = path.relative_to(ROOT)
    body_re = re.compile(r'<svg[^>]*viewBox="0 0 (\d+) (\d+)"[^>]*>(.*?)</svg>', re.S)
    rect_re = re.compile(
        r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"'
        r'[^>]*?class="(d-box[^"]*)"')
    text_re = re.compile(r'<text x="([\d.]+)" y="([\d.]+)" class="([^"]*)"([^>]*)>([^<]*)</text>')

    for vw, _vh, body in body_re.findall(path.read_text()):
        vw = int(vw)
        boxes = []
        for m in rect_re.finditer(body):
            x, y, w, h = (float(v) for v in m.group(1, 2, 3, 4))
            if h > 0:                      # 高さ 0 の飾り罫は判定しない
                boxes.append((x, y, w, h))

        for m in text_re.finditer(body):
            x, y = float(m.group(1)), float(m.group(2))
            cls, attrs, txt = m.group(3), m.group(4), m.group(5)
            bold = "d-t" in cls.split()
            w = text_width(txt, FONT["d-t"] if bold else FONT["d-s"], bold)
            if 'text-anchor="middle"' in attrs:
                x0 = x - w / 2
            elif 'text-anchor="end"' in attrs:
                x0 = x - w
            else:
                x0 = x
            x1 = x0 + w

            if x1 > vw - 2 or x0 < 2:
                fail(rel, "図の文字が viewBox からはみ出す（%.0f–%.0f / 幅 %d）: %s"
                     % (x0, x1, vw, txt[:30]))
                continue
            for (rx, ry, rw, rh) in boxes:
                if not (ry - 4 <= y <= ry + rh + 4):
                    continue
                if x0 >= rx - 2 and x1 <= rx + rw + 2:     # 箱の中に収まっている
                    continue
                if x1 > rx and x0 < rx + rw:               # 箱に食い込んでいる
                    fail(rel, "図の文字が箱に重なる（文字 %.0f–%.0f / 箱 %.0f–%.0f）: %s"
                         % (x0, x1, rx, rx + rw, txt[:30]))
                    break


def read_series():
    """shared/series.yml を読む。2 階層しかないので素朴に読む。"""
    series, cur = {}, None
    for line in (ROOT / "shared" / "series.yml").read_text().split("\n"):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line[0].isspace():
            cur = line.split(":")[0].strip()
            series[cur] = {}
        elif cur:
            k, _, v = line.strip().partition(":")
            series[cur][k.strip()] = v.split("#")[0].strip()
    return series


def field(text, name):
    m = re.search(r"^%s:\s*(.*)$" % re.escape(name), text, re.M)
    return m.group(1).split("#")[0].strip() if m else None


def check_series():
    """シリーズの定義と、ページに出ている通し番号が食い違っていないか。"""
    series = read_series()
    index = (DOCS / "index.html").read_text()
    seen = {}

    for meta in sorted(ROOT.glob("episodes/*/meta.yml")):
        slug, text = meta.parent.name, meta.read_text()
        rel = meta.relative_to(ROOT)

        sid = field(text, "series")
        if sid not in series:
            fail(rel, "series が shared/series.yml にない: %r" % sid)
            continue
        spec = series[sid]
        numbered = spec.get("numbered") == "true"
        no = field(text, "series_no")

        if numbered and not no:
            fail(rel, "%s は通し番号を振るシリーズだが series_no がない" % sid)
        if not numbered and no:
            fail(rel, "%s は通し番号を振らないシリーズなのに series_no がある" % sid)
        if numbered and no:
            if (sid, no) in seen:
                fail(rel, "series_no %s が %s と重複している" % (no, seen[(sid, no)]))
            seen[(sid, no)] = slug

        # ページのヘッダー。番号を振るシリーズは「シリーズ名 #番号」に固定する。
        # 振らないシリーズの見出しは番組名なので（例: A Dose of Alpha）中身は問わず、
        # 通し番号が紛れ込んでいないかだけ見る。
        want = "%s #%s" % (spec.get("title_ja", ""), no) if numbered and no else None
        for page in sorted((DOCS / slug).glob("*.html")):
            if page.name == "standalone.html":
                continue          # 3 ページから組み直すので元が正しければ正しい
            got = re.search(r'<p class="eyebrow">([^<]*)</p>', page.read_text())
            if not got or not got.group(1).strip():
                fail(page.relative_to(ROOT), "eyebrow がない")
            elif want and got.group(1).strip() != want:
                fail(page.relative_to(ROOT),
                     "eyebrow が meta.yml と違う: %r（期待 %r）" % (got.group(1).strip(), want))
            elif not want and re.search(r"#\d", got.group(1)):
                fail(page.relative_to(ROOT),
                     "通し番号を振らないシリーズなのに eyebrow に番号がある: %r" % got.group(1).strip())

        # 一覧ページのカードにも同じ番号が出ていること
        card = re.search(r'<a class="card" href="\./%s/">(.*?)</a>' % re.escape(slug),
                         index, re.S)
        if not card:
            fail("docs/index.html", "%s のカードがない" % slug)
        elif numbered and no:
            if '<p class="card-no">#%s</p>' % no not in card.group(1):
                fail("docs/index.html", "%s のカードに #%s が出ていない" % (slug, no))
        elif 'class="card-no"' in (card.group(1) if card else ""):
            fail("docs/index.html", "%s は通し番号を振らないシリーズなのに番号が出ている" % slug)


def main():
    pages = sorted(DOCS.rglob("*.html"))
    if not pages:
        print("docs/ に HTML がない")
        return 1

    for page in pages:
        check_page(page)

    # まとめページは見出しごとに deck を持つこと
    for summary in sorted(DOCS.glob("*/index.html")):
        text = summary.read_text()
        rel = summary.relative_to(ROOT)
        heads = re.findall(r"<h2\b([^>]*)>", text)
        body_heads = [h for h in heads if "id=" in h]
        if len(body_heads) < len(heads) - 2:      # .tldr / .card 内の h2 は除外
            fail(rel, "id のない <h2> がある（目次から飛べない）")
        if text.count('class="deck"') < len(body_heads):
            fail(rel, "deck（見出し直下の 1 行要約）が足りない: h2 %d 個に対し %d 個"
                 % (len(body_heads), text.count('class="deck"')))
        if len(body_heads) >= 6 and 'class="toc"' not in text:
            fail(rel, "節が %d 個あるのに目次がない" % len(body_heads))
        if 'class="fig"' not in text:
            fail(rel, "図が 1 つもない")
        check_svg_fit(summary)

        # まとめは日英そろっていること
        if 'class="l-en"' not in text:
            fail(rel, "英語版のまとめがない")
        else:
            ja_block = text.split('<div class="l-ja">')[1].split('<div class="l-en"')[0]
            en_block = text.split('<div class="l-en" lang="en">')[1].split("<!--/content-->")[0]
            # 言語ブロックの取り違え。日英を**同じ文字列で置換すると起きる**
            # （置換後の文字列に同じ目印が残っていると、2 回目が 1 回目の中に入る）。
            # 日本語ブロックに**日本語をひとつも含まない段落**があれば、
            # 英語版が紛れ込んでいる。逆も同じ。
            #
            # `.term-name`（用語の見出し）は日本語版でも英語のままなので除く。
            for block, tag, want in ((ja_block, "日本語", True), (en_block, "英語", False)):
                for m in re.finditer(r"<p([^>]*)>(.*?)</p>", block, re.S):
                    if "term-name" in m.group(1):
                        continue
                    body = re.sub(r"<[^>]+>", "", m.group(2)).strip()
                    if len(body) < 12:            # 短い断片は判定しない
                        continue
                    has_ja = bool(re.search(r"[ぁ-んァ-ヶ一-龥]", body))
                    if has_ja is not want:
                        fail(rel, "%s版のブロックに%sの段落がある（言語ブロックの取り違え）: %s"
                             % (tag, "英語だけ" if want else "日本語", body[:40]))
                        break

            for cls in ("fig", "qa", "term", "deck"):
                n_ja = ja_block.count('class="%s"' % cls)
                n_en = en_block.count('class="%s"' % cls)
                if n_ja != n_en:
                    fail(rel, ".%s の数が日英で違う（ja=%d / en=%d）" % (cls, n_ja, n_en))
            for block, tag in ((ja_block, "日本語"), (en_block, "英語")):
                # 飛び先は同じ言語のブロックの中に限る（節見出しのほか、解説の中の小見出しも可）。
                # 日本語の本文から英語版の id に飛ぶような取り違えを落とす
                hs = re.findall(r'\sid="([^"]+)"', block)
                anchors = [a[1:] for a in re.findall(r'href="(#[^"]+)"', block)]
                missing = [a for a in anchors if a not in hs]
                if missing:
                    fail(rel, "%s版のページ内リンクの飛び先が同じ言語のブロックにない: %s" % (tag, ", ".join(missing)))

    # 英語全文と日本語全文は同じ分割にする
    for en in sorted(DOCS.glob("*/transcript-en.html")):
        ja = en.parent / "transcript-ja.html"
        if not ja.exists():
            fail(en.relative_to(ROOT), "対応する日本語全文がない")
            continue
        a, b = en.read_text(), ja.read_text()
        for cls in ("turn", "sec"):
            n_en, n_ja = a.count('class="%s"' % cls), b.count('class="%s"' % cls)
            if n_en != n_ja:
                fail(en.parent.relative_to(ROOT),
                     ".%s の数が英日で違う（en=%d / ja=%d）" % (cls, n_en, n_ja))

    check_series()

    # 実名の残存。回ごとに切り替える。
    #
    # chatham_house_rule は 3 値。
    #   true    … 全員の実名を落とす。NAMES にはその回の全員を入れる
    #   partial … 一部の実名を残す（登壇者は実名、質問者は匿名など）。
    #             **NAMES には「残してはいけない名前」だけ**を入れる
    #   false   … 公開録画。実名を残すので走査しない
    chatham = {}
    for meta in sorted(ROOT.glob("episodes/*/meta.yml")):
        slug, rel = meta.parent.name, meta.relative_to(ROOT)
        mode = field(meta.read_text(), "chatham_house_rule") or "false"
        if mode not in ("true", "false", "partial"):
            fail(rel, "chatham_house_rule は true / partial / false のどれか: %r" % mode)
        chatham[slug] = mode in ("true", "partial")
        if chatham[slug] and slug not in NAMES:
            fail(rel, "実名を落とす回だが tools/check.py の NAMES にない")

    def names_for(path):
        """このファイルに対して検索すべき名前のリスト。None なら対象外。"""
        parts = path.relative_to(ROOT).parts
        if parts[0] in ("episodes", "docs") and len(parts) > 2:
            slug = parts[1]
            if not chatham.get(slug, False):
                return None            # 公開録画の回。実名を残してよい
            return NAMES.get(slug, [])
        return SHARED_NAMES            # shared/・README・一覧ページなど

    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or ".git/" in str(path) or "tools/" in str(path):
            continue
        if path.suffix not in (".html", ".md", ".txt", ".yml", ".srt"):
            continue
        targets = names_for(path)
        if targets is None:
            continue
        text = path.read_text()
        if targets is SHARED_NAMES:
            for allowed in SHARED_ALLOW:
                text = text.replace(allowed, "")
        for name in targets:
            if re.search(r"(?<![A-Za-z])" + re.escape(name) + r"(?![A-Za-z])", text):
                fail(path.relative_to(ROOT), "実名が残っている: %s" % name)

    # 配色は必ず変数経由。直値が混ざるとテーマ追従が壊れる
    css = (DOCS / "assets" / "style.css").read_text()
    body = re.sub(r":root(\[[^\]]+\])?\s*\{[^}]*\}", "", css)
    body = re.sub(r"@media \(prefers-color-scheme[^{]*\{(?:[^{}]|\{[^}]*\})*\}", "", body)
    body = re.sub(r"@media print\s*\{(?:[^{}]|\{[^}]*\})*\}", "", body)
    for literal in re.findall(r"#[0-9a-fA-F]{3,8}\b", body):
        fail("docs/assets/style.css", "配色トークンの外で色を直書きしている: %s" % literal)

    # 太字が面になっていないか。**落としはしないが数えて出す。**
    # 太字は「目が行き先を見つけるための印」なので、段落の半分を超えると
    # 印として働かなくなり、文字の壁になる。
    for summary in sorted(DOCS.glob("*/index.html")):
        rel = summary.relative_to(ROOT)
        heavy = 0
        for m in re.finditer(r"<(p|li)[^>]*>(.*?)</\1>", summary.read_text(), re.S):
            body = m.group(2)
            plain = re.sub(r"<[^>]+>", "", body)
            if len(plain) < 60:
                continue
            bold = sum(len(re.sub(r"<[^>]+>", "", b))
                       for b in re.findall(r"<strong>(.*?)</strong>", body, re.S))
            if bold / len(plain) > 0.5:
                heavy += 1
        if heavy:
            warn(rel, "太字が半分を超える段落が %d 箇所（読み手には文字の壁になる）" % heavy)

    if problems:
        print("NG — %d 件\n" % len(problems))
        for p in problems:
            print("  " + p)
        return 1

    print("OK — %d ページを検証" % len(pages))
    if notices:
        print("\n気になるところ — %d 件（落としてはいない）\n" % len(notices))
        for n in notices:
            print("  " + n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
