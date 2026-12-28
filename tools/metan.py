"""四国めたんの演出。文を一度に合成し、句ごとに速さ・間・抑揚・音量を整える。"""

import math
import sys
from array import array
from typing import NamedTuple

if __package__:
    from .common import RATE
else:
    from common import RATE

# VOICEVOX Engine は 24 kHz の音声を 256 サンプルごとに生成する。
HOP = 256
SEMITONE = math.log(2) / 12


class Span(NamedTuple):
    start: int
    end: int
    focus: tuple[int, int] | None
    lead: int = 0


def breath_groups(phrases):
    """VOICEVOX のアクセント句を、休止を境に束ねる。"""
    moras = []
    for phrase in phrases:
        moras.extend(phrase["moras"])
        if phrase["pause_mora"] is not None:
            yield moras, phrase["pause_mora"]
            moras = []
    if moras:
        yield moras, None


def duration(mora):
    return (mora["consonant_length"] or 0) + mora["vowel_length"]


def shape(moras, part, inner_ms):
    """自然な長さを基準に、子音・促音よりも有声の母音に時間を配る。"""
    kana = "".join(m["text"] for m in moras)
    focus = kana.find(part.focus)
    if focus < 0:
        raise ValueError(f"{kana} に強調語 {part.focus} が見つかりません")

    # 短い接続詞や息の分まで引き伸ばさない。弱音で短く聞こえる両端を約 45 ms 補う。
    natural = sum(map(duration, moras))
    if natural <= 0:
        raise ValueError(f"長さがない音素列です {kana}")
    target = (part.voice_ms + 45 - inner_ms) / 1000
    ratio = max(1.0, min(1.38, .90 * target / natural + .10 * 1.13))
    fixed = sum((m["consonant_length"] or 0) +
                (m["vowel_length"] if not m["pitch"] else 0) for m in moras)
    short = 1 + .65 * (ratio - 1)
    long = min(1.55, (natural * ratio - fixed * short) / max(.01, natural - fixed))
    stressed = []
    pos = 0
    for i, m in enumerate(moras):
        strong = focus <= pos < focus + len(part.focus)
        if strong:
            stressed.append(i)
        pos += len(m["text"])
        if m["consonant_length"] is not None:
            m["consonant_length"] *= short
            # 「履歴」「ウェブ」の語頭が 1 フレームに丸まり母音から始まるのを防ぐ。
            if i == 0 and m["consonant_length"] < .025 and m["consonant"] in ("r", "w"):
                m["consonant_length"] = .043 if m["consonant"] == "r" else .055
        m["vowel_length"] *= long if m["pitch"] else short
        if m["pitch"]:
            # pitch は基本周波数の自然対数。無声化したモーラは 0 のまま。
            m["pitch"] += SEMITONE * (part.pitch_st + (.7 if strong else 0))
            if strong:
                m["vowel_length"] *= 1.055
    if part.speech.endswith("でしょうか。") and moras[-1]["pitch"]:
        moras[-1]["pitch"] += .10
    return stressed


def direct(query, line):
    """AudioQuery を編集し、音量補正用の区間をサンプル単位で返す。"""
    def samples(seconds):
        return round(seconds * RATE / HOP / query["speedScale"]) * HOP

    cursor = samples(query["prePhonemeLength"])
    groups = iter(breath_groups(query["accent_phrases"]))
    spans = []
    previous = None
    for part in line.delivery:
        # Ed25519 の数字間など、辞書内の読点は句を区切る読点より短くする。
        inner = part.speech.rstrip("、。？").count("、")
        moras, breaks = [], {}
        for i in range(inner + 1):
            group, pause = next(groups, (None, None))
            if not group or (i < inner and pause is None):
                raise ValueError(f"{line.key} の合成用の区切りが足りません")
            moras.extend(group)
            if i < inner:
                pause["vowel_length"] = .075
                breaks[len(moras)] = pause["vowel_length"]

        stressed = shape(moras, part, inner * 75)
        positions = [cursor]
        for i, m in enumerate(moras, 1):
            cursor += samples(m["consonant_length"] or 0) + samples(m["vowel_length"])
            if i in breaks:
                cursor += samples(breaks[i])
            positions.append(cursor)
        focus = (positions[stressed[0]], positions[stressed[-1] + 1]) if stressed else None
        # 「～を、ベアラー」の /b/ が休止後に「ウェ」に聞こえるのを防ぐ。
        # 直前の「を」の母音を助走にして有声の閉鎖を作り、助走自体は balance で切る。
        lead = 0
        if previous and part.speech.startswith("ベアラー") and moras[0].get("consonant") == "b":
            vowel, gap = previous
            if vowel.get("vowel") == "o" and not vowel["consonant"] and gap["vowel_length"] >= .2:
                lead = samples(.043)
                seconds = lead * query["speedScale"] / RATE
                gap["vowel_length"] -= seconds
                head = next(p["moras"] for p in query["accent_phrases"] if p["moras"][0] is moras[0])
                head.insert(0, dict(vowel, vowel_length=seconds))
        spans.append(Span(positions[0], cursor, focus, lead))
        previous = (moras[-1], pause) if pause is not None else None
        if pause is not None:
            # 休止の両端には、音素が弱くなる時間が約 40 ms ある。
            pause["vowel_length"] = max(.065, part.pause_ms / 1000 - .040)
            cursor += samples(pause["vowel_length"])
    if next(groups, None) is not None:
        raise ValueError(f"{line.key} の合成用の区切りが多すぎます")
    return spans


def shade(audio, start, end, gain):
    """端の 45 ms は徐々に変化させ、強調語や息継ぎの境目で急に音量を変えない。"""
    ramp = min(round(.045 * RATE), (end - start) // 2)
    if ramp <= 0:
        return
    for i in range(start, end):
        scale = min(i - start, end - i - 1, ramp) / ramp
        audio[i] = round(audio[i] * (1 + (gain - 1) * scale))


def balance(pcm, query, spans, delivery):
    """語尾を残し、発話区間だけの実効音量を使って強弱をつける。"""
    samples = array("h", pcm)
    if not spans or spans[-1].end > len(samples) or any(p.end <= p.start for p in spans):
        raise ValueError("発話区間と合成した音声の長さが一致しません")
    if sys.byteorder != "little":
        samples.byteswap()
    for span in spans:
        if span.lead:
            # 助走を前後の弱音ごと消し、/b/ の閉鎖から 20 ms で音量を戻す。
            ramp = round(.020 * RATE / query["speedScale"])
            a = span.start - span.lead - 2 * ramp
            b = span.start + ramp // 2
            for i in range(ramp):
                samples[a + i] = round(samples[a + i] * (1 - i / ramp))
                samples[b + i] = round(samples[b + i] * i / ramp)
            samples[a + ramp:b] = array("h", [0]) * (b - a - ramp)
    start = 0
    for i, (span, part) in enumerate(zip(spans, delivery, strict=True)):
        last = i == len(spans) - 1
        end = len(samples) if last else (span.end + spans[i + 1].start) // 2
        block = samples[start:end]
        rms = math.sqrt(sum(s * s for s in block) / (span.end - span.start))
        if rms < 1:
            raise ValueError(f"音声がありません {part.speech}")
        desired = 32768 * 10 ** ((-23.7 + part.gain_db) / 20)
        # 強調語の持ち上げと背景音を重ねる余裕を残す。
        gain = min(desired / rms, 1.85, 20100 / max(map(abs, block)))
        samples[start:end] = array("h", (round(v * gain) for v in block))
        if span.focus:
            shade(samples, *span.focus, 1.19)
        start = end

    # 語末の疑問形ではエンジンが母音を伸ばすことがあるため、末尾の余白は後ろから測る。
    tail = round(query["postPhonemeLength"] * RATE / query["speedScale"])
    pad = round(.025 * RATE)
    for left, right in zip(spans, spans[1:]):
        shade(samples, left.end + pad, right.start - pad, .15)
    shade(samples, len(samples) - tail + pad, len(samples), .15)
    # 文ごとの WAV と映像用の無音がつながる位置で、微小な段差を作らない。
    fade = min(round(.020 * RATE), spans[0].start, tail // 2)
    for i in range(fade):
        level = .5 - .5 * math.cos(math.pi * i / fade)
        samples[i] = round(samples[i] * level)
        samples[-1 - i] = round(samples[-1 - i] * level)
    if sys.byteorder != "little":
        samples.byteswap()
    return samples.tobytes()
