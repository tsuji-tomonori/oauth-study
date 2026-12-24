# パン屋で学ぶ OAuth 2.0　音響・字幕編集キット

[oauth-study の対象版](https://github.com/tsuji-tomonori/oauth-study/tree/3fb01913fe34baa418bbb9b92cb8c220b309eb7a) に合わせた後処理用の資材です。音声は VOICEVOX:四国めたん。BGM、効果音、環境音は OpenAI Sound で制作しました。再生成に音楽生成サービスへの接続は不要です。

## 既存の動画に適用する

リポジトリのルートで実行します。入力は BGM の入っていない元の勉強会 MP4 です。元動画は同梱していません。標準の 16 章版に対応する時刻を lines.json に収録しています。

Ubuntu・WSL では FFmpeg、ffprobe、Noto Sans CJK JP Bold と Python 3.11 以降を用意します。他の環境では環境変数 OAUTH_BOLD_FONT に日本語の太字フォントを指定できます。作業領域の目安は 2 GB です。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r studio/requirements.txt
python studio/finish.py OAuth-Study.mp4 OAuth-Study-Sound.mp4
python studio/verify_strips.py OAuth-Study-Sound.mp4
```

## リポジトリで作り直す

標準の手順で動画を作った後に実行します。タイムラインを渡すと各文の ID から音の開始位置を再取得します。単章の場合は dist と build のファイル名を対応させます。第1章の単独書き出しはローカルで確認済みです。

```sh
python studio/finish.py dist/oauth-study.mp4 dist/oauth-study-sound.mp4 --timeline build/all/timeline.json
python tools/check_video.py dist/oauth-study-sound.mp4 build/all
python studio/verify_strips.py dist/oauth-study-sound.mp4 build/all/timeline.json
```

GitHub Actions では既存の検査後にこの処理を実行します。完成版で強調字幕の表示区間、音声の有無、各章の伴奏とナレーションの音量差、チャプター位置を再検査します。台本の改訂時は文 ID、カットの切り替わりと強調語を再確認してください。

## 調整する場所

- cues にある c01 から c16 までの FLAC が各章のステレオ音源です。第6章のみ c06a と c06b に分けています。foley と room は効果音と店内音です。
- mix.py の trims は章ごとの補正量（dB）です。ナレーション中と強調する文では伴奏を少し下げます。曲間では約1.25秒かけて入れ替えます。
- effects.py の hit が効果音の位置と音量です。複数カットの場面ではフレーム数に合わせて開始時刻を計算します。
- terms.json では本文中の語を文 ID ごとに指定します。titles.py がかぎ括弧、緑色と下線を加えます。通常の字幕とシークバーは保持します。字幕の文字データは元の SRT のままです。
- verify_strips.py は映像の下端を全フレーム検査し、強調の有無と表示区間を照合します。文言の意味や音の印象は検査対象外です。
