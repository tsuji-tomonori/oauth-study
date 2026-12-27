"""Match Sound cues to narration IDs. All offsets are derived from 24 fps cuts."""
import subprocess as sp,json,sys
from pathlib import Path
import numpy as np
from scipy.signal import butter,sosfilt
from scipy.ndimage import gaussian_filter1d,maximum_filter1d
from scipy.io import wavfile
from titles import HERE,TERMS
SR=48000
SPF=2000
HOP=2400
# First narration line of each movement, matching Sound file and gain trim in dB.
CUES = {
    "01-01": ("c01", 1.2),
    "02-01": ("c02", .1),
    "03-01": ("c03a", .2),
    "03-11": ("c03b", -.3),
    "03-21": ("c03c", .1),
    "04-01": ("c04", -.6),
    "05-01": ("c05", .3),
    "06-01": ("c06a", .1),
    "06-13": ("c06b", -.3),
    "07-01": ("c07", .1),
    "08-01": ("c08", .2),
    "09-01": ("c09", -.2),
    "10-01": ("c10", -.4),
    "11-01": ("c11", .1),
    "12-01": ("c12", -.5),
    "13-01": ("c13", .2),
    "14-01": ("c14", -.4),
    "15-01": ("c15", -.6),
    "16-01": ("c16", 1.2),
}
# Stereo loudness measurement at 48 kHz. R128 weighting, 50 ms power windows.
K=np.array([[1.53512486,-2.69169619,1.19839281,1,-1.69065929,.73248077],
            [1,-2,1,1,-1.99004745,.99007225]])
def levels(a):
    b=sosfilt(K,a,axis=0)
    return (b[:len(b)//HOP*HOP].reshape(-1,HOP,b.shape[1])**2).sum(2).mean(1)
def db(p):return 10*np.log10(1.e-12+p)-.691
def gain(d):return np.power(10.,np.asarray(d)/20)
def curve(d,n):
    return np.interp(np.arange(n,dtype=np.float32)/HOP-.5,np.arange(len(d)),gain(d)).astype('f')
def fade(a,start,end):
    for b,s in [(a,start),(a[::-1],end)]:
        size=min(len(a)//2,round(s*SR))
        if size:b[:size]*=np.sin(np.linspace(0,np.pi/2,size,dtype='f'))[:,None]**2
def read(path):
    if path.suffix=='.wav':
        rate,x=wavfile.read(path)
        assert rate==SR and x.dtype==np.int16 and x.shape[1]==2
        return x.astype('f')/32768.
    return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(path),'-ac','2','-ar','48000','-f','f32le','-']),dtype='<f4').reshape(-1,2).copy()
def load(cues,name):
    p=cues/(name+'.wav')
    return read(p if p.exists() else p.with_suffix('.flac'))
def retime(x, length):
    """Fit the whole phrase, including the cadence, to the narration cut."""
    if length <= 0 or not len(x):
        raise ValueError("音源と再生区間には正の長さが必要です")
    if len(x) == length:
        return x
    # For a short --limit preview, play only the opening of the cue.
    if length < 14 * SR and len(x) > 3 * length:
        return x[:length]
    # Small frame-rounding differences only affect the reverb tail.
    if abs(len(x) - length) > SPF:
        factor = len(x) / length
        filters = []
        while factor < .5:
            filters.append("atempo=0.5")
            factor *= 2
        while factor > 2:
            filters.append("atempo=2")
            factor /= 2
        filters.append(f"atempo={factor:.10f}")
        audio = sp.check_output([
            "ffmpeg", "-nostdin", "-v", "error", "-f", "f32le", "-ar", str(SR),
            "-ac", "2", "-i", "-", "-af", ",".join(filters), "-f", "f32le", "-"
        ], input=x.astype("<f4", copy=False).tobytes())
        x = np.frombuffer(audio, dtype="<f4").reshape(-1, 2)
    # atempo works in windows. Compensate only its small rounding error.
    if abs(len(x) - length) > SR // 6:
        raise ValueError(f"伴奏の長さが再生区間と一致しません（{len(x)} / {length}）")
    if len(x) < length:
        return np.pad(x, ((0, length - len(x)), (0, 0)))
    return x[:length]


def cue_ranges(rows):
    """Return contiguous intervals in stereo sample frames for any chapter set."""
    marks = [(v['i'] * SPF, *CUES[k]) for k, v in rows.items() if k in CUES]
    end = list(rows.values())[-1]['j'] * SPF
    if not marks or marks[0][0] != 0:
        raise ValueError("冒頭の文に対応する曲がありません")
    for (start, name, trim), stop in zip(marks, [m[0] for m in marks[1:]] + [end]):
        yield name, start, stop, trim


def score(rows,cues,n):
    music=np.zeros((n,2),'f')
    for name, start, stop, trim in cue_ranges(rows):
        x = retime(load(cues, name), stop - start)
        # Reduce sub-bass rumble and leave the voice's consonants clear.
        x=sosfilt(butter(2,47,fs=SR,btype='highpass',output='sos'),x,axis=0).astype('f')
        x-=.24*sosfilt(butter(1,[950,4700],fs=SR,btype='bandpass',output='sos'),x,axis=0).astype('f')
        p=levels(x)
        long=db(gaussian_filter1d(p,25))
        baseline=np.percentile(long,60)
        fluct=np.clip((baseline-long)*.72,-9,4.5)
        short=db(gaussian_filter1d(p,3))+fluct-baseline
        fluct-=gaussian_filter1d(np.maximum(maximum_filter1d(short,7)-3,0)*.79,3)
        x*=curve(-32.2+trim-baseline+fluct,len(x))[:,None]
        # The new cues have their own releases. Keep the first attack on the cut.
        fade(x,.025,.25)
        music[start:stop]=x
        print(name,round(start/SR,2),round(baseline,1),'->',round(db(levels(x).mean()),1),flush=True)
    return music
def mix(src,rows,cues,work,fx=True):
    n=list(rows.values())[-1]['j']*SPF
    voice=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(src),'-map','0:a:0','-vn','-ac','1','-ar','48000','-f','f32le','-']),dtype='<f4')[:n]
    if len(voice)<n-SPF:raise ValueError('音声と字幕の長さが一致しません')
    if len(voice)<n:voice=np.pad(voice,(0,n-len(voice)))
    music=score(rows,cues,n)
    emphasis=np.zeros(n//HOP,'f')
    for k,v in rows.items():
        if k in TERMS:emphasis[v['i']*SPF//HOP:v['j']*SPF//HOP]=1
    vpower=np.mean(voice[:len(emphasis)*HOP].reshape(-1,HOP)**2,axis=1)
    speech=gaussian_filter1d(maximum_filter1d(np.clip((db(vpower)+46)/17,0,1),5),4)
    duck=-1.6*speech-1.45*gaussian_filter1d(emphasis,6)
    duck[-34:]+=np.linspace(0,2,34)
    for start in range(0,n,SR*30):
        section=music[start:start+SR*30]
        section*=curve(duck[start//HOP:],len(section))[:,None]
    # Keep the question and the recap audible even during quiet narration.
    for key,trim in [('01-07',-2.3),('11-10',-1.1),('16-06',-1.2)]:
        if key in rows:
            a,b=rows[key]['i']*SPF,rows[key]['j']*SPF
            mask=np.ones((b-a,1),'f')
            fade(mask,.53,.57)
            music[a:b]*=1+(gain(trim)-1)*mask
    if fx:
        from effects import add
        add(music,rows,cues)
    # Optional diagnostics for the narration-to-bed balance.
    if (work/'audit.flag').exists():
        music.tofile(work/'bed.f32')
    with open(work/'mix.f32','wb') as f:
        for i in range(0,n,SR*10):
            part=music[i:i+10*SR]
            part+=voice[i:i+len(part),None]*gain(3.0)
            # Smooth safety ceiling only on isolated high peaks.
            excess=np.maximum(np.abs(part)-.70,0)
            part[:]=np.clip(part,-.70,.70)+np.sign(part)*.12*np.tanh(excess/.12)
            part.tofile(f)
    sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ac','2','-ar','48000','-i',str(work/'mix.f32'),'-c:a','aac','-b:a','192k',str(work/'mix.m4a')],check=True)
if __name__=='__main__':
    mix(sys.argv[1],json.loads((HERE/'lines.json').read_text('utf-8')),Path('cues'),Path('.'),'--dry' not in sys.argv)
