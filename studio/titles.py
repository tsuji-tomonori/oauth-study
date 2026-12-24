"""Render only definition lines. Preserve the source seek bar (y=607..614)."""
from pathlib import Path
import re, os, json
from PIL import Image,ImageFont,ImageDraw
HERE=Path(__file__).resolve().parent
FACE=os.environ.get("OAUTH_BOLD_FONT","/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")
TERMS=json.loads((HERE/'terms.json').read_text('utf-8'))
# Text on either side of the preferred break is kept intact.
AFTER={'03-24':'ブラウザは','05-04':'依頼する窓口を、','06-29':'権限を渡す枠組みが','10-05':'まとめる方法が、','10-12':'照らし合わせる方法が、','11-04':'連携する仕組みを、','15-05':'書かれた','16-05':'できません」。','15-06':'計算し、','11-06':'受け渡しを定めた仕組みが'}
def layout(key,text):
    for word in TERMS[key]:
        if text.count(word)!=1: raise ValueError((key,word,text))
        text=text.replace(word,'「'+word+'」')
    text=re.sub(r' +「','「',text).replace('」 ','」')
    for size in (36,35,34,33,32):
        face=ImageFont.truetype(FACE,size)
        w=face.getlength
        if w(text)<=1190:return [text],face
        if size>34 and (len(text)<36 or key=="16-05"):continue
        pairs=[]
        for n in range(1,len(text)):
            a,b=text[:n].strip(),text[n:].strip()
            if a.count('「')!=a.count('」') or b[0] in 'のをとがにへで、。！？）」』・ーぁぃぅぇぉっゃゅょ':continue
            if re.search('[A-Za-z0-9.]$',a) and re.match('[a-zA-Z0-9.]',b):continue
            if max(w(a),w(b))>1170:continue
            p=0 if a[-1] in '、。' else 180 if a[-1] in 'はがにともでを' else 700
            if a.endswith(AFTER.get(key,'§')):p-=1400
            pairs.append((abs(w(a)-w(b))+p,[a,b]))
        if pairs:return min(pairs)[1],face
    raise ValueError(key)
def tile(key,text):
    lines,font=layout(key,text)
    im=Image.new('RGBA',(1280,104),'#fffcf4')
    d=ImageDraw.Draw(im)
    for y,line in zip([48] if len(lines)==1 else [26,71],lines):
        x=(1280-font.getlength(line))/2
        for part in re.findall('「[^」]+」|[^「]+',line):
            emph=part.startswith('「')
            w=font.getlength(part)
            baseline=y+round(font.size*.36)
            if emph:
                left=x+font.size*.95; right=x+w-font.size*.95
                d.rounded_rectangle((left,baseline+6,right,baseline+9),2,fill='#409e89')
            d.text((round(x),baseline),part,font=font,anchor='ls',fill='#116b5e' if emph else '#3c4158')
            x+=w
        assert x<=1240
    return im,lines
def prepare(rows,dest):
    dest.mkdir(exist_ok=True,parents=True)
    Image.new('RGBA',(1280,104)).save(dest/'plain.png')
    cmd=['ffconcat version 1.0']
    last=0
    def add(name,length):
        if length:cmd.extend([f'file {name}.png','option framerate 24',f'duration {length/24:.9f}'])
    for k,row in rows.items():
        if k not in TERMS:continue
        img,lines=tile(k,row['text'])
        print(k,' / '.join(lines))
        img.save(dest/(k+'.png'))
        add('plain',row['i']-last)
        add(k,row['j']-row['i'])
        last=row['j']
    add('plain',list(rows.values())[-1]['j']-last)
    cmd+=['file plain.png','option framerate 24']
    (dest/'strip.ffconcat').write_text('\n'.join(cmd)+'\n','utf-8')
if __name__=='__main__':
    prepare(json.loads((HERE/'lines.json').read_text('utf-8')),Path('tiles'))
