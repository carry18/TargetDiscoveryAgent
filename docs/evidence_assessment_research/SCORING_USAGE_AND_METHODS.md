# 文献评分如何使用：全链路方法调研与项目规则

调研日期：2026-12-02。与2026-12-02-report.md合读。本文件为面向当前靶点发现项目的方法地图，不声称穷尽所有领域；公开官方文档和原始方法论文优先。原始卡片尚未科学审核。

## 评分的决策用途

评分需要绑定决策对象与用途：

|对象|回答的问题|实际用途|不应推导|
|检索记录|与问题有多相关|安排阅读顺序、补检|低分即无关或无效|
|AI抽取字段|是否忠实于来源|人工复核优先级|模型自信等于科学质量|
|具体实验结果|偏倚风险、对照、重复是否可靠|决定结论应给多少信任|整篇论文一个分套给所有实验|
|具体治疗命题|证据是否直接支持该方向和终点|支持/反对/不确定分类|支持机制即支持疗效|
|同一命题的证据集合|跨研究是否一致、直接、精确|确定后续验证需求|论文数等于独立研究数|
|靶点开发方案|可干预、可递送、安全吗|研发优先级|关联强即适合开发|

实际输出建议为“证据画像＋推荐下一步”，而不是一个成功概率。一个体外机制证据可质量很高、对临床效果却高度间接；一个研究报告写得完整，也可能存在严重偏倚。

示例：BANCR敲低降低迁移，但不影响活力。输出应为“支持该模型中迁移作用；抗增殖证据不足；体内和临床未确立；优先补独立工具、救援及体内转移验证”。不能把多个终点揉成“BANCR高分”。

## 完整方法地图

|环节|主要参考|可采用的规则|边界|
|检索与覆盖报告|PRISMA 2020|记录检索式、日期、筛选、排除与缺失|PRISMA是报告规范，不能作为实验质量评分|
|基因疾病关联|Open Targets / DISGENET|标准实体、来源组成、来源专属评分|用于关联线索与排序|
|单基因因果有效性|ClinGen|遗传/实验/反证及专家理由|不照搬到肿瘤药效|
|癌症分子事件解释|CIViC|类型、层级、意义、支持方向、质量分离|不自动赋予治疗有效性|
|随机临床研究|RoB 2|按具体结果评估偏倚域|不用于一般细胞实验|
|非随机干预研究|ROBINS-I|按研究问题评估混杂等偏倚|不与单纯表达关联混用|
|动物实验|SYRCLE＋ARRIVE|偏倚风险和报告充分性分别记录|未报告盲法≠确认没有盲法|
|体外/化学干预|Chemical Probes Portal|靶点结合、选择性、有效浓度、正交与阴性工具|没有可通用照搬的统一细胞实验百分制|
|人类遗传|Open Targets Gentropy|精细定位、共定位、L2G及组织背景|L2G模型分数不等于治疗成功率|
|跨研究证据确定性|GRADE|偏倚、不一致、间接、不精确、发表偏倚|正式GRADE按结局评估证据体，不按单篇论文|
|跨物种/毒理整合|OHAT|先分证据流评价，再透明整合|毒理危害结论不能直接转药效|
|效应综合|Cochrane Handbook|可比结果才合并；保留效应与精度|不能按显著/不显著投票|
|可开发性与安全|Open Targets|关联、安全、可成药和实验条件分别展示|高关联分不能抵消重大安全风险|

## 实验质量如何落地

使用域级判断low/some_concerns/high/unknown/not_applicable，并为每域保存原文和理由。项目自定义域不是经过验证的通用量表，暂不加权成百分制。

通用域：实体身份、模型身份、实验单位、对照、随机化/盲法适用性、缺失/排除、结果测量、统计、选择性报告、独立复现。

遗传干预另查：多条独立工具、编辑/敲低效率、脱靶、克隆效应、救援、遗传背景、RNA与基因座效应区别。

药物干预另查：靶点结合、选择性、浓度/暴露、细胞毒性、阴性对照、不同化学骨架工具和遗传一致性。Chemical Probes Portal建议用正交探针和无活性对照提高归因可信度；不是“用过抑制剂”就能判定on-target。

动物另查：实验单位是动物还是笼、随机分组、盲法、性别/年龄/品系、排除、样本量、肿瘤建立与治疗开始时点。预防性胚系敲除不自动等于已成瘤后药物治疗。

ncRNA另查：物种保守性、异构体、定位、ASO/siRNA序列特异性、宿主基因/邻近基因、基因座调控、RNA产物与转录过程的区别。该组为针对本项目的设计建议，需专门验证后再确立门槛。

## 从评分到行动的规则

1. 引文不匹配：进入抽取修复队列，不用于科学聚合。
2. 关键上下文不明：保留卡片，标unclear，优先补原文/图表。
3. 表达关联：进入关联证据流，不能单凭表达指定抑制或激活。
4. 干预表型：进入功能证据流；工具特异性不明则因果归因保留。
5. 有独立工具/救援：增强on-target归因，但仍保留模型与临床间接性。
6. 出现相反结果：建立冲突包，列出各自最强证据、模型差异及待解释因素。
7. 证据一致但缺正常组织窗口：推荐安全/选择性实验，不直接推荐开发。
8. 支持开发验证：给出具体适应证、方向、方式、终点和最关键失败风险。

低证据确定性也可以值得做低成本验证；高确定性支持“靶点有生物学作用”也可能伴随难以递送和严重安全风险。因此研发优先级还要考虑实验成本与补证价值。

## 聚合规则

按target×species×disease/subtype×model×intervention×endpoint建立命题。保留paper、experiment、cohort、dataset、overlap_group；同一数据的多篇论文和多个数据库记录只形成一组来源线索。重叠未知时标unknown，不默认独立。

效应量、单位、参照组、n及其单位、时间、CI和统计模型能对齐才考虑meta-analysis；有足够可比研究时由统计工作流决定模型。其余使用结构化表格和方向图。Cochrane允许在严格条件下使用基于方向的计数，但反对按统计显著性投票；计数也不能回答效应大小。

暂不采用：期刊影响因子加权、引用数加权、显著p值加分、卡片数量加分、不同疾病直接平均、支持票减反对票、将AI自评分当金标准。

## 系统数据结构

保留retrieval_priority、extraction_validation、study_design_level、risk_of_bias_domains、causal_directness、therapeutic_direction、context_match、independence、body_certainty、tractability、safety和review_status。各自带rubric_version、assessor、date、reason、source_locators。

审核操作：accept_extraction / revise / reject_extraction。科学结论：supported_in_context / contradicted / mixed / insufficient。两套状态分开。

## 验证评分是否有用

先建立分层标注集：蛋白/lncRNA、体外/动物/人体、阳性/阴性/冲突、有图/无图。人工独立标注并裁决；正式宣称准确率前要有明确分母。

评估实体/模型/干预字段准确率、逐字引用率、方向错误率、反证召回率、实验去重准确率、关键数值与重复单位准确率、结论过度外推率。排序用途可评估前K条高价值证据命中与漏掉关键反证的比例；开发优先级需另有前瞻结果，不能用训练数据回评成功率。

## 调研来源与版本入口

- Open Targets证据：https://platform-docs.opentargets.org/evidence.md
- Open Targets聚合：https://platform-docs.opentargets.org/associations
- Open Targets开发属性：https://platform-docs.opentargets.org/web-interface/target-prioritisation.md
- Gentropy共定位：https://platform-docs.opentargets.org/gentropy/colocalisation
- Gentropy L2G：https://platform-docs.opentargets.org/gentropy/locus-to-gene-l2g
- ClinGen SOP v12：https://clinicalgenome.org/docs/gene-disease-validity-standard-operating-procedures-version-12/
- CIViC：https://docs.civicdb.org/en/latest/model/evidence/overview.html
- DISGENET现行评分：https://support.disgenet.com/support/solutions/articles/202000100283-what-are-the-gda-score-vda-score-disgenet-score-
- GRADE：https://www.gradeworkinggroup.org/
- RoB 2：https://www.cochrane.org/learn/courses-and-resources/cochrane-methodology/risk-bias/about-risk-bias-2-rob-2
- ROBINS-I：https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-25
- SYRCLE原始方法：https://pmc.ncbi.nlm.nih.gov/articles/PMC4230647/
- ARRIVE：https://arriveguidelines.org/arrive-guidelines
- Chemical Probes Portal FAQ：https://prod1.chemicalprobes.org/faq （搜索可检索，正文打开失败；未据此制定具体数值阈值）
- OHAT：https://ntp.niehs.nih.gov/research/assessments/noncancer/handbook
- Cochrane综合：https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-12
- PRISMA：https://www.prisma-statement.org/s/PRISMA_2020_expanded_checklist-rp3l.pdf

上述规则属于项目方法建议；不是把临床指南体系原封不动套给靶点发现。主报告列出的SOP v12附件仍未逐条审核，后续落实具体积分阈值时须读取对应现行原文。
