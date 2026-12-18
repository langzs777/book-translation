#!/usr/bin/env python3
"""Behavioral tests using authored, public-shareable miniature book fixtures."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile
import book_project as b


def fixture(folder, mixed=False):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    source = folder / 'sample.epub'
    container = '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OPS/book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'
    opf = '''<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">urn:uuid:00000000-0000-0000-0000-000000000001</dc:identifier><dc:title>Translation Test Book</dc:title><dc:language>en</dc:language><dc:creator>Test Fixture</dc:creator><meta property="dcterms:modified">2026-12-09T00:00:00Z</meta></metadata><manifest><item id="chapter" href="chapter.xhtml" media-type="application/xhtml+xml" properties="mathml"/><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/><item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/><item id="style" href="style.css" media-type="text/css"/></manifest><spine toc="ncx"><itemref idref="chapter"/></spine></package>'''
    chapter = '''<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="en" xml:lang="en"><head><title>Sample</title><link rel="stylesheet" href="style.css" type="text/css"/></head><body><h1 id="chapter">A small book</h1><p id="p1">The spread <em>may</em> narrow if inflation falls.<a id="ref1" epub:type="noteref" href="#note1"><sup>1</sup></a></p><p>The model uses <math xmlns="http://www.w3.org/1998/Math/MathML"><msub><mi>r</mi><mi>t</mi></msub></math>, not a guaranteed return.</p><blockquote><p>“I will wait,” she whispered.</p></blockquote><p>Ur and Uruk are distinct cities; the date is 2200 BCE.</p><table><caption>Observations</caption><tr><th>Period</th><th>Value</th></tr><tr><td>Year one</td><td>4.5%</td></tr></table><p>Keep the literal <code>price * quantity</code> unchanged.</p><aside id="note1" epub:type="footnote"><p><a href="#ref1">1</a> This is a conditional illustration.</p></aside><p>Smith, A. 2020. Example. 12–14.</p>''' + ('<div>Unmapped introductory text<p>Nested paragraph.</p></div>' if mixed else '') + '</body></html>'
    nav = '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><title>Contents</title></head><body><nav epub:type="toc" id="toc"><h1>Contents</h1><ol><li><a href="chapter.xhtml#chapter">A small book</a></li></ol></nav></body></html>'
    ncx = '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head><meta name="dtb:uid" content="urn:uuid:00000000-0000-0000-0000-000000000001"/></head><docTitle><text>Translation Test Book</text></docTitle><navMap><navPoint id="n1" playOrder="1"><navLabel><text>A small book</text></navLabel><content src="chapter.xhtml#chapter"/></navPoint></navMap></ncx>'
    with zipfile.ZipFile(source, 'w') as z:
        z.writestr('mimetype', 'application/epub+zip')
        for path, text in [('META-INF/container.xml', container), ('OPS/book.opf', opf), ('OPS/chapter.xhtml', chapter), ('OPS/nav.xhtml', nav), ('OPS/toc.ncx', ncx), ('OPS/style.css', 'body{margin:1em}table,td,th{border:1px solid;padding:.3em}')]:
            z.writestr(path, text)
    return source


def draft_all(project):
    _, p = b.load(project)
    replacements = {
        'A small book':'一本小书',
        'The spread ⟦0⟧may⟦/0⟧ narrow if inflation falls.⟦1⟧⟦2⟧1⟦/2⟧⟦/1⟧':'如果通货膨胀下降，利差⟦0⟧可能⟦/0⟧收窄。⟦1⟧⟦2⟧1⟦/2⟧⟦/1⟧',
        'The model uses ⟦0/⟧, not a guaranteed return.':'模型使用⟦0/⟧，这并非有保证的回报。',
        '“I will wait,” she whispered.':'“我会等的。”她低声说。',
        'Ur and Uruk are distinct cities; the date is 2200 BCE.':'乌尔与乌鲁克是不同的城市；年代为公元前2200年。',
        'Observations':'观测值', 'Period':'时期', 'Value':'数值', 'Year one':'第一年',
        'Keep the literal ⟦0/⟧ unchanged.':'保留字面表达式⟦0/⟧，不作修改。',
        '⟦0⟧1⟦/0⟧ This is a conditional illustration.':'⟦0⟧1⟦/0⟧ 这是一个带有条件的示例。',
        'Contents':'目录', 'Nested paragraph.':'嵌套段落。'
    }
    entries = []
    for u in p['units']:
        target = replacements.get(u['template'])
        if target is None and u['template'] not in ('4.5%', 'Smith, A. 2020. Example. 12–14.'):
            raise AssertionError('Unexpected fixture unit: '+u['template'])
        entries.append({'id': u['id'], 'source_hash': u['source_hash'], 'base_hash': None,
                        'target': target, 'preserve_reason': '纯数值或参考文献著录' if target is None else ''})
    response = project / 'drafts.json'; b.write(response, entries); b.import_drafts(project, response)
    return entries


def review_all(project):
    _, p = b.load(project); rs = b.records(project)
    evidence = [{'id': u['id'], 'source_hash': u['source_hash'], 'translation_hash': rs[u['id']]['translation_hash'],
                 'context_hash': b.review_context_hash(project), 'reviewer': 'synthetic-fixture-test', 'checks': ['Authored fixture expected translation'],
                 'findings': [], 'open_issues': []} for u in p['units']]
    path = project / 'reviews.json'; b.write(path, evidence); b.record_reviews(project, path)


class BookTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.root = Path(self.temp.name)
        self.source = fixture(self.root); self.project = self.root / 'work'
        b.prepare(self.source, self.project, 'zh-Hans')

    def tearDown(self):
        self.temp.cleanup()

    def complete(self):
        entries = draft_all(self.project); review_all(self.project); return entries

    def test_final_requires_review_and_stage_is_explicit(self):
        draft_all(self.project)
        with self.assertRaises(ValueError): b.build(self.project, self.root/'final.epub')
        r = b.build(self.project, self.root/'stage.epub', True)
        self.assertTrue(r['stage']); self.assertTrue(r['pending_ids'])

    def test_original_roundtrip_assets_markup_navigation_notes(self):
        self.complete(); fingerprint = b.sha(self.source.read_bytes())
        out = self.root/'final.epub'; report = b.build(self.project, out)
        self.assertEqual(fingerprint, b.sha(self.source.read_bytes()))
        self.assertFalse(report['internal_link_errors'])
        with zipfile.ZipFile(out) as z:
            self.assertEqual(z.infolist()[0].filename, 'mimetype')
            self.assertEqual(z.infolist()[0].compress_type, zipfile.ZIP_STORED)
            tree = b.parse_xml(z.read('OPS/chapter.xhtml'))
            self.assertTrue(tree.xpath('//x:span[@class="bt-zh"]/x:em', namespaces=b.NS))
            self.assertEqual(len(tree.xpath('//*[local-name()="math"]')), 2)
            self.assertEqual(tree.xpath('count(//x:tr)', namespaces=b.NS), 2)
            self.assertTrue(tree.xpath('//x:span[@class="bt-zh"]//x:a[@href="#bt-inline-ref1"]', namespaces=b.NS))
            nav = b.parse_xml(z.read('OPS/nav.xhtml'))
            self.assertEqual(len(nav.xpath('//x:nav/x:ol/x:li/x:a', namespaces=b.NS)), 1)
            self.assertIn('一本小书 / A small book', b.plain(nav))
            ncx = b.parse_xml(z.read('OPS/toc.ncx'))
            self.assertIn('一本小书 / A small book', b.plain(ncx))

    def test_resume_does_not_reset(self):
        self.complete(); before = b.records(self.project)
        b.prepare(self.source, self.project, 'zh-Hans')
        self.assertEqual(before, b.records(self.project))
        with self.assertRaises(ValueError): b.prepare(self.source, self.project, 'ja')

    def test_stale_worker_and_changed_translation(self):
        entries = self.complete(); e = entries[0]; e['target'] += '（修订）'
        path = self.project/'change.json'; b.write(path, [e])
        with self.assertRaises(ValueError): b.import_drafts(self.project, path)
        e['base_hash'] = b.records(self.project)[e['id']]['translation_hash']; b.write(path, [e])
        b.import_drafts(self.project, path)
        self.assertFalse(b.status(self.project)['content_review_complete'])
        with self.assertRaises(ValueError): b.record_reviews(self.project, self.project/'reviews.json')

    def test_glossary_invalidates_review(self):
        self.complete(); b.write(self.project/'glossary.json', [{'id':'s1','source':'spread','sense':'bond','target':'利差'}])
        self.assertGreater(b.status(self.project)['counts']['stale'], 0)
        with self.assertRaises(ValueError): b.build(self.project, self.root/'final.epub')

    def test_marker_omission_and_nesting_rejected_atomically(self):
        _, p = b.load(self.project); u = p['units'][1]
        with self.assertRaises(ValueError): b.check_target(u, '遗漏了原有标记')
        with self.assertRaises(ValueError): b.check_target(u, '⟦0⟧⟦1⟧⟦/0⟧⟦/1⟧')
        entries = [{'id':p['units'][0]['id'], 'source_hash':p['units'][0]['source_hash'], 'target':'标题'},
                   {'id':u['id'], 'source_hash':u['source_hash'], 'target':'遗漏'}]
        path = self.project/'bad.json'; b.write(path, entries)
        with self.assertRaises(ValueError): b.import_drafts(self.project, path)
        self.assertEqual(b.records(self.project), {})

    def test_profile_changes_and_record_tampering(self):
        self.complete()
        p=self.project/'profile.json'; profile=b.read(p); profile['voice']='Changed style'; b.write(p,profile)
        self.assertGreater(b.status(self.project)['counts']['stale'],0)
        with self.assertRaises(ValueError): b.record_reviews(self.project,self.project/'reviews.json')
        path=next((self.project/'records').glob('*.json')); r=b.read(path); r['target']='Undeclared change'; b.write(path,r)
        with self.assertRaises(ValueError): b.status(self.project)

    def test_source_mutation_detected(self):
        self.source.write_bytes(self.source.read_bytes()+b'changed')
        with self.assertRaises(ValueError): b.status(self.project)

    def test_uncovered_mixed_container_blocks_final(self):
        source = fixture(self.root/'mixed', True); project = self.root/'mixed-work'
        b.prepare(source, project, 'zh-Hans'); draft_all(project); review_all(project)
        self.assertTrue(b.read(project/'project.json')['structure']['uncovered'])
        with self.assertRaises(ValueError): b.build(project, self.root/'mixed.epub')

    def test_preserve_reason_and_duplicate_ids(self):
        _, p = b.load(self.project); u = p['units'][0]
        entry = {'id':u['id'],'source_hash':u['source_hash'],'target':None}
        path = self.project/'bad.json'; b.write(path,[entry])
        with self.assertRaises(ValueError): b.import_drafts(self.project,path)
        entry['target']='标题'; b.write(path,[entry,entry])
        with self.assertRaises(ValueError): b.import_drafts(self.project,path)

    def test_output_does_not_overwrite(self):
        self.complete()
        with self.assertRaises(ValueError): b.build(self.project,self.source)
        with self.assertRaises(ValueError): b.build(self.project,self.project/'source'/'new.epub')
        out=self.root/'out.epub'; out.write_text('user data')
        with self.assertRaises(ValueError): b.build(self.project,out)
        self.assertEqual(out.read_text(),'user data')

    def test_text_and_normalized_dependency_routes(self):
        text=self.root/'text.txt'; text.write_text('First paragraph.\n\nSecond paragraph.')
        p=self.root/'text-work'; b.prepare(text,p,'zh-Hans')
        b.batch(p,1,self.root/'batch.json')
        batch=b.read(self.root/'batch.json'); self.assertEqual(len(batch['units']),1)
        self.assertEqual(batch['units'][0]['context_after'],'Second paragraph.')
        r=b.build(p,self.root/'review.html',True); self.assertEqual(r['artifact_kind'],'review_html')
        normalized=self.root/'normalized.json'; b.write(normalized,{'title':'N','source_files':[str(text)],'units':[{'id':'p1','text':'First paragraph.'}]})
        n=self.root/'n-work'; b.prepare(normalized,n,'zh-Hans'); text.write_text('changed')
        with self.assertRaises(ValueError): b.status(n)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--write-fixture':
        root = Path(sys.argv[2]).resolve(); source = fixture(root); project=root/'work'
        b.prepare(source,project,'zh-Hans'); draft_all(project); review_all(project)
        print(json.dumps(b.build(project,root/'bilingual.epub'),ensure_ascii=False,indent=2))
    else:
        unittest.main()
