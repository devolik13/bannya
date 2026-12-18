"""Сверка страницы сруба с ТЗ. Запуск: python3 -I tools/check_srub_page.py <slug> <файл.html> [...пары]
Сверяет: canonical, title, description, H1, H2, JSON-LD (со сниппетом), вводный абзац, оснащение,
«крошки», форму, телефон, упоминания других срубов, alt, og:image."""
import re, json, sys, html, os
TZ = open('tilda-snippets/ochakovo-volna3-9-srubov-tz.md', encoding='utf-8').read()
NAMES = ['Княжеский','Мужские забавы','Форт','Африка','Русская изба','Садко','Сибирский','Осенний','Летний','Зимняя сказка','Весенний']
def T(x):
    t = re.sub(r'<(script|style|noscript).*?</\1>', '', x, flags=re.S)
    t = html.unescape(re.sub(r'<[^>]+>', ' ', t)).replace('\xa0', ' ').replace('\ufeff', '')
    return re.sub(r'\s+', ' ', t)
def card(slug):
    m = re.search(r'### Сруб «([^»]+)»\n\n(?:(?!### Сруб)[\s\S])*?`ochakovo/srub-' + re.escape(slug) + r'`[\s\S]*?(?=\n### Сруб|\n## После)', TZ)
    b = m.group(0)
    g = lambda k: re.search(r'\| ' + k + r' \| `?(.*?)`? \|', b).group(1)
    return dict(name=m.group(1), h1=g('Заголовок H1'), title=g('Title'), desc=g('Description'),
                intro=re.search(r'\n> (.*)\n', b).group(1), feats=re.findall(r'^- (.+)$', b, re.M))
args = sys.argv[1:]
for slug, f in zip(args[::2], args[1::2]):
    n = open(f, encoding='utf-8').read(); t = T(n); c = card(slug); url = f'https://banniy-dvor.ru/ochakovo/srub-{slug}'
    g = lambda p: (re.search(p, n, re.S) or [None, '—'])[1]
    bad = []
    def chk(ok, msg):
        if not ok: bad.append(msg)
    chk(g(r'rel="canonical" href="(.*?)"') == url, 'canonical: ' + g(r'rel="canonical" href="(.*?)"'))
    chk(html.unescape(g(r'<title>(.*?)</title>')) == c['title'], 'title: ' + html.unescape(g(r'<title>(.*?)</title>')))
    chk(html.unescape(g(r'name="description" content="(.*?)"')) == c['desc'], 'description: ' + html.unescape(g(r'name="description" content="(.*?)"'))[:120])
    chk(html.unescape(g(r'og:title" content="(.*?)"')) == c['title'], 'og:title: ' + html.unescape(g(r'og:title" content="(.*?)"')))
    chk(html.unescape(g(r'og:description" content="(.*?)"')) == c['desc'], 'og:description: ' + html.unescape(g(r'og:description" content="(.*?)"'))[:120])
    chk('noindex' not in g(r'name="robots" content="(.*?)"'), 'robots: ' + g(r'name="robots" content="(.*?)"'))
    h1 = [T(x).strip() for x in re.findall(r'<h1[^>]*>.*?</h1>', n, re.S)]
    chk(h1 == [c['h1']], f'H1: {h1}')
    h2 = [T(x).strip() for x in re.findall(r'<h2[^>]*>.*?</h2>', n, re.S)]
    chk(len(h2) >= 2, f'H2: {h2}')
    bl = re.findall(r'<script type="application/ld\+json">(.*?)</script>', n, re.S)
    sn = json.loads(re.search(r'>(.*)</script>', open(f'tilda-snippets/ochakovo-srub-{slug}-jsonld.html', encoding='utf-8').read(), re.S).group(1))
    if len(bl) != 1: bad.append(f'JSON-LD блоков: {len(bl)}')
    else:
        try:
            j = json.loads(bl[0])
            if j != sn: bad.append('JSON-LD не совпадает со сниппетом: name=' + str(j['@graph'][0].get('name')) + ' url=' + str(j['@graph'][0].get('url')))
        except Exception as e: bad.append(f'JSON-LD не разбирается: {e}')
    chk(c['intro'] in t, 'вводный абзац не совпадает: ' + (re.search(r'«' + re.escape(c['name']) + r'» — .{0,260}', t) or [''])[0][:260])
    miss = [x for x in c['feats'] if x not in t]; chk(not miss, f'нет в оснащении: {miss}')
    crumbs = re.findall(r'<a[^>]*class="[^"]*t758__link-item[^"]*"[^>]*href="([^"]*)"[^>]*>(.*?)</a>', n, re.S)
    crumbs += [(b, a) for a, b in re.findall(r'<a[^>]*href="([^"]*)"[^>]*class="[^"]*t758__link-item[^"]*"[^>]*>(.*?)</a>', n, re.S)][:0]
    cr = [(h, T(x).strip()) for h, x in crumbs]
    chk(any(h == f'/ochakovo/srub-{slug}' and c['name'] in x for h, x in cr), f'«крошки»: {cr}')
    links = sorted(set(re.findall(r'href="(/[^"#?]*srub[^"]*)"', n)))
    chk(links == [f'/ochakovo/srub-{slug}'], f'ссылки на срубы: {links}')
    others = {x: t.count(x) for x in NAMES if x != c['name'] and x in t}
    chk(not others, f'упоминания других срубов: {others}')
    chk(n.count('<form') == 1, f'форм: {n.count("<form")}')
    fm = re.search(r'<form.*?</form>', n, re.S); ft = T(fm.group(0)) if fm else ''
    fname = re.search(r'Бронь сруба[^.]{0,40}', t); chk(bool(fname) and c['name'] in fname.group(0), f'заголовок формы: {fname.group(0) if fname else None}')
    tels = sorted(set(re.findall(r'href="tel:([^"]+)"', n))); chk(tels == ['+74957950001'], f'телефоны: {tels}')
    chk('стр. 3' not in t, 'есть «стр. 3»')
    og = g(r'og:image" content="(.*?)"'); chk(not og.endswith('.svg') and og != '—', f'og:image: {og}')
    im = re.findall(r'<img[^>]*>', n); al = [x for x in im if re.search(r'alt=["\'][^"\']+["\']', x) and 'Top.Mail' not in x]
    # Галерея Zero Block: подписи лежат в JSON data-field-imgs-value (li_imgalt) и ставятся скриптом Tilda
    gal = [it for v in re.findall(r'data-field-imgs-value="([^"]*)"', n) for it in json.loads(html.unescape(v))]
    galt = [it for it in gal if it.get('li_imgalt')]
    vid = re.findall(r'data-videolazy-id="([^"]+)"', n)
    print(f"== {c['name']} ({os.path.basename(f)}, {os.path.getsize(f)//1024} КБ): " + ('ОК' if not bad else f'{len(bad)} замеч.'))
    for b in bad: print('   -', b)
    print(f'   подписи в галерее: {len(galt)} из {len(gal)} | alt у статичных картинок (иконки): {len(al)} из {len(im)-1} | видео: {[v.rsplit("/",1)[-1][:60] for v in vid][:2]}')
