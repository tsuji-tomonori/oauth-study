"""Exercise the real ffmetadata -> H.264 + AAC -> final mix path in one second."""
import subprocess
import tempfile
from pathlib import Path

from finish import mux, probe

def run():
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        def make(*args):
            subprocess.run(['ffmpeg','-nostdin','-v','error', *args],check=True)
        make('-f','lavfi','-i','color=s=1280x720:r=24:d=1','-c:v','libx264',work/'visual.mp4')
        make('-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-t','1','-c:a','aac',work/'mix.m4a')
        name = 'Pocket TTS Japanese CC · takuma104 / Kyutai'
        meta=work/'chapters.txt'
        meta.write_text(f';FFMETADATA1\ncomment={name}\n[CHAPTER]\nTIMEBASE=1/24\nSTART=0\nEND=24\ntitle=確認\n')
        src=work/'source.mp4'
        make('-i',work/'visual.mp4','-f','ffmetadata','-i',meta,'-map_metadata','1',
             '-map_chapters','1','-c','copy',src)
        dest=work/'final.mp4'
        mux(src, work, dest, {'01-01':{'i':0, 'j':24}})
        assert probe(dest)['format']['tags']['comment'].startswith(name+' / ')

if __name__=='__main__':
    run()
