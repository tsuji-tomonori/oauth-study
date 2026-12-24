"""Check the actual green emphasis interval for every frame in the final MP4."""
import sys
import numpy as np
import subprocess as sp
from finish import timeline,verify
from titles import TERMS
from pathlib import Path
rows=timeline(Path(sys.argv[2]) if len(sys.argv)>2 else None)
verify(sys.argv[1],rows,True)
p=sp.Popen(['ffmpeg','-v','error','-xerror','-threads','4','-i',sys.argv[1],'-an','-vf','crop=1280:104:0:616,scale=320:26:flags=area,format=rgb24','-f','rawvideo','-'],stdout=sp.PIPE)
for k,r in rows.items():
    count=r['j']-r['i']
    im=np.frombuffer(p.stdout.read(count*320*26*3),dtype=np.uint8).reshape(count,26,320,3)
    green=(im[:,:,:,1].astype(int)-im[:,:,:,0]>38).sum((1,2))
    if np.any((green>=8)!=(k in TERMS)):raise ValueError('字幕強調の時刻または色が異なります '+k)
assert not p.stdout.read(10) and p.wait()==0
print('字幕強調',len(TERMS.keys() & rows.keys()),'文、全フレーム一致')
