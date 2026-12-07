from pathlib import Path
from math import radians,cos,sin,asin,sqrt
import pandas as pd

data=pd.read_csv(Path(__file__).parent/'data/spacex_launch_geo.csv')
coast=(28.56367,-80.57163)  # Reference point from the IBM Folium lab.
pad=tuple(data.loc[data['Launch Site']=='CCAFS SLC-40',['Lat','Long']].iloc[0])
def distance(a,b):
    lat1,lon1,lat2,lon2=map(radians,(*a,*b))
    return 12742*asin(sqrt(sin((lat2-lat1)/2)**2+cos(lat1)*cos(lat2)*sin((lon2-lon1)/2)**2))
def build():
    import folium
    from folium.plugins import MarkerCluster
    m=folium.Map(location=[32,-100],zoom_start=4)
    sites=folium.FeatureGroup(name='Launch sites').add_to(m)
    records=MarkerCluster(name='Launch records',options={'spiderfyOnMaxZoom':True}).add_to(m)
    for name,g in data.groupby('Launch Site'):
        loc=g[['Lat','Long']].iloc[0].tolist()
        folium.CircleMarker(loc,radius=8,tooltip=name,popup=f'{name}: {len(g)} records',color='#005ea8',fill=True).add_to(sites)
    for _,r in data.iterrows():
        ok=int(r['class'])
        folium.Marker([r.Lat,r.Long],popup=f"{r['Launch Site']} | Flight {r['Flight Number']} | {r['Landing Outcome']}",icon=folium.Icon(color='green' if ok else 'red')).add_to(records)
    p=folium.FeatureGroup(name='Coastline distance').add_to(m)
    folium.Marker(coast,tooltip='Coastline reference').add_to(p)
    folium.PolyLine([pad,coast],color='#7b38a2',tooltip=f'{distance(pad,coast):.2f} km').add_to(p)
    folium.LayerControl().add_to(m)
    return m
if __name__=='__main__': build().save('launch_map.html')
