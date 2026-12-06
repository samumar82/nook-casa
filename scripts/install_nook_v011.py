#!/usr/bin/env python3
"""Safe local migration Nook Casa 0.10.x -> 0.11.0, with rollback.

Usage: python3 install_nook_v011.py --check | --apply | --rollback
Requires renderer_v011.py next to this file (downloaded from the same commit).
Only touches /addons/nook_casa/server.py and /addons/nook_casa/config.yaml.
Does not restart/rebuild Home Assistant. No API credentials are printed.
"""

import argparse
import hashlib
import os
import re
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path('/addons/nook_casa')
BACKUPS = Path('/config/nook_casa_backups')
SERVER = ROOT / 'server.py'
CONFIG = ROOT / 'config.yaml'
RENDERER = Path(__file__).with_name('renderer_v011.py')
RENDERER_SHA256 = '992a1026fa15439b6842a45a1d547477fc1ab797a21a5cd58916a1670efff780'
START = '# NOOK_CASA_LANDSCAPE_V10_RENDER_START'
END = '# NOOK_CASA_LANDSCAPE_V10_RENDER_END'
PATCH_START = '# NOOK_CASA_V011_PATCH_START'
PATCH_END = '# NOOK_CASA_V011_PATCH_END'


def require(condition, msg):
    if not condition:
        raise SystemExit('STOP: ' + msg + '; nessun riavvio effettuato.')


def once(source, old, new, label):
    require(source.count(old) == 1, 'Struttura non riconosciuta: ' + label)
    return source.replace(old, new, 1)


def prepare():
    require(SERVER.is_file() and CONFIG.is_file(), 'Add-on Nook Casa non presente')
    original_server = SERVER.read_text(encoding='utf-8')
    original_config = CONFIG.read_text(encoding='utf-8')
    require(re.search(r'^version:\s*["\']?0\.10\.[01]["\']?\s*$', original_config, re.M),
            'Versione non supportata (richiesta 0.10.0 o 0.10.1)')
    require(original_server.count(START) == original_server.count(END) == 1,
            'Renderer originale 0.10.x non trovato')
    require(PATCH_START not in original_server and '_nook11_render' not in original_server,
            '0.11 già presente')
    require(RENDERER.is_file(), 'renderer_v011.py non trovato accanto allo script')
    code_bytes = RENDERER.read_bytes()
    require(hashlib.sha256(code_bytes).hexdigest() == RENDERER_SHA256,
            'Hash del renderer non corretto')
    module_code = code_bytes.decode('utf-8')
    compile(module_code, str(RENDERER), 'exec')

    begin, finish = original_server.index(START), original_server.index(END)
    prev = original_server[begin:finish]
    orientations = re.findall(r'result=im\.rotate\((-?90),\s*expand=True\)', prev)
    require(len(orientations) == 1, 'Rotazione precedente non riconosciuta')
    degrees = orientations[0]
    # Preserve the physical orientation chosen for the local Nook.
    module_code = once(module_code, 'NOOK11_ROTATION_DEGREES = 90',
                       f'NOOK11_ROTATION_DEGREES = {degrees}', 'rotazione')

    updated = original_server
    # The existing Ultimora fetch already loads a list of posts. Keep four
    # real headlines rather than inventing the bullets shown in design previews.
    updated = once(
        updated,
        "                self.item = max(valid, key=lambda i: parse_date(i['date'])) if valid else None",
        "                valid.sort(key=lambda i: parse_date(i['date']), reverse=True)\n"
        "                self.item = dict(valid[0]) if valid else None\n"
        "                if self.item:\n"
        "                    self.item['headlines'] = [\n"
        "                        {'text': post.get('text',''), 'date': post.get('date')}\n"
        "                        for post in valid[1:4]\n"
        "                        if post.get('text')\n"
        "                    ]",
        'lista notizie'
    )

    # HA weather entity state and current temp come from the already fetched
    # /states request; no additional HA API calls or credentials needed.
    weather_insert = """        weather_id = str(getattr(self, 'weather', '') or '')
        weather_state = by_id.get(weather_id, {})
        data['nook11_temp'] = (weather_state.get('attributes') or {}).get('temperature')
        data['nook11_weather_condition'] = weather_state.get('state')
"""
    updated = once(updated,
                   "        by_id = {s['entity_id']: s for s in all_states if 'entity_id' in s}\n",
                   "        by_id = {s['entity_id']: s for s in all_states if 'entity_id' in s}\n"+weather_insert,
                   'meteo corrente')
    updated = once(updated,
                   "    data['nook09_range_entity'] = None",
                   "    data['nook09_range_entity'] = None\n"
                   "    data['nook11_temp'] = None\n"
                   "    data['nook11_weather_condition'] = None",
                   'meteo iniziale')
    updated = once(updated,
                   "        data['nook07_agenda'] = sorted(agenda, key=lambda item: item['start'])[:2]",
                   "        data['nook07_agenda'] = sorted(agenda, key=lambda item: item['start'])[:6]",
                   'sei impegni agenda')

    # Inject a self-contained renderer but retain all existing code, telemetry,
    # API handlers, and add-on option mappings for rollback and compatibility.
    updated = once(updated, 'render = _nook10_render',
                   PATCH_START+'\n'+module_code.strip()+'\n'+PATCH_END+'\n'
                   'render = _nook11_render', 'renderer attivo')
    compile(updated, str(SERVER), 'exec')
    updated_config = re.sub(r'(?m)^version:\s*["\']?0\.10\.[01]["\']?\s*$',
                            'version: "0.11.0"', original_config, count=1)
    require(updated_config != original_config, 'Aggiornamento versione non riuscito')
    return original_server, original_config, updated, updated_config, degrees


def atomic_write(path, data):
    original_mode = path.stat().st_mode & 0o777
    fd, tmp = tempfile.mkstemp(prefix='.nook-011-', dir=str(path.parent))
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, original_mode)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def apply():
    old_s, old_c, new_s, new_c, degrees = prepare()
    print('OK: renderer 0.11.0 validato, 800×600 → 600×800')
    print('OK: rotazione esistente preservata:', degrees, 'gradi')
    print('OK: dati HA, sensori energetici e opzioni intatti')
    BACKUPS.mkdir(parents=True, exist_ok=True)
    path = BACKUPS / (datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'_prima_nook_011')
    shutil.copytree(ROOT, path)
    require((path/'server.py').read_text(encoding='utf-8') == old_s
            and (path/'config.yaml').read_text(encoding='utf-8') == old_c,
            'Backup non verificato')
    print('BACKUP VERIFICATO:', path)
    try:
        atomic_write(SERVER, new_s)
        atomic_write(CONFIG, new_c)
        require(SERVER.read_text(encoding='utf-8') == new_s
                and CONFIG.read_text(encoding='utf-8') == new_c,
                'Verifica scrittura fallita')
    except Exception:
        # Restore both original files on any partial failure.
        atomic_write(SERVER, old_s)
        atomic_write(CONFIG, old_c)
        raise
    print('OK: Nook Casa 0.11.0 salvato su disco; nessun riavvio eseguito')
    print('PROSSIMO PASSO: ricaricare catalogo e aggiornare SOLO local_nook_casa')


def rollback():
    candidates = sorted(BACKUPS.glob('*_prima_nook_011'), reverse=True)
    require(bool(candidates), 'Nessun backup 0.11 trovato')
    previous = candidates[0]
    for name in ('server.py','config.yaml'):
        require((previous/name).is_file(), 'Backup incompleto')
    source = (previous/'server.py').read_text(encoding='utf-8')
    cfg = (previous/'config.yaml').read_text(encoding='utf-8')
    require(START in source and 'version:' in cfg, 'Backup non riconosciuto')
    compile(source, str(SERVER), 'exec')
    # Save the current version before recovery, too.
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    emergency = BACKUPS/(stamp+'_prima_rollback_011')
    shutil.copytree(ROOT, emergency)
    atomic_write(SERVER,source)
    atomic_write(CONFIG,cfg)
    print('OK: codice e configurazione ripristinati da:',previous)
    print('Nuovo backup della 0.11 salvato in:',emergency)
    print('Ricaricare catalogo e aggiornare SOLO local_nook_casa per riattivare la versione precedente')


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--check',action='store_true')
    g.add_argument('--apply',action='store_true')
    g.add_argument('--rollback',action='store_true')
    a=p.parse_args()
    if a.rollback: rollback()
    elif a.check:
        old_s,old_c,new_s,new_c,degrees=prepare()
        print('CHECK OK: sorgenti compatibili, sintassi valida, rotazione',degrees)
        print('Nessun file modificato, nessun servizio riavviato')
    else: apply()
