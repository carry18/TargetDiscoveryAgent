# 基因文献库与 Graphify 展示

## 更新后的整体逻辑

疾病范围确认 → WoS/API互补发现 → 来源去重/撤稿筛查 → HGNC实体对齐 → 基因或RNA分组 → 原文提及审查 → 实验级证据提取 → 按疾病、亚型、干预方向评估候选。

新增实体对齐和按基因阅读层已实现。实验级抽取、支持/反对审查及候选评估仍需后续工作，不能把阅读索引作为已完成的科学证据库。

## 页面

从主应用侧栏进入“基因证据库”，或访问 http://127.0.0.1:54805/基因证据库 。支持符号/名称/HGNC编号搜索、查看标题摘要命中句、原始来源、分组JSON下载、Graphify关系图。保留原聊天页。

## 数据后端

`data/gene_library.sqlite3` 是独立派生索引：entities、documents、mentions、reviews、builds。reviews表预留，当前尚无人工审核提交界面。原有效证据库不改写。构建事务更新派生索引，保留历史build和reviews。

本次输入3624篇；3171个被提及的HGNC实体分组；12214条文本命中；635篇未匹配仍完整保存。数字包含歧义匹配，不代表3171个已验证靶点。默认隐藏短符号和多义别名；其余匹配仍待核验。

HGNC标准参考：`data/entity_reference/hgnc_complete_set.tsv`，builds保留来源、hash及构建时间。仅确认人类标准实体身份，文章物种不自动推断。miRNA成熟体到MIR位点仅候选映射，arm/前体/物种待审核。circRNA和未收录别名需要RNAcentral、miRBase等后续适配。

## Graphify

安装项目可选依赖 `.[ui,graph]`（graphifyy固定0.9.120）。实际调用Graphify的`export.to_html`，没有启动Claude文档抽取或将文献提交到模型服务。

图由SQLite派生：基因 → 文本提及 → 来源论文。边明确为实体匹配/原文提及，不表示支持、因果、干预方向。最多展示50篇避免浏览器拥挤，完整组可下载JSON。图的JSON和HTML在`output/gene_graphs`缓存，输入变更按内容hash生成新文件。

Graphify的EXTRACTED/AMBIGUOUS等样式不属于科学质量评分；本适配使用待核验边。渲染器可能从外部CDN加载vis-network等静态资源，离线网络不可用时图可能无法渲染；文献列表与SQLite查询不依赖这些资源。

## 重建与验证

```sh
.venv/bin/python -m target_agent.gene_library --corpus docs/complementary_retrieval/documents_with_journal_expansion.json --reference data/entity_reference/hgnc_complete_set.tsv --db data/gene_library.sqlite3
```

验证：46项单元测试通过；Streamlit AppTest验证页面与EGFR搜索无异常；实际浏览器已验证EGFR 98篇命中和Graphify图（50篇、120节点、138边）可加载。98篇是当前文本匹配数量，不等于98项直接EGFR支持实验。


更新：全库统一证据卡已接入，见 [全库证据卡整理](UNIFIED_LIBRARY_CARDS.md)。
