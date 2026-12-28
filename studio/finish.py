"""Rebuild after the default oauth-study render or from a matching source MP4."""
import argparse, json, subprocess as sp, tempfile
from pathlib import Path
from math import ceil
from titles import HERE
from picture import render
from mix import mix
def probe(path):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_chapters','-show_format','-of','json',str(path)]))
def timeline(source):
    if not source:return json.loads((HERE/'lines.json').read_text('utf-8'))
    d=json.loads(source.read_text('utf-8'))
    assert d['fps']==24
    out={}
    cursor=0
    for c in d['cuts']:
        assert c['start']==cursor
        cursor+=c['frames']
        row=out.setdefault(c['id'],{'text':c['text'],'i':c['start']})
        row.setdefault('shot_frames', []).append(c['start'] - row['i'])
        row['j']=cursor
        op=c["op"]
        if op[:2]==["acting","sign"]:
            row["stamp_frame"]=c["start"]-row["i"]+ceil(op[3][2][0]*(c["frames"]-1))
        if op[:2]==["displayPhone","press2"]:
            row["tap_frame"]=c["start"]-row["i"]
    assert cursor==d['frames']
    return out
def verify(src,rows,final=False):
    data=probe(src)
    v=next(t for t in data['streams'] if t['codec_type']=='video')
    a=next(t for t in data['streams'] if t['codec_type']=='audio')
    frames=list(rows.values())[-1]['j']
    assert (v['width'],v['height'],v['r_frame_rate'],v['codec_name'])==(1280,720,'24/1','h264')
    assert int(v['nb_frames'])==frames and abs(float(a['duration'])-frames/24)<1/24
    assert a['channels']==(2 if final else 1) and a['codec_name']=='aac'
    marks=[r['i']/24 for k,r in rows.items() if k.endswith('-01')]
    assert len(marks)==len(data['chapters'])
    assert all(abs(m-float(ch['start_time']))<.002 for m,ch in zip(marks,data['chapters']))
    print('OK',frames,'frames,',len(marks),'chapters,',len(rows),'subtitles')
def mux(src,work,out,rows):
    credit = probe(src)['format']['tags']['comment']
    sp.run(['ffmpeg','-nostdin','-v','error','-n','-i',str(work/'visual.mp4'),'-i',str(work/'mix.m4a'),'-i',str(src),'-map','0:v','-map','1:a','-map_chapters','2','-map_metadata','2','-metadata:s:a','language=jpn','-metadata:s:v','language=jpn','-metadata:s:a',f'handler_name={credit}・BGM・効果音','-metadata',f'comment={credit} / BGM・効果音・環境音: OpenAI Sound','-c','copy','-movflags','+faststart',str(out)],check=True)
    verify(out,rows,True)
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--timeline',type=Path)
    args=ap.parse_args()
    if args.out.exists():ap.error('出力先は新しいファイルを指定してください。')
    rows=timeline(args.timeline)
    verify(args.source,rows)
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        render(args.source,rows,work)
        mix(args.source,rows,HERE/'cues',work)
        mux(args.source,work,args.out,rows)
