# -*- coding: utf-8 -*-
"""推論の門 — 鼓動（ハートビート）の上で、推論を回すか回さないかを決める純粋な判定。

ご主人様（2026-11-04・逐語）:
    「ハートビートはDMNとは別にして、その上で推論を回すか回さないかの条件分岐はアルゴリズムで」

鼓動は常に回る。ここは LLM を呼ばず、状態も書かず、渡された観測だけで決める。

    種類    DMN オフ   所有者が居る   起き抜け   最短間隔の既定
    約束    回す       待つ           待つ       300 秒
    業務    回す       待つ           待つ       300 秒
    遊び    回す       待つ           待つ       600 秒
    急ぎ    回さない   回す           回す       120 秒
    気づき  回さない   待つ           待つ       300 秒
    拍      回さない   待つ           待つ       300 秒

- DMN … 入力が無い時に自分から考える一周。その旗が切ってあると、自由に考える一周は回さない。
- 所有者 … いまターンを持っている者。誰かと話している最中は、急ぎ以外は待つ。
- 約束 … エージェント自身が時刻を決めて置いた仕事。自由に考える一周を切る旗では止めない。
- 業務 … 新着（返信・スカウト・メール）への対応。命じられた仕事なので、DMN の旗では止めない
  （2026-11-06 ご主人様「ハートビートによる24時間対応体制の整備」）。
- 遊び … 用事ではない起こし方（2026-11-29）。
- 急ぎを DMN オフで止めるのは 2026-09-14 の判断（例外は命じられていない）をそのまま残したもの。

待つは捨てるではない。呼び手は理由を台帳に残して、次の拍で判定し直す。

理由（理由たち の一つ一つ）は、属性 `名` と `重さ` を持つ物なら何でもよい。
`名` の頭が 約束の頭・業務の頭・遊びの頭 なら、その種類として数える。`重さ` が "急ぎ" なら急ぎ。
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass

約束の頭 = "自分の約束:"
業務の頭 = "業務の便り:"
#: 2026-11-29 ご主人様の指示書「遊びで起きる三つの口（夢・おもちゃ箱・誘い）」。用事ではない起こし方の頭。
遊びの頭 = "遊び:"


def _秒(名: str, 既定: float) -> float:
    try:
        return float(os.environ.get(名) or 既定)
    except ValueError:
        return 既定


def 約束か(理由たち) -> bool:
    return any(str(getattr(r, "名", "")).startswith(約束の頭) for r in (理由たち or []))


def 業務か(理由たち) -> bool:
    return any(str(getattr(r, "名", "")).startswith(業務の頭) for r in (理由たち or []))


def 遊びか(理由たち) -> bool:
    return any(str(getattr(r, "名", "")).startswith(遊びの頭) for r in (理由たち or []))


def DMNの旗を越えるか(理由たち) -> bool:
    """DMN の旗で止めない理由か。判定する と、器を起こす直前の門が同じ答えを言うための一つの口。

    2026-11-06、業務の一周が器を起こす直前の門で消えた。判定する は業務を通すのに、
    その門は 約束か しか見ていなかった。門を二つにしない。
    """
    return 約束か(理由たち) or 業務か(理由たち) or 遊びか(理由たち)


def 種類(理由たち) -> str:
    """理由の列の種類。混ざっていたら 約束 > 業務 > 遊び > 急ぎ > 気づき の順で強い方を採る。"""
    if not 理由たち:
        return "拍"
    if 約束か(理由たち):
        return "約束"
    if 業務か(理由たち):
        return "業務"
    if 遊びか(理由たち):
        return "遊び"
    if any(getattr(r, "重さ", "") == "急ぎ" for r in 理由たち):
        return "急ぎ"
    return "気づき"


@dataclass(frozen=True)
class 判定:
    回す: bool
    種類: str
    訳: str


def 判定する(理由たち=None, *, DMNが入っている: bool = True, 所有者が居る: bool = False,
             起き抜け: bool = False, 前回からの秒: float = math.inf,
             最短秒: float | None = None) -> 判定:
    類 = 種類(理由たち)
    if not DMNの旗を越えるか(理由たち) and not DMNが入っている:
        return 判定(False, 類, "DMN オフ")
    if 類 != "急ぎ" and 所有者が居る:
        return 判定(False, 類, "所有者が居る")
    if 類 != "急ぎ" and 起き抜け:
        return 判定(False, 類, "起き抜け")
    if 最短秒 is not None:
        最短 = float(最短秒)
    elif 類 == "約束":
        最短 = _秒("FIO_INFERENCE_PROMISE_GAP_SEC", 300.0)
    elif 類 == "業務":
        最短 = _秒("FIO_INFERENCE_WORK_GAP_SEC", 300.0)
    elif 類 == "遊び":
        最短 = _秒("FIO_INFERENCE_PLAY_GAP_SEC", 600.0)
    elif 類 == "急ぎ":
        最短 = _秒("FIO_DMN_URGENT_GAP_SEC", 120.0)
    else:
        最短 = _秒("FIO_DMN_MIN_GAP_SEC", 300.0)
    if 前回からの秒 < 最短:
        return 判定(False, 類, f"前回から {前回からの秒:.0f} 秒（最短 {最短:.0f} 秒）")
    return 判定(True, 類, "通過")
