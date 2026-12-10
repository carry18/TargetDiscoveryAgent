# 泛癌与多癌种 WoS 连续挖掘

日期：2026-11-25。真实来源：Web of Science Core Collection，清华大学机构入口；使用网站自带 Plain Text / Full Record and Cited References 导出。
连续完成 16 个批次，共导出 747 条完整书目记录；按 DOI（缺失时 WoS ID）去重，撤稿排除后 728 篇线索，含摘要 715 篇。
解析出 32707 个参考文献节点和 41590 条去重 cites 边。参考节点多为未解析书目，不可当作已纳入文献或独立证据。

## 覆盖批次

|方向|导出记录|查询命中总量（非下载量）|
|---|---|---|
|泛癌种子|27|见原始导出/浏览记录|
|乳腺癌|50|6218|
|结直肠癌|50|4709|
|肝癌|50|4670|
|胰腺癌|50|2479|
|卵巢癌|50|2471|
|前列腺癌|50|2416|
|黑色素瘤|50|1319|
|胶质瘤|50|3250|
|血液肿瘤|50|3745|
|胃食管癌|50|4812|
|近期研究2023–2026|20|见原始导出/浏览记录|
|非编码RNA功能线索|50|见原始导出/浏览记录|
|DepMap后续引用|50|见原始导出/浏览记录|
|CRISPR靶点筛选后续引用|50|见原始导出/浏览记录|
|泛癌单细胞T细胞后续引用|50|见原始导出/浏览记录|

## 筛查状态

|状态|去重篇数|
|---|---|
|pending_retraction_and_scientific_review|680|
|excluded_notice|1|
|background_only_review|34|
|background_only_nonoriginal|13|

明确撤稿排除 0 条。标题排除 retract* 不能代替全面核验，出版类型和标题标记再次检查；未知状态继续留在待筛选库。发现更正不删除原始研究，但更正记录不计独立实验。关注声明须暂停纳入并核查。
与现有有效库有 4 篇精确 DOI 匹配；本次未修改有效证据库。

## 本次连续执行的逻辑

泛癌种子 → 10个癌种分支各50条高被引线索 → 近期20条与ncRNA50条专门补检 → DepMap/CRISPR/泛癌T细胞三个种子的近期后续引用各50条 → 书目与引文解析 → 去重与筛查队列。

癌种分支名称只是检索来源标签，疾病/亚型仍需摘要和全文确认。pancreatic、ovarian 等宽词可能带入非肿瘤研究。引文边只表示引用，不表示支持、反对或独立重复。

## 继续执行的队列

frontier.json 保存下一轮具体论文及待办，不因完成一个检索分支而丢失后续工作。优先补：肾癌/膀胱癌/头颈癌/宫颈癌；每癌种近期结果与ncRNA专项；再核查撤稿与疾病背景，提取证据。当前队列未自动在后台运行，未设置定时任务。共12个方向各保留3篇可复核线索作为首轮阅读入口；这只是阅读优先级，不是临床推荐。

## 局限

- 每分支固定50条只是有界采集，不代表全面覆盖或检索饱和；高被引样本偏向早期研究。
- 近期检索仍按被引量排列；2026未涵盖全年，日期/early access需复核。
- 引用分支按最新日期取样，可能包含2027标年等提前出版记录，均待核查。
- 没有下载全文或生成最终靶点推荐；摘要不代替图表、对照、效应量、重复和因果审查。
- 原始导出、SHA256、字段、查询和取样规则均保留。

## 各分支后续优先核查线索

下表是阅读队列，不是靶点推荐或证据质量排名。

|分支|论文|来源|
|---|---|---|
|乳腺癌|Adjuvant Olaparib for Patients with BRCA1- or BRCA2-Mutated Breast Cancer|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000660320300001)|
|乳腺癌|Oral poly(ADP-ribose) polymerase inhibitor olaparib in patients with BRCA1 or BRCA2 mutations and advanced breast cancer: a proof-of-concept trial|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000280457200032)|
|乳腺癌|PD-L1 Expression in Triple-Negative Breast Cancer|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000340033600011)|
|结直肠癌|Fusobacterium nucleatum Promotes Colorectal Carcinogenesis by Modulating E-Cadherin/β-Catenin Signaling via its FadA Adhesin|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000330851600010)|
|结直肠癌|Long Noncoding RNA HOTAIR Regulates Polycomb-Dependent Chromatin Modification and Is Associated with Poor Prognosis in Colorectal Cancers|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000296148900004)|
|结直肠癌|A Molecularly Annotated Platform of Patient-Derived Xenografts ("Xenopatients") Identifies HER2 as an Effective Therapeutic Target in Cetuximab-Resistant Colorectal Cancer|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000299411700030)|
|肝癌|A Long Noncoding RNA Activated by TGF-β Promotes the Invasion-Metastasis Cascade in Hepatocellular Carcinoma|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000336025700013)|
|肝癌|Increased regulatory T cells correlate with CD8 T-cell impairment and poor survival in hepatocellular carcinoma patients|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000247146900014)|
|肝癌|Characterization of HULC, a novel gene with striking up-regulation in hepatocellular carcinoma, as noncoding RNA|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000243843500037)|
|胰腺癌|Exosomes facilitate therapeutic targeting of oncogenic KRAS in pancreatic cancer|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000403814100032)|
|胰腺癌|Integrated Genomic Characterization of Pancreatic Ductal Adenocarcinoma|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000407932500007)|
|胰腺癌|The Pancreatic Cancer Microbiome Promotes Oncogenesis by Induction of Innate and Adaptive Immune Suppression|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000429042800022)|
|卵巢癌|Amplification of PVT1 contributes to the pathophysiology of ovarian and breast cancer|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000249993700013)|
|卵巢癌|Oral poly(ADP-ribose) polymerase inhibitor olaparib in patients with BRCA1 or BRCA2 mutations and recurrent ovarian cancer: a proof-of-concept trial|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000280457200033)|
|卵巢癌|Identification and characterization of ovarian cancer-initiating cells from primary human tumors|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000256484000036)|
|前列腺癌|Transcriptome sequencing across a prostate cancer cohort identifies PCAT-1, an unannotated lincRNA implicated in disease progression|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000293696500027)|
|前列腺癌|DD3: A new prostate-specific gene, highly overexpressed in prostate cancer|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000084296800022)|
|前列腺癌|Androgen Receptor Pathway-Independent Prostate Cancer Is Sustained through FGF Signaling|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000412566900011)|
|黑色素瘤|Frequent Mutation of BAP1 in Metastasizing Uveal Melanomas|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000284902100051)|
|黑色素瘤|KIT as a Therapeutic Target in Metastatic Melanoma|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000291349100026)|
|黑色素瘤|Characterization of a germ-line deletion, including the entire INK4/ARF locus, in a melanoma-neural system tumor family:: Identification of ANRIL, an antisense noncoding RNA whose expression coclusters with ARF|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000245779600062)|
|胶质瘤|MicroRNA-21 is an antiapoptotic factor in human glioblastoma cells|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000230633400010)|
|胶质瘤|CSF-1R inhibition alters macrophage polarization and blocks glioma progression|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000325531700025)|
|胶质瘤|EPHA2 mediates PDGFA activity and functions together with PDGFRA as prognostic marker and therapeutic target in glioblastoma|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000749563300002)|
|血液肿瘤|Diffuse large B-cell lymphoma outcome prediction by gene-expression profiling and supervised machine learning|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000173056900033)|
|血液肿瘤|RNAi screen identifies Brd4 as a therapeutic target in acute myeloid leukaemia|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000296194200045)|
|血液肿瘤|Targeting BTK with Ibrutinib in Relapsed or Refractory Mantle-Cell Lymphoma|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000322842000007)|
|胃食管癌|Ramucirumab monotherapy for previously treated advanced gastric or gastro-oesophageal junction adenocarcinoma (REGARD): an international, randomised, multicentre, placebo-controlled, phase 3 trial|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000329341200033)|
|胃食管癌|Lnc RNA HOTAIR functions as a competing endogenous RNA to regulate HER2 expression by sponging miR-331-3p in gastric cancer|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000338243100001)|
|胃食管癌|METTL3-mediated m6A modification of HDGF mRNA promotes gastric cancer progression and has prognostic significance|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000569655200009)|
|非编码RNA功能线索|Extracellular vesicle-packaged HIF-1α-stabilizing lncRNA from tumour-associated macrophages regulates aerobic glycolysis of breast cancer cells|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000462859500012)|
|非编码RNA功能线索|Long noncoding RNA MALAT1 suppresses breast cancer metastasis|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000451434400018)|
|非编码RNA功能线索|Long Noncoding RNA HOTAIR Regulates Polycomb-Dependent Chromatin Modification and Is Associated with Poor Prognosis in Colorectal Cancers|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000296148900004)|
|近期研究2023–2026|Evolution of myeloid-mediated immunotherapy resistance in prostate cancer|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:001370398000001)|
|近期研究2023–2026|Intraventricular B7-H3 CAR T Cells for Diffuse Intrinsic Pontine Glioma: Preliminary First-in-Human Bioactivity and Safety|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000918888200001)|
|近期研究2023–2026|CST1 inhibits ferroptosis and promotes gastric cancer metastasis by regulating GPX4 protein stability via OTUB1|[WoS](https://webofscience.clarivate.cn/wos/woscc/full-record/WOS:000882683400001)|
