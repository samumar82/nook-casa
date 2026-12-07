#!/usr/bin/env python3
"""Nook Casa 0.11.0 -> 0.11.1: safe local UX patch.

Usage: python3 nook_v0111_upgrade.py --check | --apply | --rollback
Only edits the local add-on's server.py and config.yaml after validation.
"""

import argparse
import os
import re
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

START_MARKER = "# NOOK_UX_0111_START"
END_MARKER = "# NOOK_UX_0111_END"
RENDER_START = '    # Household daily energy metrics, home battery charge/discharge today.'
RENDER_END = '    # Bottom: compact news header, substantial story area, latest true posts.'
ROOT = Path(os.environ.get("NOOK_ADDON_ROOT", "/addons/nook_casa"))
BACKUPS = Path(os.environ.get("NOOK_BACKUP_ROOT", "/config/nook_casa_backups"))
SERVER = ROOT / "server.py"
CONFIG = ROOT / "config.yaml"


def require(ok, message):
    if not ok:
        raise SystemExit("STOP: " + message + "; nessuna modifica applicata.")


def replace_once(source, old, new, label):
    require(source.count(old) == 1, "struttura non riconosciuta: " + label)
    return source.replace(old, new, 1)


NEW_PANELS = '''    # NOOK_UX_0111_START
    # Energia + batteria di casa; spazio riservato alla PDC.
    box(415,191,792,283)
    icon('bolt',424,196,22)
    put(451,194,'Energia oggi',17,153,True,True)
    vr(608,219,276,LINE)

    for yy,key,label,ic in (
        (222,'solar','Solare','solar'),
        (243,'grid','Rete','grid'),
        (264,'consumption','Consumo','house')
    ):
        icon(ic,426,yy,18)
        put(450,yy,label,13,78,True)
        v=val(data.get(key),1)
        put(523,yy,v+' kWh' if v!='—' else '—',12,80,True)

    icon('battery',617,198,23)
    put(646,195,'Batteria casa',13,133,True)
    soc=val(data.get('soc'))
    put(620,217,soc+'%' if soc!='—' else '—',25,150,True)
    put(620,249,'Caricata '+fmt_kwh(data.get('nook10_day_charge')),11,163)
    put(620,265,'Scaricata '+fmt_kwh(data.get('nook10_day_discharge')),11,163)

    # Ecodan: stato operativo nativo e temperatura sanitaria.
    box(415,290,792,333)
    put(426,292,'Operatività PDC',13,183,True)
    op=data.get('operation')
    if op in (None,'','unknown','unavailable'):
        op='Non disponibile'
    else:
        original=str(op)
        op={
            'space heating':'Riscaldamento',
            'heating':'Riscaldamento',
            'space cooling':'Raffrescamento',
            'cooling':'Raffrescamento',
            'dhw':'Produzione ACS',
            'hot water':'Produzione ACS',
            'idle':'Standby',
            'standby':'Standby',
            'off':'Spenta'
        }.get(original.lower(),original)
    put(426,310,op,16,182,True)
    vr(619,296,327,LINE)
    put(633,292,'Temperatura ACS',12,148,True)
    acs=val(data.get('acs'),1)
    put(647,309,acs+' °C' if acs!='—' else '—',19,133,True)

    # XPENG: % batteria + km con allineamento verticale calcolato.
    box(415,340,792,369)
    icon('car',424,343,23)
    def car_center(x,value,sz,width):
        f=font(sz,True)
        label=fit(value,sz,width,True)
        bb=d.textbbox((0,0),label,font=f)
        centre=(340+369)/2
        top=round(centre-(bb[3]-bb[1])/2-bb[1])
        d.text((x,top),label,font=f,fill=INK)
    car_center(456,'XPENG',17,106)
    car_soc=val(data.get('spanky'))
    car_center(568,car_soc+'%' if car_soc!='—' else '—',19,84)
    vr(657,346,363,LINE)
    rng=val(data.get('nook09_ev_range'))
    car_center(672,rng+' km' if rng!='—' else '— km',19,107)

    # Il filtro dopo le 08:00 è applicato al calendario prima del rendering.
    box(415,376,792,401)
    icon('waste',424,379,19)
    put(450,377,'Rifiuti',14,77,True)
    vr(531,379,396,LINE)
    put(539,378,data.get('waste_date') or '—',13,78,True)
    put(623,378,data.get('waste_name') or '—',13,155,True)
    # NOOK_UX_0111_END

'''


def prepare():
    require(SERVER.is_file() and CONFIG.is_file(), "file add-on assenti")
    src = SERVER.read_text(encoding="utf-8")
    cfg = CONFIG.read_text(encoding="utf-8")
    require(re.search(r'^version:\s*["\']?0\.11\.0["\']?\s*$', cfg, re.M),
            "richiesta versione 0.11.0")
    require(src.count('render = _nook11_render') == 1,
            "renderer 0.11.0 non riconosciuto")
    require(START_MARKER not in src and END_MARKER not in src,
            "modifica 0.11.1 già presente")
    require(src.count(RENDER_START) == src.count(RENDER_END) == 1,
            "blocchi delle card non riconosciuti")
    a, b = src.index(RENDER_START), src.index(RENDER_END)
    require(a < b, "ordine card inatteso")
    src_new = src[:a] + NEW_PANELS + src[b:]

    fonts = [
        ("put(54,73,'Agenda',20,185,True,True)",
         "put(54,73,'Agenda',22,185,True,True)"),
        ("put(20,y,when,14,92,True)",
         "put(20,y,when,16,92,True)"),
        ("put(123,y,norm(ev.get('title') or 'Appuntamento'),15,266,True)",
         "put(123,y,norm(ev.get('title') or 'Appuntamento'),16,266,True)"),
        ("put(470,69,val(temp)+'°C',27,105,True)",
         "put(470,69,val(temp)+'°C',29,105,True)"),
        ("put(46,412,'Ultime notizie',17,277,True,True)",
         "put(46,412,'Ultime notizie',18,277,True,True)"),
    ]
    for old, new in fonts:
        src_new = replace_once(src_new, old, new, "font: " + old[:35])

    # Preserve the configured calendar and native event parsing; at 08:00
    # exclude all today's events irrespective of how HA describes the end.
    old_events = 'events = sorted((e for e in events if relevant(e)), key=start_dt)'
    new_events = '''events = sorted(
                (e for e in events
                 if relevant(e)
                 and not (now.hour >= 8 and
                          start_dt(e).date() == now.date())),
                key=start_dt)'''
    src_new = replace_once(src_new, old_events, new_events, "filtro rifiuti 08:00")

    # Shift the full logical 800x600 raster +3 right / +3 down. No resampling;
    # preserve the -90/90 display orientation selected by the user.
    old_rotate = '    result=im.rotate(NOOK11_ROTATION_DEGREES, expand=True)'
    new_rotate = '''    page=Image.new('L',(800,600),255)
    page.paste(im,(3,3))
    result=page.rotate(NOOK11_ROTATION_DEGREES,expand=True)'''
    src_new = replace_once(src_new, old_rotate, new_rotate, "traslazione raster +3,+3")

    cfg_new = re.sub(r'^version:\s*["\']?0\.11\.0["\']?\s*$',
                     'version: "0.11.1"', cfg, count=1, flags=re.M)
    require(cfg_new != cfg and 'version: "0.11.1"' in cfg_new,
            "aggiornamento versione non riuscito")
    compile(src_new, str(SERVER), 'exec')
    require(src_new.count(START_MARKER) == src_new.count(END_MARKER) == 1,
            "marcatori patch non validi")
    return src, cfg, src_new, cfg_new


def atomic(path, content):
    fd, temp = tempfile.mkstemp(prefix='.nook-ux-',dir=str(path.parent))
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(temp,path.stat().st_mode & 0o777)
        os.replace(temp,path)
    finally:
        if os.path.exists(temp): os.unlink(temp)


def apply():
    old_server, old_cfg, new_server, new_cfg = prepare()
    BACKUPS.mkdir(parents=True,exist_ok=True)
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    backup=BACKUPS/(stamp+'_prima_0111')
    shutil.copytree(ROOT,backup)
    require((backup/'server.py').read_text(encoding='utf-8') == old_server
            and (backup/'config.yaml').read_text(encoding='utf-8') == old_cfg,
            "backup non verificato")
    print('BACKUP VERIFICATO:',backup)
    try:
        atomic(SERVER,new_server)
        atomic(CONFIG,new_cfg)
        require(SERVER.read_text(encoding='utf-8') == new_server
                and CONFIG.read_text(encoding='utf-8') == new_cfg,
                "scrittura non verificata")
    except Exception:
        atomic(SERVER,old_server)
        atomic(CONFIG,old_cfg)
        raise
    print('OK: patch 0.11.1 scritta e verificata; nessun servizio riavviato')


def rollback():
    candidates=sorted(BACKUPS.glob('*_prima_0111'),reverse=True)
    require(bool(candidates),"backup 0.11.1 non trovato")
    backup=candidates[0]
    require((backup/'server.py').is_file() and (backup/'config.yaml').is_file(),
            "backup incompleto")
    prev_server=(backup/'server.py').read_text(encoding='utf-8')
    prev_cfg=(backup/'config.yaml').read_text(encoding='utf-8')
    require('render = _nook11_render' in prev_server and
            'version: "0.11.0"' in prev_cfg,
            "backup inatteso")
    compile(prev_server,str(SERVER),'exec')
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    emergency=BACKUPS/(stamp+'_prima_rollback_0111')
    shutil.copytree(ROOT,emergency)
    atomic(SERVER,prev_server)
    atomic(CONFIG,prev_cfg)
    print('OK: ripristino 0.11.0 eseguito; ricaricare il catalogo e aggiornare add-on')
    print('BACKUP PRIMA DEL RIPRISTINO:',emergency)


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--check',action='store_true')
    group.add_argument('--apply',action='store_true')
    group.add_argument('--rollback',action='store_true')
    args=parser.parse_args()
    if args.rollback:
        rollback()
    elif args.check:
        _,_,source,config=prepare()
        print('CHECK OK: patch e sintassi compatibili; nessun file modificato')
    else:
        apply()
