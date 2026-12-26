from audition import *
BUILD.mkdir(exist_ok=True)
out=Path('trials')
out.mkdir(exist_ok=True)
synth = pocket() if VOICE=='pocket' else irodori()
options={
    '14-02':['デンシ署名の一例として、エドニーゴーゴーイチキューを取り上げます。',
             'でんししょめいの一例として、エド、ニーゴー、ゴーイチキューを取り上げます。',
             '電子署名の一例として、エドにーごーごーいちきゅうを取り上げます。'],
    '09-06':['ここではエスニーゴーロクという方式で印を作ります。'],
    '04-12':['ただしティーエルエス、イッテンサンで接続を再開するときに先に送るデータには、再送のリスクが残ります。'],
    '03-09':['では、実際にウェブで使うティーエルエス、イッテンサンの例を見てみましょう。'],
}
for key,variants in options.items():
    for i,text in enumerate(variants):
        data=pcm(*synth(text,5100+int(key.replace('-',''))))
        with wave.open(str(out/f'{key}-{i}.wav'),'wb') as w:
            w.setparams((1,2,RATE,0,'NONE','NONE'))
            w.writeframes(data)
