# パン屋で学ぶ OAuth 2.0

**四国めたん版（全16章・25分59秒）**　[声だけの動画](https://github.com/tsuji-tomonori/oauth-study/releases/download/metan-20261228-2/oauth-study-metan-voice.mp4)　·　[BGM・効果音付きの動画](https://github.com/tsuji-tomonori/oauth-study/releases/download/metan-20261228-2/oauth-study-metan.mp4)　·　[試聴動画（1分11秒）](https://github.com/tsuji-tomonori/oauth-study/releases/download/metan-20261228-2/oauth-metan-sample.mp4)

読み上げの速さ、間、強弱を句ごとに調整しました。試聴動画では22秒から「対になる（ついになる）」、28秒から「送る側（おくるがわ）」「受け取る側（うけとるがわ）」、57秒から最後の問いと答えを確認できます。全編の2本には同じ強調字幕とチャプターが付いています。

GitHub へのログインは不要です。[動画と試聴版の一覧](https://github.com/tsuji-tomonori/oauth-study/releases) の ZIP には、BGM 付きの `oauth-study.mp4` と字幕、章情報、音声検査結果、クレジットが入っています。

家計簿アプリに注文履歴の読み取りを許可すると、パンの追加注文もできるのでしょうか。

パン屋の会員、集計ロボ、店舗の従業員を例に、誰がどの操作を許可するのかを追う勉強会用の教材です。固定カメラ・作画改訂版の絵と図解を使い、全16章を一人のナレーションで進めます。

[台本を読む](script/narration.txt)　·　[絵コンテを見る](script/storyboard.json)　·　[音声を作る](tools/voicevox.py)　·　[動画を作る](tools/build.py)

## 同じ場面を3種類の声で聴き比べる

下の試聴版では、第7章と第8章から6文を抜き出しました。BGMと効果音を外し、音量を約−18 LUFSにそろえています。動画では話す速さに合わせて字幕、作画、BGM、効果音を個別に同期します。

| 声 | 約30秒の試聴 | 全16章の動画 |
| --- | --- | --- |
| Pocket TTS Japanese CC | [MP3](https://github.com/tsuji-tomonori/oauth-study/releases/download/voices-52132659577-1/oauth-pocket.mp3) | [ZIP](https://github.com/tsuji-tomonori/oauth-study/releases/download/voices-52132659577-1/oauth-study-pocket.zip) |
| Irodori-TTS v5 Small MF | [MP3](https://github.com/tsuji-tomonori/oauth-study/releases/download/voices-52132659577-1/oauth-irodori.mp3) | [ZIP](https://github.com/tsuji-tomonori/oauth-study/releases/download/voices-52132659577-1/oauth-study-irodori.zip) |
| VOICEVOX:四国めたん（ノーマル） | [MP3](https://github.com/tsuji-tomonori/oauth-study/releases/latest/download/oauth-metan.mp3) | [ZIP](https://github.com/tsuji-tomonori/oauth-study/releases/latest/download/oauth-study.zip) |

[3種類のナレーションで全編を生成](https://github.com/tsuji-tomonori/oauth-study/actions/workflows/voices.yml) を `main` で実行すると、3種類をまとめて公開します。コミットメッセージに `[voice-set]` を含む `main` へのプッシュでも実行できます。別ブランチからは公開しません。各ZIPを別のフォルダに展開してください。従来の `oauth-study.zip` は四国めたん版です。

- [Pocket TTS Japanese CC](https://huggingface.co/takuma104/pocket-tts-ja-cc)（takuma104）は [Pocket TTS](https://huggingface.co/kyutai/pocket-tts)（Kyutai）を日本語向けに調整したモデルです。重みは [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) です。重みを変更せず、付属の合成話者 `female_03` を使用しています。
- [Irodori-TTS v5 Small](https://huggingface.co/Aratako/Irodori-TTS-v5-Small)（Aratako）で説明役の声を文章から生成し、その声を [Small MF](https://huggingface.co/Aratako/Irodori-TTS-v5-Small-MF) に渡して全編を合成します。実在人物の音声は参照していません。
- VOICEVOX:四国めたんの単独版や特定の章だけを生成する場合は次の手順を使ってください。

## 四国めたん版を単独で生成する

PC に制作環境を用意しなくても、GitHub 上で四国めたんのナレーション、章ごとの BGM、効果音、強調字幕付きの動画を生成できます。

1. [OAuth 勉強会動画の生成](https://github.com/tsuji-tomonori/oauth-study/actions/workflows/render.yml) を開き、**Run workflow** を選びます。
2. ブランチは `main` を選び、生成範囲と話速を指定します。標準の話速は `1.0` です。
3. **Run workflow** を実行すると、動画検査に合格した ZIP が [Releases](https://github.com/tsuji-tomonori/oauth-study/releases) に公開されます。手動で選択した章だけの動画も `main` では公開対象です。

| 生成範囲 | 出力 |
| --- | --- |
| `all`（既定） | 全16章をまとめた `oauth-study.mp4` |
| `06-07` | 注文・在庫・認可サーバーを確認できる第6章と第7章の MP4 を各1本 |
| `01` 〜 `16` | 指定した章だけの MP4 |

全編の ZIP は `oauth-study.zip` です。章別の ZIP は `oauth-study-ch01.zip` や `oauth-study-ch06-07.zip` のように章番号が付きます。章別の公開では全編の最新版リンクを更新しません。各 ZIP には MP4、字幕（SRT）、章情報、音声検査結果、音声クレジットが入ります。書き出した動画とナレーションは Git に追加しません。BGM・効果音・店内音は [studio/cues](studio/cues) に収録しています。実行にはリポジトリへの書き込み権限が必要です。

ワークフローはランナー内で VOICEVOX Engine を起動します。トークンや API キーの設定は不要です。全カットを検査した上で、書き出した動画のフレーム数、再生時間、章位置、字幕を [タイムラインと照合](tools/check_video.py) します。`main` の絵コンテまたは窓口の作画設定が変わったときにも第6章と第7章を自動検査します。音響・強調字幕・読み替え辞書の変更は、コミットメッセージに `[render-all]` を含めて `main` にプッシュすると全編を生成できます。`main` での全編生成は自動・手動ともに公開されます。第6・7章の自動検査と別ブランチの実行では公開しません。Actions 側の一時保存は7日間です。Releases の ZIP はその後もダウンロードできます。

## 音響と字幕の仕上げ

[音と字幕の編集手順](studio/README.md)　·　[章ごとの演出](studio/CUE-SHEET.md)

全16章に、パン屋のワルツ、夜の集計ロボのマリンバ、二つの印を照合するピアノとヴィブラフォンなど、OpenAI Sound で制作した19曲を配置しています。[曲目表](studio/CUE-SHEET.md) で3話者それぞれの開始時刻を確認できます。

GitHub Actions はナレーションの実測時間に合わせて、曲の音程を保ちながらテンポを調整します。発券音や許可画面のタップ音も映像に合わせます。用語を定義する文では伴奏を下げ、かぎ括弧・緑色・下線を加えます。字幕の強調は映像に焼き込み、SRT は検索しやすい元の文のままです。

ローカルで同じ仕上げを行うには、通常の全章生成後に次を実行します。

```sh
python -m pip install -r studio/requirements.txt
python studio/finish.py dist/oauth-study.mp4 dist/oauth-study-sound.mp4 --timeline build/all/timeline.json
python tools/check_video.py dist/oauth-study-sound.mp4 build/all
python studio/verify_strips.py dist/oauth-study-sound.mp4 build/all/timeline.json
python studio/verify_motion.py dist/oauth-study-sound.mp4 build/all/timeline.json
```

### 手元の動きと寄りのカット

第3章では色を混ぜた後にグラスを交換します。第11章では書類の受け渡しに合わせて手元に寄ります。`detail` はこの2枚を収めた `details.webp` の上下を使います。第13・15章の押印は予備動作から接地、持ち上げまで、第16章の指は接近からタップ、離れるまでを24 fpsで描画します。接触音を調整するときは [効果音の配置](studio/effects.py) も確認してください。

## ローカルで冒頭だけ試す

音声には Python 3.10 以降と、四国めたんを使える [VOICEVOX](https://voicevox.hiroshiba.jp/product/shikoku_metan/) が必要です。Python の追加パッケージはありません。VOICEVOX を起動してから、リポジトリのルートで実行します。

```sh
python tools/voicevox.py --chapter 1 --limit 3
python tools/build.py --chapter 1 --limit 3 --audio-only
```

`build/ch01-first3/narration.wav` で冒頭の3文を確認できます。`python` がない環境では、同じバージョンの `python3` または `py` を使ってください。

映像も確認するには、次の環境を用意します。

- Node.js 20 以降と npm
- H.264（libx264）と AAC を使える FFmpeg。`ffmpeg -version` が実行できる状態にします。
- 日本語フォント。制作時は Noto Sans CJK JP を使用しました。Noto Sans JP、游ゴシック、メイリオ、ヒラギノ角ゴシックにも対応しています。

```sh
npm ci
python tools/build.py --chapter 1 --limit 3
```

`dist/oauth-study-ch01-first3.mp4` に字幕付きの映像ができます。音声生成と映像生成で同じ範囲を指定してください。

## 全章を作る

```sh
python tools/voicevox.py
python tools/build.py
```

音声は**四国めたん（ノーマル）**です。スタイル ID は起動中のエンジンから取得します。各文の長さを測り、作画、図解、字幕、シークバー、章の開始位置を24 fpsのフレーム境界にそろえます。元動画の音声や映像ファイルを用意する必要はありません。

| 出力先 | 内容 |
| --- | --- |
| `dist/oauth-study.mp4` | 1280 × 720、24 fps、H.264、AAC、字幕とチャプター付き |
| `build/voice/` | 台本の ID ごとのモノラル WAV と合成設定 |
| `build/all/narration.wav` | 章間の間を含む全編のナレーション |
| `build/all/subtitles.srt` | 読み仮名に変換する前の字幕 |
| `build/all/chapters.txt` | FFmpeg 用のチャプター情報 |
| `build/all/timeline.json` | 各カットの開始フレームと長さ |

音声だけをまとめる場合は、合成後に `python tools/build.py --audio-only` を使います。`--chapter 9` のように章を指定すると、出力先は `build/ch09/` と `dist/oauth-study-ch09.mp4` に分かれます。生成物は `.gitignore` で除外しています。

## 台本や読み方を調整する

1. [台本](script/narration.txt) の行頭の ID を残して本文を編集します。ID と章見出しは読み上げません。
2. [四国めたんの読み上げ設定](script/metan.tsv) で同じ ID の本文を句ごとに分けます。空白を除いてつなげたときに台本と一致するかを検査します。
3. 略語や助数詞は [共通辞書](script/readings.json) と [四国めたん用の辞書](script/metan-readings.json) で調整します。長い語を優先します。「対になる」のように周囲の語を含めて指定すると「対応」「対象」の読みを保てます。
4. `python tools/voicevox.py --dry-run --chapter 9` で合成に渡す文字列を確認します。`python tools/voicevox.py` を実行すると、実際の読みを示す `kana` と句の開始・終了サンプル数が `build/voice/*.json` に入ります。`python tools/build.py` で動画を書き出します。

| `metan.tsv` の列 | 意味 |
| --- | --- |
| `voice_ms` | 句を読む長さの目安（ミリ秒）。子音や促音を保ちながら主に有声の母音で調整します。 |
| `pause_ms` | 次の句までの間（ミリ秒）。文末では映像の余白を含みます。章の切り替わりにはさらに余韻を足します。 |
| `gain_db`、`pitch_st` | 句の音量補正（dB）と声の高さの補正（半音）。 |
| `focus_kana` | 強調する語を合成後のモーラの表記で指定します。例えば「認証」は `ニンショオ`。指定しない場合は `-` です。 |
| `cut_after` | 次の絵に移る句間に `cut` を付けます。1文内をすべて `-` にすると均等に割り振ります。問いの最後の句に `hold` を付けると、最後の図を次の文の冒頭まで待たせます。 |

例えば第16章では、「1斤注文できるでしょうか」と尋ねた後も約1秒間は問いの図を表示します。「答えは」と言い始めるところで、読み取り専用の券では注文できないと示します。

同じ読み・句の設定・話速・スタイル・エンジンバージョンの音声を再利用します。`--speed 1.0` が句ごとに調整した標準の話速です。VOICEVOX 側の辞書を変更した場合は `--force` で再合成してください。既定の接続先は `http://127.0.0.1:50021` です。別のローカルエンジンには `--url` または `VOICEVOX_URL` で接続できます。指定した接続先に読み上げ用の本文が送られます。

## 図解と作画を調整する

[絵コンテ](script/storyboard.json) のキーは台本の ID と一致します。1文に複数のカットを割り当てると、音声の長さに応じて順番に描画します。文を増減する場合は、台本、絵コンテ、`script/metan.tsv` で章内の ID をそろえます。

| 種類 | 表示するもの |
| --- | --- |
| `panel`、`acting` | 固定カメラの1コマ、または受け渡しなどの連続作画 |
| `flow`、`strip`、`dip` | 要求と応答、段階的な図解、二つの項目の比較 |
| `folio`、`twin` | 作画と説明、または2枚の作画 |
| `displayPhone`、`laptop` | 端末上の許可画面、注文情報や判定結果 |
| `counterPair`、`counter` | 注文・在庫の窓口を並べた画面と、窓口ごとの申請・発券・提示・応答 |
| `booking`、`paintDiagram`、`stepDiagram` | 会員番号の例、絵の具による鍵共有、歩数による署名の説明 |

[作画素材](assets/) は静止画の WebP です。作画シートは左上、右上、左下、右下の順に 0〜3 を割り当てています。例えば `shop0` は `shop.webp` の左上です。未使用のコマは透明です。アイコンは `cast`、`tokens`、`links` の3シートにまとめています。描画と字幕の配置は [draw.cjs](src/draw.cjs)、書き出しは [render.cjs](src/render.cjs) が担当します。

### 窓口と作画の対応

第6章では、同じシークレットを直接渡す場合と、認可サーバーから受け取った券を提示する場合を比較します。第7章では予約を集計する手順を通して確認できます。各カットで使う作画は [窓口ごとの設定](src/counters.json) で指定します。

| 場所 | 見分け方 | ロボが受け取るもの |
| --- | --- | --- |
| 注文の窓口 | 左のパンの看板と茶色の見出し | 明日の予約合計 36 斤 |
| 在庫の窓口 | 右の箱の看板と緑色の見出し | 現在の在庫 8 斤 |
| 認可サーバー | 鍵の看板と紫色の見出し | 注文用または在庫用のアクセストークン |

ロボが窓口に提示するときは矢印が右を向き、利用券や集計結果が返るときは左を向きます。

第6章から、注文と在庫の場面を左右に並べました。上から順に、窓口の選択、認可サーバーでの発券、各 API からの返答です。

![注文と在庫の窓口を選び、鍵の看板の受付で各用途の券を受け取り、予約36斤と在庫8斤を確認する6カット](docs/counters.webp)

## 音声なしで確認する

```sh
python -m unittest discover -s tests -v
python tools/build.py --check
python tools/build.py --preview --chapter 9
```

テストではローカルの模擬サーバーを使い、話者選択、合成リクエスト、キャッシュ、音声と映像の長さを確認します。`--check` と `--preview` には `npm ci` と日本語フォントが必要です。`build/preview/ch09/` に各カットの最終状態が JPEG で並びます。プレビューの時刻は仮の値です。フォントを指定する場合は、環境変数 `OAUTH_FONT` に日本語フォントファイルのパスを設定します。

## 章構成

| 章 | 勉強会で扱う問い |
| --- | --- |
| 01〜02 | 会員番号で注文した人を特定できるか |
| 03〜04 | TLS は通信内容と再送をどう扱うか |
| 05〜07 | 集計ロボにどの権限を与えるか。OAuth 2.0 と Client Credentials |
| 08〜09 | 家計簿アプリに履歴の読み取りを委任するには。認可コードと PKCE |
| 10〜12 | 店長が他店の注文を読めるか。RBAC、ABAC、OIDC、SAML |
| 13〜15 | トークンと署名をどう確認するか。DPoP と Ed25519 |
| 16 | 読み取りを許したアプリから追加注文できるか |

絵の具と歩数は概念を説明するためのたとえです。実際のプロトコルや暗号処理は以下の仕様を参照してください。

- [OAuth 2.0](https://www.rfc-editor.org/rfc/rfc6749.html)、[Bearer](https://www.rfc-editor.org/rfc/rfc6750.html)、[PKCE](https://www.rfc-editor.org/rfc/rfc7636.html)、[OAuth 2.0 Security BCP](https://www.rfc-editor.org/rfc/rfc9700.html)
- [TLS 1.3](https://www.rfc-editor.org/rfc/rfc9846.html)、[DPoP](https://www.rfc-editor.org/rfc/rfc9449.html)、[EdDSA](https://www.rfc-editor.org/rfc/rfc8032.html)
- [OpenID Connect Core](https://openid.net/specs/openid-connect-core-1_0.html)、[SAML 2.0 Core](https://docs.oasis-open.org/security/saml/v2.0/saml-core-2.0-os.pdf)

## 音声クレジット

BGM・効果音・環境音は OpenAI Sound で制作しました。追加作画には OpenAI ImageGen を使用しました。

**VOICEVOX:四国めたん**

生成動画の冒頭と末尾にクレジットを表示します。音声を単独で使用する際も、[VOICEVOX 利用規約](https://voicevox.hiroshiba.jp/term/) と [四国めたんの公式ページ](https://voicevox.hiroshiba.jp/product/shikoku_metan/) から利用条件を確認してください。[VOICEVOX Engine](https://github.com/VOICEVOX/voicevox_engine) と音声モデルは各自の環境で起動します。
