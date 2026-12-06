"""Nook Casa 0.11.0: live 800x600 e-ink layout, read-only.

The page retains the legacy client's 600x800 PNG transport (rotated).
No Nook battery, heat-pump operation, or civil-protection alert is drawn.
News uses actual recent Telegram posts, never synthetic headlines/photos.
"""

NOOK11_ROTATION_DEGREES = 90


def _nook11_render(data, now, interval):
    import io
    import math
    from datetime import timedelta
    from PIL import Image, ImageDraw, ImageFont

    im = Image.new('L', (800, 600), 255)
    d = ImageDraw.Draw(im)
    INK, SOFT, LINE, PALE = 0, 77, 120, 232
    cache = {}

    def font(sz, bold=False, serif=False):
        sz = max(8, int(sz))
        key = (sz, bold, serif)
        if key not in cache:
            if serif:
                family = 'DejaVuSerif-Bold.ttf' if bold else 'DejaVuSerif.ttf'
            else:
                family = 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'
            cache[key] = ImageFont.truetype(family, sz)
        return cache[key]

    def norm(value):
        return ' '.join(str(value if value is not None else '—').split())

    def fit(value, sz, width, bold=False, serif=False):
        s = norm(value)
        f = font(sz, bold, serif)
        if d.textlength(s, font=f) <= width:
            return s
        while s and d.textlength(s+'…', font=f) > width:
            s = s[:-1]
        return s.rstrip(' .')+'…' if s else '—'

    def put(x, y, value, sz=15, width=770, bold=False, serif=False, fill=INK):
        if width <= 5:
            return
        d.text((x, y), fit(value, sz, width, bold, serif), font=font(sz,bold,serif), fill=fill)

    def centered(x1, x2, y, value, sz=14, bold=False, fill=INK):
        value = fit(value, sz, x2-x1-3, bold)
        w = d.textlength(value, font=font(sz,bold))
        d.text((round((x1+x2-w)/2), y), value, font=font(sz,bold), fill=fill)

    def wrapped(text, max_width, sz, bold=False, serif=False, max_lines=3):
        words = norm(text).split()
        lines, cur = [], ''
        for word in words:
            trial = (cur+' '+word).strip()
            if d.textlength(trial, font=font(sz,bold,serif)) <= max_width:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
                if len(lines) == max_lines:
                    break
        if cur and len(lines) < max_lines:
            lines.append(cur)
        consumed = ' '.join(lines)
        if len(consumed) < len(norm(text)) and lines:
            lines[-1] = fit(lines[-1]+'…', sz, max_width, bold, serif)
        return lines

    def box(x1,y1,x2,y2, radius=8):
        d.rounded_rectangle((x1,y1,x2,y2), radius=radius, outline=INK, width=1)

    def hr(x1,y,x2,shade=LINE):
        d.line((x1,y,x2,y),fill=shade,width=1)

    def vr(x,y1,y2,shade=LINE):
        d.line((x,y1,x,y2),fill=shade,width=1)

    def val(value, digits=0):
        try:
            v=float(value)
            if not math.isfinite(v): raise ValueError()
            return f'{v:.{digits}f}'.replace('.',',')
        except (ValueError,TypeError):
            return '—'

    def fmt_kwh(v):
        a=val(v,1)
        return a+' kWh' if a!='—' else '—'

    def icon(which,x,y,s=24):
        # True vector icons for the 6-inch monochrome panel, no emoji fonts.
        if which=='calendar':
            d.rounded_rectangle((x+3,y+5,x+s-3,y+s-2),radius=3,outline=INK,width=2)
            d.line((x+4,y+11,x+s-4,y+11),fill=INK,width=2)
            for k in (8,s-8):d.line((x+k,y+2,x+k,y+8),fill=INK,width=2)
        elif which=='sun':
            cx,cy,r=x+s/2,y+s/2,s*.23
            d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=INK,width=2)
            for deg in range(0,360,45):
                a=math.radians(deg)
                d.line((cx+math.cos(a)*r*1.35,cy+math.sin(a)*r*1.35,
                        cx+math.cos(a)*r*1.8,cy+math.sin(a)*r*1.8),fill=INK,width=2)
        elif which in ('cloud','rain','partlycloudy'):
            # Keep entire shape inside the requested square.
            if which=='partlycloudy':
                icon('sun',x+s*.42,y,s*.52)
            d.ellipse((x+s*.13,y+s*.49,x+s*.50,y+s*.82),fill=255,outline=INK,width=2)
            d.ellipse((x+s*.32,y+s*.30,x+s*.76,y+s*.81),fill=255,outline=INK,width=2)
            d.line((x+s*.23,y+s*.81,x+s*.76,y+s*.81),fill=INK,width=2)
            if which=='rain':
                for dx in (.34,.55,.72):
                    d.line((x+s*dx,y+s*.86,x+s*(dx-.08),y+s*.99),fill=INK,width=1)
        elif which=='flower':
            cx,cy=x+s/2,y+s/2
            for a in range(0,360,60):
                th=math.radians(a)
                px=cx+math.cos(th)*s*.24;py=cy+math.sin(th)*s*.24
                d.ellipse((px-s*.13,py-s*.13,px+s*.13,py+s*.13),outline=INK,width=2)
            d.ellipse((cx-2,cy-2,cx+2,cy+2),fill=INK)
        elif which=='leaf':
            d.ellipse((x+3,y+3,x+s-3,y+s-4),outline=INK,width=2)
            d.line((x+6,y+s-4,x+s-5,y+5),fill=INK,width=2)
        elif which=='solar':
            icon('sun',x,y,s)
        elif which=='grid':
            d.line((x+s*.50,y+2,x+s*.2,y+s-2),fill=INK,width=2)
            d.line((x+s*.50,y+2,x+s*.8,y+s-2),fill=INK,width=2)
            for frac in (.33,.57,.80):
                yy=y+s*frac
                d.line((x+s*(.2+.3*(1-frac)),yy,x+s*(.8-.3*(1-frac)),yy),fill=INK,width=2)
        elif which=='house':
            d.line((x+2,y+s*.46,x+s*.5,y+2,x+s-2,y+s*.46),fill=INK,width=2)
            d.rectangle((x+5,y+s*.45,x+s-5,y+s-3),outline=INK,width=2)
        elif which=='battery':
            d.rounded_rectangle((x+1,y+3,x+s-5,y+s-3),radius=2,outline=INK,width=2)
            d.rectangle((x+s-5,y+s*.33,x+s-2,y+s*.67),fill=INK)
        elif which=='car':
            d.line((x+3,y+s*.6,x+s*.22,y+s*.34,x+s*.73,y+s*.34,x+s-3,y+s*.6),fill=INK,width=2)
            d.rounded_rectangle((x+2,y+s*.55,x+s-2,y+s*.85),radius=3,outline=INK,width=2)
            for dx in (.2,.78):
                d.ellipse((x+s*dx-2,y+s*.82-2,x+s*dx+2,y+s*.82+2),fill=INK)
        elif which=='waste':
            d.rectangle((x+4,y+5,x+s-4,y+s-3),outline=INK,width=2)
            d.line((x+2,y+5,x+s-2,y+5),fill=INK,width=2)
            d.line((x+s*.35,y+2,x+s*.65,y+2),fill=INK,width=2)
        elif which=='news':
            d.rounded_rectangle((x+2,y+2,x+s-2,y+s-2),radius=2,outline=INK,width=2)
            for i in (.30,.49,.68):
                yy=y+s*i
                d.line((x+s*.28,yy,x+s*.79,yy),fill=INK,width=2)
        elif which=='bolt':
            d.polygon([(x+s*.58,y+1),(x+s*.26,y+s*.54),
                       (x+s*.50,y+s*.54),(x+s*.41,y+s-1),
                       (x+s*.80,y+s*.37),(x+s*.55,y+s*.37)], fill=INK)

    def weather_icon(x,y,s,condition):
        c=str(condition or '').lower()
        if c in ('sunny','clear-night'):return icon('sun',x,y,s)
        if c in ('rainy','pouring','lightning-rainy','snowy-rainy'):return icon('rain',x,y,s)
        return icon('cloud' if c in ('cloudy','fog') else 'partlycloudy',x,y,s)

    wd=('Lunedì','Martedì','Mercoledì','Giovedì','Venerdì','Sabato','Domenica')
    short=('Lun','Mar','Mer','Gio','Ven','Sab','Dom')
    months=('gennaio','febbraio','marzo','aprile','maggio','giugno','luglio',
            'agosto','settembre','ottobre','novembre','dicembre')
    date_label = f'{wd[now.weekday()]} {now.day} {months[now.month-1]} {now.year}'
    # Header uses all available width; no project title and no rule under saint.
    put(12,2,date_label,24,636,True,True)
    put(14,32,data.get('occasion') or '',16,600,False,True)
    put(665,15,'LDP '+now.strftime('%d/%m %H:%M'),12,126,True)

    # Agenda on the left. Events come from the user's configured HA calendar.
    box(8,64,405,401)
    icon('calendar',19,76,28)
    put(54,73,'Agenda',20,185,True,True)
    events=data.get('nook07_agenda') or []
    if events:
        grouped={}
        for ev in events[:7]:
            dt=ev.get('start')
            if not hasattr(dt,'date'):continue
            grouped.setdefault(dt.date(),[]).append(ev)
        y=114
        shown=0
        for day in sorted(grouped):
            if shown>=6 or y>360:break
            marker='Oggi' if day==now.date() else 'Domani' if day==now.date()+timedelta(days=1) else short[day.weekday()]+' '+day.strftime('%d/%m')
            # Date caption consumes 23px only when groups change.
            d.rounded_rectangle((20,y,141,y+21),radius=6,fill=PALE)
            put(29,y+2,marker,12,108,True)
            y+=24
            for ev in grouped[day]:
                if shown>=6 or y+24>388:break
                dt=ev.get('start')
                when='Tutto il dì' if ev.get('all_day') else dt.strftime('%H:%M')
                put(20,y,when,14,92,True)
                vr(111,y, y+20,LINE)
                put(123,y,norm(ev.get('title') or 'Appuntamento'),15,266,True)
                y+=31
                shown+=1
            if y+24<385:hr(20,y-3,393,PALE)
        if not shown:put(22,164,'Nessun impegno programmato',15,360)
    else:
        put(22,154,'Nessun impegno nei prossimi giorni',14,366)

    # Weather (current + three day previews).
    box(415,64,792,128)
    forecast={}
    for f in data.get('forecast') or []:
        try:
            dt=f.get('datetime')
            if dt:
                from datetime import datetime
                when=datetime.fromisoformat(str(dt).replace('Z','+00:00'))
                forecast[when.date()]=f
        except (ValueError,TypeError,KeyError):pass
    today=forecast.get(now.date(), (data.get('forecast') or [{}])[0] if data.get('forecast') else {})
    temp=data.get('nook11_temp')
    if temp in (None,'unknown','unavailable',''): temp=today.get('temperature')
    weather_icon(422,77,43,data.get('nook11_weather_condition') or today.get('condition'))
    put(470,69,val(temp)+'°C',27,105,True)
    put(468,103,'Meteo oggi',11,105)
    vr(577,74,119,LINE)
    upcoming=[now.date()+timedelta(days=k) for k in (1,2,3)]
    for j,day in enumerate(upcoming):
        xx=583+j*68
        f=forecast.get(day,{})
        centered(xx,xx+67,70,short[day.weekday()],12,True)
        weather_icon(xx+20,85,27,f.get('condition'))
        hi=val(f.get('temperature'))
        lo=val(f.get('templow'))
        centered(xx,xx+67,111,f'{hi}°/{lo}°',11,True)
        if j<2: vr(xx+67,77,117,PALE)

    # AQI and pollen risk; no city label and no DPC warnings.
    box(415,134,792,185)
    icon('leaf',424,145,27)
    put(456,138,'AQI',13,75,True)
    put(458,156,val(data.get('aqi')),21,65,True)
    try:
        aq=float(data.get('aqi'))
        qual='Buona' if aq<=50 else 'Moderata' if aq<=100 else 'Elevata'
    except (ValueError,TypeError):qual='—'
    put(518,162,qual,12,79)
    vr(606,143,177,LINE)
    icon('flower',615,146,26)
    put(647,138,'Allergeni',13,130,True)
    put(647,158,str(data.get('nook07_allergens') or '—').capitalize(),15,133,True)

    # Household daily energy metrics, home battery charge/discharge today.
    box(415,191,792,317)
    icon('bolt',424,200,23)
    put(451,197,'Energia oggi',17,168,True,True)
    vr(607,221,309,LINE)
    for yy,key,label,ic in ((229,'solar','Solare','solar'),
                            (255,'grid','Rete','grid'),
                            (281,'consumption','Consumo','house')):
        icon(ic,426,yy,22)
        put(457,yy+1,label,13,91,True)
        v=val(data.get(key),1)
        metric=v+' kWh' if v!='—' else '—'
        put(529,yy+1,metric,12,72,True)
        if yy<281:hr(458,yy+24,598,PALE)
    icon('battery',619,207,24)
    put(651,205,'Batteria casa',13,128,True)
    put(630,232,val(data.get('soc'))+'%',28,148,True)
    put(621,268,'Caricata '+fmt_kwh(data.get('nook10_day_charge')),11,163)
    put(621,289,'Scaricata '+fmt_kwh(data.get('nook10_day_discharge')),11,163)

    # XPENG: percentage and real remaining kilometres at equivalent font sizes.
    box(415,324,792,358)
    icon('car',427,330,25)
    put(463,328,'XPENG',16,101,True)
    pct=val(data.get('spanky'))+'%'
    km=val(data.get('nook09_ev_range'))+' km'
    sz=21
    while sz>16 and d.textlength(pct,font=font(sz,True))+d.textlength(km,font=font(sz,True))+12>212:
        sz-=1
    put(571,327,pct,sz,89,True)
    vr(671,330,352,LINE)
    put(684,327,km,sz,102,True)

    # Waste collection, concise and readable.
    box(415,365,792,401)
    icon('waste',427,370,23)
    put(460,369,'Rifiuti',15,92,True)
    vr(557,371,394,LINE)
    put(566,370,data.get('waste_date') or '—',12,79,True)
    put(646,370,data.get('waste_name') or '—',13,134,True)

    # Bottom: compact news header, substantial story area, latest true posts.
    box(8,408,792,592)
    icon('news',19,414,21)
    put(46,412,'Ultime notizie',17,277,True,True)
    if (data.get('news') or {}).get('unavailable'):
        put(643,415,'Feed non aggiornato',11,135,False,False,SOFT)
    hr(20,442,781,LINE)
    news=data.get('news') or {}
    primary=norm(news.get('text') or 'Notizie momentaneamente non disponibili')
    extras=news.get('headlines') or []
    if not isinstance(extras,list):extras=[]
    extras=[v.get('text') if isinstance(v,dict) else v for v in extras]
    extras=[norm(x) for x in extras if x]
    strikes=[str(t) for typ,t in (data.get('nook07_alerts') or []) if typ=='SCIOPERI']
    # The right-hand column appears only with genuine secondary information.
    right_items=strikes[:1]+extras[:3]
    has_right=bool(right_items)
    left_end=548 if has_right else 780
    title_w=left_end-31
    # The original mockup pictured an illustrative newspaper photo. We omit
    # it in the live E Ink display: fake or unrelated photographs would be misleading.
    base_sz=22 if has_right else 24
    title_lines=wrapped(primary,title_w,base_sz,True,True,4)
    yy=454
    for line in title_lines:
        put(27,yy,line,base_sz,title_w,True,True)
        yy+=29
    if news.get('date'):
        try:
            from datetime import datetime
            when=datetime.fromisoformat(str(news['date']).replace('Z','+00:00'))
            news_time=when.astimezone(now.tzinfo).strftime('%H:%M')
            put(29,min(567,yy+6),'Ultimora · '+news_time,11,title_w,False,False,SOFT)
        except (ValueError,TypeError):pass
    if has_right:
        vr(552,452,579,LINE)
        yy=455
        for content in right_items[:3]:
            if yy>=566:break
            d.ellipse((563,yy+7,567,yy+11),fill=INK)
            lines=wrapped(content,204,12,True,False,2)
            for line in lines:
                put(574,yy,line,12,203,True)
                yy+=17
            yy+=11

    # Preserve the physical orientation chosen for the existing installation.
    result=im.rotate(NOOK11_ROTATION_DEGREES, expand=True)
    out=io.BytesIO()
    result.save(out,'PNG',optimize=True)
    return out.getvalue()
