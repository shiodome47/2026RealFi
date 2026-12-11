#!/usr/bin/env python3
"""2026-12-11 Ethereum & Partnerships 回の原本を .turn に割る。

原本には話者ラベルも時刻もない。段落（空行区切り）が 210 あり、
1 段落の中で話者が入れ替わる箇所も多い。
CUTS … (段落番号, その段落内で新しいターンが始まる文字列, 話者)
       話者が None なら同じ話者の話題の切れ目。文字列が "" なら段落の先頭。
       文字列が "~" で始まれば、段落内の最後の出現位置を使う。
SECS … .sec（話題の見出し）を差し込む位置 → (日本語, 英語)
       キーが段落番号なら段落の先頭に、(段落番号, 文字列) なら CUTS のその切れ目の直前に差し込む。
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "episodes/2026-12-11-office-hours-ethereum/transcript.txt"

H, S = "host", "seny"

CUTS = [
    (0, "", H), (6, "", None), (12, "", None),
    (13, "Hey, hey, everybody.", S), (13, "Welcome back, Seny.", H), (13, "~Thank you.", S),
    (14, "Well, welcome to another", H),
    (16, "~Yeah, for sure.", S), (21, "", None),
    (25, "Great. So yeah.", H),
    (27, "~Sure.", S),
    (34, "Which is insane.", H), (35, "Indeed.", S), (35, "Cool.", H),
    (36, "", None),
    (37, "Sorry, apologies", S),
    (44, "", None), (53, "", None),
    (57, "", H),
    (59, "", S), (62, "So, there's three different", None),
    (73, "", H), (73, "Yeah, for sure.", S),
    (87, "", H), (87, "~Yeah.", S),
    (100, "So in terms of like TVL", H),
    (101, "Yeah, I mean, I can cover off-", S), (101, "Sorry, Seny.", H), (101, "Yeah, institutions for sure.", S),
    (118, "~Okay.", H),
    (121, "", S),
    (134, "We did a lot of kind of segueing", H),
    (135, "~Yeah.", S),
    (142, "", H),
    (143, "Yeah, no, happy to.", S), (143, "Otherwise, I might", H),
    (144, "", S),
    (158, "", H),
    (159, "Yeah, that's a great question.", S),
    (169, "", H),
    (171, "Yeah, definitely.", S),
    (179, "So a couple of questions", H),
    (181, "", S),
    (189, "That's great.", H),
    (192, "This has been really interesting", None),
    (193, "Yeah, I mean, look, I...", S),
    (194, "You're on the naughty", H), (194, "Huh? Sorry.", S), (194, "Are you on the naughty", H),
    (195, "", S),
    (202, "That's great. Thanks, Seny.", H),
    (203, "", S), (203, "Been working with", H),
    (207, "Appreciate it. Thanks for having me.", S),
    (208, "Yeah. Thanks everybody.", H),
]

SECS = {
    0: ("冒頭", "Opening"),
    16: ("自己紹介 — go-to-market とパートナーシップ", "Introductions: go-to-market and partnerships"),
    (25, "Great. So yeah."): ("RealFi をどう説明するか", "How to pitch RealFi"),
    36: ("なぜ Cardano から始め、なぜ今 Ethereum なのか", "Why Cardano first, and why Ethereum now"),
    57: ("Ethereum でいま何ができるか", "What you can do on Ethereum now"),
    73: ("AlphaGrowth とは", "Who AlphaGrowth are"),
    87: ("パートナーを選ぶ 3 つの基準", "Three tests for a partner"),
    (100, "So in terms of like TVL"): ("機関投資家と TVL", "Institutions and TVL"),
    (118, "~Okay."): ("報酬が止まっても資金を残すには", "Keeping the money after the rewards stop"),
    (134, "We did a lot of kind of segueing"): ("R-Points と RFG", "R-Points and RFG"),
    142: ("ループとそのリスク", "Looping and its risks"),
    158: ("利回り付きステーブルコインはどう育ったか", "How yield-bearing stablecoins grew"),
    169: ("データの見え方 — Token Terminal と DefiLlama", "Visibility: Token Terminal and DefiLlama"),
    (179, "So a couple of questions"): ("チャットから — 他のチェーン、使える地域", "From the chat: other chains, and where RealFi can be used"),
    (192, "This has been really interesting"): ("2027 年に向けて", "Looking ahead to 2027"),
    (202, "That's great. Thanks, Seny."): ("締め", "Closing"),
}


def paragraphs():
    text = SRC.read_text(encoding="utf-8").split("\n\n", 1)[1]   # 先頭のメモを落とす
    return [p.strip() for p in text.split("\n\n") if p.strip()]


def _pos(p, marker):
    if marker == "":
        return 0
    if marker.startswith("~"):
        return p.rfind(marker[1:])
    return p.find(marker)


def build():
    """[{"who", "paras": [...]}, ...] と、SECS を差し込む位置（turn 番号）を返す。"""
    paras = paragraphs()
    cuts = {}
    for idx, marker, who in CUTS:
        cuts.setdefault(idx, []).append((marker, who))
    sec_pos = {}
    for key, val in SECS.items():
        if isinstance(key, tuple):
            i, marker = key
            pos = _pos(paras[i], marker)
            assert pos >= 0, key
            sec_pos[(i, pos)] = val
    turns, secs_at = [], {}
    cur = None
    for i, p in enumerate(paras):
        if i in SECS:
            secs_at[len(turns)] = SECS[i]
        pieces = [(0, None)]
        for marker, who in cuts.get(i, []):
            pos = _pos(p, marker)
            assert pos >= 0, (i, marker)
            pieces.append((pos, who))
        pieces.sort(key=lambda x: x[0])
        merged = []
        for pos, who in pieces:
            if merged and merged[-1][0] == pos:
                merged[-1] = (pos, who if who is not None else merged[-1][1])
                if who is None and merged[-1][1] is None:
                    merged[-1] = (pos, "SAME")
            else:
                merged.append((pos, who))
        for k, (pos, who) in enumerate(merged):
            end = merged[k + 1][0] if k + 1 < len(merged) else len(p)
            seg = p[pos:end].strip()
            if not seg:
                continue
            starts_new = (k > 0) or (i in cuts and merged[0][0] == 0 and merged[0][1] is not None) or cur is None
            if k == 0 and i in cuts and merged[0][0] == 0 and merged[0][1] == "SAME":
                starts_new = True
                who = None
            if starts_new:
                if (i, pos) in sec_pos:
                    assert len(turns) not in secs_at, (i, pos)
                    secs_at[len(turns)] = sec_pos[(i, pos)]
                new_who = cur["who"] if (who is None or who == "SAME") and cur else who
                if new_who is None:
                    new_who = H
                cur = {"who": new_who, "paras": [seg]}
                turns.append(cur)
            else:
                cur["paras"].append(seg)
    assert len(secs_at) == len(SECS), (len(secs_at), len(SECS))
    return turns, secs_at


if __name__ == "__main__":
    turns, secs = build()
    print(len(turns), "turns", len(secs), "secs")
    for n, t in enumerate(turns):
        if n in secs:
            print("  ---", secs[n][0])
        print("%3d %-4s %s" % (n, t["who"], " // ".join(t["paras"])))
