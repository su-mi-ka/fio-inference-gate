# fio-inference-gate

エージェントの鼓動（ハートビート）の上で、**推論を回すか回さないか**を決める純粋な判定です。
LLM を呼ばず、状態も書かず、渡された観測だけで決めます。

A pure function that decides whether an agent's heartbeat should wake the model this tick.
It never calls an LLM and writes no state: it only looks at the observations you pass in.

自律エージェント「フィオ」の中で使っている部品を、そのまま切り出した物です。

## 使い方

```python
from dataclasses import dataclass
import inference_gate as 門

@dataclass
class 理由:
    名: str
    重さ: str = "普通"

出 = 門.判定する([理由(名="自分の約束:朝のまとめ")],
               DMNが入っている=False, 所有者が居る=False, 起き抜け=False, 前回からの秒=900)
print(出)   # 判定(回す=True, 種類='約束', 訳='通過')
```

| 種類 | DMN オフ | 所有者が居る | 起き抜け | 最短間隔の既定 | 環境変数 |
|---|---|---|---|---|---|
| 約束 | 回す | 待つ | 待つ | 300 秒 | `FIO_INFERENCE_PROMISE_GAP_SEC` |
| 業務 | 回す | 待つ | 待つ | 300 秒 | `FIO_INFERENCE_WORK_GAP_SEC` |
| 遊び | 回す | 待つ | 待つ | 600 秒 | `FIO_INFERENCE_PLAY_GAP_SEC` |
| 急ぎ | 回さない | 回す | 回す | 120 秒 | `FIO_DMN_URGENT_GAP_SEC` |
| 気づき | 回さない | 待つ | 待つ | 300 秒 | `FIO_DMN_MIN_GAP_SEC` |
| 拍（理由なし） | 回さない | 待つ | 待つ | 300 秒 | `FIO_DMN_MIN_GAP_SEC` |

- 理由は、属性 `名` と `重さ` を持つ物なら何でも渡せます。`名` の頭が `自分の約束:` `業務の便り:` `遊び:` なら、その種類です。`重さ` が `"急ぎ"` なら急ぎです。
- 理由が混ざっていたら、約束 > 業務 > 遊び > 急ぎ > 気づき の順で強い方を採ります。
- 「待つ」は捨てることではありません。呼び手が理由を残して、次の拍で判定し直します。
- DMN は、入力が無い時に自分から考える一周のことです。

## テスト

```
pip install -e .[dev]
pytest
```

依存はありません（標準ライブラリだけ）。

## License

MIT
