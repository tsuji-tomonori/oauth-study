"""Make matched, dry MP3 auditions and include voice attribution in ID3."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import wave
from audition import SAMPLE,MODELS
from common import RATE, read_pcm

CREDITS = {
    'pocket': 'Pocket TTS Japanese CC (takuma104) / Pocket TTS (Kyutai) · CC BY 4.0 · https://huggingface.co/takuma104/pocket-tts-ja-cc · https://huggingface.co/kyutai/pocket-tts · https://creativecommons.org/licenses/by/4.0/',
    'irodori': 'Irodori-TTS v5 Small MF (Aratako) · https://huggingface.co/Aratako/Irodori-TTS-v5-Small-MF',
    'metan': 'VOICEVOX:四国めたん'
}


def preview(model, source, dest):
    dest.mkdir(parents=True,exist_ok=True)
    output = dest / f'oauth-{model}.mp3'
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'sample.wav'
        with wave.open(str(path),'wb') as out:
            out.setparams((1,2,RATE,0,'NONE','NONE'))
            for i, key in enumerate(SAMPLE):
                if i:
                    out.writeframes(bytes(2*(7200 if i == 2 else 3000)))
                out.writeframes(read_pcm(source/(key+'.wav')))
        base = ['ffmpeg','-nostdin','-y','-hide_banner','-i',str(path),'-af']
        norm = 'loudnorm=I=-18:TP=-2:LRA=7'
        probe = subprocess.run(base+[norm+':print_format=json','-f','null','-'],check=True,capture_output=True,text=True)
        stats = json.loads(probe.stderr[probe.stderr.rindex('{'):probe.stderr.rindex('}')+1])
        params = ''.join(f':measured_{k}='+stats['input_'+k.lower()] for k in ['I','LRA','TP','thresh'])
        af = norm+params+':offset='+stats['target_offset']+':linear=true'
        subprocess.run(base+[af,'-loglevel','error','-ar','48000','-ac','1','-b:a','128k',
                       '-metadata','title=パン屋で学ぶ OAuth 2.0 ・ '+model,
                       '-metadata','artist='+CREDITS[model].split(' · ')[0],
                       '-metadata','comment='+CREDITS[model],str(output)],check=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('model', choices=MODELS)
    p.add_argument('source',type=Path)
    p.add_argument('dest',type=Path)
    args=p.parse_args()
    preview(args.model,args.source,args.dest)
