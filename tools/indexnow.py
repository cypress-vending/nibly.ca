"""Compare published sitemap pages with a prior revision. Dry run unless --submit is set."""
import argparse
import json
import subprocess
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ORIGIN = 'https://nibly.ca/'
KEY = '140c6e03ac262be51998a6aa4ccd5135'
KEY_FILE = KEY + '.txt'


def urls(xml):
    pages = {node.text for node in ET.fromstring(xml).findall('.//{*}loc')}
    if ORIGIN not in pages or any(not url.startswith(ORIGIN) for url in pages):
        raise ValueError('Invalid Nibly sitemap')
    return pages


def page_file(url):
    path = url.removeprefix(ORIGIN)
    if not path or path.endswith('/'):
        return path + 'index.html'
    return path if path.endswith('.html') else path + '.html'


def changes(base):
    before = urls(subprocess.check_output(['git', 'show', base + ':sitemap.xml']))
    after = urls(Path('sitemap.xml').read_bytes())
    changed = set(subprocess.check_output(
        ['git', 'diff', '--name-only', base, '--'], text=True).splitlines())
    result = (before ^ after) | {url for url in after if page_file(url) in changed}
    # At activation, tell search engines about the current availability notice.
    if KEY_FILE in changed:
        result.add(ORIGIN)
    return sorted(result)


def submit(pages):
    with urllib.request.urlopen(ORIGIN + KEY_FILE, timeout=20) as response:
        if response.geturl() != ORIGIN + KEY_FILE or response.read().strip() != KEY.encode():
            raise ValueError('IndexNow key is not live on nibly.ca')
    with urllib.request.urlopen(ORIGIN + 'sitemap.xml', timeout=20) as response:
        if urls(response.read()) != urls(Path('sitemap.xml').read_bytes()):
            raise ValueError('Published sitemap differs from this deployment')
    payload = json.dumps({'host': 'nibly.ca', 'key': KEY, 'urlList': pages}).encode()
    request = urllib.request.Request('https://api.indexnow.org/indexnow', data=payload,
                                     headers={'Content-Type': 'application/json; charset=utf-8'})
    with urllib.request.urlopen(request, timeout=30) as response:
        print('IndexNow HTTP', response.status)
        if response.status not in (200, 202):
            raise ValueError('Unexpected IndexNow response')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base')
    parser.add_argument('--submit', action='store_true')
    args = parser.parse_args()
    pages = changes(args.base)
    print('IndexNow URLs:', len(pages), *pages)
    if args.submit and pages:
        submit(pages)
