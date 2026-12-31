# パン屋で学ぶ OAuth 2.0　音響・字幕編集キット

四国めたん、Pocket TTS、Irodori-TTS の3版で同じ音源を使います。BGM、効果音、環境音は OpenAI Sound で制作しました。各動画の ZIP に話者別のクレジットを同梱します。

Ubuntu・WSL では FFmpeg、ffprobe、Noto Sans CJK JP Bold と Python 3.11 を用意します。環境変数 OAUTH_BOLD_FONT で太字フォントを指定できます。生成した動画と同じタイムラインを指定してください。既存の lines.json は旧版の時刻です。

```sh
python -m pip install -r studio/requirements.txt
```

## リポジトリで作り直す

標準の手順で動画を作った後に実行します。タイムラインを渡すと各文の ID から音の開始位置を再取得します。単章の場合は dist と build のファイル名を対応させます。第1章の単独書き出しはローカルで確認済みです。

```sh
python studio/finish.py dist/oauth-study.mp4 dist/oauth-study-sound.mp4 --timeline build/all/timeline.json
python tools/check_video.py dist/oauth-study-sound.mp4 build/all
python studio/verify_strips.py dist/oauth-study-sound.mp4 build/all/timeline.json
python studio/verify_motion.py dist/oauth-study-sound.mp4 build/all/timeline.json
```

強調字幕を残して声だけの動画も作る場合は、次を実行します。完成した映像をそのままコピーし、`build/all/narration.wav` の音量を約 −18 LUFS に調整して付けます。字幕とチャプターの時刻は共通です。

```sh
python tools/voice_only.py dist/oauth-study-sound.mp4 build/all dist/oauth-study-voice.mp4
python tools/check_video.py dist/oauth-study-voice.mp4 build/all
```

GitHub Actions では既存の検査後にこの処理を実行します。完成版で強調字幕の表示区間、音声の有無、各章の伴奏とナレーションの音量差、チャプター位置を再検査します。台本の改訂時は文 ID、カットの切り替わりと強調語を再確認してください。

## 調整する場所

- [曲目表](CUE-SHEET.md) の19曲は `cues/` の48 kHzステレオFLACです。本編では第3章の2曲を外し、全17曲を使います。第6章のみ途中で曲を切り替えます。`foley` と `room` は効果音と店内音です。
- `mix.py` の `CUES` で開始する文の ID、ファイル名、音量補正（dB）を指定します。24 fps の映像1フレームに音声2,000サンプルを割り当て、各場面の長さに合わせてテンポを調整します。場面が短く、テンポが速くなりすぎる場合は曲の冒頭を使ってフェードアウトします。ナレーション中と強調する文では伴奏を少し下げます。
- `effects.py` の `hit` が効果音の位置と音量です。複数カットの場面では `timeline.json` の実際の切り替わりを使います。四国めたん版は [句ごとの設定](../script/metan.tsv) の `cut_after` で図が切り替わる間を選べます。
- terms.json では本文中の語を文 ID ごとに指定します。titles.py がかぎ括弧、緑色と下線を加えます。通常の字幕とシークバーは保持します。字幕の文字データは元の SRT のままです。
- verify_strips.py は映像の下端を全フレーム検査し、強調の有無と表示区間を照合します。文言の意味や音の印象は検査対象外です。

## 伴奏だけを更新して同じ音声で生成する

3話者の台本・読み・音声設定が同じ場合は、`main` に push する最新のコミットメッセージに `[voice-set] [reuse-voices]` を指定できます。直近の実行から全話者分がそろった音声素材を探し、文ごとの照合後に動画を再生成します。素材の保存期間は合成から2日です。期限切れの場合やナレーションを変更した場合は `[voice-set]` だけで合成から実行します。どちらも全版の検査に通ると Releases に公開されます。
