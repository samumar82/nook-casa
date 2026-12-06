#!/usr/bin/env python3
"""For maintainers: apply the same safe 0.11 patch to repository source tree."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import install_nook_v011 as installer

installer.ROOT = ROOT/'nook_casa'
installer.SERVER = installer.ROOT/'server.py'
installer.CONFIG = installer.ROOT/'config.yaml'
installer.RENDERER = installer.ROOT/'renderer_v011.py'
installer.BACKUPS = ROOT/'tests'/'_temp_backups'

source=installer.SERVER.read_text(encoding='utf-8')
if installer.PATCH_START in source:
    assert 'version: "0.11.0"' in installer.CONFIG.read_text(encoding='utf-8')
    print('Already integrated 0.11.0')
else:
    _, _, server, config, degrees = installer.prepare()
    installer.SERVER.write_text(server,encoding='utf-8')
    installer.CONFIG.write_text(config,encoding='utf-8')
    print('Integrated 0.11.0 (rotation',degrees,')')
