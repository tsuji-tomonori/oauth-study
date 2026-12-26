from pathlib import Path
import torch, numpy as np
from safetensors import safe_open
from scipy.io.wavfile import write
from common import read_script
from style_bert_vits2.tts_model import TTSModel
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
model=TTSModel(path,hp,np.zeros((1,256),dtype=np.float32),device="cpu")
model.load()
with torch.no_grad():model.net_g.emb_g.weight.zero_()
bert="ku-nlp/deberta-v2-large-japanese-char-wwm"
bert_models.load_model(Languages.JP,bert)
bert_models.load_tokenizer(Languages.JP,bert)
for line in read_script():
    if line.key in ("01-01","01-03","06-04","09-11","13-12","16-05") or "Client Credentials" in line.text:
        print(line.key,line.speech)
        sr,y=model.infer(text=line.speech,line_split=False,noise=.35,noise_w=.45,sdp_ratio=.2)
        print(sr,len(y)/sr,y.min(),y.max())
        write(line.key+".wav",sr,y)
