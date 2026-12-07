"""Insert live Folium and Dash browser captures into the supplied PPTX and PDF.

Run from the unpacked project after copying the two reports to this folder.
The originals remain available and the updated files are written in submission/.
"""
from pathlib import Path
from threading import Thread
from tempfile import TemporaryDirectory
import io
from PIL import Image,ImageOps
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
from pptx import Presentation
from pptx.util import Pt
import pymupdf
from maps import build, pad, coast
from dashboard import app, figures
import plotly.io as pio

ROOT=Path(__file__).parent.resolve()
DEST=ROOT/'submission'
def settle_map(page):
    page.wait_for_function("() => Array.from(document.querySelectorAll('.leaflet-tile')).some(t => t.complete && t.naturalWidth > 0)")
    page.wait_for_timeout(1200)
def capture():
    DEST.mkdir(exist_ok=True)
    with TemporaryDirectory() as tmp,sync_playwright() as pw:
        tmp=Path(tmp)
        m=build()
        m.save(tmp/'map.html')
        browser=pw.chromium.launch()
        page=browser.new_page(viewport={'width':1400,'height':520},device_scale_factor=1)
        page.goto((tmp/'map.html').as_uri(),wait_until='domcontentloaded')
        name=m.get_name()
        page.wait_for_function(f'window.{name} && window.{name}._loaded')
        # Hide clustered records for the overview so four site circle markers remain.
        cluster=next(c for c in m._children.values() if c.__class__.__name__=='MarkerCluster').get_name()
        page.evaluate(f'{name}.removeLayer({cluster}); {name}.fitBounds([[27,-121],[36,-79]],{{padding:[35,35],animate:false}})')
        settle_map(page);page.screenshot(path=DEST/'35.png')
        page.evaluate(f'{name}.addLayer({cluster}); {name}.setView({list(pad)},18,{{animate:false}})')
        settle_map(page)
        page.locator('.marker-cluster').first.click()
        page.wait_for_timeout(500);page.screenshot(path=DEST/'36.png')
        page.evaluate(f'{name}.removeLayer({cluster}); {name}.fitBounds({[list(pad),list(coast)]},{{padding:[100,100],animate:false}})')
        page.evaluate(f'{name}.eachLayer(l => {{if (l instanceof L.Polyline && l.getTooltip()) l.openTooltip()}})')
        settle_map(page);page.screenshot(path=DEST/'37.png')
        server=make_server('127.0.0.1',0,app.server)
        th=Thread(target=server.serve_forever,daemon=True);th.start()
        try:
            page.goto(f'http://127.0.0.1:{server.server_port}')
            page.locator('#pie .main-svg').first.wait_for()
            # Render the exact callback results for the four requested filter states.
            # Plotly's HTML export uses the same Plotly.js graph renderer as dcc.Graph.
            def snap(site,limits,kind,file,width=1400):
                figure=figures(site,limits)[kind]
                figure.update_layout(width=width,height=480,margin=dict(t=60,b=55,l=75,r=50))
                html=tmp/'figure.html';html.write_text(pio.to_html(figure,include_plotlyjs=True,full_html=True))
                page.goto(html.as_uri());plot=page.locator('.js-plotly-plot');plot.locator('.main-svg').first.wait_for();plot.screenshot(path=file)
            snap('All sites',[0,10000],0,DEST/'39.png')
            snap('KSC LC-39A',[0,10000],0,DEST/'40.png')
            for j,limits in enumerate([[0,3000],[3000,10000]]):snap('All sites',limits,1,tmp/f'{j}.png',700)
            canvas=Image.new('RGB',(1400,480),'white')
            for j in [0,1]:canvas.paste(Image.open(tmp/f'{j}.png'),(700*j,0))
            canvas.save(DEST/'41.png')
        finally:server.shutdown();browser.close()
def update():
    deck=Presentation(ROOT/'Falcon9_Capstone.pptx')
    pdf=pymupdf.open(ROOT/'Data Science Capstone Project Report.pdf')
    for n in (35,36,37,39,40,41):
        shot=Image.open(DEST/f'{n}.png').convert('RGB')
        panel=ImageOps.pad(shot,(1500,445),color='white')
        buf=io.BytesIO();panel.save(buf,format='PNG');blob=buf.getvalue()
        slide=deck.slides[n-1];old=next(sh for sh in slide.shapes if sh.shape_type==13)
        old._element.getparent().remove(old._element)
        slide.shapes.add_picture(io.BytesIO(blob),Pt(54),Pt(104),Pt(852),Pt(253))
        pdf[n-1].insert_image(pymupdf.Rect(54,104,906,357),stream=blob)
    deck.save(DEST/'Falcon9_Capstone.pptx');pdf.save(DEST/'Data Science Capstone Project Report.pdf')
if __name__=='__main__':capture();update()
