"""Publish the checked tag using the GitHub Actions job's repository token.

This repository-maintenance script is separate from the simulated course factory.
It runs only for a tag push; credentials are never written to files or output.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import urllib.error
import urllib.parse
import urllib.request


def main():
    tag = os.environ.get('GITHUB_REF_NAME', '')
    repo = os.environ.get('GITHUB_REPOSITORY', '')
    if os.environ.get('GITHUB_EVENT_NAME') != 'push' or os.environ.get('GITHUB_REF_TYPE') != 'tag':
        raise SystemExit('Release publication requires a tag-push workflow')
    if repo != 'TheStoneSpain/software-kitchen-companion' or not re.fullmatch(r'v\d+\.\d+\.\d+', tag):
        raise SystemExit('Unexpected repository or release tag')
    token = os.environ['GITHUB_TOKEN']
    api = 'https://api.github.com/repos/' + repo

    def request(method, url, data=None, content_type='application/json'):
        headers = {'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json',
                   'User-Agent': 'software-kitchen-release', 'X-GitHub-Api-Version': '2026-03-10'}
        if data is not None:
            headers['Content-Type'] = content_type
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=60) as response:
            return json.load(response)

    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    root = Path(__file__).resolve().parents[1]
    notes = root / 'docs' / f'release-{tag}.md'
    if not notes.is_file():
        raise SystemExit('Release notes are missing for this tag')
    out = root / 'release-assets'
    out.mkdir(exist_ok=True)
    asset = out / f'software-kitchen-companion-{tag}.zip'
    subprocess.run(['git', 'archive', '--format=zip', f'--prefix=software-kitchen-companion-{tag}/',
                    '--output', str(asset), head], cwd=root, check=True)
    checksum = out / 'SHA256SUMS.txt'
    checksum.write_text(f'{hashlib.sha256(asset.read_bytes()).hexdigest()}  {asset.name}\n')
    try:
        release = request('GET', api + '/releases/tags/' + tag)
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        release = request('POST', api + '/releases', json.dumps({
            'tag_name': tag, 'target_commitish': head, 'name': tag + ' - first-edition companion',
            'body': notes.read_text(), 'draft': False, 'prerelease': False, 'make_latest': 'true',
        }).encode())
    if release['tag_name'] != tag or release['draft'] or release['prerelease']:
        raise SystemExit('Existing release does not match the requested final release')
    existing = {item['name']: item for item in release.get('assets', [])}
    upload = release['upload_url'].split('{', 1)[0]
    if urllib.parse.urlparse(upload).netloc != 'uploads.github.com':
        raise SystemExit('Unexpected release upload host')
    for path in (asset, checksum):
        digest = 'sha256:' + hashlib.sha256(path.read_bytes()).hexdigest()
        if path.name in existing:
            if existing[path.name].get('digest') != digest:
                raise SystemExit('Existing asset differs; refusing to overwrite ' + path.name)
            continue
        mime = 'application/zip' if path.suffix == '.zip' else 'text/plain'
        request('POST', upload + '?' + urllib.parse.urlencode({'name': path.name}), path.read_bytes(), mime)
    print(json.dumps({'release': release['html_url'], 'tag': tag, 'commit': head,
                      'assets': [asset.name, checksum.name]}))


if __name__ == '__main__':
    main()
