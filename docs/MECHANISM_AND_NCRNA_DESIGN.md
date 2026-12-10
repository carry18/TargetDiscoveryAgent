# 机制、干预方向与非编码 RNA 证据扩展

更新：2026-11-19。状态：设计稿；尚未接入运行引擎、数据库或 UI。依据用户提供的 Virtual Biotech LUAD 回复调整论证结构；未独立核验该回复的底层数据。下列资源为拟评估来源，当前版本、访问方式、许可及覆盖度需在接入前核查。

## 1. 目标与输出单位

输入疾病，输出可检验的干预假设，而非混合类型的基因榜单。一个候选实体可对应多个假设；同一基因的不同突变、转录本或作用背景不能自动合并。

最小单元：实体与分子状态 × 疾病/细胞/阶段 × 干预方向 × 预期终点。

新增候选类别：driver_dependency（驱动依赖）、susceptibility_mechanism（易感机制）、synthetic_lethal_partner（合成致死伙伴）、delivery_antigen（递送抗原）、regulatory_rna（调控 RNA）。类别允许多选，但必须分别评价。

- 遗传位点到基因映射不提供治疗方向；LoF/GoF、风险/保护、拟干预方向分别记录。
- 易感机制与已患病治疗场景分开；已有抑制剂不证明应抑制该候选。
- 肿瘤敲除依赖与 ADC 抗原适用性使用不同标准。缺失背景/分层标志物不自动视为直接药物靶点。
- 不输出跨类别的伪精确总分。按机制、方向、疾病上下文、可干预性、安全性和证据独立性分别展示。
- 工具调用、hash、JSON 校验成功只代表溯源/结构状态；不代表科学真实性。

## 2. 工作流与模块调整

疾病范围解析 → 候选发现 → 实体/状态消歧 → 按候选类型分流 → 原子证据抽取 → 方向与机制审查 → 可开发性/安全性 → 可证伪实验 → 实验反馈。

|模块|职责|输出或停止条件|
|---|---|---|
|协调器|限定疾病、治疗/预防场景、预算，按证据缺口补检|失败/阻塞与阴性分开；计算资源失败不能降低生物学评价|
|实体模块|区分基因、蛋白、转录本、成熟 miRNA、环状 RNA 和变异|身份未解决时不合并证据、不提出序列特异试剂|
|机制/方向模块|对照遗传功能影响、表达变化、扰动与救援|方向未知则输出 direction_unresolved，不能自动推荐抑制|
|文献模块|检索原始研究、反证和重复研究，回溯数据库原始出处|区分 own_result/cited_background/hypothesis；摘要未报告不等于未做|
|ncRNA 模块|身份、定位、互作、特异性、RNA/位点效应区分|按 RNA 亚型调用条件字段；不将预测软件结果晋级为直接实验|
|可开发性/安全模块|区分抗原、胞内蛋白、RNA 的模态标准|RNA 丰度不直接等同蛋白表面密度；组织表达不等于安全窗口|
|审查模块|核查结论是否超出数据，寻找替代解释|保留支持、反对和不确定项，不仅计算论文数量|
|实验反馈模块|比较预期与实测、QC、效应方向、背景和反例|独立保存原始观察，版本化更新假设；不覆盖旧结论|

这些是逻辑模块，第一版不要求分别启动子 agent。

## 3. 非编码 RNA：需要定向证据层，不仅是论文列表

采用三层：公共文献检索（PubMed/Europe PMC）+ ncRNA 专项索引/数据库 + 本地可审计 Observation 库。专项数据库用于召回与导航，返回其原始研究；同一实验在多个库出现只计一个独立证据组。无需先下载所有全文；按预算获取合法全文并保留版本和定位。

|证据需求|拟评估资源及入口|使用边界|
|---|---|---|
|RNA 基础身份/序列|RNAcentral https://rnacentral.org/；GENCODE https://www.gencodegenes.org/；Ensembl https://www.ensembl.org/|版本、物种、组装和转录本一致性；收录不代表功能确证|
|miRNA 命名与注释|miRBase https://www.mirbase.org/；MirGeneDB https://mirgenedb.org/|前体与成熟体、5p/3p、物种及序列分开；不同注释体系不可盲目互换|
|RNA–疾病关联|RNAInter https://www.rnainter.org/；RNA 疾病专项资源如 RNADisease、HMDD、LncRNADisease（接入前核实官方入口/版本）|核查是预测、表达关联还是干预实验；数据库证据等级不直接作为本项目结论等级|
|miRNA–靶 RNA 关系|miRTarBase https://mirtarbase.cuhk.edu.cn/；DIANA-TarBase（核实当前官方服务）|区分报告基因、蛋白变化、高通量结合等方法；结合不等于表型介导|
|RNA 互作/结合|ENCODE https://www.encodeproject.org/；POSTAR、ENCORI 等专项资源（核实服务与许可）|CLIP 支持结合位置，不独自证明疾病作用或调控方向|
|定位及表达|RNA 定位专项资源，如 RNALocate、lncATLAS（核实服务）；GEO https://www.ncbi.nlm.nih.gov/geo/|实验/预测分开；核质定位受细胞背景和方法影响|
|circRNA 身份与功能|circBase http://www.circbase.org/；其他 circRNA 专项库按维护状态选择|以 back-splice junction、序列和组装核对；宿主基因不等于环状转录本|
|原始功能与递送研究|PubMed https://pubmed.ncbi.nlm.nih.gov/；Europe PMC https://europepmc.org/|检索原始敲低、救援、定位、递送与毒性研究，而非只搜索积极疾病关联|

资源名称不构成已完成 API 验证的承诺。接入清单需记录 retrieved_at、resource_version、access_method、license、coverage、original_reference_ids 和 mapping_status。

## 4. 数据合同增量（拟 v0.3）

Candidate 从仅 gene 扩展为 entity：

- entity_type：gene/protein/transcript/mirna/circrna/other_ncrna。
- label、taxon_id、identifiers[]（namespace/accession/version）、aliases[]、identity_status。
- gene_ref、transcript_ref、sequence_ref/sha256（可空）；genome_build、coordinates、strand、coordinate_convention。
- molecular_state：变异/异构体/修饰等；unknown 必须显式保留。
- candidate_roles[]、context_ref、proposal_observation_ids。
- RNA 条件字段：rna_biotype、mature_arm、backsplice_junction、host_gene_ref、subcellular_localization；不适用与未知分别表示。

Hypothesis 增加：intervention_entity_ref、biomarker_entity_refs、disease_stage、treatment_context、direction_status、mechanism_chain、alternative_explanations、falsification_criteria。干预可表达 inhibit/activate/degrade/replace/block_interaction/splice_modulate/unknown；实际试剂动作与功能方向分开。

Observation 增加：evidence_origin（experimental/predicted/curated_summary）、result_attribution、assay_type、directness、rna_specificity、reagent_sequence_ref、off_target_assessment、rescue_design、orthogonal_validation、locus_vs_transcript_effect、host_gene_effect、sequence_or_isoform_match_status。这些条件字段允许 unknown，但未知必须阻止相应强结论。

数据库记录须引用资源条目和其原始文献。测量的 mRNA、蛋白、表面蛋白、定位和表型各自保存，不把一个层级自动映射为另一层级。数据字典在真实试填后再定枚举和生产 Schema。

## 5. ncRNA 专项科学审查

### lncRNA

区分 RNA 分子功能与启动子/增强子/DNA 位点、转录过程的效应。CRISPRi 可影响邻近基因；ASO/siRNA 也可能有脱靶。结合适配定位的正交干预、邻近基因检测与救援，但异位救援失败不能单独否定 cis 机制。记录转录本及核/质定位。

### miRNA

记录成熟体与 5p/3p，核实剂量是否超生理水平及其对多靶点的影响。直接结合、调控靶基因、介导疾病表型是三条不同结论；以结合位点突变、靶标干预/救援等证据分别支持，不能仅凭预测软件或单一 luciferase 结果串联整个机制。

### circRNA

记录反向剪接位点与序列，检查 junction 特异干预、线性宿主转录本、检测伪影及环状结构的互补证据。RNase R 等单项实验不是绝对鉴定。提出 miRNA sponge/ceRNA 时，审查共定位、绝对丰度、结合位点数量和内源性剂量下的机制实验；仅共表达或预测网络不能支持该机制。

### 通用限制

常规 3′ poly(A) 单细胞数据通常无法充分覆盖成熟 miRNA、许多非 poly(A) RNA 或 circRNA junction；“未检出”不能作为不存在。按问题选择小 RNA、链特异 total RNA、去 rRNA 或 junction 相关实验/数据。跨物种同源、定位、递送、免疫刺激和正常组织效应均单独评价。

## 6. 证据卡与内部审核

顶部：实体/分子状态 + 背景 + 干预 + 结果 + 因果边界。左侧原图（有合法来源）；右侧身份、实验设计、测量层级、效应、反证、局限和下一步。底部同时展示科学审核状态及溯源状态。

每条结论可展开：原文短摘录、图/段落定位、方法、样本、原始数据库行、计算代码/版本、失败与重试摘要、文件hash、审核修改。显示执行事件与简短行动理由，不展示或要求模型内部思维链。

输出层次分别为 discovery_lead、mechanism_supported、intervention_supported、experiment_ready；这是待校准工作状态而非概率/疗效等级。没有肿瘤表达时不能宣称抗原具有良好治疗窗口；没有方向证据时不能晋级方向性建议。

## 7. 首批试填与验收

1. 以用户提供报告中的 ATM 为方向未解决案例；MTAP 为背景标志物/伙伴区分案例；TROP2 为递送抗原案例。先验证原始数据，不能沿用报告未核验数字。
2. 非编码 RNA 选 lncRNA、miRNA、circRNA 各一个，疾病匹配后确定；每类先取 3–5 篇原始研究用于字段试填，不把这一数量视为证据充分阈值。
3. 刻意包含阴性、反例、身份歧义、仅预测及同一实验重复入库记录。人工复核实体、方向、证据归属与独立性。
4. 验收：不把位点映射变成抑制建议；不把宿主基因证据赋给 circRNA；不把预测互作当实验；不把 RNA 丰度当表面蛋白；阻塞不记阴性；同一论文/实验不重复计票。
5. 字段通过试填后才实现生产 Schema、检索适配器、受预算约束的执行循环及结果页面。

当前完成的是设计调整，不代表 ncRNA 文献库已采集、API 已接入或上述候选已验证。
