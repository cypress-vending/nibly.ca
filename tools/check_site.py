#!/usr/bin/env python3
"""Dependency-free checks for the static site; optionally verify preview HTTP routes."""
import argparse
import hashlib
import http.client
import json
import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = 'https://nibly.ca'
PAGES = {'index.html': '/', 'the-machine.html': '/the-machine',
         'locations.html': '/locations', 'contact-us.html': '/contact-us',
         'privacy-policy.html': '/privacy-policy'}
PAGES.update({item['file']: item['path'] for item in json.loads((ROOT / 'standalone-pages.json').read_text())})
ROUTE_TO_FILE = {route: file_name for file_name, route in PAGES.items()}
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}

class Node:
    def __init__(self, tag='', attrs=()):
        self.tag, self.attrs, self.children = tag, dict(attrs), []
    def text(self):
        return ' '.join(c.text() if isinstance(c, Node) else c for c in self.children)
    def find(self, tag=None):
        result = []
        for child in self.children:
            if isinstance(child, Node):
                if tag is None or child.tag == tag:
                    result.append(child)
                result.extend(child.find(tag))
        return result

class Document(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.root = Node()
        self.stack = [self.root]
        self.feed(text)
    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)
    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)
    def handle_endtag(self, tag):
        for i in range(len(self.stack)-1, 0, -1):
            if self.stack[i].tag == tag:
                self.stack = self.stack[:i]
                break
    def handle_data(self, text):
        self.stack[-1].children.append(text)

normalize = lambda s: re.sub(r'\s+', ' ', s).strip()
docs = {name: Document((ROOT / name).read_text()).root for name in PAGES}
# Campaign layouts are checked in check_business.py; the legacy request page is
# intentionally outside the current navigation and sitemap.
# /meet is the noindex email step in front of the cypress-webtools booking page.
additional_pages = {'business/index.html', 'side-hustle/index.html', 'franchise/index.html', 'request-v1.html', 'meet.html'}
all_pages = {str(p.relative_to(ROOT)) for p in ROOT.rglob('*.html') if '.git' not in p.parts}
# GitHub Pages serves this document on missing routes, including the parked pages.
error_page = Document((ROOT / '404.html').read_text()).root
assert any(n.attrs.get('name') == 'robots' and n.attrs.get('content') == 'noindex' for n in error_page.find('meta'))
assert any(a.attrs.get('href') == '/' for a in error_page.find('a'))
all_pages.remove('404.html')
assert all_pages == set(PAGES) | additional_pages, 'Unexpected public page'
meet = (ROOT / 'meet.html').read_text()
assert "location.replace('https://profitpad-inc.github.io/cypress-webtools/book/' + location.search + location.hash)" in meet
assert "rest.push('email=' + encodeURIComponent(email))" in meet and 'id="email-form"' in meet
assert '<meta name="robots" content="noindex">' in meet
meta_fallback = 'https://www.facebook.com/tr?id=1051763753797502&ev=PageView&noscript=1'
for name in all_pages:
    doc = Document((ROOT / name).read_text()).root
    pixel_scripts = [n for n in doc.find('head')[0].find('script') if 'connect.facebook.net/en_US/fbevents.js' in n.text()]
    assert len(pixel_scripts) == 1, (name, 'Expected one Meta pixel loader in head')
    assert pixel_scripts[0].text().count("fbq('init', '1051763753797502')") == 1, name
    assert pixel_scripts[0].text().count("fbq('track', 'PageView')") == 1, name
    fallbacks = [n for n in doc.find('body')[0].find('noscript') if any(i.attrs.get('src') == meta_fallback for i in n.find('img'))]
    assert len(fallbacks) == 1, (name, 'Expected one Meta noscript fallback in body')
print(f'PASS: Meta pixel 1051763753797502 and noscript fallback on all {len(all_pages)} pages; /meet keeps query strings.')
titles, descriptions, canonical_urls = set(), set(), set()
for name, doc in docs.items():
    assert len(doc.find('main')) == 1 and len(doc.find('h1')) == 1, name
    title = doc.find('title')[0].text()
    desc = [n.attrs['content'] for n in doc.find('meta') if n.attrs.get('name') == 'description']
    canonical = [n.attrs['href'] for n in doc.find('link') if n.attrs.get('rel') == 'canonical']
    assert len(desc) == len(canonical) == 1, name
    assert canonical[0] == DOMAIN + PAGES[name], name
    noindex = any(n.attrs.get('name') == 'robots' and 'noindex' in n.attrs.get('content', '') for n in doc.find('meta'))
    titles.add(title); descriptions.add(desc[0])
    if not noindex:
        canonical_urls.add(canonical[0])  # noindex review previews stay out of the sitemap
    ids = [n.attrs['id'] for n in doc.find() if 'id' in n.attrs]
    assert len(ids) == len(set(ids)), (name, 'Duplicate id')
    for n in doc.find():
        assert n.tag != 'iframe' or (name == 'travis.html' and n.attrs.get('src') == 'https://www.youtube.com/embed/A6o-OlP_Sg4?feature=oembed'), (name, 'Unexpected embed')
        refs = [(key, n.attrs[key]) for key in ('src', 'href') if key in n.attrs]
        if 'srcset' in n.attrs:
            refs += [('src', value.strip().split()[0]) for value in n.attrs['srcset'].split(',')]
        for key, ref in refs:
            url = urlsplit(ref)
            if url.scheme or url.netloc:
                assert key != 'src' or (name == 'madd.html' and n.tag == 'script' and
                    ref == 'https://www.paypal.com/sdk/js?client-id=AfXrXyNJPulSnb7GRRX8jWrO6O5zKEplRF1SeIsIG-yoG9ls1SUaRoqDQyVwpKH-D4iYNfVzBoF806dz&vault=true&intent=subscription' and
                    n.attrs.get('data-sdk-integration-source') == 'button-factory') or (n.tag == 'script' and
                    ref == 'https://js.hsforms.net/forms/embed/22691627.js' and
                    'defer' in n.attrs) or (n.tag == 'script' and
                    ref == '//js.hs-scripts.com/22691627.js' and
                    n.attrs.get('id') == 'hs-script-loader' and
                    'async' in n.attrs and 'defer' in n.attrs) or (n.tag == 'img' and ref == meta_fallback) or (name == 'travis.html' and n.tag == 'iframe' and ref == 'https://www.youtube.com/embed/A6o-OlP_Sg4?feature=oembed'), (name, 'Unexpected remote runtime asset', ref)
                continue
            assert ref, (name, 'Empty reference')
            raw_path = unquote(url.path) if url.path else name
            if raw_path.startswith('/'):
                file_name = ROUTE_TO_FILE.get(raw_path) or (raw_path.lstrip('/') if raw_path.startswith('/s/') else None)
                assert file_name, (name, 'Unknown route', ref)
                dest = ROOT / file_name
            else:
                dest = ((ROOT / name).parent / raw_path).resolve() if url.path else ROOT / name
            assert dest.exists(), (name, 'Missing target', ref)
            if url.fragment and str(dest.relative_to(ROOT)) in docs:
                assert any(n.attrs.get('id') == url.fragment for n in docs[str(dest.relative_to(ROOT))].find()), (name, ref)
    scripts = [n for n in doc.find('script') if n.attrs.get('type') == 'application/ld+json']
    assert len(scripts) == 1, name
    graph = json.loads(scripts[0].text())['@graph']
    nodes = {n['@id']: n for n in graph}
    assert len(nodes) == len(graph), (name, 'Duplicate schema node')
    def check(value):
        if isinstance(value, dict):
            if set(value) == {'@id'}:
                assert value['@id'] in nodes, (name, 'Unresolved schema reference', value)
            assert value.get('@type') not in {'Offer', 'AggregateOffer', 'Review', 'AggregateRating', 'DonateAction'}, name
            for item in value.values(): check(item)
        elif isinstance(value, list):
            for item in value: check(item)
        elif isinstance(value, str):
            assert 'TODO' not in value and 'localhost' not in value and '127.0.0.1' not in value, name
    check(graph)
    if name == 'the-machine.html':
        visible = {}
        for detail in doc.find('details'):
            summary = detail.find('summary')[0]
            answer = next(n for n in detail.find() if 'answer' in n.attrs.get('class', '').split())
            visible[normalize(summary.text())] = normalize(answer.text())
        faq = next(n for n in graph if n['@type'] == 'FAQPage')
        encoded = {normalize(q['name']): normalize(q['acceptedAnswer']['text']) for q in faq['mainEntity']}
        assert visible == encoded, 'Visible FAQ and schema differ'
        product = next(n for n in graph if n['@type'] == 'Product')
        assert product['width']['value'] == 40 and product['depth']['value'] == 30 and product['height']['value'] == 72
    assert not re.search(r'\b(TODO|AggregateOffer|ShoppingCart)\b', (ROOT / name).read_text()), name
assert len(titles) == len(descriptions) == len(PAGES), 'Duplicate metadata'
sitemap = ET.parse(ROOT / 'sitemap.xml')
# Direct links stay out of the homepage and sitemap during the pause.
assert {n.text for n in sitemap.findall('.//{*}loc')} == {DOMAIN + '/'}, 'Only Home should be listed'
home = (ROOT / 'index.html').read_text()
assert 'Nibly is not currently available in Canada. Please check back again soon for updates.' in docs['index.html'].find('main')[0].text()
assert not re.search(r'hsforms|hs-form-frame|<form|tel:|telephone|604[ .-]?638[ .-]?6078', home, re.I)
assert all(urlsplit(a.attrs['href']).path in ('', '/') or urlsplit(a.attrs['href']).scheme
           for a in docs['index.html'].find('a')), 'Home links to an unpublished page'
robots = (ROOT / 'robots.txt').read_text()
assert 'User-agent: *\nAllow: /' in robots and DOMAIN + '/sitemap.xml' in robots
# Machine stickers and onboarding emails must still work during the sales pause.
for page in ('request.html', 'madd.html', 'ops-manual.html', 'quick-start-guide.html'):
    assert any(n.attrs.get('name') == 'robots' and 'noindex' in n.attrs.get('content', '')
               for n in docs[page].find('meta')), (page, 'Direct link must remain unlisted')
request_doc = docs['request.html']
assert any(n.attrs.get('src') == 'https://js.hsforms.net/forms/embed/22691627.js'
           for n in request_doc.find('script')), 'Missing service form loader'
service_embeds = [n for n in request_doc.find() if 'hs-form-frame' in n.attrs.get('class', '').split()]
assert len(service_embeds) == 1 and service_embeds[0].attrs.get('data-form-id') == '2ff4c7dd-449f-469a-a5b1-68c8db99fb0a'
assert service_embeds[0].attrs.get('data-portal-id') == '22691627'
assert not request_doc.find('form'), 'Service requests use the HubSpot embed'
# The disconnected native form remains only in the retained legacy page.
request_doc = Document((ROOT / 'request-v1.html').read_text()).root
form = request_doc.find('form')[0]
assert not form.attrs.get('action'), 'Service form must have no submission endpoint'
assert any(n.attrs.get('http-equiv') == 'Content-Security-Policy' and n.attrs.get('content') == "form-action 'none'" for n in request_doc.find('meta')), 'Unwired service form must block native submissions too'
assert all(n.attrs.get('type') != 'submit' for n in form.find('button'))
assert {n.attrs.get('name') for n in form.find('input') if 'required' in n.attrs} == {'machine_number', 'request_details'}
for path in ROOT.glob('s/*.pdf'):
    assert path.read_bytes().startswith(b'%PDF'), path
assert len(list(ROOT.glob('s/*.pdf'))) == 14
# Byte-for-byte original downloaded from Squarespace on 2026-09-16.
# Update this fingerprint only when intentionally replacing the manual.
for rep in ('Pat', 'Graham', 'Jeff', 'Matt', 'Mackenzie'):
    filename = f'Nibly-InfoPackPricing-8p5x11_{rep}.pdf'
    links = [n for n in docs[f'{rep.lower()}.html'].find('a')
             if urlsplit(n.attrs.get('href', '')).path.endswith('.pdf')]
    assert len(links) == 1, (rep, 'Expected one info kit')
    assert links[0].attrs.get('href') == '/s/' + filename, (rep, 'Wrong rep PDF')
    assert links[0].attrs.get('download') == filename, (rep, 'Info kit must download')
    assert 'target' not in links[0].attrs, (rep, 'Download must not open an empty tab')
assert not any(urlsplit(n.attrs.get('href', '')).path.endswith('.pdf')
               for n in docs['travis.html'].find('a')), 'Travis has no source PDF'
print(f'PASS: {len(PAGES)} pages, unique metadata, H1s, local assets/anchors, graph references, visible FAQ parity and sitemap.')
print('PASS: five info-kit buttons download the PDF for the matching rep; Travis has no PDF.')

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--url', help='Local preview origin, e.g. http://127.0.0.1:4174')
args = parser.parse_args()
if args.url:
    origin = urlsplit(args.url)
    assert origin.scheme == 'http' and origin.hostname in {'localhost', '127.0.0.1'}, 'Preview checks are local-only'
    def request(path):
        conn = http.client.HTTPConnection(origin.hostname, origin.port)
        conn.request('GET', path)
        response = conn.getresponse()
        result = response.status, dict(response.getheaders()), response.read()
        conn.close()
        assert 'noindex' in result[1].get('X-Robots-Tag', ''), path
        return result
    for line in (ROOT / 'routes.txt').read_text().splitlines():
        if not line.strip() or line.startswith('#'): continue
        source, target, status = line.split()
        actual, headers, body = request(source + '?ref=route-check')
        assert actual == int(status), (source, actual)
        if actual == 301:
            assert headers['Location'] == target + '?ref=route-check', source
            final, _, body = request(headers['Location'])
            assert final == 200, (source, 'Redirect loop or missing destination')
        else:
            assert body == (ROOT / target.lstrip('/')).read_bytes(), source
    assert request('/not-a-real-page')[0] == 404
    for path in ['/cart', '/checkout', '/search']:
        assert request(path)[0] == 404, ('Excluded route unexpectedly remapped', path)
    assert b'Disallow: /' in request('/robots.txt')[2]
    print('PASS: canonical routes, 301 aliases, query preservation, actual HTML responses, 404s and preview noindex.')
