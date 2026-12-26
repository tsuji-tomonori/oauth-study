from pathlib import Path
import torch, numpy as np
from safetensors import safe_open
from scipy.io.wavfile import write
from common import read_script
from style_bert_vits2.models.infer import get_net_g,infer
from style_bert_vits2.constants import Languages
from style_bert_vits2.models.hyper_parameters import HyperParameters
from style_bert_vits2.nlp import bert_models
torch.manual_seed(5)
path=Path("G_0.safetensors")
hp=HyperParameters()
with safe_open(path,framework='pt') as f:
    if "enc_p.ja_bert_proj.weight" in f.keys(): hp.version="2.0"
    hp.data.n_speakers=1; print([k for k in f.keys() if "emb" in k])
    print(hp.version,hp.data.n_speakers)
model=get_net_g(str(path),hp.version,"cpu",hp)
bert="ku-nlp/deberta-v2-large-japanese-char-wwm"
bert_models.load_model(Languages.JP,bert)
bert_models.load_tokenizer(Languages.JP,bert)
pth=torch.load('G_0.pth',map_location='cpu',weights_only=True)
print(pth.keys())
weights=pth['model']
print([k for k in weights if 'emb_g' in k],len(weights))
v=np.load('style.npy')[0].astype('f')
print("style",v.shape,v.min(),v.max())
orig=model.emb_g.weight.detach().clone()
for name,w,style in [('orig',weights.get('emb_g.weight',orig),v),('zero',torch.zeros_like(orig),v),('rand',orig,v),('bare',weights.get('emb_g.weight',orig),v*0)]:
    print(name,w.shape,w.std())
    with torch.no_grad():model.emb_g.weight.copy_(w)
    for line in read_script():
        if line.key in ("01-01","07-10","09-11"):
            torch.manual_seed(128)
            y=infer(line.speech,style,.2,.48,.55,1.07,0,Languages.JP,hp,model,"cpu")
            print(name,line.key,len(y)/44100,y.min(),y.max())
            write(name+line.key+".wav",44100,y)
