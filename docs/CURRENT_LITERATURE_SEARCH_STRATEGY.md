# 当前文献检索策略与优化路线

更新：2026-11-25。适用目标：为疾病驱动的蛋白及非编码RNA靶点发现建立可追溯的文献发现库，再筛选为实验级证据。本文件整理实际执行方式；不是已完成系统综述的声明。

## 1. 总体流程

研究问题与疾病背景 → 疾病词×证据词多路检索 → WoS/Europe PMC互补 → 保存原始记录 → 标识去重与撤稿筛查 → 分疾病/分研究类型初筛 → 抽样评价与关键词修订 → 全文实验级证据提取 → 候选靶点评估。

目前主要完成到发现、元数据处理与抽样准备。全文证据提取仅有早期EGFR小规模试验，尚未覆盖新采集库；相关性人工审核、科学审核和最终靶点排序没有随采集自动完成。

## 2. 数据源及分工

|来源|实际使用方式|用途|边界|
|---|---|---|---|
|Web of Science Core Collection|清华机构浏览器入口，网站自带Plain Text / Full Record and Cited References导出|关键种子、前向引用、后向参考文献、分癌种及期刊检索|需浏览器执行；没有无人值守worker；参考文献字段多为尚未解析的书目|
|Europe PMC|公开REST API，resultType=core，cursorMark分页|批量标题/摘要检索、出版类型与期刊元数据、补齐WoS覆盖|可包含预印本；网络失败较多；TITLE_ABS与WoS TS不等价|
|PMC开放全文|早期EGFR XML与段落定位试验|后续原句、图表、方法证据定位|本轮多癌种采集未批量抓全文|

PubMed标识及链接来自上述返回记录，不应表述为本轮另行完成了独立PubMed系统检索。其他数据库不是当前这轮文献检索的新增数据源。

## 3. 疾病范围与背景约束

从肺腺癌出发，扩展到泛癌、乳腺癌、结直肠癌、肝癌、胰腺癌、卵巢癌、前列腺癌、黑色素瘤、胶质瘤、血液肿瘤、胃食管癌，以及补充的肾癌/膀胱癌、头颈癌/宫颈癌分组。

分组不等于完成病理亚型归一化。血液肿瘤包含多个病种；肾癌/膀胱癌等暂时合并检索，证据评估必须再拆。基因分型、治疗线数、耐药状态、模型物种需要在全文阶段记录。

已发现的误检：MALAT1全名含lung adenocarcinoma，会带入其他癌种；pancreatic、ovarian等宽词也可带入非肿瘤研究。因此按实际实验疾病背景判定，而非只看命中词。

## 4. 关键词分层

|检索层|已使用词示例|用途及限制|
|---|---|---|
|疾病|lung adenocarcinoma、breast cancer、hepatocellular carcinoma等|多同义词OR；与证据词AND|
|早期基线|therapeutic target、CRISPR screen、synthetic lethality、noncoding RNA|较窄，作为历史对照保留，不当作完整覆盖|
|功能扩展|dependency、essentiality、loss of function、gain of function、rescue、drug resistance、genome-wide screen、driver mutation|增加功能线索；不保证返回文章做了原始实验|
|RNA类型|lncRNA、microRNA、circRNA、noncoding RNA、non-coding RNA、small nucleolar RNA、tRNA-derived|避免仅覆盖miRNA；不同批次词表范围不同|
|RNA名称|MALAT1、NEAT1、HOTAIR、PVT1、XIST、H19、TUG1、NORAD、MEG3、miR-21、miR-34、miR-155|补类型词漏检；名称可有同名歧义，当前并非完整RNA实体词典|
|干预|antisense oligonucleotide、RNA interference、CRISPRi、CRISPRa、antagomir、gapmer|补RNA干预文献；RNA药物不必然靶向ncRNA|
|早期肺腺癌主题|遗传驱动、耐药、扰动、单细胞/空间、免疫、RNA、临床、安全性|这些主题尚未完整扩展到每个癌种|
|期刊专项|Nature、Science、Cell、Nature Communications、Cancer Cell、Molecular Cell、Science Advances、Nature Cancer、Nature Genetics、Cell Reports|补重要来源，不能替代全期刊检索或作为证据质量评分|

使用多条互补查询，不将全部词强制AND在一条检索式中。保留宽检索组，另设实验优先组，降低过度约束导致的漏检。

## 5. 可复用的检索式

### Europe PMC：疾病×功能

```text
(TITLE_ABS:"breast cancer" OR TITLE_ABS:"mammary carcinoma")
AND (TITLE_ABS:"dependency" OR TITLE_ABS:"essentiality"
     OR TITLE_ABS:"loss of function" OR TITLE_ABS:"rescue"
     OR TITLE_ABS:"drug resistance" OR TITLE_ABS:"genome-wide screen")
AND FIRST_PDATE:[2000-01-01 TO 2026-11-25]
```

### Europe PMC：指定期刊×癌症×RNA

```text
JOURNAL:"Cell"
AND (TITLE_ABS:"cancer" OR TITLE_ABS:"carcinoma"
     OR TITLE_ABS:"tumor" OR TITLE_ABS:"tumour")
AND (TITLE_ABS:"lncRNA" OR TITLE_ABS:"microRNA"
     OR TITLE_ABS:"circRNA" OR TITLE_ABS:"non-coding RNA")
AND FIRST_PDATE:[2000-01-01 TO 2026-11-25]
```

### WoS：补缺失癌种

```text
TS=("renal cell carcinoma" OR "bladder cancer")
AND TS=(dependency OR essentiality OR "synthetic lethality"
        OR CRISPR OR antisense OR lncRNA)
AND DT=(Article)
NOT TI=(retract*)
```

这些是可读示例，精确执行式以每批queries.json、manifest或queue中的记录为准。早期EGFR批次时间范围从2004年起；近期专项为2023–2026年。截止年和日期上限不完全等价，early access及未来标年需复核。

## 6. 引文网络策略

已使用TCGA肺腺癌、Defining a Cancer Dependency Map、Prioritization of cancer therapeutic targets using CRISPR-Cas9 screens、泛癌T细胞单细胞图谱等种子。

- 后向：追溯原始驱动、机制与早期干预研究。
- 前向：寻找复现、扩展、临床转化、反对结果和新方法。
- 引文边保存source→target及cites类型，不自动赋予supports关系。
- 同名更正、预印本/正式版本、复用TCGA或DepMap的数据分析不能当作独立验证。

当前没有完成无限递归引文扩展、自动共被引/书目耦合评分或引用语境判断。页面显示被引数与可检索引用列表条数曾不一致，分别保留，不合并计算。

## 7. 分页、排序与来源切换

实际采样预算：早期WoS分支通常前50条；肾癌/膀胱癌后来导出1–200条；近期WoS专项实际20条。API多癌种每式最多2页×100条；期刊RNA专项最多3页×100条。它们是本轮执行预算，不是科学停止标准。

排序：WoS癌种/期刊发现多按被引量；引文续检按日期降序；API使用默认排序，早期部分批次加入被引排序。不同排序不可混为同一抽样设计。

互补规则：API保存成功页→连续两轮失败先切WoS→WoS补主题/引文并保存实际检索式→合并去重→再补API缺页/标识。查询是互补而非严格等价；不能以WoS宽查询完成为由将原API任务标完成。

当前已有逐查询检查点与queue.json。队列保存next_provider、next_action、失败和补检状态；没有常驻轮询进程或定时任务。

## 8. 纳入、排除及审核分层

1. 明确撤稿论文和撤稿通知排除；疑似撤稿暂停纳入。标题、出版类型、返回的撤稿状态用于自动筛查，尚未全面核对关联通知/出版商状态。
2. unknown不代表已通过撤稿检查；新采集保存在发现/待筛选库，不自动进入有效证据库。
3. 普通更正不等于撤稿。更正记录单列，并回查其对应论文。
4. 综述用于背景及种子发现；预印本单列；会议摘要/社论不能自动当完整原始证据。关注声明暂停并核查。
5. ncRNA表达关联、生物标志物、公共数据再分析、直接扰动和治疗干预分别判定；预测不升级为因果证据。
6. miRNA需区分成熟体/前体及5p/3p；lncRNA需核查RNA产物与位点/转录效应；circRNA需核查BSJ特异性与宿主线性转录本。这些是后续证据提取要求，当前检索未自动验证。

## 9. 去重与追溯

当前主要按规范化DOI去重；缺失时用PMID或来源ID。保存WoS/Europe PMC双来源记录、检索分组、原始响应、页码、时间和SHA256。

局限：DOI缺失可能造成跨来源重复，跨版本与队列独立性尚未全面消歧。期刊缩写、更名和ISSN归并不完整。参考文献中的未解析书目节点不计作已阅读文献。

## 10. 检索评价

|指标|当前用途|不能解释为|
|---|---|---|
|新增量/新增率|相较已有集合带来多少去重线索|相关性准确率|
|跨来源重叠|WoS与API互补程度|来源一致即可证明结论正确|
|摘要、DOI、期刊覆盖|元数据完整性|实验质量|
|分页完成/失败率|采集可靠性|零召回或主题无证据|
|分层随机样本相关性|待审核表按疾病/检索式抽样|未经标注即可输出precision|
|独立已知文献集命中|建议后续建设|已知总体recall|
|候选稳定性、反证覆盖|建议后续证据阶段评价|目前已经完成的排名验证|

已生成75行多癌种抽样表、64行期刊RNA抽样表，均未完成用户/专家审核。助理曾便利抽读10篇摘要，发现预印本、公共数据复用和预测混入；该样本不具代表性，不报告总体准确率。

完整且等预算样本才描述检索差异；基线失败时新增对照记null。无独立完整金标准不报告总体召回率。

优化规则：疾病误匹配→补实际病理背景；纯表达过多→另建扰动/救援/体内优先组；预印本/综述过多→分层；RNA漏检→扩具体名称/干预；接口失败→切来源。保留旧版本，避免只留下优化后结果。

## 11. 当前数据快照及口径

|阶段|去重发现线索|口径|
|---|---:|---|
|WoS多癌种第一轮|728|747原始记录去重后的发现集|
|API扩展及续检|2467|独立API集合，不能直接与WoS数量相加|
|WoS补肾癌/膀胱癌后合并|3384|双来源去重；非有效证据篇数|
|指定期刊RNA补检后|3624|新增240，最新单独合并快照|

“997篇ncRNA相关、660篇标题命中”及原期刊分布基于3384篇旧快照，尚未基于3624篇全面重算，不可当作最新全集统计。本轮267篇期刊RNA线索包含名称词命中，仍需核对实际ncRNA主体性。

## 12. 停止与继续条件

不以固定文献数宣布足够。建议后续按疾病×证据类型覆盖、不同检索路线连续有效新增率、候选稳定性和反证/安全性核查综合决定。此前提出“连续三轮有效新增率低于5%”仅是待验证的检查触发值，未实现为自动停止逻辑，也不证明饱和。网络失败不计饱和轮次。

优先下一步：补失败查询、补期刊元数据和RNA实体词典；完成跨检索式随机抽样相关性审核；据错漏类型改词；选定癌种把原始研究拆到实验级证据，再评估候选是否稳定。

## 13. 文件入口

- [互补队列与规则](complementary_retrieval/REPORT.md)
- [39项队列](complementary_retrieval/queue.json)
- [最新合并发现集](complementary_retrieval/documents_with_journal_expansion.json)
- [检索评价协议](retrieval_optimization/EVALUATION_PROTOCOL.md)
- [多癌种WoS报告](pancancer_wos/REPORT.md)
- [API第一轮评价](retrieval_optimization/20261125T065228Z/REPORT.md)
- [API续检覆盖](retrieval_optimization/20261125T065228Z/retry/COVERAGE.md)
- [期刊RNA补检](ncrna_journal_expansion/20261125T094907Z/REPORT.md)
- [统一证据规范](UNIFIED_EVIDENCE_SPEC.md)

实现脚本：scripts/iterative_literature.py、retry_literature.py、complementary_retrieval.py、expand_ncrna_journals.py；WoS浏览器导出仍由会话执行，不是脚本自动调度。
