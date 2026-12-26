"""Generate one frame-ready WAV per line from the ver1 generator."""
import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

from common import BUILD, RATE, cached_audio, select, selection

GENERATOR = ("ayousanz/style-bert-vits2-pretrained-model-ver1", "G_0.pth",
             "c236e6904b35f967f3158720e2566c11d7f594f3e2f6e1427d1baae12f6e58df")
STYLE = ("ayousanz/tsukuyomi-chan-style-bert-vits2-model", "style_vectors.npy",
         "c3b8cda77c40697e8548eea0fa74bcf6bd107703fd9bb07acd4d169a6858a57b")
BERT = "ku-nlp/deberta-v2-large-japanese-char-wwm"


def download(repo, name, digest):
    folder = BUILD / "models"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    if not path.exists():
        subprocess.run(["curl", "-fLsS", "--retry", "4", "--max-time", "420",
                        f"https://huggingface.co/{repo}/resolve/main/{name}",
                        "-o", str(path.with_suffix(".part"))], check=True)
        path.with_suffix(".part").replace(path)
    with path.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != digest:
            raise ValueError(f"重みの SHA-256 不一致 {path}")
    return path


def load():
    import numpy as np
    import torch
    from safetensors.torch import save_file
    from style_bert_vits2.constants import Languages
    from style_bert_vits2.models.hyper_parameters import HyperParameters
    from style_bert_vits2.models.infer import get_net_g, infer
    from style_bert_vits2.nlp import bert_models

    hp = HyperParameters(version="2.0-JP-Extra")
    hp.data.use_jp_extra = True
    # The pretraining safetensors distribution omits emb_g. Keep the original
    # single speaker from ver1 and discard the optimizer before loading BERT.
    weights = torch.load(download(*GENERATOR), weights_only=True, map_location="cpu")["model"]
    if tuple(weights["emb_g.weight"].shape) != (1, 512):
        raise ValueError("ver1 の話者情報が不正です")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "ver1.safetensors"
        save_file({k: v.contiguous() for k, v in weights.items()}, path)
        model = get_net_g(str(path), hp.version, "cpu", hp)
        if set(model.state_dict()) != set(weights) or not torch.equal(
                model.emb_g.weight, weights["emb_g.weight"]):
            raise ValueError("ver1 の重みが一致しません")
        del weights
    style = np.load(download(*STYLE), allow_pickle=False)[0].astype("f")
    if style.shape != (256,) or not np.isfinite(style).all():
        raise ValueError("スタイル設定が不正です")
    bert_models.load_model(Languages.JP, BERT)
    bert_models.load_tokenizer(Languages.JP, BERT)

    # In the ver1 listening test, lowering the contextual projection made
    # loanwords clearer while retaining sentence intonation.
    model.enc_p.bert_proj.register_forward_hook(lambda _layer, _args, out: out * .38)

    def speak(row, speed):
        torch.manual_seed(128)
        audio = infer(row.speech, style, .15, .47, .53, 1.09/speed,
                      0, Languages.JP, hp, model, "cpu")
        return master(audio, hp.data.sampling_rate)
    return speak


def master(audio, sr):
    import numpy as np
    from scipy.signal import resample_poly, butter, sosfilt
    if audio.ndim != 1 or len(audio) < sr//5 or not np.isfinite(audio).all():
        raise ValueError("合成音声を確認してください")
    x = resample_poly(audio, RATE, sr)
    x = sosfilt(butter(2, 65, fs=RATE, btype="highpass", output="sos"), x)
    loud = np.flatnonzero(np.abs(x) > .007)
    if not loud.size:
        raise ValueError("無音です")
    x = x[max(0, loud[0]-RATE//12):loud[-1]+RATE//8]
    # Keep final fricatives, match voiced energy and soften exceptional peaks.
    rms = np.sqrt(np.mean(x*x))
    x *= min(.059/rms, .82/np.abs(x).max())
    x = .59*np.tanh(x/.59)
    ramp = np.sin(np.linspace(0, np.pi/2, RATE//125))**2
    x[:len(ramp)] *= ramp
    x[-len(ramp):] *= ramp[::-1]
    return np.rint(np.pad(x, (960, 1680))*32767).astype("<i2")


def main():
    parser = argparse.ArgumentParser()
    selection(parser)
    parser.add_argument("--speed", type=float, default=1.)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--shard", type=int, choices=range(4))
    args = parser.parse_args()
    if not .5 <= args.speed <= 2:
        parser.error("話速は 0.5〜2.0 です")
    speak = None
    for i, row in enumerate(select(args)):
        if args.shard is not None and i % 4 != args.shard:
            continue
        info = {"digest": row.digest, "speed": args.speed, "engine": "ver1-jp-extra-2"}
        if args.dry_run:
            print(row.key, row.speech)
            continue
        if not args.force and cached_audio(row, wanted=info):
            continue
        if speak is None:
            from scipy.io.wavfile import write
            speak = load()
        pcm = speak(row, args.speed)
        path = BUILD / "voice" / row.key
        path.parent.mkdir(exist_ok=True, parents=True)
        path.with_suffix(".json").unlink(missing_ok=True)
        write(path.with_suffix(".wav"), RATE, pcm)
        path.with_suffix(".json").write_text(json.dumps(info), encoding="utf-8")
        print(row.key, round(len(pcm)/RATE, 3), row.speech, flush=True)


if __name__ == "__main__":
    main()
