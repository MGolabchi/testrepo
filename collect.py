"""Rebuild the API and Wikipedia extracts using the historical sources in the labs."""
from functools import lru_cache
from pathlib import Path
import pandas as pd
import requests
from bs4 import BeautifulSoup
from io import StringIO

BASE='https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/'
LAUNCHES=BASE+'IBM-DS0321EN-SkillsNetwork/datasets/API_call_spacex_api.json'
LOOKUPS={'rockets':'VbmjUw14jGPt8E8_Hb6lQA','launchpads':'XnXIdEANhnOV_Zs5xtbWgQ','payloads':'6bVXawUSEJdtD1EHI9TQTg','cores':'edwB5Rch3YxgP_Kcq3Fqog'}
WIKI='https://en.wikipedia.org/w/index.php?title=List_of_Falcon_9_and_Falcon_Heavy_launches&oldid=1027686922'
def get(url):
    response=requests.get(url,timeout=60,headers={'User-Agent':'Falcon9CourseAnalysis/1.0 (educational historical data analysis)'})
    response.raise_for_status()
    return response
def api():
    launches=get(LAUNCHES).json()
    refs={}
    for name,key in LOOKUPS.items():
        raw=get(f'{BASE}{key}/{name}.json').json()
        refs[name]=({r['id']:r for r in raw} if isinstance(raw,list) else raw)
    rows=[]
    for flight in launches:
        if len(flight['cores'])!=1 or len(flight['payloads'])!=1 or flight['date_utc'][:10]>'2020-11-13': continue
        if refs['rockets'][flight['rocket']]['name']!='Falcon 9': continue
        core=flight['cores'][0]
        if not core.get('core'): continue
        hardware=refs['cores'][core['core']]
        pad=refs['launchpads'][flight['launchpad']]
        payload=refs['payloads'][flight['payloads'][0]]
        rows.append(dict(Date=flight['date_utc'][:10],BoosterVersion='Falcon 9',PayloadMass=payload['mass_kg'],Orbit=payload['orbit'],LaunchSite=pad['name'],Outcome=f"{core['landing_success']} {core['landing_type']}",Flights=core['flight'],GridFins=core['gridfins'],Reused=core['reused'],Legs=core['legs'],LandingPad=core['landpad'],Block=hardware['block'],ReusedCount=hardware['reuse_count'],Serial=hardware['serial'],Longitude=pad['longitude'],Latitude=pad['latitude']))
    d=pd.DataFrame(rows).sort_values('Date').reset_index(drop=True)
    d.insert(0,'FlightNumber',range(1,len(d)+1))
    d.PayloadMass=d.PayloadMass.fillna(d.PayloadMass.mean())
    d['Class']=d.Outcome.str.startswith('True').astype(int)
    return d

def scrape():
    soup=BeautifulSoup(get(WIKI).text,'html.parser')
    blocks=[]
    for table in soup.select('table.wikitable'):
        heads=' '.join(t.get_text(' ',strip=True) for t in table.select('tr:first-child th')).lower()
        if 'flight' not in heads or 'payload' not in heads: continue
        for note in table.select('sup.reference'): note.decompose()
        d=pd.read_html(StringIO(str(table)))[0]
        d.columns=[' '.join(map(str,c)) if isinstance(c,tuple) else str(c) for c in d.columns]
        # Narrative rows span the table. Keep the first mission row per flight.
        ids=d.iloc[:,0].astype(str).str.extract(r'^\s*(\d+)\s*$')[0]
        d=d.loc[ids.notna()].copy()
        d['FlightID']=ids[ids.notna()].astype(int)
        blocks.append(d.drop_duplicates('FlightID'))
    if not blocks: raise ValueError('No launch tables matched the historical schema.')
    return pd.concat(blocks,ignore_index=True).drop_duplicates('FlightID')
if __name__=='__main__':
    out=Path('refreshed');out.mkdir(exist_ok=True)
    for name,loader in [('api',api),('wikipedia',scrape)]:
        d=loader();d.to_csv(out/f'{name}.csv',index=False);print(name,len(d));print(d.head(3))
