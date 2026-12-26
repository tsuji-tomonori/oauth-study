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
with torch.no_grad():model.emb_g.weight.zero_()
bert="ku-nlp/deberta-v2-large-japanese-char-wwm"
bert_models.load_model(Languages.JP,bert)
bert_models.load_tokenizer(Languages.JP,bert)
for line in read_script():
    if line.key in ("01-01","01-03","06-04","09-11","13-12","16-05") or "Client Credentials" in line.text:
        print(line.key,line.speech)
        sr=44100
        y=infer(line.speech,np.zeros(256,dtype=np.float32),.2,.35,.45,1.,0,Languages.JP,hp,model,"cpu")
        print(sr,len(y)/sr,y.min(),y.max())
        write(line.key+".wav",sr,y)
