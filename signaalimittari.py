"""Ennustavatko uutissignaalit kurssia? Vain lukee arkistoa, ei verkkoa.

  python signaalimittari.py v4 v5

IC = signaalin ja tulevan tuoton järjestyskorrelaatio (0 = arvausta, 0,05 = hyvä). t yli 2 = tuskin sattumaa.
Tuotto lasketaan seuraavan päivän avauksesta, ja siitä on vähennetty päivän mediaaniosake.
"""
import sys,yaml,warnings; warnings.filterwarnings("ignore")
import pandas as pd,numpy as np,importlib,glob
c=yaml.safe_load(open('config.yaml'));o=c['osakkeet'];perus=o['helsinki']+o['pohjoismaat']
d=pd.concat([pd.read_csv(f) for f in sorted(glob.glob('arkisto/kurssit/*.csv'))]).drop_duplicates(['osake','paiva'],keep='last')
d['paiva']=pd.to_datetime(d.paiva)
C=d.pivot(index='paiva',columns='osake',values='paatos');O=d.pivot(index='paiva',columns='osake',values='avaus')
perus=[t for t in perus if t in C]
print(C.index[0].date(),C.index[-1].date(),len(C),len(perus))
def ic(sig,h,cols):
    # osto seuraavan päivän avaukseen, tuotto h päivän päästä, markkinan keskiarvo pois
    f=(C.shift(-h)/O.shift(-1)-1)[cols]; f=f.sub(f.median(axis=1),axis=0)
    ics=[];ylä=[];ala=[]
    for p in sig.index:
        s=sig.loc[p,cols];y=f.loc[p];m=s.notna()&y.notna()&(s.abs()>0.05)
        if m.sum()<15: continue
        ics.append(s[m].rank().corr(y[m].rank()))
        ylä+=list(y[m&(s>0.3)]);ala+=list(y[m&(s<-0.3)])
    ics=np.array(ics);t=ics.mean()/ics.std()*np.sqrt(len(ics)/h) if len(ics)>2 else 0
    return f"IC {ics.mean():+.3f} (t {t:+.1f}, {len(ics)} pv)  myönteiset {np.mean(ylä)*100:+.2f}% n={len(ylä)}  kielteiset {np.mean(ala)*100:+.2f}% n={len(ala)}"
for v in sys.argv[1:] or ['v4', 'v5']:
    U=importlib.import_module(f'versiot.{v}.botti.uutiset');SG=importlib.import_module(f'versiot.{v}.botti.signaalit')
    s=SG.Signaalit(U.lataa_arkisto(),C.index,perus)
    for nimi in ('uutis_lyhyt','analyytikko','sisapiiri'):
        for h in (1,5,10):
            try: print(v,f"{nimi:12}",f"{h:2}pv",ic(getattr(s,nimi),h,perus),flush=True)
            except Exception as e: print(v,nimi,h,'ei dataa',type(e).__name__)
