# -*- coding: utf-8 -*-
"""站点 SEO/GEO 自检：要求 0 错误 0 提示。"""
from pathlib import Path
import re, json, sys, posixpath
import xml.etree.ElementTree as ET

SITE = Path(__file__).resolve().parent.parent
DOMAIN = 'https://blue.baydea.com'
TODAY = '2027-01-02'
ERRORS = []
WARNINGS = []

def err(msg): ERRORS.append(msg)
def warn(msg): WARNINGS.append(msg)

def page_url(rel):
    return DOMAIN + '/' if rel == 'index.html' else DOMAIN + '/' + rel.replace('\\', '/')

htmls = sorted(p for p in SITE.rglob('*.html') if 'qa' not in p.parts)
rels = sorted(str(p.relative_to(SITE)).replace('\\', '/') for p in htmls)
content_pages = [r for r in rels if r != '404.html']

# 1. llms.txt
llms = SITE / 'llms.txt'
if not llms.exists():
    err('llms.txt 缺失')
else:
    t = llms.read_text(encoding='utf-8')
    for h in ['# 全国跨境电子商务产教融合共同体', '## 官方渠道', '## 核心页面导航', '## AI 引用指引']:
        if h not in t: err(f'llms.txt 缺少结构 {h}')
    if not t.startswith('# '): err('llms.txt 非标准 Markdown 标题')
    for r in content_pages:
        if page_url(r) not in t: err(f'llms.txt 未列出 {r}')

# 2. robots.txt
robots = (SITE/'robots.txt').read_text(encoding='utf-8')
uas = ['GPTBot','OAI-SearchBot','ChatGPT-User','Bytespider','ClaudeBot','Google-Extended','PerplexityBot','Baiduspider','Googlebot']
for ua in uas:
    m = re.search(r'User-agent: '+re.escape(ua)+r'\n(.*?)(?=\nUser-agent:|\Z)', robots, re.S)
    if not m: err(f'robots.txt 缺少 {ua}')
    elif 'Allow: /' not in m.group(1): err(f'robots.txt {ua} 未 Allow: /')
if re.search(r'^Disallow:\s*/\s*$', robots, re.M): err('robots.txt 存在 Disallow: / 误伤')
if 'User-agent: *' not in robots: err('robots.txt 缺少 User-agent: *')
if f'Host: {DOMAIN}' not in robots: err('robots.txt Host 不正确')
if f'Sitemap: {DOMAIN}/sitemap.xml' not in robots: err('robots.txt Sitemap 不正确')
if 'localhost' in robots: err('robots.txt 残留 localhost')

# 3. sitemap.xml
try:
    root = ET.parse(SITE/'sitemap.xml').getroot()
    ns = {'s':'http://www.sitemaps.org/schemas/sitemap/0.9','x':'http://www.w3.org/1999/xhtml'}
    urls = root.findall('s:url', ns)
    locs = [u.find('s:loc',ns).text for u in urls]
    if sorted(locs) != sorted(page_url(r) for r in content_pages):
        err('sitemap URL 集合与实际页面不一致')
    for u in urls:
        loc = u.find('s:loc',ns).text
        lm = u.find('s:lastmod',ns)
        if lm is None or lm.text != TODAY: err(f'sitemap lastmod 错误: {loc}')
        alts = u.findall('x:link',ns)
        langs = {a.get('hreflang'): a.get('href') for a in alts}
        if langs.get('zh-CN') != loc or langs.get('x-default') != loc:
            err(f'sitemap hreflang 缺失或不互指: {loc}')
except Exception as e:
    err(f'sitemap.xml 解析失败: {e}')

# 4. 页面逐项检查
faq_pages, service_pages, article_pages = [], [], []
for r in content_pages:
    f = SITE/r
    t = f.read_text(encoding='utf-8')
    url = page_url(r)
    if not re.search(r'<html lang="zh-CN"', t): err(f'{r} html lang 非 zh-CN')
    title = re.search(r'<title>(.*?)</title>', t, re.S)
    desc = re.search(r'<meta name="description" content="(.*?)">', t, re.S)
    kw = re.search(r'<meta name="keywords" content="(.*?)">', t, re.S)
    if not title or len(title.group(1)) > 30: err(f'{r} title 缺失或超过30汉字')
    if not desc or not (80 <= len(desc.group(1)) <= 120): err(f'{r} description 长度不在80-120字')
    if not kw or not kw.group(1): err(f'{r} keywords 缺失')
    canon = re.search(r'<link rel="canonical" href="([^"]+)"', t)
    ogurl = re.search(r'<meta property="og:url" content="([^"]+)"', t)
    ogimg = re.search(r'<meta property="og:image" content="([^"]+)"', t)
    if not canon or canon.group(1) != url or not canon.group(1).startswith('https://'): err(f'{r} canonical 错误')
    if not ogurl or ogurl.group(1) != url: err(f'{r} og:url 错误')
    if not ogimg or not ogimg.group(1).startswith(DOMAIN): err(f'{r} og:image 非 HTTPS 绝对地址')
    for lang in ['zh-CN','x-default']:
        m = re.search(r'<link rel="alternate" hreflang="'+lang+r'" href="([^"]+)"', t)
        if not m or m.group(1) != url: err(f'{r} hreflang {lang} 错误')
    if len(re.findall(r'<link rel="alternate" hreflang=', t)) != 2: err(f'{r} hreflang 数量异常')
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S)
    if len(blocks) != 1: err(f'{r} JSON-LD 块数量异常: {len(blocks)}')
    else:
        try:
            data = json.loads(blocks[0])
            types = [n.get('@type') for n in data.get('@graph',[])]
            for need in ['Organization','WebSite','WebPage']:
                if need not in types: err(f'{r} JSON-LD 缺少 {need}')
            if 'FAQPage' in types:
                faq_pages.append(r)
                node = [n for n in data['@graph'] if n.get('@type')=='FAQPage'][0]
                if not node.get('mainEntity'): err(f'{r} FAQPage 无问答')
            if 'Service' in types: service_pages.append(r)
            if 'BlogPosting' in types:
                article_pages.append(r)
                node = [n for n in data['@graph'] if n.get('@type')=='BlogPosting'][0]
                for k in ['datePublished','dateModified','publisher','image']:
                    if k not in node: err(f'{r} BlogPosting 缺少 {k}')
        except Exception as e:
            err(f'{r} JSON-LD 解析失败: {e}')
    for bad in ['localhost','旧域名','元/年','www.baydea.com']:
        if bad in t: err(f'{r} 残留禁用词: {bad}')
    if re.search(r'(?<!手)续费', t): err(f'{r} 残留禁用词: 续费')
    if re.search(r'(?:href|src)https://', t): err(f'{r} 存在格式错误的属性（缺少引号）')
    if r != 'mp/lijiancai.html' and 'qr-official-wechat.jpg' not in t: err(f'{r} 页脚缺少公众号二维码')
    # 站内链接绝对化
    for m in re.finditer(r'(?:src|href)="([^"]+)"', t):
        v = m.group(1)
        if not v or v.startswith(('https://','http://','//','mailto:','tel:','data:','#')): continue
        if v.startswith('/'): err(f'{r} 存在非 HTTPS 绝对路径: {v}')
        else: err(f'{r} 存在相对站内链接: {v}')
if len(article_pages) != 100: err(f'BlogPosting 页面数应为100，实际{len(article_pages)}')
if len(service_pages) != 7: err(f'Service 页面数应为7，实际{len(service_pages)}')
if len(faq_pages) != 7: err(f'FAQPage 页面数应为7，实际{len(faq_pages)}')

# 5. 404.html
t404 = (SITE/'404.html').read_text(encoding='utf-8')
if 'noindex,follow' not in t404: err('404.html 缺少 noindex,follow')
for k in ['rel="canonical"','property="og:','application/ld+json','http-equiv="refresh"','window.location','location.href']:
    if k in t404: err(f'404.html 不应包含 {k}')
if '页面未找到' not in t404: err('404.html 缺少本地语言提示')

# 6. 本地文件存在性
for r in content_pages + ['404.html']:
    f = SITE/r
    t = f.read_text(encoding='utf-8')
    base_dir = posixpath.dirname(r.replace('\\','/'))
    for m in re.finditer(r'(?:src|href)="https://blue\.baydea\.com/([^"]*)"', t):
        p = m.group(1).split('#')[0].split('?')[0] or 'index.html'
        target = SITE/p
        if not target.exists(): err(f'{r} 指向不存在的本地文件: {p}')

print('=== SEO/GEO 自检结果 ===')
print('检查页面:', len(rels), '| 内容页:', len(content_pages), '| 文章页:', len(article_pages), '| 服务页:', len(service_pages), '| FAQ页:', len(faq_pages))
print('错误:', len(ERRORS), '提示:', len(WARNINGS))
for e in ERRORS: print('ERROR', e)
for w in WARNINGS: print('WARN ', w)
sys.exit(1 if ERRORS or WARNINGS else 0)
