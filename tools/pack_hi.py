import json,numpy as np,base64
d=json.load(open('human_hi.json'))
P=np.array(d['pos'],np.float32);I=np.array(d['idx'],np.uint16);SI=np.array(d['si'],np.uint8);SW=np.round(np.array(d['sw'])*255).astype(np.uint8)
q=np.round(P*4000).astype(np.int16)
b=lambda a:base64.b64encode(a.tobytes()).decode()
meta={'bones':d['bones'],'bh':d['bh'],'bt':d['bt'],'eyes':d['eyes']}
js="const HUMAN_HI={pos:'%s',idx:'%s',si:'%s',sw:'%s',meta:%s}; // CC0 MakeHuman hm08 base mesh + game-engine rig weights (makehumancommunity/mpfb2), decimated and reduced to 17 bones\n"%(b(q),b(I),b(SI),b(SW),json.dumps(meta,separators=(',',':')))
open('human_hi.js','w').write(js);print(len(js))
