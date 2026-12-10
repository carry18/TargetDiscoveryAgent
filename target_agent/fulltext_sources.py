"""Validated full text with bounded public-source fallbacks and an attempt trace.

HTTP 200, metadata, captions alone and CAPTCHA pages are never full-text success.
Publisher PDF URLs are discovery leads; this module does not parse PDFs.
"""
import io
import http.client
import threading
import time
from urllib.parse import urljoin
import hashlib
import ipaddress
import json
import os
import re
import socket
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urlencode, urlparse

MAX_BYTES = 12_000_000
MIN_BODY = 1000
_LOCK = threading.Lock()
_CIRCUITS = {}
_HOST_NEXT = {}


def route_key(url):
    p=urlparse(url)
    if p.hostname=='www.ebi.ac.uk':return 'europepmc'
    if 'bionlp' in p.path:return 'bioc'
    return p.hostname+p.path.split('/')[1]


def route_available(url):
    with _LOCK:
        return _CIRCUITS.get(route_key(url),(0,0))[1]<=time.monotonic()


def route_failure(url):
    with _LOCK:
        count,_=_CIRCUITS.get(route_key(url),(0,0));count+=1
        _CIRCUITS[route_key(url)]=(count,time.monotonic()+300 if count>=3 else 0)


def route_success(url):
    with _LOCK:_CIRCUITS.pop(route_key(url),None)



def norm_doi(value):
    return re.sub(r'^https?://(?:dx\.)?doi.org/', '', str(value or '').strip().lower()).rstrip('.')


def local(tag):
    return tag.rsplit('}', 1)[-1]


def clean(node):
    return ' '.join(''.join(node.itertext()).split()) if node is not None else ''


def public_url(url):
    """No credentials, local addresses, non-HTTPS or nonstandard ports, including redirects."""
    p = urlparse(url)
    if p.scheme != 'https' or not p.hostname or p.username or p.password or p.port not in (None, 443):
        raise ValueError('unsafe_source_url')
    addresses = socket.getaddrinfo(p.hostname, 443, type=socket.SOCK_STREAM)
    if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global for a in addresses):
        raise ValueError('unsafe_source_address')


class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        public_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def request(url, timeout):
    public_url(url)
    # Shared pacing across worker threads, including redirects handled below.
    host=urlparse(url).hostname
    with _LOCK:
        wait=max(0,_HOST_NEXT.get(host,0)-time.monotonic())
        _HOST_NEXT[host]=time.monotonic()+wait+(0.1 if host=='cdn.ncbi.nlm.nih.gov' else 0.4)
    if wait:time.sleep(wait)
    req = urllib.request.Request(url, headers={
        'User-Agent': 'TargetDiscoveryAgent/0.2',
        'Accept': 'application/xml,text/html,application/json;q=0.9,*/*;q=0.5'})
    with urllib.request.build_opener(Redirect()).open(req, timeout=timeout) as r:
        raw = r.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError('response_too_large')
        return raw, r.url, r.headers.get('Content-Type', '')


def xml_structure(raw, pmcid=None, doi=None):
    root = ET.fromstring(raw)
    for node in root.iter():node.tag=local(node.tag)
    article = next((n for n in root.iter() if local(n.tag) == 'article'), None)
    if article is None:
        raise ValueError('not_article_xml')
    if article.get('article-type') in {'retraction', 'retracted-article'}:
        raise ValueError('retracted_excluded')
    ids = {n.get('pub-id-type'): clean(n) for n in article.findall('./front/article-meta/article-id')}
    if doi and ids.get('doi') and norm_doi(doi) != norm_doi(ids['doi']):
        raise ValueError('identity_mismatch')
    actual_pmc = ids.get('pmcid') or ids.get('pmc')
    if pmcid and actual_pmc and actual_pmc.removeprefix('PMC') != pmcid.removeprefix('PMC'):
        raise ValueError('identity_mismatch')
    identity = bool((pmcid and actual_pmc) or (doi and ids.get('doi')))
    body = next((n for n in article.iter() if local(n.tag) == 'body'), None)
    if body is None:
        raise ValueError('restricted_xml' if b'does not allow download' in raw.lower() else 'metadata_only')
    paragraphs = []
    def walk(node, section='body'):
        if local(node.tag)=='sec':
            section=next((clean(n) for n in node if local(n.tag)=='title'), section)
        if local(node.tag)=='p' and clean(node):
            paragraphs.append(dict(index=len(paragraphs),text=clean(node),section=section))
            return
        # Figure/table/abstract text is retained separately, never counted as body.
        for child in node:
            if local(child.tag) not in {'fig','table-wrap','supplementary-material','abstract','ref-list'}:walk(child,section)
    walk(body)
    if not identity:
        raise ValueError('identity_unverified')
    if sum(len(p['text']) for p in paragraphs) < MIN_BODY:
        raise ValueError('insufficient_body')
    # Peer-review sub-articles have their own DOI and are not the primary article.
    for child in list(article):
        if local(child.tag) in {'sub-article','response'}:article.remove(child)
    figures = []
    for f in article.iter():
        if local(f.tag) != 'fig':
            continue
        figures.append(dict(id=f.get('id'), label=clean(f.find('label')), caption=clean(f.find('caption')),
                            graphics=[g.get('{http://www.w3.org/1999/xlink}href') or g.get('href') for g in f.iter() if local(g.tag) == 'graphic'], matched_images=[]))
    supplements = [dict(id=n.get('id'), caption=clean(n.find('caption')), links=[v for z in n.iter() for k,v in z.attrib.items() if local(k)=='href']) for n in article.iter() if local(n.tag)=='supplementary-material']
    return dict(title=next((clean(n) for n in article.iter() if local(n.tag)=='article-title'), ''), identifiers=ids,
                license_text=' '.join(clean(n) for n in article.iter() if local(n.tag)=='permissions'),
                paragraphs=paragraphs, figures=figures, supplements=supplements)


def bioc_structure(raw, pmcid=None, doi=None):
    root = ET.fromstring(raw)
    doc = root.find('.//document')
    if doc is None:
        raise ValueError('not_bioc_document')
    infos = {n.get('key'): n.text or '' for n in doc.iter('infon')}
    actual = infos.get('article-id_pmc') or doc.findtext('id', '')
    if pmcid and actual.removeprefix('PMC') != pmcid.removeprefix('PMC'):
        raise ValueError('identity_mismatch')
    actual_doi = infos.get('article-id_doi')
    if doi and actual_doi and norm_doi(doi) != norm_doi(actual_doi):
        raise ValueError('identity_mismatch')
    if not ((pmcid and actual) or (doi and actual_doi)):
        raise ValueError('identity_unverified')
    paragraphs=[]; title=''
    for p in doc.findall('passage'):
        meta={n.get('key'): n.text for n in p.findall('infon')}
        section=(meta.get('section_type') or meta.get('type') or '').upper()
        value=p.findtext('text','').strip()
        if section=='TITLE': title=value
        if section in {'TITLE','ABSTRACT','REF','REFERENCES','FIG','TABLE','SUPPL','FRONT'} or not section:
            continue
        if value: paragraphs.append(dict(index=len(paragraphs),text=value,section=section,offset=p.findtext('offset')))
    if sum(len(p['text']) for p in paragraphs)<MIN_BODY:
        raise ValueError('insufficient_body')
    return dict(title=title,identifiers={'pmcid':pmcid,'doi':actual_doi},license_text=infos.get('license',''),paragraphs=paragraphs,figures=[],supplements=[])


class ArticleHTML(HTMLParser):
    def __init__(self):
        super().__init__(); self.depth=0; self.skip=0; self.buffer=[]; self.paragraphs=[]; self.meta={}; self.article=False; self.main=False; self.headings=[]; self.heading=''
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='meta': self.meta[(a.get('name') or '').lower()]=a.get('content','')
        if tag in {'article','main'}:
            self.depth+=1
            if tag=='article':self.article=True
            else:self.main=True
        if self.depth and tag in {'script','style','nav','aside'}: self.skip+=1
        if self.depth and tag in {'p','h1','h2','h3'}: self.buffer=[]
    def handle_data(self,data):
        if self.depth and not self.skip: self.buffer.append(data)
    def handle_endtag(self,tag):
        if self.depth and tag in {'p','h1','h2','h3'}:
            value=' '.join(''.join(self.buffer).split()); self.buffer=[]
            if tag!='p': self.heading=value; self.headings.append(value)
            elif value and self.heading.lower() not in {'abstract','references','bibliography'}:
                self.paragraphs.append(dict(index=len(self.paragraphs),text=value,section=self.heading))
        if tag in {'script','style','nav','aside'} and self.skip: self.skip-=1
        if tag in {'article','main'} and self.depth: self.depth-=1


def html_structure(raw,pmcid=None,doi=None):
    text=raw.decode('utf-8','replace')
    if re.search(r'<title[^>]*>[^<]*(?:checking your browser|captcha|access denied)|verify you are human',text,re.I):
        raise ValueError('challenge_page')
    p=ArticleHTML();p.feed(text)
    found_doi=p.meta.get('citation_doi') or p.meta.get('dc.identifier','')
    found_pmc=p.meta.get('citation_pmcid','') or p.meta.get('citation_pmc_id','')
    if doi and found_doi and norm_doi(doi)!=norm_doi(found_doi): raise ValueError('identity_mismatch')
    if pmcid and found_pmc and found_pmc.removeprefix('PMC')!=pmcid.removeprefix('PMC'): raise ValueError('identity_mismatch')
    if not ((doi and found_doi) or (pmcid and found_pmc)):
        raise ValueError('identity_unverified')
    substantive=set(re.findall(r'\b(?:results|methods|discussion|conclusions?|introduction|experimental)\b',' '.join(p.headings).lower()))
    if not (p.article or p.main and len(substantive)>=2) or sum(len(x['text']) for x in p.paragraphs)<MIN_BODY:
        raise ValueError('insufficient_body')
    return dict(title=p.meta.get('citation_title',''),identifiers={'doi':found_doi,'pmcid':found_pmc},license_text='',paragraphs=p.paragraphs,figures=[],supplements=[])


def pdf_structure(raw,doi=None,title=None):
    if not raw.startswith(b'%PDF-'):raise ValueError('not_pdf_response')
    try:
        from pypdf import PdfReader
    except ImportError as exc:raise ValueError('pdf_parser_not_installed') from exc
    try:
        reader=PdfReader(io.BytesIO(raw))
        if len(reader.pages)>300:raise ValueError('pdf_page_limit')
        texts=[p.extract_text() or '' for p in reader.pages]
    except Exception as exc:raise ValueError('pdf_parse_failed') from exc
    header=' '.join(texts[:2])[:6000]
    compact=lambda t:re.sub(r'[^a-z0-9]','',t.lower())
    identity=(bool(doi) and compact(doi) in compact(header)) or (bool(title) and len(compact(title))>20 and compact(title) in compact(header))
    if not identity:raise ValueError('identity_unverified')
    if re.search(r'^\s*(?:supplementary|supporting information)',texts[0],re.I):raise ValueError('supplement_not_main_article')
    paragraphs=[dict(index=i,text=t.strip(),section='pdf_page',page=i+1) for i,t in enumerate(texts) if t.strip()]
    if sum(len(p['text']) for p in paragraphs)<MIN_BODY:raise ValueError('insufficient_body')
    return dict(title=title or '',identifiers={'doi':doi},license_text='',paragraphs=paragraphs,figures=[],supplements=[])


def retrieve(pmcid=None,doi=None,output=None,timeout=12,email=None,title=None,locations=None):
    """Return verified structure/raw asset, or explicit failures; no model/API key needed.

    Crossref/Unpaywall locate publisher/repository HTML and PDF leads. Only identity-
    verified content is accepted; PDF text requires the optional pypdf dependency.
    """
    if pmcid and not re.fullmatch(r'PMC\d+',pmcid): raise ValueError('invalid_pmcid')
    doi=norm_doi(doi); trace=[]; leads=list(locations or []); candidates=[]
    if pmcid and locations is None:
        n=pmcid[3:]
        candidates=[('europe_pmc','xml',f'https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML'),
                    ('pmc_oai','xml',f'https://pmc.ncbi.nlm.nih.gov/api/oai/v1/mh/?'+urlencode(dict(verb='GetRecord',metadataPrefix='pmc',identifier='oai:pubmedcentral.nih.gov:'+n))),
                    ('pmc_efetch','xml',f'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id={n}&retmode=xml'),
                    ('pmc_bioc','bioc',f'https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_xml/{pmcid}/unicode'),
                    ('pmc_html','html',f'https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/')]
    def attempt(source,fmt,url):
        event=dict(source=source,url=url,format=fmt);trace.append(event)
        if not route_available(url):
            event['status']='source_cooldown';return None
        try:
            raw,final,ct=request(url,timeout);route_success(url);event.update(http_status=200,final_url=final,content_type=ct,bytes=len(raw))
            hint=fmt
            if raw.startswith(b'%PDF-'):fmt='pdf'
            elif fmt=='pdf' and ('html' in ct.lower() or raw.lstrip().lower().startswith((b'<!doctype html',b'<html'))):fmt='html'
            elif fmt not in {'xml','bioc'} and ('xml' in ct.lower() or raw.lstrip().startswith(b'<?xml')):fmt='xml'
            if fmt!=hint:
                event.update(requested_format=hint,format=fmt)
                if source.endswith('_'+hint):source=source[:-(len(hint)+1)]+'_'+fmt
                event['source']=source
            structure=pdf_structure(raw,doi,title) if fmt=='pdf' else {'xml':xml_structure,'bioc':bioc_structure,'html':html_structure}[fmt](raw,pmcid,doi)
            event['status']='verified_fulltext'
            result=dict(ok=True,status='verified_fulltext',source=source,format=fmt,url=final,structure=structure,attempts=trace,discovered_urls=leads)
            if output:
                out=Path(output);out.mkdir(parents=True,exist_ok=True);path=out/('article.'+('html' if fmt=='html' else 'pdf' if fmt=='pdf' else 'bioc.xml' if fmt=='bioc' else 'xml'));path.write_bytes(raw)
                result.update(path=str(path),sha256=hashlib.sha256(raw).hexdigest())
            return result
        except urllib.error.HTTPError as e:
            event.update(status='http_error',http_status=e.code)
            if e.code in {429,500,502,503,504}:route_failure(url)
        except (TimeoutError,urllib.error.URLError,OSError,http.client.HTTPException) as e:
            route_failure(url);event.update(status='network_error',error=str(e)[:250])
        except (ValueError,ET.ParseError) as e:event.update(status=str(e) if isinstance(e,ValueError) else 'invalid_xml',error=str(e)[:250])
        return None
    # Revalidate saved content before reusing it for an assets-only retry.
    if output:
        out=Path(output)
        for filename,fmt in [('article.xml','xml'),('article.bioc.xml','bioc'),('article.html','html'),('article.pdf','pdf')]:
            path=out/filename
            if not path.exists():continue
            try:
                raw=path.read_bytes()
                structure=pdf_structure(raw,doi,title) if fmt=='pdf' else {'xml':xml_structure,'bioc':bioc_structure,'html':html_structure}[fmt](raw,pmcid,doi)
                meta=json.loads((out/'article_structure.json').read_text()) if (out/'article_structure.json').exists() else {}
                source=meta.get('source','local_cache');url=meta.get('source_url','')
                trace.append(dict(source=source,url=url,status='verified_local_cache'))
                return dict(ok=True,status='verified_fulltext',source=source,format=fmt,url=url,structure=structure,attempts=trace,discovered_urls=[],path=str(path),sha256=hashlib.sha256(raw).hexdigest())
            except (ValueError,OSError,ET.ParseError):continue
    for source,fmt,url in candidates:
        result=attempt(source,fmt,url)
        if result:return result
        if trace[-1]['status'] in {'identity_mismatch','retracted_excluded'}:
            return dict(ok=False,status=trace[-1]['status'],attempts=trace,discovered_urls=leads)
    # Resolve other lawful versions only after archive routes fail.
    if doi and locations is None:
        resolvers=[('crossref','https://api.crossref.org/works/'+quote(doi,safe=''))]
        email=email or os.getenv('TARGET_AGENT_UNPAYWALL_EMAIL')
        if email:resolvers.insert(0,('unpaywall','https://api.unpaywall.org/v2/'+quote(doi,safe='')+'?'+urlencode({'email':email})))
        for source,url in resolvers:
            event=dict(source=source,url=url,kind='url_discovery');trace.append(event)
            if not route_available(url):
                event['status']='source_cooldown';continue
            try:
                raw,_,_=request(url,timeout);data=json.loads(raw)
                record=data if source=='unpaywall' else data.get('message',{})
                if norm_doi(record.get('doi') or record.get('DOI'))!=doi: raise ValueError('identity_mismatch')
                if source=='unpaywall':
                    for loc in record.get('oa_locations',[]):
                        for key in ['url_for_pdf','url_for_landing_page']:
                            if loc.get(key):leads.append(dict(source=source,url=loc[key],format='pdf' if key=='url_for_pdf' else 'html',license=loc.get('license')))
                else:
                    for link in record.get('link',[]):
                        if link.get('URL'):leads.append(dict(source=source,url=link['URL'],format='pdf' if link.get('content-type')=='application/pdf' else 'html',access='not_verified'))
                event['status']='urls_discovered';event['http_status']=200
            except Exception as e:event.update(status='discovery_failed',error=str(e)[:250])
    seen=set()
    for lead in leads:
        url=lead['url']
        if url.startswith('http://'):url='https://'+url[7:]
        if url in seen or lead['format'] not in {'html','pdf'} or not url.startswith('https://'):continue
        seen.add(url)
        result=attempt(lead['source']+'_'+lead['format'],lead['format'],url)
        if result:return result
        if len(seen)>=3:break
    statuses={e['status'] for e in trace}
    status=('restricted_xml' if 'restricted_xml' in statuses else 'challenge_page' if 'challenge_page' in statuses else
            'retryable_failure' if statuses & {'network_error','http_error','source_cooldown'} else 'fulltext_unavailable')
    return dict(ok=False,status=status,attempts=trace,discovered_urls=leads)
