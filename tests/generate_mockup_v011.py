import sys, io
from datetime import datetime,timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'nook_casa'))
from renderer_v011 import _nook11_render
now=datetime(2026,12,6,19,10,tzinfo=ZoneInfo('Europe/Rome'))
sample={
 'occasion':"San Nicola di Bari",'aqi':'42','nook07_allergens':'bassa','soc':76,
 'nook11_temp':8,'nook11_weather_condition':'partlycloudy',
 'nook10_day_charge':5.8,'nook10_day_discharge':4.1,
 'solar':'12.6','grid':'4.8','consumption':'7.9',
 'spanky':'68','nook09_ev_range':338,'waste_name':'Plastica e metalli','waste_date':'Domani',
 'nook07_agenda':[
  {'start':now.replace(hour=9,minute=30),'title':'Riunione di progetto','all_day':False},
  {'start':now.replace(hour=12,minute=30),'title':'Pranzo con Luca','all_day':False},
  {'start':now.replace(hour=15,minute=0),'title':'Call fornitore impianto fotovoltaico','all_day':False},
  {'start':now.replace(hour=18,minute=30),'title':'Palestra','all_day':False},
  {'start':now+timedelta(days=1),'title':'Visita di controllo','all_day':False},
 ],
 'news':{'text':'Governo: via libera al decreto sull’energia, incentivi alle rinnovabili e alle famiglie',
         'date':now.isoformat(),
         'headlines':[
         {'text':'UE, accordo su nuove misure per il clima entro il 2030'},
         {'text':'Scuola, al via le iscrizioni per l’anno prossimo'},
         {'text':'Spazio, nuovo progetto di ricerca europeo'}]},
 'nook07_alerts':[],
 'forecast': [{'datetime':(now+timedelta(days=i)).isoformat(),'condition':c,'temperature':11+i,'templow':5+i} for i,c in enumerate(['partlycloudy','sunny','cloudy','rainy'])]
}
raw=_nook11_render(sample,now,900)
im=Image.open(io.BytesIO(raw))
assert im.size==(600,800) and im.mode=='L'
layout=im.rotate(-90,expand=True)
assert layout.size==(800,600)
layout.save(ROOT/'docs/images/mockup-v011.png')
print('wrote',ROOT/'docs/images/mockup-v011.png')
