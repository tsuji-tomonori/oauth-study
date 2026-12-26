"""Narration identity, credits and provenance for the three video editions."""
import os

MODELS = ('metan', 'pocket', 'irodori')
VOICE = os.getenv('OAUTH_VOICE', 'metan')
SHORT = {
    'metan': 'VOICEVOX:四国めたん',
    'pocket': 'Pocket TTS Japanese CC · takuma104 / Kyutai',
    'irodori': 'Irodori-TTS v5 Small MF · Aratako',
}
CREDITS = {
    'pocket': 'Pocket TTS Japanese CC (takuma104) / Pocket TTS (Kyutai) · CC BY 4.0 · https://huggingface.co/takuma104/pocket-tts-ja-cc · https://huggingface.co/kyutai/pocket-tts · https://creativecommons.org/licenses/by/4.0/',
    'irodori': 'Irodori-TTS v5 Small MF (Aratako) · https://huggingface.co/Aratako/Irodori-TTS-v5-Small-MF',
    'metan': 'VOICEVOX:四国めたん'
}


def credits(voice):
    details = {
        'pocket': '日本語版の合成話者 female_03 を使用。モデルの重みは変更していません。',
        'irodori': '声の設計には Aratako/Irodori-TTS-v5-Small を使用しました。\nhttps://huggingface.co/Aratako/Irodori-TTS-v5-Small',
        'metan': 'https://voicevox.hiroshiba.jp/product/shikoku_metan/',
    }
    return (f'ナレーション　{CREDITS[voice]}\n{details[voice]}\n'
            'BGM・効果音・環境音　OpenAI Sound\n追加作画　OpenAI ImageGen\n')


if __name__ == '__main__':
    print(credits(VOICE), end='')
