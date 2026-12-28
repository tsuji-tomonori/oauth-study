"""Cut real Sound foley onsets to the matching picture events."""
import numpy as np
SR=48000
def add(bed,rows,cues):
    from mix import load,fade,gain
    fx=load(cues,'foley'); room=load(cues,'room')
    def scene(key,offset):return rows[key]['i']*2000+round(offset*SR)
    def shot(key,num,den):
        row = rows[key]
        if 'shot_frames' in row:
            return row['shot_frames'][num] / 24
        return (row['j']-row['i']-3)*num//den/24
    def lay(start,x):
        dest=bed[start:start+len(x)]
        dest+=x[:len(dest)]
    cuts={'bell':(.37,2.3,.51),'tap':(3.07,3.57,3.22),'slip':(6.02,6.66,6.22),'stamp':(9.04,9.8,9.23)}
    def hit(key,kind,offset,level):
        if key not in rows:return
        a,b,sync=cuts[kind]
        x=fx[round(a*SR):round(b*SR)].copy()
        x*=gain(level)/max(.00001,np.abs(x).max())
        fade(x,.018,.09)
        lay(scene(key,offset-sync+a),x)
    for key,a,b,boost in [('02-01',.1,12.3,-4),('05-01',.3,7.2,2),('10-01',4.5,13.7,-5)]:
        if key in rows:
            x=room[round(a*SR):round(b*SR)].copy()*gain(boost)
            fade(x,.6,1.5)
            lay(scene(key,0),x)
    hit('01-02','tap',.21,-28)
    hit('02-01','bell',.18,-27)
    hit('06-16','slip',.84,-22)
    if '06-24' in rows:hit('06-24','slip',shot('06-24',1,2)+.84,-24)
    if '07-06' in rows:hit('07-06','slip',shot('07-06',1,2)+.84,-25)
    hit('08-09','slip',1.21,-26)
    if '09-14' in rows:hit('09-14','stamp',shot('09-14',1,2)+.32,-23)
    for key,level in [('13-12',-22),('15-10',-25)]:
        if key in rows and 'stamp_frame' in rows[key]:
            hit(key,'stamp',rows[key]['stamp_frame']/24,level)
    # Legacy timing map (pre-ver1) does not have per-shot markers.
    if '13-12' in rows and 'stamp_frame' not in rows['13-12']:
        from math import ceil
        row=rows['13-12']
        first=(row['j']-row['i']-3)//2
        second=row['j']-row['i']-first
        hit('13-12','stamp',(first+ceil(.776*(second-1)))/24,-22)
    hit('10-01','bell',.17,-29)
    for key in ('12-08','12-10','12-13'):hit(key,'tap',.33,-26)
    if '16-02' in rows:
        frame=rows['16-02'].get('tap_frame')
        hit('16-02','tap',frame/24 if frame is not None else shot('16-02',2,3),-22)
