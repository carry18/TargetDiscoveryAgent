# EGFR 20篇文献内部测试

完整全文及段落定位成功：20/20；实际尝试：30。

## 测试范围

这是开放全文中与 EGFR/肺癌/耐药或敏感性相关段落的确定性检索测试，尚未完成自动科学证据抽取或人工审核。未调用用户 API Key。

查询：`EGFR AND ("lung adenocarcinoma" OR "non-small cell lung cancer") AND (resistance OR sensitivity) AND OPEN_ACCESS:Y AND FIRST_PDATE:[2004-01-01 TO 2026-11-05] NOT PUB_TYPE:Review`

原始检索返回总量：31046；取 API 默认顺序前20篇可提取全文，存在可及性与排序偏倚。

## 结果清单

|编号|文章|期刊/年份|PMCID|段落数|核验|
|---|---|---|---|---|---|
|1|Correction: Case Report: Exceptional survival with immunotherapy in a patient with &lt;i&gt;EGFR&lt;/i&gt; exon 20 insertion (p.S768_D770dup) and high PD-L1 expression.|Frontiers in immunology / 2026|PMC13584310|2|hash/定位/原句通过；科学审核pending|
|2|Triple Genetic Alterations (EGFR Mutation, ALK Fusion, and MET Polysomy) in Gynecological Metastasis of Lung Adenocarcinoma Patient with Acquired Resistance to Furmonertinib: A Case Report.|Current oncology (Toronto, Ont.) / 2026|PMC13703546|2|hash/定位/原句通过；科学审核pending|
|3|Dynamic clonal evolution of multiple bypass resistance mechanisms in &lt;i&gt;EGFR&lt;/i&gt;-mutant lung adenocarcinoma: a case report.|Frontiers in oncology / 2026|PMC13597235|2|hash/定位/原句通过；科学审核pending|
|4|Long-term Disease Control After Probable Endobronchial Small-cell Transformation During Osimertinib Therapy for &lt;i&gt;EGFR&lt;/i&gt;-mutant Lung Adenocarcinoma.|In vivo (Athens, Greece) / 2026|PMC13724012|2|hash/定位/原句通过；科学审核pending|
|5|First-Line Lorlatinib in Striatin-Anaplastic Lymphoma Kinase-Positive Lung Adenocarcinoma: A Case Report and Literature Review.|Respirology case reports / 2026|PMC13541762|1|hash/定位/原句通过；科学审核pending|
|6|Early disease control with a biochemical response to aumolertinib after postoperative recurrence of EGFR-Mutant stage IIIA lung adenocarcinoma after icotinib, with EGFR T790M detected at recurrence: a Case Report|Frontiers in pharmacology / None|PMC13668514|2|hash/定位/原句通过；科学审核pending|
|7|Treatment-Emergent Isolated EGFR C797S Mutation Following First-Line Osimertinib-Based Combination Therapy: A Case Report and Literature Review.|Respirology case reports / 2026|PMC13373311|2|hash/定位/原句通过；科学审核pending|
|8|Editorial: EGFR-targeted therapy in lung cancer: unraveling molecular regulation, overcoming resistance, and advancing precision clinical practice.|Frontiers in molecular biosciences / 2026|PMC13501033|2|hash/定位/原句通过；科学审核pending|
|9|Race-Associated EGFR and KRAS Mutation Profiles in Lung Adenocarcinoma.|Genes / 2026|PMC13512713|2|hash/定位/原句通过；科学审核pending|
|10|Acquired &lt;i&gt;EML4-ALK&lt;/i&gt; fusion and &lt;i&gt;BRAF&lt;/i&gt; V600G dual bypass activation following osimertinib resistance in lung adenocarcinoma and successful treatment with lorlatinib: a case report.|Frontiers in oncology / 2026|PMC13508028|2|hash/定位/原句通过；科学审核pending|
|11|Glecirasib treatment in KRAS G12C-positive non-small cell lung cancer with leptomeningeal metastasis|Frontiers in oncology / None|PMC13642809|2|hash/定位/原句通过；科学审核pending|
|12|Ribonucleotide Reductase Inhibition Triggers Ferroptosis in Genetically Defined Subsets of Non-Small Cell Lung Cancer.|Cancer research communications / 2026|PMC13564884|2|hash/定位/原句通过；科学审核pending|
|13|Acquired BRAF-AGK Fusion Following Osimertinib Plus Savolitinib in EGFR-Mutated MET-Amplified Non-Small-Cell Lung Cancer: Durable Response to Gefitinib and Trametinib in a Case Report.|OncoTargets and therapy / 2026|PMC13243355|2|hash/定位/原句通过；科学审核pending|
|14|Molecular tumor board-guided osimertinib therapy in EGFR L858R/Q701L-mutant lung adenocarcinoma supported by functional validation.|The oncologist / 2026|PMC13451091|2|hash/定位/原句通过；科学审核pending|
|15|Emergence of EGFR C797S as a resistance mechanism to CLN081 in EGFR exon 20-mutant NSCLC: case report.|Frontiers in oncology / 2026|PMC13489930|2|hash/定位/原句通过；科学审核pending|
|16|Plasticity in &lt;i&gt;EGFR&lt;/i&gt;-mutant NSCLC: SCLC transformation and subsequent re-emergence: case report.|Frontiers in oncology / 2026|PMC13391332|2|hash/定位/原句通过；科学审核pending|
|17|Unlocking the central nervous system sanctuary in EGFR-mutant non-small cell lung cancer: molecular insights and therapeutic signals from amivantamab-lazertinib in leptomeningeal disease|Translational Lung Cancer Research / 2026|PMC13657878|2|hash/定位/原句通过；科学审核pending|
|18|Distinct genomic landscape of non-small cell lung cancer in Bangladeshi patients: Implications for precision oncology in a resource-limited setting.|Translational oncology / 2026|PMC13653998|2|hash/定位/原句通过；科学审核pending|
|19|Complete response in disseminated &lt;i&gt;EGFR&lt;/i&gt;-mutated lung adenocarcinoma through chemosensitivity-guided chemotherapy, osimertinib, and stereotactic ablative body radiotherapy: a case report.|Translational lung cancer research / 2026|PMC13351874|2|hash/定位/原句通过；科学审核pending|
|20|Retrospective real-world associations between EGFR alterations and furmonertinib outcomes in advanced non-small cell lung cancer|Translational Lung Cancer Research / 2026|PMC13657901|2|hash/定位/原句通过；科学审核pending|

## 校验和局限

- 每篇校验原始全文 hash、段落索引及提取原句是否逐字存在于该段落。
- 引用他人结果与作者自己的实验尚未自动区分；这是候选证据片段，不能标为已支持某靶点。
- 未完成模型、突变、药物、对照、重复、效应及偏倚的结构化提取。
- 原文片段含数值不等于数值已正确解释，未从不显著结果推断无效。
- 未核查撤稿、版本合并及跨文献队列重叠。

## 固定字段前必须解决

1. Observation 增加 attribution（own_result/cited_background/hypothesis/unknown）。
2. source_locator 保留章节+固定XML索引+hash，另保留图表引用。
3. 将候选证据原句与最终结构化实验观察分开；前者通过定位检查仍不能晋级。
4. 用人工标注的模型/突变/药物/对照/效应作为金标准，再测模型准确率。

## 逐篇原文与候选证据片段

### 1. Correction: Case Report: Exceptional survival with immunotherapy in a patient with &lt;i&gt;EGFR&lt;/i&gt; exon 20 insertion (p.S768_D770dup) and high PD-L1 expression.

来源：Frontiers in immunology；2026；DOI 10.3389/fimmu.2026.1952941；PMID 42756698。

https://pmc.ncbi.nlm.nih.gov/articles/PMC13584310/

**定位：**  / body-p2

**候选证据原句（非最终科学结论）：**

> Biochemical analysis of EGFR exon20 insertion variants insASV and insSVD and their inhibitor sensitivity.
> Biochemical analysis of EGFR exon20 insertion variants insASV and insSVD and their inhibitor sensitivity.

**状态：** 待人工核验；实验字段未提取。

**定位：**  / body-p4

**候选证据原句（非最终科学结论）：**

> Research progress in immunotherapy of NSCLC with EGFR-sensitive mutations.
> Research progress in immunotherapy of NSCLC with EGFR-sensitive mutations.

**状态：** 待人工核验；实验字段未提取。

### 2. Triple Genetic Alterations (EGFR Mutation, ALK Fusion, and MET Polysomy) in Gynecological Metastasis of Lung Adenocarcinoma Patient with Acquired Resistance to Furmonertinib: A Case Report.

来源：Current oncology (Toronto, Ont.)；2026；DOI 10.3390/curroncol33100613；PMID 42930180。

https://pmc.ncbi.nlm.nih.gov/articles/PMC13703546/

**定位：** 1. Introduction / body-p1

**候选证据原句（非最终科学结论）：**

> Classical EGFR alterations, including exon 19 deletions and exon 21 L858R point mutations, are highly sensitive to EGFR tyrosine kinase inhibitors (TKIs).
> Although third-generation EGFR-targeted therapy has demonstrated superior efficacy as first-line treatment for advanced NSCLC, acquired resistance remains inevitable.

**状态：** 待人工核验；实验字段未提取。

**定位：** 1. Introduction / body-p2

**候选证据原句（非最终科学结论）：**

> MET gene amplification constitutes a key resistance mechanism in EGFR-mutant lung cancer and manifests in two distinct forms: focal amplification and polysomy.
> Previous studies have reported that approximately 1–3% of patients with acquired resistance to EGFR TKIs develop secondary ALK fusion [7].

**状态：** 待人工核验；实验字段未提取。

### 3. Dynamic clonal evolution of multiple bypass resistance mechanisms in &lt;i&gt;EGFR&lt;/i&gt;-mutant lung adenocarcinoma: a case report.

来源：Frontiers in oncology；2026；DOI 10.3389/fonc.2026.1912859；PMID 42780026。

https://pmc.ncbi.nlm.nih.gov/articles/PMC13597235/

**定位：** Introduction / body-p2

**候选证据原句（非最终科学结论）：**

> Nevertheless, despite the substantial clinical benefits of third-generation EGFR-TKIs, acquired resistance remains almost inevitable.
> In the first-line setting, resistance typically emerges within 18–22 months of treatment initiation, posing a major challenge to achieving favorable long-term outcomes in patients with EGFR-mutant NSCLC (9).

**状态：** 待人工核验；实验字段未提取。

**定位：** Introduction / body-p3

**候选证据原句（非最终科学结论）：**

> Among EGFR-independent resistance mechanisms, MET amplification is the most prevalent event following third-generation EGFR-TKI treatment, occurring in over 15% of patients receiving first-line osimertinib (10).
> Notably, the sequential emergence of three distinct bypass resistance mechanisms (MET amplification, BRAF V600E mutation, and RET fusion) in a single patient during acquired resistance to third-generation EGFR-TKIs has not been previously documented.

**状态：** 待人工核验；实验字段未提取。

### 4. Long-term Disease Control After Probable Endobronchial Small-cell Transformation During Osimertinib Therapy for &lt;i&gt;EGFR&lt;/i&gt;-mutant Lung Adenocarcinoma.

来源：In vivo (Athens, Greece)；2026；DOI 10.21873/invivo.14531；PMID 42957218。

https://pmc.ncbi.nlm.nih.gov/articles/PMC13724012/

**定位：** Introduction / body-p0

**候选证据原句（非最终科学结论）：**

> Osimertinib, a third-generation EGFR-tyrosine kinase inhibitor (TKI), is a standard first-line treatment for EGFR-mutant advanced non-small-cell lung cancer (NSCLC) that provides prolonged progression-free survival and overall survival (1, 2). However, acquired resistance is inevitable. Histologic transformation to small-cell lung cancer (SCLC) is one of the most clinically challenging resistance mechanisms and carries a poor prognosis (3). Effective post-transformation treatment strategies remain to be defined.

**状态：** 待人工核验；实验字段未提取。

**定位：** Conclusion / body-p18

**候选证据原句（非最终科学结论）：**

> Endobronchial SCLC arising during osimertinib therapy is a rare but critical presentation of acquired resistance. Multimodal therapy comprising rigid bronchoscopic resection, temporary airway stenting, sequential chemoradiotherapy, and the resumption of osimertinib resulted in durable disease control for over four years. Even in this setting, patients with locoregional disease may benefit from multimodal therapy, which offers the potential for long-term disease control. This case underscores the clinical importance of early detection and prompt intervention when disease progression occurs during EGFR-TKI therapy.

**状态：** 待人工核验；实验字段未提取。

### 5. First-Line Lorlatinib in Striatin-Anaplastic Lymphoma Kinase-Positive Lung Adenocarcinoma: A Case Report and Literature Review.

来源：Respirology case reports；2026；DOI 10.1002/rcr2.70750；PMID 42698585。

https://pmc.ncbi.nlm.nih.gov/articles/PMC13541762/

**定位：** Discussion / body-p16

**候选证据原句（非最终科学结论）：**

> Emerging evidence further suggests that STRN–ALK and other non‐EML4 ALK fusion variants may be enriched in the setting of secondary ALK rearrangements. Although EGFR and ALK alterations are generally considered mutually exclusive [33], concomitant alterations have been reported [34] and secondary acquisition of ALK rearrangements during EGFR‐TKI therapy has been documented in a small subset of EGFR‐mutant NSCLC [13, 18, 20, 35]. In these cases, non‐EML4 fusion partners accounted for approximately one‐third of ALK rearrangements [35], a substantially higher proportion than that observed in de novo ALK‐positive NSCLC, in which EML4–ALK predominates [5]. These findings suggest that secondary ALK fusions, including STRN–ALK, may arise through distinct biological mechanisms compared with primary ALK rearrangements, potentially contributing to differences in therapeutic sensitivity.

**状态：** 待人工核验；实验字段未提取。

### 6. Early disease control with a biochemical response to aumolertinib after postoperative recurrence of EGFR-Mutant stage IIIA lung adenocarcinoma after icotinib, with EGFR T790M detected at recurrence: a Case Report

来源：Frontiers in pharmacology；None；DOI None；PMID None。

https://pmc.ncbi.nlm.nih.gov/articles/PMC13668514/

**定位：** Introduction / body-p0

**候选证据原句（非最终科学结论）：**

> However, most patients develop acquired resistance to first-generation (icotinib, erlotinib, or gefitinib) or second-generation (afatinib/dacomitinib) EGFR-TKIs and experience disease progression within 9–14 months of treatment initiation.
> These T790M resistance mutations are specifically targeted by the third-generation EGFR-TKIs, which irreversibly bind to EGFR and prolong tumor control in patients with NSCLC (Riely et al., 2024).

**状态：** 待人工核验；实验字段未提取。

**定位：** Introduction / body-p1

**候选证据原句（非最终科学结论）：**

> Aumolertinib (formerly almonertinib; HS-10296), a new third-generation EGFR-TKI, has demonstrated potent anti-cancer activity in phase 1/2 trials involving patients with advanced and metastatic NSCLC carrying sensitive EGFR or acquired T790M mutations (Lu et al., 2022; Yang et al., 2020).

**状态：** 待人工核验；实验字段未提取。

### 7. Treatment-Emergent Isolated EGFR C797S Mutation Following First-Line Osimertinib-Based Combination Therapy: A Case Report and Literature Review.

来源：Respirology case reports；2026；DOI 10.1002/rcr2.70673；PMID 42466433。

https://pmc.ncbi.nlm.nih.gov/articles/PMC13373311/

**定位：** Introduction / body-p1

**候选证据原句（非最终科学结论）：**

> Mechanisms of resistance are broadly categorized into EGFR‐dependent (on‐target) and EGFR‐independent (off‐target) alterations.
> Among the on‐target resistance mechanisms, the EGFR C797S point mutation in exon 20 is the most frequently identified alteration.

**状态：** 待人工核验；实验字段未提取。

**定位：** Introduction / body-p2

**候选证据原句（非最终科学结论）：**

> Because C797S‐only tumours lack T790M, they are not resistant to reversible 1G EGFR TKIs, which do not form the covalent bond at C797 that osimertinib exploits [10].

**状态：** 待人工核验；实验字段未提取。

### 8. Editorial: EGFR-targeted therapy in lung cancer: unraveling molecular regulation, overcoming resistance, and advancing precision clinical practice.

来源：Frontiers in molecular biosciences；2026；DOI 10.3389/fmolb.2026.1936450；PMID 42639209。

https://pmc.ncbi.nlm.nih.gov/articles/PMC13501033/

**定位：**  / body-p0

**候选证据原句（非最终科学结论）：**

> Although EGFR-TKIs can effectively suppress tumor growth and significantly improve patient outcomes, acquired resistance inevitably develops, resulting in disease progression through diverse molecular mechanisms, including secondary EGFR alterations and co-occurring mutations such as TP53.
> The aim of this Research Topic was to highlight recent advances in overcoming EGFR-TKI resistance, including novel therapeutic strategies, emerging resistance mechanisms, predictive biomarkers, and personalized treatment approaches, while providing an overview of current progress and future directions in the field.

**状态：** 待人工核验；实验字段未提取。

**定位：**  / body-p1

**候选证据原句（非最终科学结论）：**

> EGFR-TKIs remain the standard first-line treatment for patients with EGFR-mutant NSCLC. However, despite their remarkable clinical efficacy, most patients eventually develop disease progression or metastasis due to acquired resistance. Therefore, identifying effective treatment strategies after TKI resistance remains a major clinical challenge.

**状态：** 待人工核验；实验字段未提取。

### 9. Race-Associated EGFR and KRAS Mutation Profiles in Lung Adenocarcinoma.

来源：Genes；2026；DOI 10.3390/genes17080960；PMID 42650153。

https://pmc.ncbi.nlm.nih.gov/articles/PMC13512713/

**定位：** 1. Introduction / body-p1

**候选证据原句（非最终科学结论）：**

> Activating EGFR mutations confer sensitivity to tyrosine kinase inhibitors (TKIs), making them highly actionable targets in the management of NSCLC [3].
> KRAS mutations are strongly associated with smoking-related carcinogenesis, generally confer resistance to EGFR-targeted therapies, and are more prevalent in non-EGFR-driven tumors [4].

**状态：** 待人工核验；实验字段未提取。

**定位：** 4. Discussion / body-p26

**候选证据原句（非最终科学结论）：**

> Activating EGFR mutations drive RTK signaling and confer sensitivity to tyrosine kinase inhibitors, making them among the most clinically actionable genomic alterations in NSCLC [3].
> In contrast, KRAS-driven tumors are more strongly linked to tobacco-associated mutagenesis and downstream activation of RAF–MEK–ERK signaling pathways, often demonstrating relative resistance to EGFR-directed therapies [4].

**状态：** 待人工核验；实验字段未提取。

### 10. Acquired &lt;i&gt;EML4-ALK&lt;/i&gt; fusion and &lt;i&gt;BRAF&lt;/i&gt; V600G dual bypass activation following osimertinib resistance in lung adenocarcinoma and successful treatment with lorlatinib: a case report.

来源：Frontiers in oncology；2026；DOI 10.3389/fonc.2026.1919298；PMID 42656778。

https://pmc.ncbi.nlm.nih.gov/articles/PMC13508028/

**定位：** Introduction / body-p0

**候选证据原句（非最终科学结论）：**

> The mechanisms driving resistance to osimertinib are highly complex and heterogeneous, including on-target secondary mutations (e.g., EGFR C797S), activation of bypass signaling pathways (e.g., MET or HER2 amplification), and histologic transformation (3–5).
> Intriguingly, anaplastic lymphoma kinase (ALK) fusions—canonical oncogenic drivers traditionally considered mutually exclusive with EGFR alterations—have been sporadically identified as a rare bypass resistance mechanism following EGFR-TKI therapy (6–8).

**状态：** 待人工核验；实验字段未提取。

**定位：** Introduction / body-p1

**候选证据原句（非最终科学结论）：**

> Herein, we describe the case of a patient with advanced lung adenocarcinoma, initially positive for an EGFR exon 19 deletion, a TP53 mutation, and EGFR amplification, who developed acquired resistance to first-line osimertinib after five years of treatment.
> To the best of our knowledge, this is the first reported instance of an EGFR-mutant NSCLC undergoing an ALK rearrangement coupled with a BRAF V600G mutation as an osimertinib resistance mechanism.

**状态：** 待人工核验；实验字段未提取。

### 11. Glecirasib treatment in KRAS G12C-positive non-small cell lung cancer with leptomeningeal metastasis

来源：Frontiers in oncology；None；DOI None；PMID None。

https://pmc.ncbi.nlm.nih.gov/articles/PMC13642809/

**定位：** Results / Serial CSF ctDNA monitoring in an acquired KRAS G12C case / body-p16

**候选证据原句（非最终科学结论）：**

> At LM progression in December 2025, EGFR exon 19 deletion increased to 18.64%, and KRAS G12C newly emerged at 10.81%, supporting the emergence of KRAS G12C as an acquired resistance alteration in CSF.

**状态：** 待人工核验；实验字段未提取。

**定位：** Discussion / body-p25

**候选证据原句（非最终科学结论）：**

> Serial CSF ctDNA was available in two patients and provided complementary information alongside conventional LM assessment. In the patient with acquired KRAS G12C, the alteration was identified in CSF after LM progression during EGFR-TKI treatment, supporting the rationale for glecirasib treatment. The subsequent decrease in KRAS G12C VAF was temporally concordant with symptomatic and imaging improvement. At later LM progression, KRAS G12C VAF increased, KRAS G12D emerged, and CDK4/MDM2 amplification increased. In this single patient, the pattern is compatible with, but does not establish, an acquired resistance mechanism. Previous studies have indicated that secondary KRAS variations and RAS-MAPK signaling reactivation may occur during the resistance development to KRAS G12C inhibitors (18–21). Additionally, copy number variations and bypass signaling may also play a role (21). In the patient with primary KRAS G12C, KRAS G12C and TP53 G244fs VAFs initially decreased and then increased at the final CSF assessment. No clinical, MRI, or cytological evidence of LM progression was present at that time. This molecular-clinical discordance should not be interpreted as evidence that a VAF rise predicts progression. Rather, it is an interesting exploratory observation that requires validation in larger, prospectively sampled studies. Existing studies advocate for the use of CSF ctDNA as an adjunct marker for assessing disease activity and prognosis (22, 23), yet they do not establish that isolated molecular elevation should warrant treatment discontinuation. Consequently, changes in CSF ctDNA must be interpreted alongside neurological examinations, CSF cytology, and CNS imaging (24).

**状态：** 待人工核验；实验字段未提取。

### 12. Ribonucleotide Reductase Inhibition Triggers Ferroptosis in Genetically Defined Subsets of Non-Small Cell Lung Cancer.

来源：Cancer research communications；2026；DOI 10.1158/2767-9764.crc-25-0829；PMID 42664521。

https://pmc.ncbi.nlm.nih.gov/articles/PMC13564884/

**定位：** Introduction / body-p0

**候选证据原句（非最终科学结论）：**

> Non–small cell lung cancer (NSCLC) is a leading cause of cancer-related mortality worldwide (1). It represents significant challenges in modern oncology due to its high incidence rate, poor prognosis, and dismal survival rates associated with advanced-stage disease (2). Lung adenocarcinoma, the most common NSCLC subtype, is mainly driven by genetic alterations that can be used to predict patient prognosis and treatment strategies. The treatment landscape for advanced lung adenocarcinoma has rapidly evolved with the discovery of oncogenic drivers such as KRAS, EGFR, ALK, METex, ROS1, RET+, and others, enabling effective targeted therapies (3, 4). Despite impressive advances in recent years, metastatic aggressive lung adenocarcinoma remains a devastating disease, and treatment success is limited by the emergence of resistance (5).

**状态：** 待人工核验；实验字段未提取。

**定位：** Discussion / body-p58

**候选证据原句（非最终科学结论）：**

> Notably, our study demonstrates the efficacy of RNR inhibition across major oncogene-driven lung adenocarcinoma models (KRAS, EGFR, ALK, METex14, ROS, and RET mutants), indicating a potentially broad vulnerability of the RNR pathway in this setting. Additionally, our study provides compelling real-world data and in vitro evidence that support RNR inhibition as a feasible therapeutic strategy. Although clinical trials investigating RNR inhibitors have included patients with pretreated NSCLC with oncogene-driven tumors, no specific data are available about the efficacy of RNR inhibition in this molecular subset. Given the potential vulnerability of these oncogene-addicted tumors to RNR targeting, combining RNR inhibitors with standard or targeted therapies represents a promising strategy that could be explored in future clinical trial designs. However, we emphasize the need for preclinical studies to confirm the efficacy of our approach and safety features first. Although our data suggest a link between RRM1/2 activity and ferroptosis sensitivity, the mechanistic basis of this relationship was not delineated in this study. Future work will be required to define the specific pathways through which the RNR complex influences ferroptotic regulation in lung adenocarcinoma. Moreover, the observation of alternate forms of cell death should be evaluated to determine the temporal relationship between RNR inhibition and ferroptosis. Although RNR has been linked to maintaining mitochondrial DNA copy number and mitochondrial permeability in different cancer types (38–40), the effect of RNR inhibition on mitochondrial function of our NSCLC preclinical models needs further investigation and clinical profiling. To further the translational potential of our findings, studies are required to assess the therapeutic impact of RNR inhibitors in lung adenocarcinoma mouse models and potential combination strategies that target oxidative stress pathways to enhance treatment efficacy in oncogene-driven settings.

**状态：** 待人工核验；实验字段未提取。

### 13. Acquired BRAF-AGK Fusion Following Osimertinib Plus Savolitinib in EGFR-Mutated MET-Amplified Non-Small-Cell Lung Cancer: Durable Response to Gefitinib and Trametinib in a Case Report.

来源：OncoTargets and therapy；2026；DOI 10.2147/ott.s605699；PMID 42267361。

https://pmc.ncbi.nlm.nih.gov/articles/PMC13243355/

**定位：** Introduction / body-p0

**候选证据原句（非最终科学结论）：**

> Treatment options and outcomes have rapidly evolved for patients with advanced non-small-cell lung cancer (NSCLC) with epidermal growth factor receptor (EGFR)-sensitizing mutations in recent years.1 First-line treatment with osimertinib, a third-generation oral irreversible EGFR tyrosine kinase inhibitor (TKI) that selectively inhibits both EGFR-TKI-sensitizing and EGFR Thr790Met resistance mutations was found to be associated with longer progression-free survival and overall survival compared with treatment with first-generation EGFR-TKIs in this population, subsequently emerging as a standard of care.2

**状态：** 待人工核验；实验字段未提取。

**定位：** Introduction / body-p1

**候选证据原句（非最终科学结论）：**

> Resistance to oncogene-targeted therapy in EGFR-mutated NSCLC is increasingly recognized as a temporally dynamic process: distinct resistance mechanisms can emerge sequentially under successive lines of therapeutic pressure, with one bypass alteration giving rise to another over time.1,3,4 Upon assessing acquired resistance to osimertinib, up to 25% of the patients had MET amplification, and approximately 2.3% harbored a BRAF rearrangement.5 Other reported resistance mechanisms include HER2 (ERBB2) amplification, KRAS or PIK3CA mutations, oncogenic fusions involving RET, ALK or NTRK, and small-cell histologic transformation.5 In an early-phase trial, the combination of osimertinib and savolitinib (a potent MET inhibitor) demonstrated promising anti-tumor effects in patients with EGFR-mutated, MET-amplified NSCLC following osimertinib progression.6 The confirmatory SAVANNAH trial (NCT03778229) demonstrated the efficacy of MET inhibition in patients harboring MET amplification-mediated resistance.7 Moreover, BRAF rearrangement was shown to be inhibited by the combination of EGFR-TKI and MEK inhibitors.8,9

**状态：** 待人工核验；实验字段未提取。

### 14. Molecular tumor board-guided osimertinib therapy in EGFR L858R/Q701L-mutant lung adenocarcinoma supported by functional validation.

来源：The oncologist；2026；DOI 10.1093/oncolo/oyag242；PMID 42391607。

https://pmc.ncbi.nlm.nih.gov/articles/PMC13451091/

**定位：**  / body-p0

**候选证据原句（非最终科学结论）：**

> The rare EGFR L858R/Q701L compound alteration created molecular uncertainty because EGFR Q701L is a variant, classified as variant of uncertain significance and had previously been observed after osimertinib exposure in an EGFR L858R-mutant NSCLC case, raising the hypothesis that L858R/Q701L may represent a potentially resistance-associated compound EGFR alteration; however, functional evidence had been lacking.

**状态：** 待人工核验；实验字段未提取。

**定位：**  / body-p1

**候选证据原句（非最终科学结论）：**

> Functional in vitro testing demonstrated preserved sensitivity of the L858R/Q701L co-mutated receptor to first-, second-, and third-generation EGFR tyrosine kinase inhibitors, including osimertinib, resolving therapeutic uncertainty in the context of very limited clinical data.

**状态：** 待人工核验；实验字段未提取。

### 15. Emergence of EGFR C797S as a resistance mechanism to CLN081 in EGFR exon 20-mutant NSCLC: case report.

来源：Frontiers in oncology；2026；DOI 10.3389/fonc.2026.1812440；PMID 42625609。

https://pmc.ncbi.nlm.nih.gov/articles/PMC13489930/

**定位：** Introduction / body-p0

**候选证据原句（非最终科学结论）：**

> Sensitivity to EGFR tyrosine kinase inhibitors (TKIs) varies substantially by mutation subtype.
> While common mutations in exon 19 and exon 21 confer marked sensitivity to EGFR TKIs, uncommon mutations, including exon 20 insertions, are associated with intrinsic resistance to first-, second-, and third-generation EGFR inhibitors.

**状态：** 待人工核验；实验字段未提取。

**定位：** Introduction / body-p2

**候选证据原句（非最终科学结论）：**

> Acquired resistance mechanisms to EGFR-targeted therapies include secondary EGFR mutations such as T790M and C797S that abrogates covalent TKI binding, as well as bypass alterations including MET amplification.
> Phase I/II data from the REZILIENT trial program have demonstrated confirmed objective response rates of 35–41% with CLN081 in previously treated patients with EGFR exon 20 insertion NSCLC (12); however, resistance mechanisms emerging during CLN081 therapy remain poorly characterized in clinical practice, and systematic characterization of acquired resistance in this population has not been reported.

**状态：** 待人工核验；实验字段未提取。

### 16. Plasticity in &lt;i&gt;EGFR&lt;/i&gt;-mutant NSCLC: SCLC transformation and subsequent re-emergence: case report.

来源：Frontiers in oncology；2026；DOI 10.3389/fonc.2026.1902531；PMID 42494602。

https://pmc.ncbi.nlm.nih.gov/articles/PMC13391332/

**定位：** Introduction / body-p0

**候选证据原句（非最终科学结论）：**

> Small cell lung cancer (SCLC) transformation represents a rare mechanism of resistance to EGFR-tyrosine kinase inhibitors (TKIs) in EGFR-mutated non-small cell lung cancer (NSCLC), with an incidence of 5-15% (1).

**状态：** 待人工核验；实验字段未提取。

**定位：** Introduction / body-p2

**候选证据原句（非最终科学结论）：**

> We report a unique case of bidirectional lineage plasticity characterized by initial transformation to SCLC followed by a return to an adenocarcinoma phenotype harboring novel and complex EGFR resistance mutations.

**状态：** 待人工核验；实验字段未提取。

### 17. Unlocking the central nervous system sanctuary in EGFR-mutant non-small cell lung cancer: molecular insights and therapeutic signals from amivantamab-lazertinib in leptomeningeal disease

来源：Translational Lung Cancer Research；2026；DOI None；PMID None。

https://pmc.ncbi.nlm.nih.gov/articles/PMC13657878/

**定位：**  / body-p1

**候选证据原句（非最终科学结论）：**

> This was a chemotherapy-free regimen, combining antibody-mediated EGFR/MET targeting with TKI-mediated EGFR inhibition—a rationale designed to address both EGFR-dependent and MET-driven resistance mechanisms while leveraging lazertinib’s CNS penetrance.

**状态：** 待人工核验；实验字段未提取。

**定位：**  / body-p5

**候选证据原句（非最终科学结论）：**

> A major strength of this study lies in its comprehensive molecular analyses. A striking finding is the marked heterogeneity in treatment response across EGFR mutation subtypes, with response rates of 60% for L858R, 35% for exon 19 deletions, 40% for exon 20 insertions, and 0% for uncommon mutations. The higher response rate observed in L858R compared with exon 19 deletions contrasts with the well-established efficacy profile of EGFR-TKIs. Whether this unexpected pattern reflects treatment-specific activity, the unique biology of LMD, or simply the limited sample size remains uncertain. To note, this combination demonstrated an ORR of 52% in uncommon EGFR mutations in the CHRYSALIS-2 study. The substantially higher response rate observed in MET-positive patients (77% vs. 26%) further emphasizes the importance of molecular profiling at progression and aligns with MET amplification as the predominant off-target resistance mechanism to osimertinib (4). Nevertheless, neither EGFR mutation subtype nor MET status was associated with OS, underscoring the continued lack of validated predictive biomarkers for durable clinical benefit.

**状态：** 待人工核验；实验字段未提取。

### 18. Distinct genomic landscape of non-small cell lung cancer in Bangladeshi patients: Implications for precision oncology in a resource-limited setting.

来源：Translational oncology；2026；DOI 10.1016/j.tranon.2026.103051；PMID 42809935。

https://pmc.ncbi.nlm.nih.gov/articles/PMC13653998/

**定位：** Introduction / body-p0

**候选证据原句（非最终科学结论）：**

> Lung cancer remains the leading cause of cancer-related mortality worldwide, accounting for approximately one in five cancer deaths despite continued advances in prevention, diagnosis, and treatment [1,2]. According to the GLOBOCAN 2022 estimates, lung cancer is the third most frequently diagnosed cancer and the second leading cause of cancer-related death in Bangladesh, underscoring its substantial public health burden [2]. Non-small cell lung cancer (NSCLC) constitutes approximately 85% of all lung cancers. It is characterized by considerable histological and molecular heterogeneity that contributes to disease progression, therapeutic response, and clinical outcomes [3,4]. Although improvements in molecular diagnostics and targeted therapies have significantly improved survival in selected patient populations, the overall prognosis of NSCLC remains poor because many patients are diagnosed at advanced stages and exhibit diverse genomic alterations that influence treatment efficacy [[3], [4], [5]]. Over the past few decades, comprehensive genomic studies have transformed the understanding of NSCLC biology by identifying numerous gene mutations and alterations. Activating mutations in genes such as EGFR, KRAS, BRAF, MET, ERBB2, rearrangements, for instance in ALK and ROS1, and alterations in tumor suppressor genes including TP53, have become integral to molecular classification and therapeutic management [[3], [4], [5], [6]]. Among these, EGFR mutations represent one of the most clinically important predictive biomarkers because they are associated with favorable responses to epidermal growth factor receptor tyrosine kinase inhibitors. It is worth mentioning that EGFR mutations occur more frequently in Asian populations compared to Western populations, emphasizing the importance of population-specific genomic studies for optimizing precision medicine strategies [7,8]. Moreover, co-occurring alterations including TP53, KRAS, and other oncogenic pathways have been associated with therapeutic resistance, disease progression, and patient prognosis, which further highlights the complexity of NSCLC genomics [5,6]. Current international guidelines recommend comprehensive molecular profiling of patients with advanced NSCLC to identify actionable genomic alterations and subsequent personalized treatment plan [3,4]. Tissue biopsy is still standard for histopathological analysis and genomic testing; however, adequate tumor tissue is frequently unavailable because of inaccessible tumor location, limited biopsy specimens, poor patient performance status, or insufficient DNA for comprehensive molecular analysis [4,9]. Moreover, tissue biopsies represent only a single snapshot of the tumor and may not adequately capture intratumoral heterogeneity or dynamic genomic evolution during disease progression and treatment [9,10]. Hence, liquid biopsy based on circulating tumor DNA (ctDNA) has emerged as a minimally invasive and clinically valuable alternative for molecular characterization of NSCLC and other cancers. Recent advances in next-generation sequencing (NGS) technologies enable highly sensitive and simultaneous detection of multiple genomic alterations from plasma-derived ctDNA. It provides opportunities for identifying gene mutations, monitoring treatment response, detecting resistance mechanisms, and assessing disease progression [[10], [11], [12]]. Multiple studies have revealed high agreement between tissue- and plasma-based genomic profiling of clinically relevant driver mutations, supporting the increasing integration of ctDNA analysis into routine clinical practice [[10], [11], [12], [13]]. Importantly, liquid biopsy offers particular advantages in resource-limited healthcare settings where repeated tissue sampling is often impractical or impossible. Despite extensive genomic profiling studies in Europe, North America, and East Asia, genomic data from South Asian populations remain comparatively limited, particularly those generated using ctDNA-based NGS approaches [[11], [12], [13], [14]]. Although several studies have described the molecular characteristics of NSCLC in neighboring South Asian countries, comprehensive analyses of the ctDNA mutational landscape in Bangladeshi patients are still scarce. This knowledge gap limits the understanding of population-specific mutation spectra, the identification of clinically actionable genomic alterations, and the implementation of precision oncology strategies tailored to Bangladeshi patients [3,4,11,15,16]. As ethnic background, environmental exposures, smoking patterns, and lifestyle factors can shape the genomic landscape of NSCLC, characterization of the mutational landscape in the Bangladeshi population is essential.

**状态：** 待人工核验；实验字段未提取。

**定位：** Discussion / body-p34

**候选证据原句（非最终科学结论）：**

> Beyond the diagnostic part, ctDNA profiling also offers significant potential for treatment monitoring and detection of resistance mutations. Several studies have demonstrated that serial ctDNA analysis can identify emerging resistance mechanisms during targeted therapy, allowing clinicians to adjust treatment strategies in real time [27,35]. Furthermore, ctDNA analysis may facilitate early detection of minimal residual disease and recurrence following therapy, highlighting its growing importance in precision oncology [18,23]. When we compared our data with those from the TCGA and Asia-NSCLC datasets, our EGFR results align with Asia-NSCLC, and our TP53 results align with the global dataset. Other gene mutation results are consistent across the two datasets, except for ROS1, which showed a different pattern (Table 3) [[32], [33], [34]]. Despite these promising findings, our study has some limitations that should be acknowledged. First, the study's sample size was relatively modest and drawn from a single population, which may limit the generalizability of the results. Second, clinical outcomes such as treatment response and survival status were not evaluated in our study, preventing the correlation of genomic alterations with patient prognosis. Third, we did not take environmental or lifestyle factors into account when analyzing sex-specific mutation patterns. Finally, we did not perform tumor tissue sequencing, which prevented assessment of concordance between ctDNA and tissue-derived mutations.

**状态：** 待人工核验；实验字段未提取。

### 19. Complete response in disseminated &lt;i&gt;EGFR&lt;/i&gt;-mutated lung adenocarcinoma through chemosensitivity-guided chemotherapy, osimertinib, and stereotactic ablative body radiotherapy: a case report.

来源：Translational lung cancer research；2026；DOI 10.21037/tlcr-2026-1-0020；PMID 42433231。

https://pmc.ncbi.nlm.nih.gov/articles/PMC13351874/

**定位：** Key findings / body-p0

**候选证据原句（非最终科学结论）：**

> • A 75-year-old patient with disseminated epidermal growth factor receptor (EGFR) exon 19-mutated lung adenocarcinoma achieved complete remission following personalized treatment combining chemosensitivity-guided chemotherapy, osimertinib, and consolidative stereotactic ablative body radiotherapy (SABR).

**状态：** 待人工核验；实验字段未提取。

**定位：** Key findings / body-p1

**候选证据原句（非最终科学结论）：**

> • Ex vivo chemosensitivity testing identified oxaliplatin and pemetrexed as the most effective combination of cytotoxic agents, despite oxaliplatin not being part of standard first-line guideline recommendations for EGFR-mutated non-small cell lung cancer (NSCLC).

**状态：** 待人工核验；实验字段未提取。

### 20. Retrospective real-world associations between EGFR alterations and furmonertinib outcomes in advanced non-small cell lung cancer

来源：Translational Lung Cancer Research；2026；DOI None；PMID None。

https://pmc.ncbi.nlm.nih.gov/articles/PMC13657901/

**定位：** What is known and what is new?  / body-p1

**候选证据原句（非最终科学结论）：**

> • Third-generation EGFR-tyrosine kinase inhibitors (TKIs) such as furmonertinib are effective in EGFR-mutant NSCLC, and that TP53 co-mutations are generally associated with poorer outcomes, while ex19del and L858R mutations show differential sensitivity to EGFR-TKI therapy.

**状态：** 待人工核验；实验字段未提取。

**定位：** Introduction / body-p6

**候选证据原句（非最终科学结论）：**

> Critically, these distinct mutation subtypes differentially affect the spatial conformation of the EGFR kinase domain, conferring marked variability in sensitivity to different generations of EGFR-TKIs.

**状态：** 待人工核验；实验字段未提取。

