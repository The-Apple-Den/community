"""Local, read-only guide checks. From the site root run python tests/guides.py .
Requires lxml and pypdf. No external requests and no private data required.
"""
import argparse
import datetime as dt
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from lxml import html
from pypdf import PdfReader

base = "https://the-apple-den.github.io/community/"
cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument('community', type=Path)
args = cli.parse_args()
failures = []


def test(ok, detail):
    if not ok:
        failures.append(f"{stem} · {detail}")


def normalized(s):
    return ' '.join(re.findall(r"[a-z0-9]+", s.casefold()))


def inspect_pdf(reader):
    doc = reader.root_object
    test(doc.get('/Lang', '').startswith('en') and bool(reader.metadata.title), 'missing catalog language or title')
    test(doc.get('/MarkInfo', {}).get('/Marked') and '/StructTreeRoot' in doc, 'missing document tags')
    test(not reader.is_encrypted and '/AcroForm' not in doc and '/OpenAction' not in doc, 'unexpected active content')
    annots = []
    for index, page in enumerate(reader.pages):
        test(page.get('/Tabs') == '/S', f'page {index+1} does not use structure tab order')
        test('/StructParents' in page, f'page {index+1} missing structure parent')
        for item in page.get('/Annots', []):
            a = item.get_object()
            test(a.get('/Subtype') == '/Link' and a.get('/Contents') and '/StructParent' in a, 'unlabelled or untagged annotation')
            x, y, r, t = map(float, a['/Rect'])
            test(0 <= x < r <= page.mediabox.width and 0 <= y < t <= page.mediabox.height, 'link out of bounds')
            annots.append(a)
    return annots


routes = ['','rules/','xp/','contributions/']
docs = {route:html.fromstring((args.community / route / 'index.html').read_text(encoding='utf-8-sig')) for route in routes}
for route, tree in docs.items():
    stem = route.rstrip('/') or 'information'
    if stem not in ('information','rules'):
        continue
    url = base + route
    ids = Counter(tree.xpath('//@id'))
    title = tree.xpath('//title/text()')
    test(len(title) == 1 and bool(title[0].strip()), 'missing page title')
    test(len(tree.xpath('//main')) == 1 and len(tree.xpath('//main//h1')) == 1, 'main landmark or H1')
    test(tree.xpath('//link[@rel="canonical"]/@href') == [url], 'canonical URL')
    test(all(n == 1 for n in ids.values()), 'duplicate IDs')
    for attr in ('aria-controls', 'aria-labelledby', 'aria-describedby'):
        for keys in tree.xpath('//@'+attr):
            test(all(ids[key]==1 for key in keys.split()), 'missing reference in '+attr)
    toc = tree.xpath('//*[@id="sections"]//a/@href')
    sections = tree.xpath('//main//section')
    test(toc == ['#'+s.get('id','') for s in sections], 'section index order')
    expected = (['brandon-butch','channels','levels','premium','staff','get-involved'] if not route else
                ['rule-'+str(i) for i in range(1,10)]+['disclaimer','enforcement'])
    test(all(ids[x] == 1 for x in expected), 'missing previously published section')
    for item in tree.xpath('//*[@href or @src]'):
        ref = urljoin(url, item.get('href', item.get('src')))
        test(ref.startswith('https://'), 'unexpected URL scheme')
        if not ref.startswith(base):
            continue
        path = urlsplit(ref[len(base):])
        if path.path in docs:
            if path.fragment:
                test(len(docs[path.path].xpath('//*[@id=$name]', name=path.fragment)) == 1, f'broken heading link to {path.path}#{path.fragment}')
        else:
            test((args.community / path.path).is_file(), f'missing asset {path.path}')
    test(len(tree.xpath('//img[not(@alt)]')) == 0, 'image lacking alt attribute')
    download = base+'pdf/'+stem+'.pdf'
    test([urljoin(url, a) for a in tree.xpath('//a[@download]/@href')] == [download], 'PDF download link')
    test([urljoin(url, a) for a in tree.xpath('//link[@type="application/pdf"]/@href')] == [download], 'PDF alternate')
    dates = tree.xpath('//time/@datetime')
    test(len(dates) == 1, 'missing or duplicate revision date')
    updated = dt.date.fromisoformat(dates[0])
    pdf = PdfReader(args.community/'pdf'/(stem+'.pdf'))
    annotations = inspect_pdf(pdf)
    pdf_text = '\n'.join(p.extract_text() for p in pdf.pages)
    test('Last Updated' in pdf_text and updated.strftime('%m/%d/%Y') in pdf_text, 'HTML and PDF revision dates differ')
    test('\ufffd' not in pdf_text, 'replacement character in PDF text')
    bookmarks = [k for k in pdf.outline if isinstance(k, dict)]
    test([normalized(k.title) for k in bookmarks[1:]] == [normalized(s.xpath('.//h2')[0].text_content()) for s in sections], 'PDF outline differs from HTML headings')
    test(all(0<=pdf.get_destination_page_number(k)<len(pdf.pages) for k in bookmarks), 'invalid PDF destination')
    external = {a['/A']['/URI'] for a in annotations if '/A' in a and '/URI' in a['/A']}
    html_links = {urljoin(url, link) for link in tree.xpath('//a/@href')}
    test(external <= html_links, 'PDF link missing from HTML')
    test(all(u.startswith('https://') for u in external), 'unexpected PDF URL scheme')
    missing = {u for u in html_links-external if not u.startswith(base)}
    discord_nav = tree.xpath('//a[@class="discord"]/@href')
    missing.difference_update(discord_nav)
    modmail = tree.xpath('//a[normalize-space()="ModMail"]/@href')
    test(modmail == ['https://discord.com/users/575252669443211264'], 'wrong or missing ModMail contact in HTML')
    contacts = [a for a in annotations if 'modmail' in a.get('/Contents', '').casefold()]
    test(len(contacts) == 1 and [a.get('/A', {}).get('/URI') for a in contacts] == modmail,
         'missing, duplicated or mismatched ModMail link in PDF')
    test(not missing, 'HTML external destinations absent from PDF')
    if stem == 'rules':
        jump = [a for a in annotations if '/Dest' in a and 'Rule 9' in a['/Contents']]
        test(len(jump) == 1, 'missing PDF Rule 9 link')
        if jump and len(bookmarks) >= 10:
            target = jump[0]['/Dest']
            test(target[0].idnum == pdf.pages[pdf.get_destination_page_number(bookmarks[9])].indirect_reference.idnum and target[3] == bookmarks[9].top, 'Rule 9 anchor and bookmark disagree')
    else:
        compact = normalized(pdf_text)
        test('level 3 apple seed' in compact or 'apple seed level 3' in compact, 'Apple Seed level in PDF')
        for link in tree.xpath('//a[contains(@href, "#level-")]'):
            if link.get('href').endswith('#level-3'):
                continue
            role = normalized(link.text_content())
            test(role in compact, f'missing or mismatched PDF milestone {role}')
        test(base + 'rules/#rule-9' in html_links, 'missing reports and appeals link')
        test({base + 'rules/', base + 'xp/'} <= external, 'missing Rules or XP link in Information PDF')
        idea = 'Share an idea. Use /suggest in #bot-commands or vote on ideas in #suggestions.'
        test(idea in ' '.join(pdf_text.split()) and idea in ' '.join(tree.xpath('//*[@id="get-involved"]')[0].text_content().split()), 'suggestion instructions')
    print(stem, 'HTML/PDF', updated, '·', len(sections), 'sections ·', len(bookmarks), 'bookmarks ·',len(annotations),'links')
for problem in failures:
    print('FAIL ·',problem)
print('Guide check failures',len(failures))
raise SystemExit(1 if failures else 0)
