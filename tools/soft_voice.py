"""Dry Irodori v5 RF auditions with matched Japanese copy and two alternate takes."""
from pathlib import Path
import os
import sys
import subprocess
from common import read_script
from audition import SAMPLE

sys.path.insert(0,str(Path('iro').resolve()))
import infer
from irodori_tts.inference_runtime import InferenceRuntime, RuntimeKey, SamplingRequest

style = '目の前の一人にそっと話しかけるように、優しく自然体で説明する。落ち着いた会話のテンポ。言葉のまとまりごとに軽く息を継ぎ、大切な言葉だけをさりげなく立てる。語尾は柔らかく力を抜く。'
profiles = {
    'warm': ('日本語の若い成人女性。やや低めの地声で、丸く柔らかい響き。穏やかで温かみがあり、発声にほんの少し息が混じる。自然な口元の質感のある、滑らかな声。', 235),
    'airy': ('A young adult Japanese woman with a gentle, slightly airy, velvety voice, a relaxed mid register and a soft, warm chest resonance. Quiet clear studio recording.', 742),
    'gentle': ('優しく穏やかな成人女性の声。柔らかな中音域で、透明感と落ち着きがあり、少しかすれた繊細な息遣いが自然に聞こえる。', 197),
    'same': ('', 104),
}
out=Path('trials')
out.mkdir(exist_ok=True)
profile=os.environ['PROFILE']
desc,seed=profiles[profile]
path=infer.download_hf_checkpoint('Aratako/Irodori-TTS-v5-Small')
def parse(extra):
    return infer.build_parser().parse_args(['--checkpoint',str(path),'--output-wav','dry.wav',*extra])
opts=parse(['--text','声'])
runtime=InferenceRuntime.from_key(RuntimeKey(**{**infer._fields_from_args(RuntimeKey,opts),'checkpoint':str(path)}))

def render(name, text, speaker, prompt, seed, steps=32):
    args=parse(['--text',text,'--seed',str(seed),'--num-steps',str(steps),'--cfg-scale-speaker','3.6',
                '--cfg-scale-style','3.3','--cfg-scale-voice','2.6','--cfg-scale-text','3.15',
                '--style-caption',prompt,*speaker])
    if args.speaker_kv_scale is None:
        args.speaker_kv_min_t=None
    res=runtime.synthesize(SamplingRequest(**infer._fields_from_args(SamplingRequest,args)),log_fn=None)
    infer.save_wav(str(out/name),res.audio,res.sample_rate)
    print(name,res.audio.shape,res.sample_rate,flush=True)

if desc:
    render('guide.wav','例えば、朝、お店に行くと、焼きたてのパンが並んでいます。どれにしようか、ちょっと迷いますよね。では、スマートフォンで注文する場合は、どうでしょうか。',['--voice-caption',desc],style,seed)
else:
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i','voices/guide.flac','trials/guide.wav'],check=True)
rows={r.key:r.speech for r in read_script()}
for idx in range(3):
    script=''.join(rows[k] for k in SAMPLE[2*idx:2*idx+2])
    render(f'pair{idx}.wav',script,['--ref-wav','trials/guide.wav'],style,seed*10+idx,36)
