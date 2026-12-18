# 動画工場（factory）：台本の JSON 1つ → 縦型ショート1本

量産用の仕組みです。1本につき `specs/<id>.json` を1つ書くと、ナレーションの音声合成・字幕・図解・効果音・BGM・書き出し・検査までを自動で行います。
見た目と音は NEXT01〜05（`../next-shorts/`）と同じです（画面いっぱいの写真、上の見出し、中央の図、下の全文字幕、強めの効果音、軽いドラムのBGM）。

**費用はかかりません。** 音声合成は無料の Kokoro か VOICEVOX、効果音・BGMはプログラムで生成、背景は既存の画像（`../IMAGES.md`）、書き出しはこのマシンの ffmpeg です。

## 使い方

```
cd media/factory
bash setup.sh                                  # 新しい環境で最初に1回（フォント・Python部品・Kokoro・VOICEVOX・音声認識モデル）
cd src
python3 factory.py build ../specs/F001_high_income.json         # 1本
python3 factory.py build ../specs/*.json                        # まとめて（_template.json は除いて指定）
python3 factory.py preview ../specs/F001_high_income.json 0.5 3 6   # 指定した秒のコマを一覧に（build の後）
python3 factory.py qa F001_high_income         # 書き出しの検査だけやり直す
python3 factory.py hear F001_high_income       # 合成音声を音声認識にかけ、台本と比べる
python3 factory.py types                       # シーンの型・背景・BGM の一覧
```

`build` で `out/<id>.mp4` と `out/<id>.srt`（字幕）ができ、続けて2つの検査が自動で走ります。

- **書き出しの検査（qa）**：解像度、長さ、音量、最大音量、黒い画面、1.2秒以上の無音、1秒以上の静止、3行になる字幕
- **読み上げの検査（hear）**：合成音声を音声認識にかけ、行ごとに台本との一致度を出す。音声認識は漢字を聞き違える（求人→旧人 など）ので、低い行は「確認する」目印

## 台本（spec）の書き方

`specs/_template.json` に全項目の説明があります。最低限はこれだけです。

```json
{
 "id": "F003_example",
 "topic": "未経験転職｜○○の見方",
 "voice": {"engine": "voicevox", "voice": 11, "speed": 1.4},
 "bgm": "drive",
 "scenes": [
  {"type": "hook", "headline": "見出し\n{強調}", "big": "{大きな数字}", "lines": ["ナレーション1行目"]},
  {"type": "checklist", "telop": "確認する{3つ}", "items": ["{項目}1", "{項目}2", "{項目}3"], "lines": ["1つ目", "2つ目", "3つ目"]},
  {"type": "cta", "kind": "save", "telop": "見返せるよう{保存}", "lines": ["保存して見返そう。"]}
 ]
}
```

- `lines` はナレーションの文で、そのまま全文字幕になります。読み方を変えたいときは `{"text": "字幕", "say": "よみかた"}`
- 図の要素は、その行が読まれ始めた瞬間に出ます（`at` で行の番号を指定。`0.5` なら1行目の途中）
- シーンの型：`hook`（冒頭。`center: true` で問いを画面中央に大きく、`card` で求人の一言などの吹き出し）、`compare`（2つを比べる）、`breakdown`（内訳の帯グラフ）、`checklist`、`steps`（手順）、`cards`（条件カード。`vs` で間に記号）、`quote`（吹き出し）、`big`（締めの一言）、`flow`（箱と矢印の流れ。`rows` で1〜2段）、`calc`（計算を1行ずつ）、`memo`（スマホのメモに1行ずつ）、`build`（回答や志望動機を一文ずつ組み立てる）、`cta`（`save`＝保存／`link`＝プロフィールのリンク／`line`＝MakeCareerの無料相談・プロフィールのLINE）
- 字幕を1文の途中で分けるときは `|` を入れる（例：`"販売で、お客さまの希望を聞いて|商品を提案していた。"`）。VOICEVOX では、分ける時刻を AudioQuery のモーラの長さから求める（文字数の割り算ではない）
- 別のフォルダに出力するシリーズは `MC_PROJECT=<フォルダ>` を付けて実行する（narration/、timing/、out/ がそこにできる）。字幕の大きさ・改行・音量の目標は環境変数 `MC_SUB_SIZE`、`MC_SUB_MIN`、`MC_SUB_WRAP=phrase`（文節で改行）、`MC_LOUDNORM` で変えられる（見本：`../makecareer-20/build.sh`）
- `MC_MOTION=1` で動きを強める：背景のぼかしを弱め（`MC_BG_BLUR`、`MC_BG_DARK`）、寄り・引きを大きく、要素が出るたびにカメラが少し寄り、場面は押し出しやズームで切り替わる。冒頭は `prop`（`ad` 求人の一言／`doc` 書類／`phone` 通知・投稿・保存した求人／`numbers` 数字／`code` コード画面／`qa` 面接の問答／`icon` アイコン）、`fx`（入り方）、`mark`（circle／marker）、`stamp`（赤いスタンプと揺れ）で作る。背景のキーに `@0.7` を付けると同じ写真の別の構図
- VOICEVOX の抑揚は `voice` の `intonation`（全体）と `hook_intonation`（冒頭の行）、行ごとの `intonation`
- `bg`：背景の写真（`types` で一覧）。行ごとに切り替えるなら `[["p3_phone", 0], ["p5_home", 2]]`
- 金額などの図には `tag`（「例」「説明用の例」）を付けられます。収入や転職成功を保証する表現は書かない（`docs/HQ_DECISIONS.md` 37行目）

## 声の選び方

**既定は VOICEVOX です**（2026-12-18 にユーザーが決定）。男性は `11`（玄野武宏）、女性は `14`（冥鳴ひまり）、速さ 1.4。台本に `voice` を書かなければ玄野武宏になります。投稿の概要欄に「VOICEVOX:キャラ名」を必ず入れます。Kokoro は予備として残しています。

| engine | 費用 | 品質 | 準備 |
|---|---|---|---|
| `kokoro` | 無料（Apache-2.0） | 聞き取れるが、Fish Audio の声よりは機械的 | `setup.sh` で入る。男性 `jm_kumo`、女性 `jf_alpha` |
| `voicevox` | 無料（声ごとの規約で、投稿の概要欄に「VOICEVOX:キャラ名」の表記が必須） | 日本語の読みが正確で自然 | `setup.sh` から `fetch_voicevox.sh` が入れる（公式の GitHub リリース、版を固定）。男性 `11`（玄野武宏 ノーマル）、女性 `14`（冥鳴ひまり ノーマル） |
| `fish` | Fish Audio のクレジットを消費 | これまでの Jin の声 | `api.fish.audio` の鍵は環境に保存済み（新しい環境「IKORABUagent」では保存し直しが必要）。声のIDを `voice` に指定 |
| `none` | 無料 | 音声なし（文字・効果音・BGMだけ） | なし |

Kokoro の速さ 1.35 で、5シーン・12行の台本がおよそ25秒になります。

### VOICEVOX を使うとき

- 台本では `"voice": {"engine": "voicevox", "voice": 11, "speed": 1.4}` のように、`voice` にスタイルIDを書きます（見本：`specs/F001v_high_income.json` 男性、`specs/F002v_take_home.json` 女性）
- 使える声は `src/factory.py` の `VOICEVOX_CREDIT` に載せたものだけです（玄野武宏 11、剣崎雌雄 21、冥鳴ひまり 14、雀松朱司 52、麒ヶ島宗麟 53、東北ずん子 107、東北きりたん 108、東北イタコ 109）。どれも「VOICEVOX:キャラ名」の表記だけで商用利用できる声です
- 速さは 1.4 にしています（Kokoro 1.35 とほぼ同じ長さ）。1.25 では F001 が29.1秒と長めでした。1.4 にしても `hear` の点は下がりませんでした
- 2026-12-18 の測定（`hear` の平均／最低、長さ）：F001 Kokoro 0.88／0.64・25.4秒、VOICEVOX 玄野武宏 0.83／0.56・26.8秒。F002 Kokoro 0.81／0.65・13.7秒、VOICEVOX 冥鳴ひまり 0.93／0.82・14.0秒。F001 の低い行は「月収→熱州」「歩合→愛」「求人→旧人」など音声認識の聞き違いで、VOICEVOX の読み（ゲッシュウ、ブアイ）は正しいことを確認済み
- 候補の声を F001 の最初の5行で比べた結果（平均）：玄野武宏 0.87、東北イタコ 0.82、剣崎雌雄・雀松朱司・冥鳴ひまり 0.80、東北ずん子 0.79、麒ヶ島宗麟 0.78。女性は差が小さいので、テンポの良さで冥鳴ひまりにした。聞こえ方は人が確かめる
- CPU では1行あたり約4秒かかります（12行で約1分）
- 青山龍星（13）は企業が関わる利用に事前確認が必要なので使いません。もち子さん・Voidoll・No.7・ぞん子・ユーレイちゃんも同じ理由で外しています
- **投稿の概要欄に表記を必ず入れます。** `build` の最後に「credit for the post description: VOICEVOX:玄野武宏」のように出るので、その文をそのまま貼ります。規約の全文は `../recruit-shorts/sales-to-jimu/voicevox/models/README.txt` と `TERMS.txt`
- 別の声を足すときは、`models/README.txt` の対応表で VVM の番号を調べ、`VVMS="1 4 12 21 <番号>" bash fetch_voicevox.sh` で取得し、規約を読んでから `VOICEVOX_CREDIT` に足します

## 量産の流れ

1. テーマを並べる（例：「求人の見方」10本）
2. Claude に `specs/_template.json` の形で台本を書いてもらう（1本＝1ファイル）
3. `python3 factory.py build ../specs/F0*.json` でまとめて書き出す（1本あたり約1〜2分）
4. `qa` と `hear` の結果、コマの一覧（`preview`）で確認し、気になる行だけ台本を直して再度 `build`

## 限界

- 図の型は上の13種類です。新しい見せ方が必要なときは `src/factory.py` の `LAYOUTS` に型を足します
- 背景は既存の画像の使い回しです。新しい人物や場面が必要なら、Figma AI などで作って `../IMAGES.md` に追加し、`../career-edu-3/src/edu3.py` の `IMG` と `FACE` に登録します
- 音はこちらで聴けないため、聞こえ方の最終確認は人がしてください（`hear` は読み間違いの目安です）
