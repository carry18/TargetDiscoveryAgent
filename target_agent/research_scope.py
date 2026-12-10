"""Research intake contract shared by UI and runtime; no model calls."""
from dataclasses import dataclass, asdict
import json

EVIDENCE = ['人类遗传学','功能与扰动','表达与细胞类型','文献机制','临床与安全性']
ENTITIES = ['蛋白编码基因/蛋白','miRNA','lncRNA','circRNA','其他非编码RNA']
FOCUS = ['已知/临床验证','新兴/探索性','两者兼顾']
DEPTH = {'快速概览':{'max_candidates':5,'max_steps':10,'max_calls':20,'max_seconds':300},'标准研究':{'max_candidates':8,'max_steps':18,'max_calls':35,'max_seconds':600},'深入调查':{'max_candidates':12,'max_steps':30,'max_calls':65,'max_seconds':1200}}
LUNG_SUBTYPES = ['全部肺癌（不限定亚型）','NSCLC—肺腺癌（LUAD）','NSCLC—肺鳞癌（LUSC）','小细胞肺癌（SCLC）']

def is_lung(question):
    text=question.casefold()
    return any(x in text for x in ('肺癌','肺腺癌','肺鳞癌','lung cancer','lung adenocarcinoma','nsclc','sclc'))

@dataclass
class ResearchScope:
    question: str
    subtype: str
    evidence: list
    entity_types: list
    focus: str
    depth: str
    context: str = ''
    defaults_used: bool = False
    disease_ontology: dict | None = None

    def validate(self):
        if not self.question.strip() or len(self.question)>6000: raise ValueError('研究问题需为1–6000字符')
        if not self.subtype.strip() or len(self.subtype)>500: raise ValueError('请注明疾病亚型或明确不限定')
        if not self.evidence or not set(self.evidence)<=set(EVIDENCE): raise ValueError('请选择有效证据类型')
        if not self.entity_types or not set(self.entity_types)<=set(ENTITIES): raise ValueError('请选择有效实体类型')
        if self.focus not in FOCUS or self.depth not in DEPTH: raise ValueError('无效研究范围')
        if len(self.context)>1500: raise ValueError('补充背景过长')
        if self.disease_ontology is not None:
            import re
            if not isinstance(self.disease_ontology,dict) or not re.fullmatch(r'DOID:\d+',str(self.disease_ontology.get('id',''))): raise ValueError('疾病本体ID无效')
        return self

    def to_dict(self):
        self.validate()
        return {**asdict(self),'budget':dict(DEPTH[self.depth]),'species':'Homo sapiens','intake_version':'1.0'}

    def prompt(self):
        return self.question+'\n\n用户已确认研究范围（不是科学证据）：\n'+json.dumps(self.to_dict(),ensure_ascii=False)+'\n仅在选定范围内发现候选。证据优先级决定调查路线，不保证工具覆盖全部类型。候选类型限制针对推荐实体，必要机制伙伴可作为背景但不要混入候选榜单。不得把未检查的轴写成阴性，不得把预算秒数当预计完成耗时。'
