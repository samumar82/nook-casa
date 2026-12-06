"""Smoke/regression tests for the real Nook Casa 0.11 Pillow renderer.

Does not connect to Home Assistant and never exposes real user data.
"""
from datetime import datetime, timedelta
from pathlib import Path
import io
import sys
from PIL import Image, ImageChops

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'nook_casa'))
try:
    import server as s
    render=s.render
    tz=s.TZ
except ImportError:
    from renderer_v011 import _nook11_render as render
    from zoneinfo import ZoneInfo
    tz=ZoneInfo('Europe/Rome')

now=datetime(2026,12,6,19,10,tzinfo=tz)
record={'start':now, 'title':'Appuntamento con la squadra', 'all_day':False}
common={
    'occasion':'San Nicola', 'nook07_agenda':[record],
    'aqi':'42', 'nook07_allergens':'bassa',
    'nook11_temp':12, 'nook11_weather_condition':'partlycloudy',
    'solar':'5.8','grid':'0.3','consumption':'8.1',
    'soc':'68','nook10_day_charge':1.26,'nook10_day_discharge':2.7,
    'spanky':'91','nook09_ev_range':392,
    'waste_name':'Umido','waste_date':'Domani',
    'news':{'text':'Una notizia di esempio sul settore energetico europeo',
            'date':now.isoformat(),
            'headlines':[{'text':'Secondo titolo di notizia'}]},
    'nook07_alerts':[('DPC','Allerta rossa'),('SCIOPERI','Sciopero trasporti domani')],
    'forecast':[{'datetime':(now+timedelta(days=i)).isoformat(),
                 'condition':'rainy','temperature':14+i,'templow':5+i} for i in range(4)],
}
images={}
for scenario in ('normal','missing','long','empty'):
    data=dict(common)
    if scenario=='missing':
        data.update({'nook11_temp':None,'nook10_day_charge':None,
                     'nook10_day_discharge':None,'nook09_ev_range':None,'aqi':'unavailable',
                     'news':{'unavailable':True}})
    if scenario=='long':
        data['nook07_agenda']=[dict(record,title='Appuntamento molto lungo con una descrizione ripetuta '*8)]*6
        data['news']={'text':'Cronaca del giorno con lunghissimo testo. '*25,
                      'headlines':[{'text':'Aggiornamento approfondito e dettagliato '*17}]*4}
    if scenario=='empty':
        data.update({'nook07_agenda':[], 'forecast':[], 'news':{},
                     'nook07_alerts':[],'waste_name':None})
    png=render(data,now,900)
    im=Image.open(io.BytesIO(png))
    assert im.size==(600,800),(scenario,im.size)
    assert im.mode=='L'
    assert im.getextrema()[0] <= 15
    images[scenario]=im

# Daily energy readouts must change the actual bitmap in their panel.
with_energy=images['normal'].rotate(-90,expand=True)
no_energy=Image.open(io.BytesIO(render(dict(common,nook10_day_charge=None,
    nook10_day_discharge=None),now,900))).rotate(-90,expand=True)
assert ImageChops.difference(with_energy.crop((614,266,785,315)),
                             no_energy.crop((614,266,785,315))).getbbox() is not None
assert images['normal'].tobytes()!=images['long'].tobytes()
print('PASS: 600x800 transport, grayscale, real-data energy, missing state and long text')
