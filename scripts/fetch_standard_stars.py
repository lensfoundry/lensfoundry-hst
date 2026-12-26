#!/usr/bin/env python
"""Fetch the archive exposures of flux-standard stars that lensfoundry.psf_wing measures.

    uv run python scripts/fetch_standard_stars.py [--workers 6]

The outer light of a PSF belongs to the camera and filter, not to the target, so isolated bright
standards (GRW+70D5824, G191B2B, GD71, GD153, P330E) constrain it as well as a lens field's own
stars do. The files are listed in info/overrides/wing_standard_stars.json and go to
data/reference_files/standard_stars/<camera>_<filter>/ (about 2.5 GB; files already there are kept).
The archive exposures whose field stars scripts/build_wfpc2_epsf.py uses
(info/overrides/wfpc2_archive_stars.json) go to data/reference_files/archive_stars/ (about 1 GB).
"""
import argparse
import json
import os
from concurrent.futures import ThreadPoolExecutor

import requests

ws_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIST = os.path.join(ws_path, 'info', 'overrides', 'wing_standard_stars.json')
ARCHIVE = os.path.join(ws_path, 'info', 'overrides', 'wfpc2_archive_stars.json')
OUT = os.path.join(ws_path, 'data', 'reference_files')
URL = 'https://mast.stsci.edu/api/v0.1/Download/file'


def fetch(a):
    folder, name = a
    path = os.path.join(OUT, folder, name)
    if os.path.exists(path):
        return 'kept'
    try:
        r = requests.get(URL, params={'uri': f'mast:HST/product/{name}'}, timeout=120)
    except requests.RequestException as exc:
        return f'FAILED {name}: {exc}'
    if r.status_code != 200 or not r.content.startswith(b'SIMPLE'):
        return f'FAILED {name}: HTTP {r.status_code}'
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.part', 'wb') as f:
        f.write(r.content)
    os.replace(path + '.part', path)
    return 'fetched'


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    p.add_argument('--workers', type=int, default=6)
    a = p.parse_args()
    with open(LIST) as f:
        jobs = [(f'standard_stars/{k}', n) for k, v in json.load(f)['files'].items() for n in v]
    with open(ARCHIVE) as f:
        jobs += [(f'archive_stars/WFPC2_{k}', n) for k, v in json.load(f).items() if k != '_note' for n in v]
    with ThreadPoolExecutor(a.workers) as pool:
        res = list(pool.map(fetch, jobs))
    failed = [r for r in res if r.startswith('FAILED')]
    print('\n'.join(failed + [f'{res.count("fetched")} fetched, {res.count("kept")} already there, '
                              f'{len(failed)} failed']))
    return int(bool(failed))


if __name__ == '__main__':
    raise SystemExit(main())
