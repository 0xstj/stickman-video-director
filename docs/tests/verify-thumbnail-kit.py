#!/usr/bin/env python3
"""Check localized publishing-kit structure and shared Skill wiring, not model behavior."""
from pathlib import Path
import json
import re
import struct

root = Path(__file__).resolve().parents[2]
source = (root / "README.md").read_text()
start, end = "<!-- thumbnail-publishing-kit:start -->", "<!-- thumbnail-publishing-kit:end -->"
assert source.count(start) == source.count(end) == 1
kit = source.split(start, 1)[1].split(end, 1)[0]
assert "## 🖼️ YouTube Thumbnails & Publishing Kit" in kit
assert source.index('<a id="b2"></a>') < source.index(start) < source.index('<a id="faq"></a>')
assert "[Publishing Kit](#thumbnail-publishing-kit)" not in source
assert "[FAQ](#faq) · [Roadmap](#road-to-10000-stars--creator-ecosystem)" in source
assert "Mix any art style (A/B) with any layout (T)." in kit
assert "By default, the cover keeps your video’s art style." in kit
assert '### What the kit delivers:' in kit
assert re.findall(r'^- \*\*([^*]+)\*\*:', kit, re.M) == [
    'Thumbnail Image', '5 High-CTR Title Variants',
    'YouTube Studio Description & SEO', 'Pinned Comment Hook', 'Pre-Publish Checklist',
]
assert '### How to trigger it:' in kit
assert 'After you confirm the final video' in kit
assert 'No need to copy a prompt.' in kit
assert '''```text
Generate the Thumbnail & Publishing Kit for this video:
- 1 landscape 16:9 thumbnail image matching the approved art style
- 5 YouTube title options
- A description, relevant tags, and verified timestamps if available
- 1 engagement question for the pinned comment
- A pre-publish checklist with any pending checks clearly marked
```''' in kit
assert 'An early request based on an approved script produces drafts' in kit
assert 'nothing is uploaded or published automatically.' in kit
assert 'Content-ID clearance and monetization eligibility are not guaranteed.' in kit
assert 'Copy the image prompts' not in source
assert 'docs/thumbnail-image-prompts.md' not in source
skill = root / "skills/directing-stickman-videos"
cards = json.loads((skill / "references/thumbnail-templates.json").read_text())
ids = [f"T{i:02}" for i in range(1, 21)]
styles = [f"{series}{i}" for series in "AB" for i in range(1, 11)]
assert [c["id"] for c in cards] == ids
assert [c["example_style"] for c in cards] == styles
assert len({c["layout"] for c in cards}) == 20
for c in cards:
    assert all(c[k].strip() for k in ("name", "zh", "fit", "layout", "copy", "check", "hint_zh"))
    assert len(c["slots"]) == len(c["slots_zh"]) == 2 and all(c["slots"] + c["slots_zh"])
preview = skill / "assets/thumbnail-templates"
picker = (preview / "index.html").read_text()
offline = json.loads(picker.split('id="catalog">', 1)[1].split('</script>', 1)[0])
fields = "id name zh example_style slots slots_zh layout hint_zh".split()
assert offline == [{k: c[k] for k in fields} for c in cards]
assert not (preview / "B8-T01.jpg").exists()
assert not re.search(r'(?:src|href)="https?://', picker)
assert all(f'id="{key}"' in picker for key in ("useLayout", "useSample", "cover", "video"))
image_paths = [f"{preview.relative_to(root)}/{code}.jpg" for code in ids]
featured = ["T03", "T05", "T10", "T11", "T15", "T17"]
art = ["A3", "A5", "A10", "B1", "B5", "B7"]
pages = "https://doorlessai.github.io/stickman-video-director/thumbnails/"
for image_path in image_paths:
    data = (root / image_path).read_bytes()
    assert data.startswith(b'\xff\xd8') and data.endswith(b'\xff\xd9'), image_path
    assert len(data) < 2_000_000, image_path
    # Walk JPEG markers to obtain the dimensions from a Start-of-Frame segment.
    offset = 2
    dimensions = None
    while offset < len(data):
        assert data[offset] == 0xFF, image_path
        while data[offset] == 0xFF:
            offset += 1
        marker = data[offset]
        offset += 1
        length = struct.unpack('>H', data[offset:offset + 2])[0]
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack('>HH', data[offset + 3:offset + 7])
            dimensions = (width, height)
            break
        offset += length
    assert dimensions == (1280, 720), (image_path, dimensions)

roadmap_labels = {
    'en': 'Roadmap', 'zh-CN': '路线图', 'ja': 'ロードマップ', 'ko': '로드맵',
    'fr': 'Roadmap', 'pt-BR': 'Roadmap',
    'tr': 'Yol Haritası', 'id': 'Roadmap', 'es': 'Hoja de ruta', 'ar-EG': 'خريطة الطريق',
}
kit_labels = {
    'en': 'Thumbnail', 'zh-CN': '视频发布包', 'ja': 'サムネイル', 'ko': '썸네일',
    'fr': 'Miniatures', 'pt-BR': 'Miniaturas', 'tr': 'Küçük resim',
    'id': 'Thumbnail', 'es': 'Miniaturas', 'ar-EG': 'الصور المصغرة',
}
for locale, roadmap in roadmap_labels.items():
    filename = 'README.md' if locale == 'en' else f'docs/i18n/README.{locale}.md'
    text = (root / filename).read_text()
    assert text.count(start) == text.count(end) == 1, filename
    finishing_link = text.split('</div>', 1)[1].split('<a id="style-gallery"></a>', 1)[0]
    assert re.search(r'\]\(#thumbnail-publishing-kit\)', finishing_link), filename
    localized = text.split(start, 1)[1].split(end, 1)[0]
    assert text.index('<a id="b2"></a>') < text.index(start) < text.index('<a id="faq"></a>'), filename
    lang = "zh" if locale == "zh-CN" else locale
    url = pages + "#" + lang
    assert re.findall(r'<a href="([^"]+)"', localized) == [url + "/" + code for code in featured] + [url], filename
    button = f"assets/readme/thumbnails/browse-{'zh' if lang == 'zh' else locale}.svg"
    assert (root / button).is_file(), filename
    assert re.findall(r'<img src="([^"]+)"', localized) == [
        pages + Path(image_paths[ids.index(code)]).name for code in featured
    ] + [pages + Path(button).name], filename
    assert "B8 × T01" not in localized and "B8 × T18" not in localized, filename
    assert finishing_link.count("B8 × T05 × B7") == 1, filename
    assert len(re.findall(r'^- \*\*([^*]+)\*\*:', localized, re.M)) == 5, filename
    assert len(re.findall(r'^### ', localized, re.M)) == 2, filename
    assert localized.count('<table width="100%">') == localized.count('</table>') == 1, filename
    assert localized.count('<tr>') == localized.count('</tr>') == 2, filename
    assert re.findall(r'<b>([AB]\d+)</b> × (T\d{2})', localized) == list(zip(art, featured)), filename
    assert re.findall(r'alt="([AB]\d+) × (T\d{2}) · [^"]+"', localized) == list(zip(art, featured)), filename
    assert not re.search(r'<th\b', localized), filename
    prompt = re.findall(r'```text\n(.*?)```', localized, re.S)
    assert len(prompt) == 1 and len(re.findall(r'^- ', prompt[0], re.M)) == 5, filename
    assert all(token in prompt[0] for token in ('16:9', '1', '5', 'YouTube')), filename
    assert all(token in localized for token in ('YouTube Studio', 'SEO', 'Content-ID', 'TikTok')), filename
    nav = next(line for line in text.splitlines() if '](#quick-start)' in line and '](#faq)' in line)
    kit_label = kit_labels[locale]
    assert nav.count(f'[{kit_label}](#thumbnail-publishing-kit)') == 1, filename
    if locale not in ('en', 'zh-CN'):
        intro = localized.split('<table', 1)[0]
        heading = re.search(r'^## 🖼️ (.+)$', intro, re.M)
        assert heading and 'YouTube' in heading[1] and kit_label in heading[1], filename
        assert all(token in intro for token in ('20', 'A/B', '(T)' if locale != 'ja' else '（T）')), filename
    if locale == 'zh-CN':
        assert '## 🎯 YouTube 视频发布包' in localized, filename
        assert '20 款爆款封面模板' in localized, filename
        assert '[视频发布包](#thumbnail-publishing-kit)' in finishing_link, filename
    assert text.count('<a id="thumbnail-publishing-kit"></a>') == localized.count('<a id="thumbnail-publishing-kit"></a>') == 1, filename
    targets = re.findall(r'\]\(([^)]+)\)', nav)
    assert targets == ['#quick-start', 'https://x.com/AveryRunsAI/status/2124444676937621723', '#thumbnail-publishing-kit', '#faq', '#road-to-10000-stars--creator-ecosystem', '#community'], (filename, targets)
    assert f'[{roadmap}](#road-to-10000-stars--creator-ecosystem)' in nav and nav.endswith('](#community)'), filename
    if locale != 'en':
        assert 'Your video is only as good as the click.' not in localized, filename
        assert '### What the kit delivers:' not in localized, filename
        assert 'A simple question and one clear symbol.' not in localized, filename
    print(f'{filename}: localized kit, six featured covers and links to all 20 templates, five deliverables, trigger and {kit_label} → FAQ → Roadmap → Community navigation passed.')

# Shared routing must be included in the same installed Skill, not a new mode.
skill = root / 'skills/directing-stickman-videos'
entry = (skill / 'SKILL.md').read_text()
guide = (skill / 'references/getting-started.md').read_text()
autopilot = (skill / 'references/autopilot.md').read_text()
finishing = skill / 'references/thumbnail-publishing-kit.md'
assert '(references/thumbnail-publishing-kit.md)' in entry
assert '(thumbnail-publishing-kit.md)' in guide and '(thumbnail-publishing-kit.md)' in autopilot
assert finishing.is_file()
assert '(thumbnail-templates.json)' in finishing.read_text()
assert '(../assets/thumbnail-templates/index.html)' in finishing.read_text()
assert 'T01–T20' in entry
for document in (skill / 'SKILL.md', skill / 'references/getting-started.md',
                 skill / 'references/autopilot.md', finishing):
    for target in re.findall(r'\]\(([^)]+\.md)(?:#[^)]*)?\)', document.read_text()):
        if not target.startswith(('https://', 'http://')):
            assert (document.parent / target).is_file(), (document, target)
assert len(re.findall(r'^\d\. \*\*', finishing.read_text(), re.M)) == 5
print(f"All {len(roadmap_labels)} READMEs, 20 landscape covers and the shared layout picker passed.")
