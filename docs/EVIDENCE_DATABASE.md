# 本地证据整合数据库 v1

2026-11-19。当前为独立命令行组件，不自动改变主引擎或 Streamlit。标准库 SQLite，无新增依赖。

## 已实现

- 实体、文献、原子观察、来源注册表、导入原文和追加执行日志。
- miRNA 成熟体/5p/3p 等身份字段；允许 unknown，不能假装已消歧。
- 直接结合、RNA 调控、蛋白调控、疾病关联、表型介导和扰动效应分别保存。
- 预测/实验/数据库摘要分开；全部导入观察默认未审核。
- 原子事务、外键、不可覆盖的版本 ID、内容 hash、相同 bundle 去重和 JSON 快照导出。
- Europe PMC 在线检索、摘要、标识、来源和原始响应缓存；仅登记检索线索，不自动生成实验结论。
- 观察及文献的字面子串检索，支持预测/实验筛选。

## 运行

从项目目录执行：

```bash
python3 -m target_agent.evidence_db init
python3 -m target_agent.evidence_db resources
python3 -m target_agent.evidence_db literature 'microRNA AND lung adenocarcinoma' --limit 20
python3 -m target_agent.evidence_db documents 'lung'
python3 -m target_agent.evidence_db import /absolute/path/bundle.json
python3 -m target_agent.evidence_db search 'hsa-miR' --origin experimental
python3 -m target_agent.evidence_db export /absolute/path/snapshot.json
```

可在子命令前加 `--db /absolute/path/evidence.sqlite3`。默认数据库 data/evidence.sqlite3；同一来源内容变化须使用新版本 ID，冲突会回滚整个导入，不覆盖旧结果。

## 导入合同

根对象：schema_version="1.0"，entities/documents/observations 数组，均可省略。实体必填 id/kind/label/taxon_id/identifiers；miRNA 另填 maturation（mature/precursor/unknown）、arm（5p/3p/unknown/not_applicable）、identity_status。

文献必填 id/title/identifiers/access_level/retraction_status。建议 id 使用 PMID 等稳定 namespace。文献去重以 ID 为基础，尚无跨 DOI/PMID 自动归并；需导入前规范化，不能直接统计文献 ID 数为独立研究数。

观察必填 id/subject/document/predicate/origin/independence_group/locator/excerpt/context/method/resource_refs；object 可空，否则须引用实体。predicate：binds/regulates_rna/regulates_protein/associated_with/mediates_phenotype/perturbation_effect。origin：experimental/predicted/curated_summary。direction 是实测增减，不是治疗建议。

可附 effect、controls、biological_n、dose、timepoint、limitations、reagent、rescue_design 等研究字段；目前只保存，不做完整统计或科学语义校验。locator/excerpt 的存在不代表已与全文逐字校验。human_review_status 只允许 pending；没有人工审批接口，不伪造审核。independence_group 由导入者提供，数据库不能自动识别共享队列。

## 来源接入边界

miRBase、MirGeneDB、miRTarBase、TarBase、HMDD、ENCORI、TargetScan、RNAcentral 已登记为来源，但尚未下载或实现专用格式转换。通过上述统一 bundle 手工导入；不能直接把各库原始 TSV 当 bundle。在线 API、批量许可及具体版本仍需核查。此版本不是已整合所有数据库的完整生物医学知识图谱。

## 已运行验证

4 项新增测试覆盖重复导入、预测/实验过滤、SQL 通配符字面查询、外键错误全量回滚、伪造人工审核拒绝和不可变 ID 冲突。连同现有测试共 25 项。

后续工程：专项格式适配、标识归并、全文段落核验、审核追加事件、图像证据、类型条件 Schema、关联图与主引擎集成。大规模检索需分页和索引扩展；本版本每次 Europe PMC 检索限制 1–100 条并记录总命中数。
