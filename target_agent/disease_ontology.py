"""Disease Ontology through EBI OLS4; cached, versioned, no API key."""
import re
from urllib.parse import urlencode, quote
from .http import HTTPClient
BASE='https://www.ebi.ac.uk/ols4/api'
# Explicit convenience aliases, not translations supplied by the ontology.
ALIASES={'肺癌':'lung cancer','肺腺癌':'lung adenocarcinoma','肺鳞癌':'lung squamous cell carcinoma','小细胞肺癌':'small cell lung carcinoma','阿尔茨海默病':"Alzheimer disease",'阿尔兹海默症':"Alzheimer disease",'阿尔茨海默症':"Alzheimer disease"}

def normalize(t):
    synonyms=t.get('synonyms',[])
    if not synonyms:
        synonyms=list(dict.fromkeys(t.get('exact_synonyms',[])+t.get('related_synonyms',[])))
    return {'id':t.get('obo_id'),'iri':t.get('iri'),'label':t.get('label'),'definitions':t.get('description',[]),'synonyms':synonyms,'cross_references':t.get('annotation',{}).get('database_cross_reference',[]),'obsolete':t.get('is_obsolete',False),'has_children':t.get('has_children'),'mapping_status':'ontology_term_only_not_cross_platform_equivalence'}

class DiseaseOntology:
    def __init__(self,cache='data/ontology-cache',client=None):
        self.http=client or HTTPClient(cache,timeout=20)
    def metadata(self):
        raw=self.http.get(BASE+'/ontologies/doid')
        config=raw['data'].get('config',{})
        return {'ontology':'DOID','provider':'EBI OLS4','version':config.get('version'),'version_iri':config.get('versionIri'),'retrieved_at':raw['retrieved_at'],'url':raw['url']}
    def search(self,query,limit=8):
        if not isinstance(query,str) or not query.strip() or len(query)>200: raise ValueError('疾病检索词需为1–200字符')
        if type(limit)!=int or not 1<=limit<=20: raise ValueError('limit must be 1..20')
        translated=ALIASES.get(query.strip(),query.strip())
        raw=self.http.get(BASE+'/search?'+urlencode({'q':translated,'ontology':'doid','type':'class','obsoletes':'false','rows':limit}))
        result=raw['data']['response']
        return {'query':query,'effective_query':translated,'alias_applied':translated!=query.strip(),'matches':[normalize(t) for t in result.get('docs',[]) if t.get('ontology_name')=='doid'],'total_matches':result.get('numFound'),'provenance':{**self.metadata(),'search_url':raw['url'],'search_retrieved_at':raw['retrieved_at']},'warning':'候选匹配不代表诊断或跨平台等价；请核对定义后确认。'}
    def term(self,doid):
        if not re.fullmatch(r'DOID:\d+',doid): raise ValueError('expected DOID:number')
        iri='http://purl.obolibrary.org/obo/'+doid.replace(':','_')
        raw=self.http.get(BASE+'/ontologies/doid/terms?'+urlencode({'iri':iri}))
        terms=raw['data'].get('_embedded',{}).get('terms',[])
        exact=[t for t in terms if t.get('obo_id')==doid]
        if not exact: raise ValueError('term not found')
        term=normalize(exact[0])
        if term['obsolete']: raise ValueError('obsolete term; choose a current term')
        encoded=quote(quote(iri,safe=''),safe='')
        relations={}
        for relation in ('parents','children'):
            response=self.http.get(BASE+'/ontologies/doid/terms/'+encoded+'/'+relation+'?size=20')
            data=response['data']
            rows=data.get('_embedded',{}).get('terms',[])
            relations[relation]={'terms':[normalize(t) for t in rows if not t.get('is_obsolete')],'truncated':bool(data.get('_links',{}).get('next')),'url':response['url'],'retrieved_at':response['retrieved_at']}
        return {**term,**relations,'provenance':{**self.metadata(),'term_url':raw['url'],'term_retrieved_at':raw['retrieved_at']},'scope':'direct is-a parents/children, at most 20 each; not an exhaustive clinical subtype list'}

    def guide(self,doid,parent_id=None):
        current=self.term(doid)
        parents=current['parents']['terms']
        peers=[]; selected_parent=None; truncated=False
        if parent_id:
            if parent_id not in {p['id'] for p in parents}: raise ValueError('parent must be a direct parent of current term')
            selected_parent=self.term(parent_id)
            peers=[t for t in selected_parent['children']['terms'] if t['id']!=doid]
            truncated=selected_parent['children']['truncated']
        return {'current':current,'narrower_choices':current['children']['terms'],'broader_choices':parents,'peer_choices':peers,'peer_parent':selected_parent,'peer_truncated':truncated,'guidance':'先比较定义，选择细化、同上级下的其他疾病、扩大范围或保持当前疾病。共同上级不证明机制、治疗或证据可通用。','selection_status':'requires_user_confirmation'}
