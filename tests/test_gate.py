# -*- coding: utf-8 -*-
from __future__ import annotations

import math
from dataclasses import dataclass

import pytest

import inference_gate as 門


@dataclass(frozen=True)
class 理由:
    名: str
    言葉: str = ""
    重さ: str = "普通"


約束 = 理由(名=f"{門.約束の頭}abc", 言葉="時刻になった")
業務 = 理由(名=f"{門.業務の頭}見張り", 言葉="新着")
遊び = 理由(名=f"{門.遊びの頭}おもちゃ箱")
急ぎ = 理由(名="ディスク", 言葉="空きが無い", 重さ="急ぎ")
気づき = 理由(名="画面", 言葉="窓が変わった")


@pytest.fixture(autouse=True)
def _既定の間隔(monkeypatch):
    for k in ("FIO_INFERENCE_PROMISE_GAP_SEC", "FIO_INFERENCE_WORK_GAP_SEC", "FIO_INFERENCE_PLAY_GAP_SEC",
              "FIO_DMN_URGENT_GAP_SEC", "FIO_DMN_MIN_GAP_SEC"):
        monkeypatch.delenv(k, raising=False)


@pytest.mark.parametrize("理由たち, 種類, 回す", [
    ([約束], "約束", True),
    ([業務], "業務", True),
    ([遊び], "遊び", True),
    ([急ぎ], "急ぎ", False),
    ([気づき], "気づき", False),
    ([], "拍", False),
])
def test_DMNオフで回るのは約束と業務と遊びだけ(理由たち, 種類, 回す):
    出 = 門.判定する(理由たち, DMNが入っている=False)
    assert (出.種類, 出.回す) == (種類, 回す)


def test_所有者が居れば急ぎだけ通る():
    assert 門.判定する([急ぎ], 所有者が居る=True).回す is True
    for 理由たち in ([約束], [業務], [遊び], [気づき], []):
        出 = 門.判定する(理由たち, 所有者が居る=True)
        assert 出.回す is False and 出.訳 == "所有者が居る"


def test_起き抜けは急ぎだけ通る():
    assert 門.判定する([急ぎ], 起き抜け=True).回す is True
    assert 門.判定する([約束], 起き抜け=True).回す is False


@pytest.mark.parametrize("理由たち, 最短", [
    ([急ぎ], 120), ([約束], 300), ([業務], 300), ([遊び], 600), ([気づき], 300), ([], 300),
])
def test_最短間隔は種類ごと(理由たち, 最短):
    assert 門.判定する(理由たち, 前回からの秒=最短 - 1).回す is False
    assert 門.判定する(理由たち, 前回からの秒=最短).回す is True


def test_最短間隔は環境変数と引数で変えられる(monkeypatch):
    monkeypatch.setenv("FIO_INFERENCE_PROMISE_GAP_SEC", "10")
    assert 門.判定する([約束], 前回からの秒=10).回す is True
    monkeypatch.setenv("FIO_INFERENCE_PROMISE_GAP_SEC", "読めない")
    assert 門.判定する([約束], 前回からの秒=299).回す is False   # 読めなければ既定へ戻る
    assert 門.判定する([約束], 前回からの秒=5, 最短秒=5).回す is True


def test_混ざった理由は強い方の種類():
    assert 門.種類([気づき, 急ぎ, 約束]) == "約束"
    assert 門.種類([気づき, 急ぎ, 業務]) == "業務"
    assert 門.種類([気づき, 急ぎ, 遊び]) == "遊び"
    assert 門.種類([気づき, 急ぎ]) == "急ぎ"
    assert 門.種類(None) == "拍"


def test_旗を越える理由は一つの口で決まる():
    assert 門.DMNの旗を越えるか([約束]) and 門.DMNの旗を越えるか([業務]) and 門.DMNの旗を越えるか([遊び])
    assert not 門.DMNの旗を越えるか([急ぎ]) and not 門.DMNの旗を越えるか(None)


def test_判定は値で状態を持たない():
    出 = 門.判定する([約束], 前回からの秒=math.inf)
    assert 出 == 門.判定(True, "約束", "通過")
    with pytest.raises(Exception):
        出.回す = False   # frozen
