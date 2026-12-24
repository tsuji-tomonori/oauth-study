"""Use a sparse, frame-locked overlay so the original drawings stay intact."""
import subprocess, sys, json
from pathlib import Path
from titles import prepare,HERE
def render(src,rows,work):
    prepare(rows,work/'tiles')
    cmd=['ffmpeg','-nostdin','-loglevel','error','-y','-i',str(src),'-f','concat','-safe','0','-i',str(work/'tiles/strip.ffconcat'),
         '-filter_complex','[0:v][1:v]overlay=0:616:eof_action=pass:format=yuv420[v]','-map','[v]','-an','-map_chapters','0',
         '-metadata:s:v','language=jpn','-c:v','libx264','-preset','veryfast','-threads','6','-tune','animation','-crf','15','-pix_fmt','yuv420p',
         '-progress',str(work/'picture.log'),str(work/'visual.mp4')]
    subprocess.run(cmd,check=True)
if __name__=='__main__':
    render(sys.argv[1],json.loads((HERE/'lines.json').read_text('utf-8')),Path('.'))
