import numpy as np, wave, sys
SR=44100; T=15.0; n=int(SR*T); t=np.arange(n)/SR
m=lambda k: 440*2**((k-69)/12)
def render(name,BPM,chords,voices,drums,seed):
    rng=np.random.default_rng(seed); beat=60/BPM; out=np.zeros((n,2))
    def add(s,start,amp,pan=0.0):
        i0=int(start*SR); L=min(len(s),n-i0)
        if L<=0: return
        out[i0:i0+L,0]+=s[:L]*amp*(1-pan); out[i0:i0+L,1]+=s[:L]*amp*(1+pan)
    def tone(f,dur,kind):
        L=int(dur*SR); tt=np.arange(L)/SR
        if kind=="marimba":
            return (np.sin(2*np.pi*f*tt)+0.3*np.sin(2*np.pi*4*f*tt)*np.exp(-tt*25))*np.exp(-tt*7)*(1-np.exp(-tt*400))
        if kind=="uke":
            return (np.sin(2*np.pi*f*tt)+0.5*np.sin(2*np.pi*2*f*tt)+0.25*np.sin(2*np.pi*3*f*tt)+0.1*np.sin(2*np.pi*5*f*tt))*np.exp(-tt*4)*(1-np.exp(-tt*500))
        if kind=="piano":
            return (np.sin(2*np.pi*f*tt)+0.35*np.sin(2*np.pi*2*f*tt)*np.exp(-tt*3)+0.1*np.sin(2*np.pi*3*f*tt)*np.exp(-tt*5))*np.exp(-tt*1.3)*(1-np.exp(-tt*300))
        if kind=="pad":
            env=np.minimum(1,tt/1.2)*np.minimum(1,(dur-tt)/1.2)
            return sum(np.sin(2*np.pi*f*d*tt+p) for d,p in ((1,0),(1.003,1.3),(0.997,2.1),(2,0.5)))/4*env
        if kind=="bass":
            return np.sin(2*np.pi*f*tt)*np.exp(-tt*1.8)*(1-np.exp(-tt*150))
        if kind=="bell":
            return (np.sin(2*np.pi*f*tt)+0.4*np.sin(2*np.pi*2.76*f*tt)*np.exp(-tt*4))*np.exp(-tt*1.6)*(1-np.exp(-tt*300))
    bar=4*beat; k=0; s0=0.0
    while s0<T:
        root,ch=chords[k%len(chords)]
        for v in voices: v(add,tone,s0,bar,root,ch,beat,rng)
        s0+=bar; k+=1
    if drums:
        b=0
        while b*beat<T:
            st=b*beat
            if drums.get("kick") and b%2==0:
                L=int(0.3*SR); tt=np.arange(L)/SR; f=48+55*np.exp(-tt*30)
                add(np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*10),st,drums["kick"])
            if drums.get("clap") and b%2==1:
                L=int(0.15*SR); tt=np.arange(L)/SR; s=rng.normal(0,1,L)
                add(np.convolve(s,np.ones(5)/5,'same')*np.exp(-tt*25),st,drums["clap"])
            if drums.get("shaker"):
                for h in (0,0.5):
                    L=int(0.05*SR); s=rng.normal(0,1,L); s=s-np.convolve(s,np.ones(3)/3,'same')
                    add(s*np.exp(-np.arange(L)/SR*70),st+h*beat,drums["shaker"],0.2)
            b+=1
    rev=np.zeros_like(out)
    for d,g in ((0.029,0.3),(0.043,0.25),(0.067,0.2),(0.097,0.15),(0.14,0.1),(0.19,0.07)):
        s=int(d*SR); rev[s:,0]+=out[:-s,1]*g; rev[s:,1]+=out[:-s,0]*g
    out=out+rev
    out*=(np.minimum(1,t/0.4)*np.minimum(1,(T-t)/1.8))[:,None]
    out/=np.abs(out).max()*1.12
    w=wave.open(name,"wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((out*32767).astype(np.int16).tobytes()); w.close()

# B: bright marimba + ukulele travel pop, 104 BPM, I-V-vi-IV in D
def B_uke(add,tone,s0,bar,root,ch,beat,rng):
    pat=[0,0.75,1.5,2,2.75,3.5]   # island strum
    for p in pat:
        for j,x in enumerate(ch[:3]): add(tone(m(x),0.5,"uke"),s0+p*beat+j*0.012,0.035,-0.25)
def B_mar(add,tone,s0,bar,root,ch,beat,rng):
    mel=[ch[2]+12,ch[1]+12,ch[3]+12,ch[2]+12,ch[1]+12,ch[0]+12,ch[1]+12,ch[2]+12]
    for j,x in enumerate(mel):
        if j in (0,2,3,5,6): add(tone(m(x),0.6,"marimba"),s0+j*beat/2,0.07,0.3)
def B_bass(add,tone,s0,bar,root,ch,beat,rng):
    add(tone(m(root),1.2,"bass"),s0,0.22); add(tone(m(root+7),0.8,"bass"),s0+2*beat,0.15)
Bch=[(38,[62,66,69,74]),(45,[61,64,69,73]),(47,[62,66,71,74]),(43,[62,67,71,74])]
render("music_B.wav",104,Bch,[B_uke,B_mar,B_bass],{"kick":0.25,"clap":0.06,"shaker":0.03},5)

# C: calm ambient piano + pad, no drums, 72 BPM
def C_piano(add,tone,s0,bar,root,ch,beat,rng):
    for j,x in enumerate([ch[0],ch[1],ch[2],ch[3],ch[2],ch[1]]):
        add(tone(m(x+12),2.5,"piano"),s0+j*beat*0.66,0.06,(j%2-0.5)*0.4)
def C_pad(add,tone,s0,bar,root,ch,beat,rng):
    for x in ch[:3]: add(tone(m(x),bar+0.6,"pad"),s0,0.03)
    add(tone(m(root),bar,"bass"),s0,0.15)
Cch=[(41,[57,60,64,67]),(43,[55,59,62,67]),(45,[57,60,64,69]),(40,[55,59,64,67])]
render("music_C.wav",72,Cch,[C_piano,C_pad],None,7)

# D: upbeat bells + pad + light beat, 96 BPM
def D_bell(add,tone,s0,bar,root,ch,beat,rng):
    seq=[ch[0],ch[2],ch[1],ch[3],ch[2],ch[1],ch[3],ch[2]]
    for j,x in enumerate(seq): add(tone(m(x+12),1.2,"bell"),s0+j*beat/2,0.05,(j%2-0.5)*0.5)
def D_pad(add,tone,s0,bar,root,ch,beat,rng):
    for x in ch[:3]: add(tone(m(x),bar+0.5,"pad"),s0,0.028)
    add(tone(m(root),1.0,"bass"),s0,0.2); add(tone(m(root),0.8,"bass"),s0+1.5*beat,0.12); add(tone(m(root+7),0.8,"bass"),s0+3*beat,0.12)
Dch=[(45,[60,64,67,69]),(41,[60,65,69,72]),(48,[60,64,67,71]),(43,[59,62,67,71])]
render("music_D.wav",96,Dch,[D_bell,D_pad],{"kick":0.28,"clap":0.07,"shaker":0.025},9)
