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
ORDER=['c01','c02','c03','c04','c05','c06a','c06b']+['c%02d'%i for i in range(7,17)]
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
def retime(x,length):
    # Preserve pitch when narration speed was changed. Only retime the score.
    if len(x)<length or len(x)>1.12*length and length>14*SR:
        factor=(len(x)-.25*SR)/length
        # Keep each atempo stage within its pitch-preserving range for 0.5–2.0 speech.
        if factor > 0:
            filters=[]
            while factor < .5:
                filters.append('atempo=0.5')
                factor *= 2
            while factor > 2:
                filters.append('atempo=2')
                factor /= 2
            filters.append(f'atempo={factor:.8f}')
            x=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-f','f32le','-ar','48000','-ac','2','-i','-','-af',','.join(filters),'-f','f32le','-'],input=x.tobytes()),dtype='<f4').reshape(-1,2).copy()
    if len(x)+SR//3<length:raise ValueError('音源長が不足しています。話速または選曲を確認してください。')
    return x[:length]
def score(rows,cues,n):
    marks=[]
    for k,v in rows.items():
        if k.endswith('-01') or k=='06-13':
            marks.append((v['i']*SPF,'c06b' if k=='06-13' else 'c06a' if k=='06-01' else 'c'+k[:2]))
    music=np.zeros((n,2),'f')
    # Trim between per-chapter loudness normalization and voice ducking.
    trims={'c01':1.7,'c02':.4,'c03':-.6,'c04':-3.2,'c05':.2,'c06a':-.8,'c06b':-.9,'c07':-1.0,'c08':-.3,'c09':-.3,'c10':.3,'c11':0,'c12':0,'c13':-.4,'c14':-1.1,'c15':-1.2,'c16':1.1}
    for j,(pos,name) in enumerate(marks):
        end=marks[j+1][0] if j+1<len(marks) else n
        start=max(0,pos-int(.62*SR))
        stop=min(n,end+int(.63*SR))
        x=load(cues,name)
        if name=='c01':x=x[:round(32*SR)]
        # Skip pre-roll, shorten generated rests and fit the closing cadence.
        if name=='c08': x=x[round(SR*2.31):]
        if name=='c10': x=x[round(SR*1.95):]
        if name=='c06a': x=x[:round(SR*59.3)]
        if name=='c16': x=x[:round(SR*40.05)]
        if name=='c12':
            parts=[x[:round(23.95*SR)],x[round(24.96*SR):round(52.34*SR)],x[round(53.78*SR):]]
            for part in parts:fade(part,.075,.075)
            x=np.concatenate(parts)
        if name in ('c09','c11','c13'):
            a,b={'c09':(59.55,62.12),'c11':(66.8,69.1),'c13':(60.55,61.87)}[name]
            left=x[:round(a*SR)]; right=x[round(b*SR):]
            fade(left,0,.13);fade(right,.13,0)
            x=np.concatenate([left,right])
        x=retime(x,stop-start)
        # Reduce sub-bass rumble and leave the voice's consonants clear.
        x=sosfilt(butter(2,47,fs=SR,btype='highpass',output='sos'),x,axis=0).astype('f')
        x-=.24*sosfilt(butter(1,[950,4700],fs=SR,btype='bandpass',output='sos'),x,axis=0).astype('f')
        p=levels(x)
        long=db(gaussian_filter1d(p,25))
        baseline=np.percentile(long,60)
        fluct=np.clip((baseline-long)*.72,-9,4.5)
        short=db(gaussian_filter1d(p,3))+fluct-baseline
        fluct-=gaussian_filter1d(np.maximum(maximum_filter1d(short,7)-3,0)*.79,3)
        x*=curve(-33.4+trims[name]-baseline+fluct,len(x))[:,None]
        fade(x,.32 if start==0 else 1.28,2.25 if end==n else 1.25)
        music[start:start+len(x)]+=x
        print(name,round(pos/SR,2),round(baseline,1),'->',round(db(levels(x).mean()),1),flush=True)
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
