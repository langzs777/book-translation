#!/usr/bin/env python3
"""Book translation bookkeeping and native EPUB pairing; never generates prose."""
import argparse
import copy
import datetime as dt
import hashlib
import html
import json
import os
from pathlib import Path
import posixpath
import re
import shutil
import tempfile
from urllib.parse import unquote, urlsplit
import uuid
import zipfile

X = 'http://www.w3.org/1999/xhtml'
OPF = 'http://www.idpf.org/2007/opf'
DC = 'http://purl.org/dc/elements/1.1/'
XML = 'http://www.w3.org/XML/1998/namespace'
NS = {'x': X, 'o': OPF, 'dc': DC}
TOKEN = re.compile(r'⟦(/?)(\d+)(/?)⟧')
BLOCKS = {'p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'dt', 'dd',
          'td', 'th', 'caption', 'figcaption', 'blockquote', 'div', 'section',
          'article', 'header', 'footer', 'aside', 'body'}
PROTECTED = {'math', 'svg', 'code', 'pre', 'img', 'br', 'hr', 'audio', 'video'}


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def jhash(value):
    return sha(json.dumps(value, ensure_ascii=False, sort_keys=True).encode())


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.book-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write('\n')
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def xml_tools():
    try:
        from lxml import etree
    except ImportError as e:
        raise ValueError('EPUB operations require lxml; select an interpreter containing it.') from e
    return etree


def parse_xml(data):
    E = xml_tools()
    return E.fromstring(data, E.XMLParser(resolve_entities=False, no_network=True, remove_blank_text=False))


def local(el):
    return el.tag.rsplit('}', 1)[-1] if isinstance(el.tag, str) else ''


def plain(el):
    return ''.join(el.itertext())


def c14n(el):
    return xml_tools().tostring(el, method='c14n')


def target_path(base, href):
    path = unquote(urlsplit(href).path)
    return posixpath.normpath(posixpath.join(posixpath.dirname(base), path)) if path else base


def read_epub(source):
    with zipfile.ZipFile(source) as z:
        names = z.namelist()
        if len(names) != len(set(names)):
            raise ValueError('Duplicate ZIP entries')
        if any(n.startswith('/') or '..' in n.split('/') for n in names):
            raise ValueError('Non-relative archive paths need inspection')
        data = {n: z.read(n) for n in names if not n.endswith('/')}
    if 'META-INF/encryption.xml' in data:
        raise ValueError('Encrypted resources require a separate supported adapter')
    container = parse_xml(data['META-INF/container.xml'])
    opf_path = container.xpath('//*[local-name()="rootfile"]/@full-path')[0]
    opf = parse_xml(data[opf_path])
    if opf.xpath('//*[local-name()="meta" and @property="rendition:layout" and text()="pre-paginated"]'):
        raise ValueError('Fixed-layout EPUB requires a separate adapter')
    manifest = {el.get('id'): el for el in opf.findall('.//o:manifest/o:item', NS)}
    order = [el.get('idref') for el in opf.findall('.//o:spine/o:itemref', NS)]
    order += [key for key in manifest if key not in order]
    paths = []
    for key in order:
        el = manifest[key]
        if el.get('media-type') == 'application/xhtml+xml':
            path = target_path(opf_path, el.get('href'))
            if path not in paths:
                paths.append(path)
    return data, opf_path, opf, paths


def template(el):
    E = xml_tools()
    inline = []

    def walk(node):
        parts = [node.text or '']
        for child in node:
            i = len(inline)
            opaque = local(child) in PROTECTED or not isinstance(child.tag, str)
            info = {'index': i, 'protected': opaque, 'tag': child.tag if isinstance(child.tag, str) else '#comment',
                    'attributes': dict(child.attrib), 'text': plain(child),
                    'xml': E.tostring(child, encoding='unicode', with_tail=False)}
            inline.append(info)
            if opaque:
                parts.append(f'⟦{i}/⟧')
            else:
                parts.extend([f'⟦{i}⟧', walk(child), f'⟦/{i}⟧'])
            parts.append(child.tail or '')
        return ''.join(parts)

    return walk(el), inline


def extract_epub(source):
    data, opf_path, opf, paths = read_epub(source)
    units, uncovered, attributes = [], [], []
    for path in paths:
        tree = parse_xml(data[path])
        body = tree.find('x:body', NS)
        if body is None:
            raise ValueError(f'No XHTML body: {path}')
        selected = []
        for el in body.iter():
            if not isinstance(el.tag, str):
                continue
            ancestors = list(el.iterancestors())
            if any(local(a) in PROTECTED | {'script', 'style'} for a in ancestors):
                continue
            nav = any(local(a) == 'nav' for a in ancestors)
            if nav:
                choose = local(el) == 'a' or local(el) in {'h1', 'h2', 'h3', 'h4', 'h5', 'h6'}
            else:
                choose = local(el) in BLOCKS and not any(local(d) in BLOCKS for d in el.iterdescendants())
            if choose and plain(el).strip():
                selected.append(el)
        section = ''
        for el in selected:
            if re.fullmatch('h[1-6]', local(el)):
                section = plain(el)
            templ, inline = template(el)
            if '⟦' in plain(el):
                raise ValueError(f'Source collides with reserved marker syntax: {path}')
            ident = f'u{len(units) + 1:06d}'
            units.append({'id': ident, 'file': path, 'xpath': el.getroottree().getpath(el),
                          'kind': 'navigation' if local(el) == 'a' else local(el),
                          'section': section, 'location': el.get('id', ''),
                          'text': plain(el), 'template': templ, 'inline': inline,
                          'source_hash': sha(E_bytes(el))})
        chosen = set(selected)
        for node in body.xpath('.//text()'):
            if not str(node).strip():
                continue
            parent = node.getparent()
            owner = parent.getparent() if node.is_tail else parent
            lineage = [owner] + list(owner.iterancestors())
            if any(a in chosen or local(a) in PROTECTED | {'script', 'style'} for a in lineage):
                continue
            uncovered.append({'file': path, 'xpath': owner.getroottree().getpath(owner), 'text': str(node)})
        for el in body.iter():
            for attr in ('alt', 'title', 'aria-label'):
                if el.get(attr):
                    attributes.append({'file': path, 'xpath': el.getroottree().getpath(el), 'attribute': attr, 'text': el.get(attr)})
    title = opf.findtext('.//dc:title', namespaces=NS) or Path(source).stem
    return units, {'opf': opf_path, 'xhtml': paths, 'uncovered': uncovered, 'accessibility_attributes': attributes}, title


def E_bytes(el):
    return xml_tools().tostring(el, with_tail=False)


def record_path(project, ident):
    if not re.fullmatch(r'[A-Za-z0-9_-]+', ident):
        raise ValueError('Invalid unit ID')
    return project / 'records' / (ident + '.json')


def load(project):
    project = Path(project).resolve()
    p = read(project / 'project.json')
    for key in ('original', 'copy'):
        f = Path(p[key])
        if not f.exists() or sha(f.read_bytes()) != p['source_hash']:
            raise ValueError(f'Source changed or missing: {f}')
    for dep in p.get('dependencies', []):
        if sha(Path(dep['path']).read_bytes()) != dep['sha256']:
            raise ValueError(f'Source dependency changed: {dep["path"]}')
    return project, p


def records(project):
    result = {}
    known = {u['id'] for u in read(project / 'project.json')['units']}
    for path in (project / 'records').glob('*.json'):
        r = read(path)
        if r.get('id') != path.stem or path.stem not in known:
            raise ValueError('Unknown or misplaced unit record: '+str(path))
        core = {key: r[key] for key in ('target', 'preserve_reason', 'term_ids', 'issues', 'id', 'source_hash')}
        if r.get('translation_hash') != jhash(core):
            raise ValueError('Translation record edited outside import protocol: '+str(path))
        result[path.stem] = r
    return result


def review_context_hash(project):
    return jhash({'glossary': read(project / 'glossary.json'), 'profile': read(project / 'profile.json')})


def reviewed(u, r, gh):
    v = r.get('review', {})
    return bool(v and v.get('source_hash') == u['source_hash'] and
                v.get('translation_hash') == r.get('translation_hash') and v.get('context_hash') == gh)


def status(project):
    project, p = load(project)
    rs, gh = records(project), review_context_hash(project)
    counts = {'pending': 0, 'draft': 0, 'stale': 0, 'reviewed': 0, 'preserved_reviewed': 0}
    states = []
    for u in p['units']:
        r = rs.get(u['id'], {})
        state = 'pending'
        if r:
            state = ('reviewed' if r.get('target') is not None else 'preserved_reviewed') if reviewed(u, r, gh) else ('stale' if r.get('review') else 'draft')
        counts[state] += 1
        states.append({'id': u['id'], 'state': state, 'translation_hash': r.get('translation_hash')})
    result = {'updated_at': now(), 'context_hash': gh, 'counts': counts, 'units': states,
              'content_review_complete': not any(counts[k] for k in ('pending', 'draft', 'stale')),
              'final_acceptance': 'separate structural/rendering/semantic evidence required'}
    write(project / 'progress.json', result)
    return result


def prepare(source, project, language):
    source, project = Path(source).resolve(), Path(project).resolve()
    if not source.is_file():
        raise ValueError('Input file is missing')
    fingerprint = sha(source.read_bytes())
    if (project / 'project.json').exists():
        _, p = load(project)
        if p['source_hash'] != fingerprint or p['language'] != language:
            raise ValueError('Different source/target language: choose a new project')
        return status(project)
    if project.exists() and any(project.iterdir()):
        raise ValueError('Refusing to overwrite a nonempty project directory')
    mode = source.suffix.lower().lstrip('.')
    deps = []
    if mode == 'epub':
        units, info, title = extract_epub(source)
    elif mode in ('txt', 'json'):
        info = {'uncovered': [], 'accessibility_attributes': []}
        if mode == 'txt':
            text = source.read_text(encoding='utf-8-sig')
            source_units = [{'id': f'u{i + 1:06d}', 'text': s, 'location': f'paragraph {i + 1}'}
                            for i, s in enumerate(re.split(r'\n[ \t]*\n', text)) if s.strip()]
            title = source.stem
        else:
            raw = read(source)
            source_units, title = raw['units'], raw.get('title', source.stem)
            for name in raw.get('source_files', []):
                f = Path(name).resolve()
                deps.append({'path': str(f), 'sha256': sha(f.read_bytes())})
        units = []
        for item in source_units:
            u = dict(item)
            record_path(project, u['id'])
            if not isinstance(u.get('text'), str) or not u['text'].strip() or '⟦' in u['text']:
                raise ValueError('Normalized units need nonempty literal text without reserved markers')
            u.update(template=u['text'], inline=[], source_hash=jhash(item))
            units.append(u)
    else:
        raise ValueError('Native inputs: EPUB/TXT or normalized-unit JSON. Use the format-specific extraction guide.')
    if not units or len({u['id'] for u in units}) != len(units):
        raise ValueError('Empty or duplicate unit inventory')
    project.mkdir(parents=True, exist_ok=True)
    (project / 'source').mkdir()
    (project / 'records').mkdir()
    saved = project / 'source' / source.name
    shutil.copy2(source, saved)
    write(project / 'project.json', {'schema_version': 1, 'original': str(source), 'copy': str(saved),
          'source_hash': fingerprint, 'dependencies': deps, 'mode': mode, 'language': language,
          'title': title, 'units': units, 'structure': info})
    write(project / 'profile.json', {'title': title, 'target_language': language,
          'voice': 'Preserve the author; decide from actual source samples', 'domains': [],
          'annotations': 'Only clearly identified translator notes', 'output': 'target-first bilingual'})
    write(project / 'glossary.json', [])
    return status(project)


def check_target(u, target):
    if target is None:
        return
    if not isinstance(target, str) or not target.strip():
        raise ValueError(f'Empty target: {u["id"]}')
    expected = {i['index']: i['protected'] for i in u['inline']}
    seen, stack = set(), []
    for match in TOKEN.finditer(target):
        end, number, single = match.groups()
        i = int(number)
        if i not in expected or (end and single):
            raise ValueError(f'Unknown/malformed marker in {u["id"]}')
        if end:
            if not stack or stack.pop() != i:
                raise ValueError(f'Marker nesting in {u["id"]}')
        else:
            if i in seen or expected[i] != bool(single):
                raise ValueError(f'Duplicate/wrong marker in {u["id"]}')
            seen.add(i)
            if not single:
                stack.append(i)
    if seen != set(expected) or stack or '⟦' in TOKEN.sub('', target) or '⟧' in TOKEN.sub('', target):
        raise ValueError(f'Missing/unclosed marker in {u["id"]}')


def import_drafts(project, response):
    project, p = load(project)
    us, rs = {u['id']: u for u in p['units']}, records(project)
    entries = read(response)
    if not isinstance(entries, list) or len({e['id'] for e in entries}) != len(entries):
        raise ValueError('Expected unique response IDs')
    pending = []
    for entry in entries:
        u = us[entry['id']]
        if entry['source_hash'] != u['source_hash']:
            raise ValueError('Response source hash mismatch')
        target = entry['target']
        check_target(u, target)
        if target is None and not entry.get('preserve_reason', '').strip():
            raise ValueError('Preservation needs a reason')
        new = {k: entry.get(k, default) for k, default in [('target', None), ('preserve_reason', ''), ('term_ids', []), ('issues', [])]}
        new.update(id=u['id'], source_hash=u['source_hash'])
        digest = jhash(new)
        old = rs.get(u['id'], {})
        if old.get('translation_hash') == digest:
            continue
        if entry.get('base_hash') != old.get('translation_hash'):
            raise ValueError('Stale worker response; compare with current translation first')
        new.update(translation_hash=digest, imported_at=now())
        pending.append(new)
    for new in pending:
        write(record_path(project, new['id']), new)
    return status(project)


def record_reviews(project, response):
    project, p = load(project)
    us, rs, gh = {u['id']: u for u in p['units']}, records(project), review_context_hash(project)
    entries = read(response)
    if not isinstance(entries, list) or len({e['id'] for e in entries}) != len(entries):
        raise ValueError('Expected unique review IDs')
    pending = []
    for entry in entries:
        u, r = us[entry['id']], copy.deepcopy(rs[entry['id']])
        if entry['source_hash'] != u['source_hash'] or entry['translation_hash'] != r['translation_hash']:
            raise ValueError('Review does not match current source/translation')
        if not entry.get('reviewer') or not entry.get('checks') or not isinstance(entry.get('findings'), list):
            raise ValueError('Review requires reviewer, checks and findings (possibly empty)')
        if entry.get('context_hash') != gh:
            raise ValueError('Review context changed; reread profile/glossary before recording review')
        r['review'] = dict(entry, context_hash=gh, reviewed_at=now())
        pending.append(r)
    for r in pending:
        write(record_path(project, r['id']), r)
    return status(project)


def batch(project, limit, output):
    project, p = load(project)
    rs, gh = records(project), review_context_hash(project)
    selected = []
    for i, u in enumerate(p['units']):
        r = rs.get(u['id'], {})
        if reviewed(u, r, gh):
            continue
        selected.append(dict(u, base_hash=r.get('translation_hash'), current=r,
                             context_before=p['units'][i-1]['text'][-1800:] if i else '',
                             context_after=p['units'][i+1]['text'][:1800] if i+1 < len(p['units']) else ''))
        if len(selected) >= limit:
            break
    result = {'context_hash': gh, 'profile': read(project / 'profile.json'), 'glossary': read(project / 'glossary.json'),
              'units': selected, 'instruction': 'Translate targets only; context is read-only. Review separately after saving.'}
    write(output, result)
    return {'batch_units': len(selected), 'output': str(Path(output).resolve())}


def append_text(el, value):
    if len(el):
        el[-1].tail = (el[-1].tail or '') + value
    else:
        el.text = (el.text or '') + value


def translated_span(u, target, language, idmap):
    E = xml_tools()
    root = E.Element('{'+X+'}span', {'class': 'bt-zh', 'id': 'bt-'+u['id'], '{'+XML+'}lang': language, 'lang': language})
    stack, cursor = [root], 0
    for m in TOKEN.finditer(target):
        append_text(stack[-1], target[cursor:m.start()])
        end, number, single = m.groups()
        if end:
            stack.pop()
        else:
            info = u['inline'][int(number)]
            el = parse_xml(info['xml'].encode()) if single else E.Element(info['tag'], info['attributes'])
            el.tail = None
            for node in el.iter():
                if node.get('id'):
                    node.set('id', 'bt-inline-'+node.get('id'))
                href = node.get('href')
                if href and not urlsplit(href).scheme and '#' in href:
                    path, frag = href.split('#', 1)
                    replacement = idmap.get((target_path(u['file'], href), unquote(frag)))
                    if replacement:
                        node.set('href', path+'#'+replacement)
            stack[-1].append(el)
            if not single:
                stack.append(el)
        cursor = m.end()
    append_text(stack[-1], target[cursor:])
    return root


CSS = '''.bt-zh{display:block;line-height:1.7;margin:0 0 .3em;white-space:normal}
.bt-en{display:block;font-size:.94em;line-height:1.55;margin:0 0 1em;color:inherit}
nav a > .bt-zh,nav a > .bt-en{display:inline} nav a > .bt-en{font-size:inherit}
img,svg{max-width:100%;height:auto} table{max-width:100%;border-collapse:collapse}
td,th{overflow-wrap:anywhere} body{overflow-wrap:break-word}
'''


def link_errors(data):
    errors, trees, ids = [], {}, {}
    for path, raw in data.items():
        if path.endswith(('.xhtml', '.html', '.opf', '.ncx')):
            tree = parse_xml(raw)
            trees[path] = tree
            values = tree.xpath('//@id')
            if len(values) != len(set(values)):
                errors.append([path, 'duplicate IDs'])
            ids[path] = set(values)
    for path, tree in trees.items():
        for el in tree.iter():
            for attr in ('href', 'src'):
                value = el.get(attr)
                if not value or urlsplit(value).scheme or value.startswith('//'):
                    continue
                dest = target_path(path, value)
                frag = unquote(urlsplit(value).fragment)
                if dest not in data:
                    errors.append([path, value, 'missing resource'])
                elif frag and dest in ids and frag not in ids[dest]:
                    errors.append([path, value, 'missing fragment'])
        if path.endswith('.ncx'):
            for src in tree.xpath('//*[local-name()="content"]/@src'):
                dest = target_path(path, src)
                frag = unquote(urlsplit(src).fragment)
                if dest not in data or (frag and frag not in ids.get(dest, set())):
                    errors.append([path, src, 'missing NCX target'])
    return errors


def build(project, output, stage=False):
    project, p = load(project)
    progress = status(project)
    if not stage and not progress['content_review_complete']:
        raise ValueError('Final build requires current reviewed records for every unit')
    if not stage and p['structure']['uncovered']:
        raise ValueError('Uncovered source text; inspect extraction before final build')
    output = Path(output).resolve()
    if output in (Path(p['original']), Path(p['copy'])) or project == output or project in output.parents:
        raise ValueError('Output must be outside the working project and distinct from the original')
    if output.exists():
        raise ValueError('Output exists; choose a new revision filename')
    rs, gh = records(project), review_context_hash(project)
    report = {'stage': stage, 'source_sha256': p['source_hash'], 'output': str(output),
              'pending_ids': [v['id'] for v in progress['units'] if v['state'] in ('pending', 'draft', 'stale')],
              'epubcheck': 'not_run', 'visual_check': 'not_run', 'accessibility_attributes': p['structure']['accessibility_attributes']}
    profile = read(project / 'profile.json')
    suffix = ('（双语阶段版）' if stage else '（逐段双语对照）') if p['language'].startswith('zh') else (' — Bilingual Stage' if stage else ' — Bilingual Edition')
    title = profile.get('translated_title', p['title']) + suffix
    if p['mode'] != 'epub':
        if output.suffix.lower() != '.html':
            raise ValueError('TXT/normalized route builds review HTML; final requested formats require an adapter')
        chunks = [f'<!doctype html><html lang="{html.escape(p["language"])}"><meta charset="utf-8"><title>{html.escape(title)}</title><style>{CSS}</style><body><h1>{html.escape(title)}</h1>']
        for u in p['units']:
            r = rs.get(u['id'], {})
            if reviewed(u, r, gh) and r.get('target') is not None:
                chunks.append('<p class="bt-zh">'+html.escape(r['target'])+'</p>')
            chunks.append('<p class="bt-en">'+html.escape(u['text'])+'</p>')
        chunks.append('</body></html>')
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text('\n'.join(chunks), encoding='utf-8')
        report['artifact_kind'] = 'review_html'
    else:
        if output.suffix.lower() != '.epub':
            raise ValueError('Native EPUB route requires .epub output')
        E = xml_tools()
        original, opf_path, opf, paths = read_epub(p['copy'])
        data = dict(original)
        before_errors = link_errors(data)
        csspath = posixpath.join(posixpath.dirname(opf_path), 'book-translation.css')
        if csspath in data:
            raise ValueError('Reserved stylesheet path exists')
        data[csspath] = CSS.encode()
        idmap = {}
        for u in p['units']:
            r = rs.get(u['id'], {})
            if reviewed(u, r, gh) and r.get('target') is not None:
                for info in u['inline']:
                    node = parse_xml(info['xml'].encode())
                    for ident in node.xpath('.//@id') + ([node.get('id')] if node.get('id') else []):
                        idmap[(u['file'], ident)] = 'bt-inline-'+ident
        roundtrips, nav_labels = [], {}
        for path in paths:
            tree = parse_xml(data[path]); baseline = copy.deepcopy(tree)
            nodes = {u['id']: tree.getroottree().xpath(u['xpath'])[0] for u in p['units'] if u.get('file') == path}
            modified = []
            for u in p['units']:
                if u.get('file') != path:
                    continue
                r = rs.get(u['id'], {})
                if not reviewed(u, r, gh) or r.get('target') is None:
                    continue
                el = nodes[u['id']]
                if sha(E_bytes(el)) != u['source_hash']:
                    raise ValueError('Source locator no longer matches')
                check_target(u, r['target'])
                zh = translated_span(u, r['target'], p['language'], idmap)
                en = E.Element('{'+X+'}span', {'class': 'bt-en'})
                en.text, el.text = el.text, None
                for child in list(el):
                    el.remove(child); en.append(child)
                el.extend([zh, en])
                if local(el) in {'h1', 'h2', 'h3', 'h4', 'h5', 'h6'} and el.get('id'):
                    nav_labels[(path, el.get('id'))] = plain(zh)+' / '+plain(en)
                    nav_labels.setdefault((path, ''), plain(zh)+' / '+plain(en))
                if u['kind'] == 'navigation':
                    zh.tail = ' / '
                    nav_labels[(target_path(path, el.get('href', '')), unquote(urlsplit(el.get('href', '')).fragment))] = plain(zh)+' / '+plain(en)
                modified.append(el)
            undo = copy.deepcopy(tree)
            for u in p['units']:
                if u.get('file') != path:
                    continue
                el = undo.getroottree().xpath(u['xpath'])[0]
                if len(el) == 2 and el[0].get('class') == 'bt-zh' and el[1].get('class') == 'bt-en':
                    en = el[1]; el.text = en.text
                    children = list(en)
                    el.remove(el[0]); el.remove(en)
                    for child in children:
                        en.remove(child); el.append(child)
            if c14n(undo) != c14n(baseline):
                raise ValueError(f'Original XML round-trip failed: {path}')
            roundtrips.append(path)
            head = tree.find('x:head', NS)
            E.SubElement(head, '{'+X+'}link', {'rel': 'stylesheet', 'type': 'text/css', 'href': posixpath.relpath(csspath, posixpath.dirname(path))})
            data[path] = E.tostring(tree, encoding='utf-8', xml_declaration=True)
        meta = opf.find('o:metadata', NS)
        meta.find('dc:title', NS).text = title
        uid = opf.get('unique-identifier')
        idnodes = meta.xpath('dc:identifier[@id=$ident]', namespaces=NS, ident=uid)
        new_id = 'urn:uuid:'+str(uuid.uuid4())
        if not idnodes:
            raise ValueError('Missing primary publication identifier')
        old_id = idnodes[0].text
        idnodes[0].text = new_id
        idnodes[0].attrib.pop('{'+OPF+'}scheme', None)
        for detail in meta.xpath('o:meta[@refines=$ref and @property="identifier-type"]', namespaces=NS, ref='#'+uid):
            meta.remove(detail)
        E.SubElement(meta, '{'+DC+'}source').text = old_id
        languages = [el.text for el in meta.findall('dc:language', NS)]
        if p['language'] not in languages:
            E.SubElement(meta, '{'+DC+'}language').text = p['language']
        E.SubElement(meta, '{'+DC+'}description').text = 'User-source bilingual reading edition; '+('INCOMPLETE STAGE. ' if stage else '')+'Original publication metadata belongs to the source edition.'
        if opf.get('version', '').startswith('3'):
            modified = meta.xpath('o:meta[@property="dcterms:modified"]', namespaces=NS)
            (modified[0] if modified else E.SubElement(meta, '{'+OPF+'}meta', {'property': 'dcterms:modified'})).text = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        manifest = opf.find('o:manifest', NS)
        cssid = 'bt-css-'+uuid.uuid4().hex[:8]
        E.SubElement(manifest, '{'+OPF+'}item', {'id': cssid, 'href': posixpath.relpath(csspath, posixpath.dirname(opf_path)), 'media-type': 'text/css'})
        data[opf_path] = E.tostring(opf, encoding='utf-8', xml_declaration=True)
        for path in [n for n in data if n.endswith('.ncx')]:
            ncx = parse_xml(data[path])
            for el in ncx.xpath('//*[local-name()="meta" and @name="dtb:uid"]'):
                el.set('content', new_id)
            for node in ncx.xpath('//*[local-name()="navPoint"]'):
                content = node.find('{*}content'); label = node.find('{*}navLabel/{*}text')
                if content is not None and label is not None:
                    href = content.get('src', '')
                    translated = nav_labels.get((target_path(path, href), unquote(urlsplit(href).fragment)))
                    if translated:
                        label.text = translated
            data[path] = E.tostring(ncx, encoding='utf-8', xml_declaration=True)
        errors = link_errors(data)
        if errors:
            raise ValueError('Internal links/IDs need repair (including source defects): '+json.dumps(errors[:12], ensure_ascii=False))
        untouched = [n for n in original if n not in paths and n != opf_path and not n.endswith('.ncx')]
        if any(data[n] != original[n] for n in untouched):
            raise ValueError('Original resource bytes changed')
        output.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr('mimetype', b'application/epub+zip', compress_type=zipfile.ZIP_STORED)
            for name, raw in data.items():
                if name != 'mimetype':
                    z.writestr(name, raw)
        report.update(artifact_kind='bilingual_epub', original_xml_roundtrip=roundtrips,
                      unchanged_resource_count=len(untouched), original_link_errors=before_errors, internal_link_errors=errors)
    report['output_sha256'] = sha(output.read_bytes())
    report['built_at'] = now()
    write(project / 'build-report.json', report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    a = sub.add_parser('prepare'); a.add_argument('input'); a.add_argument('--project', required=True); a.add_argument('--language', default='zh-Hans')
    a = sub.add_parser('status'); a.add_argument('project')
    a = sub.add_parser('batch'); a.add_argument('project'); a.add_argument('--limit', type=int, default=12); a.add_argument('--output', required=True)
    for cmd in ('import', 'review', 'glossary'):
        a = sub.add_parser(cmd); a.add_argument('project'); a.add_argument('response')
    a = sub.add_parser('build'); a.add_argument('project'); a.add_argument('--output', required=True); a.add_argument('--stage', action='store_true')
    args = parser.parse_args()
    try:
        if args.command == 'prepare': result = prepare(args.input, args.project, args.language)
        elif args.command == 'status': result = status(args.project)
        elif args.command == 'batch':
            if args.limit < 1: raise ValueError('Batch limit must be positive')
            result = batch(args.project, args.limit, args.output)
        elif args.command == 'import': result = import_drafts(args.project, args.response)
        elif args.command == 'review': result = record_reviews(args.project, args.response)
        elif args.command == 'glossary':
            project, _ = load(args.project); terms = read(args.response)
            if not isinstance(terms, list) or len({t['id'] for t in terms}) != len(terms): raise ValueError('Glossary requires unique IDs')
            if any(not all(t.get(k) for k in ('id', 'source', 'sense', 'target')) for t in terms): raise ValueError('Glossary entries require id/source/sense/target')
            write(project / 'glossary.json', terms); result = status(project)
        else: result = build(args.project, args.output, args.stage)
        if 'units' in result:
            result = {k: v for k, v in result.items() if k != 'units'}
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, KeyError, OSError, zipfile.BadZipFile) as e:
        parser.exit(2, f'{type(e).__name__}: {e}\n')


if __name__ == '__main__':
    main()
