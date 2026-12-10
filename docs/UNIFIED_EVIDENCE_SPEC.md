# 疾病驱动靶点发现：统一数据合同 v0.2（设计稿）

日期：2026-11-04。适用范围：疾病探索、候选生成、文献抽取、数据库分析、实验结果导入、决策及执行审计。本文为拟采用合同，尚未迁移现有 v0.1 数据模型。

## 设计依据与阅读范围

本次对照本地 Virtual Biotech 的 src/utils/claims.py、plan_runner.py、run_manifest.py、provenance.py 和 provenance MCP 实现，并检索以下原始研究/平台论文的出版页、摘要和可用页面信息；没有声称下载或完整阅读所有论文。

- Open Targets Platform: facilitating therapeutic hypotheses building in drug discovery. DOI: 10.1093/nar/gkae1128。区分 target–disease 支持证据与临床先例、可干预性、实验可行性、安全性；区分基因功能影响与疾病影响。
- Refining the impact of genetic evidence on clinical success. DOI: 10.1038/s41586-024-07316-0。明确靶点–适应症匹配、遗传证据与临床成功的研究对象，不能把关联支持当作某一候选的疗效概率。
- Mapping information-rich genotype-phenotype landscapes with genome-scale Perturb-seq. DOI: 10.1016/j.cell.2022.05.013；PMID: 35688146。扰动结果需表达基因干预和表型读出之间的关系；具体实验字段是本项目扩展，不声称由该论文规定。

论文作为设计依据，不是本规范的外部认证。下一阶段需用遗传/单细胞/扰动/临床各类真实记录试填字段再定稿。

## 从 Virtual Biotech 借鉴什么

|层|源码字段|保留与加强|
|---|---|---|
|计划|goal; steps[].id/agent/task/depends_on/expected_outputs|增加工具枚举、输入引用、预算、停止条件、失败策略；依赖必须由执行器强制检查|
|结论|id/text/agent/confidence/evidence|单一原子结论；confidence 必须有 rationale，缺失/非法不得静默默认 moderate|
|证据定位|kind/path/tool_use_id/citation/note|引用本地文件须 hash 校验；引用工具须实际执行；增加段落/表格/行定位|
|引用状态|verified/external/unresolved|保留其可解析状态，但命名为 provenance_status；不能理解为科学真实性验证|
|运行产物|manifest + trace|记录实际调用、文件、时间和版本；扩展模型配置指纹、尝试次数和软件环境|

关键边界：Virtual Biotech 的 claim 对象主要解决“这句话指向的文件/工具记录是否存在”，不是完整的生物学实验 schema。本项目需要补研究设计、统计、细胞上下文、干预方向与证据独立性。

## 统一对象及关系

ResearchQuestion → ResearchPlan → Task → RetrievalHit → SourceDocument → Observation → HypothesisAssessment → Decision。
Candidate 是贯穿多个对象的实体；Artifact 与 ExecutionEvent 为每一层提供追溯。每个对象有 schema_version、id、run_id、created_at、producer（system/model/human），均由服务端设置，模型不得冒充 human。

### 1. ResearchQuestion

必填：disease.label、species.taxon_id、objective。
可空：disease.ontology_id、tissue、cell_types、phenotypes、intervention_preference。
约束：候选靶点可为空；null=未知，不是无效/不存在。物种不允许默认跨物种外推。scope_assumptions 保存模型提出且尚未确认的范围假设。
预算：max_candidates、max_tool_calls、max_documents、max_iterations、deadline_seconds 均为有界正整数，由用户/程序限定，模型不能提高。

### 2. ResearchPlan / Task

字段：goal、tasks[].id、purpose、agent_role、tool_name、arguments、depends_on、input_refs、expected_outputs、stop_condition、failure_policy。
程序约束：工具白名单、参数 schema、无环依赖、引用存在、任务预算；失败状态包含 failed/unavailable/empty/blocked/skipped，不能相互替代。LLM 给出下一步行动的简短理由，不收集内部思维链。

### 3. Candidate

字段：gene.symbol、gene.ensembl_id（可空）、gene.taxon_id、entity_status、proposal_reason、proposal_observation_ids、context_ref、status。
status：hypothesis/source_backed/under_review/prioritized/deprioritized。
模型凭知识提出候选允许 status=hypothesis；source_backed 必须引用已存在且实体/上下文核验的 Observation。不得将论文数量作为唯一晋级依据。

### 4. RetrievalHit / SourceDocument

Hit：source_id、query_event_id、rank、retrieval_score（可空）、title、identifiers（PMID/PMCID/DOI/NCT/数据集ID）、screening_status、screening_reason。
Document：identifiers、publication_type、peer_review_status、retraction_status、published_at、source_version、access_level（metadata/abstract/full_text）、license、artifact_ref、content_sha256。
retraction_status 默认 unknown；未查不许标 clear。不同来源按标识去重；预印本与正式论文建立 version_of，不能当独立研究。
筛选排除需填写理由和执行人；找不到全文是 access limitation，不是证据阴性。

文献纳入要求（2026-11-25 更新）：已撤稿论文及撤稿通知必须排除，不得进入有效文献库、支持性证据卡或候选评分。出版类型、明确撤稿状态或标题中的撤稿标记命中即阻止纳入；疑似撤稿（flagged）也先排除，待人工核实。普通更正、勘误及关注声明不能仅因存在通知而等同撤稿，应另行核验。状态 unknown 表示尚未确认，不得展示为已通过撤稿检查。后续发现撤稿时，移除有效文献及关联 observation，并复核引用它的结论；原始检索快照、排除理由、时间与操作记录保留用于审计。当前自动规则仅覆盖已返回元数据中的明确标记，不代表已完成全部出版商/关联撤稿通知核查。


### 5. Observation：一条记录对应一个实验比较或结果

身份：target_ref、source_document_id、study_id、cohort_id、experiment_id、independence_group_id。
类型：human_genetics/single_cell/perturbation/clinical_trial/safety/mechanistic/other。
上下文：疾病ID/标签、物种、组织、细胞、模型系统；query_context 与 observed_context 必须分开。
设计：study_design、comparison、controls、biological_n、technical_n、replicate_unit、covariates。
干预：modality、direction（inhibit/activate/degrade/unknown）、reagent、dose（value/unit）、timepoint（value/unit）。
观测：endpoint、effect_measure、effect_value、unit、reference_group、ci_lower/ci_upper/confidence_level、p_value、adjusted_p_value、correction_method、sample_size。
定位：source_locator（section/page/paragraph/table/figure/row）、evidence_excerpt（短摘录）、artifact_refs、tool_event_refs。
质量：qc_status、limitations、risk_of_bias、missing_fields。
状态必须拆开：extraction_status；schema_validation_status；entity_match_status；context_match_status；human_review_status；provenance_status。

互相独立的语义：
- 遗传 functional_effect：LoF/GoF/mixed/unknown。
- 遗传 disease_effect：risk/protective/neutral/unknown。
- observed_effect：测量结果，不代表治疗好坏。
- hypothesis_relation：supports/opposes/neutral/unclear；放在 Assessment，必须引用具体假设。
- safety_signal：concern/no_signal_observed/unknown；no_signal_observed 必须写检查范围。

### 6. 特有字段：按类型条件必填

遗传：variant_id、genome_build、effect_allele、trait_id、mapping_method；可加 credible_set、colocalization method/posterior、L2G score/version。不同指标不可混为总置信度。
单细胞：dataset_id/version、assay、expression_layer、dataset_donor_composite_id、donor_n、cell_n、primary_data_filter、analysis_method、batch_covariates；差异检验要求对照和独立重复，描述性表达允许这些字段未知但不能声称疾病差异。
扰动：experiment_id、modality、reagent、controls、replicate_unit、biological_n、dose、timepoint、qc_status、endpoint、analysis_method；缺失阻止效力判断，但允许保留 incomplete 记录。
临床：NCT ID、phase、overall_status、interventions、population、eligibility、primary_endpoint、results_available、termination_reason、target_mapping_method/status；注册状态和疗效结果分开。
文献：文献不是生物证据类型；它是载体，同一论文可含多条遗传/扰动/动物观察。文献综述只用于路线与溯源，不计为新独立实验。

### 7. HypothesisAssessment / Claim / Decision

Hypothesis：target + disease + context + intervention + intended_endpoint；允许部分未知，必须明确。
Assessment：hypothesis_id、observation_ids、relation、rationale、applicability、uncertainties、reviewer。
Claim：text、claim_type（observation/inference/proposal）、assessment_refs、evidence_refs、confidence、confidence_rationale。
Decision：candidate_ref、dimension_assessments、supporting_assessment_ids、opposing_assessment_ids、conflicts、missing_evidence、recommendation、next_actions、rubric_version。
不能没有依据就给 strong；没有统一可校准依据时输出 unknown，不生成精确成功概率。跨细胞、剂量、疾病亚型的不同结果先分层再判断冲突。

### 8. Artifact / ExecutionEvent

Artifact：id、relative_path、sha256、media_type、producer_event_id、source_version。
Event：id、parent_event_id、task_id、actor、tool_name、redacted_arguments、started_at、finished_at、status、attempt、cache_hit、retrieved_at、output_refs、error_code、error_summary。
模型调用：provider、base_url_host、model、prompt_template_version、request_artifact_ref、response_artifact_ref、token_usage、budget_remaining；不记录 API Key。
审核事件：reviewer、timestamp、object_id、previous_status、new_status、reason；追加保存，禁止覆写旧核验记录。

## 硬校验及迁移

1. JSON Schema：禁额外字段；枚举；必填；允许 null 表达未知；字符串/数组上限；有限数字。
2. 语义：p值在[0,1]，CI次序正确、上下文匹配、重复单位合规、类型条件字段齐备。
3. 关系：来源/证据/任务引用存在，文件hash一致，候选证据归属正确。
4. 权限：只有人工审核事件能标 human_reviewed；服务端管理生产者和时间；模型不能提升预算。
5. 晋级：检索命中→抽取不自动批准；字段完整不等于科学正确；独立性无法确定须保留 unknown。
6. 重试：结构输出最多修正2次，保留错误与修订；不合格返回结构化失败。

迁移不应直接重命名旧字段：v0.1 literature 迁到 RetrievalHit；curated 拆为来源和人工审核状态（没有审核身份/时间的标 legacy_unconfirmed）；direction 只有可恢复具体假设时才迁到 Assessment；旧运行保持只读，用 migration_provenance 关联新对象。先以4类真实论文/实验记录试填，再实施主 agent 循环。

## 2026-11-19 机制与 ncRNA 扩展

后续合同迁移以 [机制、干预方向与非编码 RNA 证据扩展](MECHANISM_AND_NCRNA_DESIGN.md) 为增量设计依据：Candidate 不再限定为基因，区分候选角色、干预实体与背景标志物，补充 RNA 身份、方向性及机制特异性审查。该扩展仍为设计稿，不改变当前 v0.1 运行模型或试点校验器。
