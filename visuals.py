"""Generate static evidence panels with the same observations and filters as the apps."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json
from analysis import df,dash_data,geo,results,matrix,ROOT
from maps import pad,coast,distance
import numpy as np
import pandas as pd

OUT=ROOT/'figures';OUT.mkdir(exist_ok=True)
ink='#182e42'; blue='#1665a0'; green='#008372';orange='#cc602d';purple='#765392';pale='#dbe4ec'
def font(size):
    for path in ['/System/Library/Fonts/Supplemental/Arial.ttf','DejaVuSans.ttf','arial.ttf']:
        try: return ImageFont.truetype(path,size)
        except OSError: pass
    return ImageFont.load_default(size=size)
def start():
    global im,d
    im=Image.new('RGB',(1400,415),'white');d=ImageDraw.Draw(im)
def txt(x,y,s,size=22,color=ink,anchor='lm'):
    d.text((x,y),str(s),font=font(size),fill=color,anchor=anchor)
def save(i):im.save(OUT/f'{i}.png')
def dot(x,y,c,r=5):d.ellipse((x-r,y-r,x+r,y+r),fill=c,outline='white',width=1)
def line(a,b,c=pale,w=1):d.line([a,b],fill=c,width=w)
def scatter(i,xc,yc):
    start(); cats=sorted(df[yc].unique()); left,right,top,bottom=210,1340,60,332
    mx=16000 if xc=='PayloadMass' else 90
    for v in np.linspace(0,mx,6 if mx==90 else 5):
        xp=left+v/mx*(right-left);line((xp,top-5),(xp,bottom));txt(xp,355,f'{v:,.0f}',19,anchor='mm')
    for j,c in enumerate(cats):
        yp=top+(j+.5)/len(cats)*(bottom-top);txt(left-14,yp,c,19,anchor='rm');line((left,yp),(right,yp))
    for _,r in df.iterrows():
        xp=left+r[xc]/mx*(right-left);yp=top+(cats.index(r[yc])+.5)/len(cats)*(bottom-top)+(1 if r.Class else -1)*4
        dot(xp,yp,green if r.Class else orange,6)
    txt(750,390,'Payload mass (kg)' if xc=='PayloadMass' else 'Flight number',22,anchor='mm')
    txt(230,23,'●  Class 1     ',20,green);txt(370,23,'●  Class 0',20,orange);txt(20,25,'Launch site' if yc=='LaunchSite' else 'Orbit',19)
    save(i)
def bars(i,labels,vals,counts):
    start();left,right=85,1360;top,bottom=60,325
    for v in [0,.25,.5,.75,1]:
        yp=bottom-v*(bottom-top);line((left,yp),(right,yp));txt(left-10,yp,f'{v:.0%}',18,anchor='rm')
    width=(right-left)/len(vals)
    for j,(lab,val,n) in enumerate(zip(labels,vals,counts)):
        x=left+(j+.5)*width;y=bottom-val*(bottom-top);d.rectangle((x-width*.27,y,x+width*.27,bottom),fill=blue);txt(x,y-15,f'{val:.0%}',18,anchor='mm');txt(x,350,lab,18,anchor='mm');txt(x,383,n,17,anchor='mm')
    save(i)
def pie(i,labels,vals,colors):
    start();start_angle=-90;total=sum(vals)
    for j,(lab,val,c) in enumerate(zip(labels,vals,colors)):
        end=start_angle+360*val/total;d.pieslice((220,25,575,380),start_angle,end,fill=c,outline='white',width=3);start_angle=end
        y=105+j*62;dot(710,y,c,12);txt(745,y,lab,26);txt(1170,y,f'{val}  ({val/total:.1%})',26,anchor='rm')
    save(i)
def run():
    for args in [(18,'FlightNumber','LaunchSite'),(19,'PayloadMass','LaunchSite'),(21,'FlightNumber','Orbit'),(22,'PayloadMass','Orbit')]:scatter(*args)
    orbit=df.groupby('Orbit').Class.agg(['mean','size']);bars(20,orbit.index,orbit['mean'],['n='+str(n) for n in orbit['size']])
    start();g=df.groupby(df.Date.str[:4]).Class.agg(['mean','size']);prior=None
    for year in range(2010,2021):
        x=110+(year-2010)*119;txt(x,350,year,18,anchor='mm')
        if str(year) not in g.index: prior=None;continue
        row=g.loc[str(year)];y=292-row['mean']*222
        if prior:line(prior,(x,y),blue,4)
        dot(x,y,blue,8);txt(x,y-20,f"{row['mean']:.0%}",20,anchor='mm');txt(x,382,'n='+str(int(row['size'])),16,anchor='mm');prior=(x,y)
    txt(45,28,'Recorded success rate',21);save(23)
    start()
    def xy(lon,lat):return (110+(lon+127)*23,340-(lat-23)*10.4)
    for polygon in json.loads((ROOT/'data/usa.geojson').read_text())['features'][0]['geometry']['coordinates']:
        pts=polygon[0]
        if all(-130<lon<-60 and 24<lat<51 for lon,lat in pts):d.polygon([xy(*v) for v in pts],fill='#e4edf4',outline='#8098ad')
    for s,grp in geo.groupby('Launch Site'):
        x,y=xy(grp.Long.iloc[0],grp.Lat.iloc[0]);dot(x,y,blue,7)
    txt(35,340,'Vandenberg • California',21);txt(915,356,'Cape Canaveral / Kennedy • Florida',21);txt(70,30,'United States | four site labels in two coastal regions',23);save(35)
    start();txt(45,26,'Each circle is one launch record, grouped by the site marker',22)
    for j,(s,g) in enumerate(geo.groupby('Launch Site')):
        y=100+76*j;txt(50,y,s,24); 
        for k,(_,r) in enumerate(g.iterrows()):dot(340+32*k,y,green if r['class'] else orange,11)
        txt(1290,y,f"{g['class'].sum()}/{len(g)}",23,anchor='rm')
    txt(340,385,'Green = class 1     Orange = class 0     Right = successes / records',20);save(36)
    start();a=(220,270);b=(1100,150);line(a,b,purple,6);dot(*a,blue,13);dot(*b,green,13)
    txt(120,320,'CCAFS SLC-40',27);txt(120,356,f'{pad[0]:.5f}, {pad[1]:.5f}',20)
    txt(970,85,'Coastline reference',26);txt(970,116,f'{coast[0]:.5f}, {coast[1]:.5f}',20)
    txt(640,165,f'{distance(pad,coast):.2f} km',36,purple,anchor='mm');txt(30,26,'Plan view | north up, east right',21);save(37)
    g=dash_data.groupby('Launch Site')['class'].agg(['sum','size']);pie(39,g.index,g['sum'],[blue,orange,green,purple])
    site=(g['sum']/g['size']).idxmax();r=g.loc[site];pie(40,['Class 1','Class 0'],[r['sum'],r['size']-r['sum']],[green,orange])
    start();cats=sorted(dash_data['Booster Version Category'].unique());colors=[blue,green,orange,purple,'#9b7c18','#683a49']
    for j,(lo,hi) in enumerate([(0,3000),(3000,10000)]):
        l=100+680*j;rr=l+565;txt(l,46,f'{lo:,}–{hi:,} kg',24)
        subset=dash_data[dash_data['Payload Mass (kg)'].between(lo,hi)]
        for label in [0,1]:
            yy=265-label*135;line((l,yy),(rr,yy));txt(l-10,yy,label,20,anchor='rm')
        for _,r in subset.iterrows():
            xx=l+(rr-l)*(r['Payload Mass (kg)']-lo)/(hi-lo);yy=265-r['class']*135;dot(xx,yy,colors[cats.index(r['Booster Version Category'])],8)
        txt(l,305,f'{lo:,} kg',18);txt(rr,305,f'{hi:,} kg',18,anchor='rm')
    for j,v in enumerate(cats):txt(95+205*j,365,'● '+v,21,colors[j])
    save(41)
    bars(43,[r[0] for r in results],[r[3] for r in results],[f'CV {r[2]:.1%}' for r in results])
    start();txt(740,32,'Predicted class',24,anchor='mm')
    for j in range(2):
        txt(630+280*j,82,j,24,anchor='mm')
        txt(430,162+j*115,f'Observed {j}',24,anchor='rm')
        for k in range(2):
            x=500+k*280;y=108+j*115;d.rectangle((x,y,x+265,y+108),fill='#cbe9df' if k==j else '#f7dace');txt(x+132,y+54,int(matrix.iloc[j,k]),42,anchor='mm')
    save(44)
if __name__=='__main__':run()
