from pathlib import Path
import pandas as pd
from dash import Dash, dcc, html, Input, Output
import plotly.express as px

data=pd.read_csv(Path(__file__).parent/'data/spacex_launch_dash.csv')
mass='Payload Mass (kg)'
app=Dash(__name__)
app.layout=html.Main([html.H1('Falcon 9 landing outcomes'),html.Label('Launch site'),
    dcc.Dropdown(['All sites',*sorted(data['Launch Site'].unique())],'All sites',id='site',clearable=False),
    html.Label('Payload range (kg)'),dcc.RangeSlider(0,10000,500,value=[0,10000],id='mass',marks={i:str(i) for i in range(0,10001,2000)}),
    dcc.Graph(id='pie'),dcc.Graph(id='scatter')],style={'maxWidth':'980px','margin':'auto','fontFamily':'Arial'})
@app.callback(Output('pie','figure'),Output('scatter','figure'),Input('site','value'),Input('mass','value'))
def figures(site,limits):
    d=data[data[mass].between(*limits)].copy()
    if site!='All sites': d=d[d['Launch Site']==site]
    d['Outcome']=d['class'].map({0:'Class 0',1:'Class 1'})
    if site=='All sites':
        counts=d[d['class']==1]['Launch Site'].value_counts()
        title='Share of successful landings by site'
    else:
        counts=d.Outcome.value_counts()
        title=f'Landing outcomes at {site}'
    pie=px.pie(names=counts.index,values=counts.values,title=title)
    scatter=px.scatter(d,x=mass,y='class',color='Booster Version Category',hover_data=['Launch Site','Flight Number'],title='Payload and landing outcome')
    scatter.update_yaxes(tickvals=[0,1],title='Landing class')
    return pie,scatter
if __name__=='__main__': app.run(debug=False)
