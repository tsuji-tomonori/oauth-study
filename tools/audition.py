"""Create narration stems for three versions of the OAuth lesson."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time
import wave

from common import BUILD, RATE, read_script
from narrators import MODELS, VOICE

SAMPLE = ('07-09', '07-10', '08-01', '08-02', '08-09', '08-10')


def pocket():
    import torch
    from pocket_tts import TTSModel
    from huggingface_hub import hf_hub_download
    repo = 'takuma104/pocket-tts-ja-cc'
    model = TTSModel.load_model(config=f'hf://{repo}/japanese.yaml')
    ref = hf_hub_download(repo, 'voices/female_03.wav')
    voice = model.get_state_for_audio_prompt(ref)

    def synth(text, seed):
        torch.manual_seed(seed)
        return model.generate_audio(voice, text), model.sample_rate
    return synth


def irodori():
    clip = BUILD/'guide.wav'
    # Use the identical synthetic v5 Small speaker for every CPU worker.
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i',
                    'voices/guide.flac', str(clip)], check=True)
    sys.path.insert(0, str(Path('iro').resolve()))
    import infer
    from irodori_tts.inference_runtime import InferenceRuntime, RuntimeKey, SamplingRequest
    path = infer.download_hf_checkpoint('Aratako/Irodori-TTS-v5-Small-MF')
    def parse(args):
        return infer.build_parser().parse_args(['--checkpoint', str(path), '--text', 'テスト。', '--output-wav', 'sample.wav', *args])
    opts = parse([])
    runtime = InferenceRuntime.from_key(RuntimeKey(**{**infer._fields_from_args(RuntimeKey, opts), 'checkpoint': str(path)}))
    def say(text, seed, voice):
        args = parse([*voice, '--text', text, '--seed', str(seed),
                      '--style-caption', '落ち着いた研修動画のナレーション。聞き取りやすい速さで、語尾まで明瞭に、自然な抑揚で説明する。'])
        if args.speaker_kv_scale is None:
            args.speaker_kv_min_t = None
        result = runtime.synthesize(SamplingRequest(**infer._fields_from_args(SamplingRequest,args)), log_fn=None)
        return result.audio, result.sample_rate
    return lambda text, seed: say(text, seed, ['--ref-wav',str(clip)])


def pcm(audio, rate):
    import numpy as np
    from scipy.signal import resample_poly, butter, sosfilt
    x = audio.detach().cpu().float().numpy().squeeze()
    if x.ndim != 1 or not np.isfinite(x).all():
        raise ValueError('Invalid waveform')
    x = resample_poly(x, RATE, rate)
    x = sosfilt(butter(2, 60, fs=RATE, btype='highpass', output='sos'), x)
    ix = np.flatnonzero(np.abs(x) > max(.001, np.max(np.abs(x))*.012))
    if not ix.size:
        raise ValueError('Silent waveform')
    x = x[max(0,ix[0]-1200):ix[-1]+2400]
    if VOICE == "pocket":
        from pause import shorten_gaps
        x = shorten_gaps(x, RATE)
    x *= min(.064/np.sqrt(np.mean(x*x)), .87/np.abs(x).max())
    x = .66*np.tanh(x/.66)
    fade = np.sin(np.linspace(0,np.pi/2,120))**2
    x[:120] *= fade
    x[-120:] *= fade[::-1]
    return np.rint(np.pad(x,(1200,2400))*32767).astype('<i2').tobytes()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('model', choices=MODELS)
    p.add_argument('--part', type=int)
    p.add_argument('--parts', type=int, default=1)
    args = p.parse_args()
    if args.model != VOICE:
        p.error("OAUTH_VOICE must match the requested voice")
    rows = read_script()
    if args.part is not None and not 0 <= args.part < args.parts:
        p.error("invalid shard")
    if args.part is None:
        rows = [r for r in rows if r.key in SAMPLE]
        assert tuple(r.key for r in rows) == SAMPLE
    else:
        rows = rows[args.part::args.parts]
    folder = BUILD/'voice'
    folder.mkdir(parents=True,exist_ok=True)
    if args.model == 'metan':
        from voicevox import Engine
        engine = Engine('http://127.0.0.1:50021')
    else:
        synth = pocket() if args.model == 'pocket' else irodori()
    for row in rows:
        path = folder/row.key
        t = time.monotonic()
        if args.model == 'metan':
            engine.generate(row)
        else:
            seed = 5100 + int(row.key.replace('-', ''))
            for retry in range(3):
                data = pcm(*synth(row.speech, seed + retry * 10000))
                seconds = len(data) / (2 * RATE)
                if .088 * len(row.speech) < seconds < .31 * len(row.speech) + .45:
                    break
                print(row.key, '音声の長さを再確認', seconds)
            else:
                raise ValueError(f'{row.key} の合成時間が異常です')
            with wave.open(str(path.with_suffix('.wav')), 'wb') as w:
                w.setparams((1,2,RATE,0,'NONE','NONE'))
                w.writeframes(data)
            path.with_suffix('.json').write_text(json.dumps(dict(digest=row.digest,model=args.model)))
        with wave.open(str(path.with_suffix('.wav'))) as w:
            print(row.key, round(w.getnframes()/RATE, 2), round(time.monotonic()-t, 1), row.speech, flush=True)


if __name__ == '__main__':
    main()
