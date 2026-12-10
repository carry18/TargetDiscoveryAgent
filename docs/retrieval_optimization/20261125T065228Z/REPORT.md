# 泛癌检索扩展与评价

{"run": "20261125T065228Z", "queries": 39, "successful_queries": 6, "unique_documents": 1936, "novel_vs_wos": 1928, "explicit_retraction_exclusions": 43, "with_abstract": 1904, "human_review_sample_rows": 75, "source": "Europe PMC (complement to WoS; not WoS data)", "active_library_modified": false}

## 方法与边界

13个疾病分组 × 基线/功能扩展/RNA扩展3组关键词，每式最多2页×100条；按DOI、PMID去重。来源为Europe PMC，与已有WoS独立标记。默认API排序，尚非全面或饱和采集。
新增率、重叠率、摘要覆盖属于检索过程指标，不是准确率、召回率或科学证据评分。不同检索返回的有界样本无法证明哪个检索式总体更好，失败查询不可与成功查询直接排名。
明确撤稿记录与撤稿通知排除；unknown继续待核查，不晋级有效证据库。

## 自动评价

|疾病|关键词组|保留去重|较WoS新增|较基线样本新增|状态|
|---|---|---|---|---|---|
|pan_cancer|baseline|100|99|None|partial_or_failed_do_not_rank|
|pan_cancer|expanded_function|200|196|192|partial_or_failed_do_not_rank|
|pan_cancer|expanded_rna|99|99|94|partial_or_failed_do_not_rank|
|breast|baseline|0|0|None|partial_or_failed_do_not_rank|
|breast|expanded_function|196|195|None|partial_or_failed_do_not_rank|
|breast|expanded_rna|0|0|None|partial_or_failed_do_not_rank|
|colorectal|baseline|0|0|None|partial_or_failed_do_not_rank|
|colorectal|expanded_function|196|195|None|partial_or_failed_do_not_rank|
|colorectal|expanded_rna|178|178|None|partial_or_failed_do_not_rank|
|liver|baseline|92|92|None|partial_or_failed_do_not_rank|
|liver|expanded_function|199|199|190|partial_or_failed_do_not_rank|
|liver|expanded_rna|0|0|0|partial_or_failed_do_not_rank|
|pancreatic|baseline|0|0|None|partial_or_failed_do_not_rank|
|pancreatic|expanded_function|0|0|None|partial_or_failed_do_not_rank|
|pancreatic|expanded_rna|0|0|None|partial_or_failed_do_not_rank|
|ovarian|baseline|0|0|None|partial_or_failed_do_not_rank|
|ovarian|expanded_function|199|199|None|partial_or_failed_do_not_rank|
|ovarian|expanded_rna|91|91|None|partial_or_failed_do_not_rank|
|prostate|baseline|97|96|None|partial_or_failed_do_not_rank|
|prostate|expanded_function|98|98|84|partial_or_failed_do_not_rank|
|prostate|expanded_rna|0|0|0|partial_or_failed_do_not_rank|
|melanoma|baseline|0|0|None|partial_or_failed_do_not_rank|
|melanoma|expanded_function|0|0|None|partial_or_failed_do_not_rank|
|melanoma|expanded_rna|0|0|None|partial_or_failed_do_not_rank|
|glioma|baseline|0|0|None|partial_or_failed_do_not_rank|
|glioma|expanded_function|100|100|None|partial_or_failed_do_not_rank|
|glioma|expanded_rna|91|91|None|partial_or_failed_do_not_rank|
|hematologic|baseline|0|0|None|partial_or_failed_do_not_rank|
|hematologic|expanded_function|98|97|None|partial_or_failed_do_not_rank|
|hematologic|expanded_rna|0|0|None|partial_or_failed_do_not_rank|
|gastric|baseline|0|0|None|partial_or_failed_do_not_rank|
|gastric|expanded_function|0|0|None|partial_or_failed_do_not_rank|
|gastric|expanded_rna|0|0|None|partial_or_failed_do_not_rank|
|renal_bladder|baseline|0|0|None|partial_or_failed_do_not_rank|
|renal_bladder|expanded_function|0|0|None|partial_or_failed_do_not_rank|
|renal_bladder|expanded_rna|0|0|None|partial_or_failed_do_not_rank|
|head_neck_cervical|baseline|0|0|None|partial_or_failed_do_not_rank|
|head_neck_cervical|expanded_function|0|0|None|partial_or_failed_do_not_rank|
|head_neck_cervical|expanded_rna|0|0|None|partial_or_failed_do_not_rank|

## 人工评价与优化

review_sample.csv按疾病×检索式随机抽5条，固定随机种子；重复文献可出现在不同检索式样本，评价时按分组统计，不能将重复行算独立论文。先判断疾病背景、靶点证据相关性、原始研究类型，再核验撤稿。未填写即未评价。
每组可计算precision@sample并给Wilson置信区间；总体召回率未知，不提供虚构召回率。可建立独立人工种子集计算已知文献命中率，须避免以当前检索返回结果自建测试集造成泄漏。
下一轮以审核错误分型调整：疾病误匹配→增加病理上下文；表达关联过多→增加扰动/救援/体内证据；RNA机制漏检→补转录本名称、ASO、gapmer；高重复低新增→转向近期文献/新癌种/新引文分支。新增率低只能触发检查，不能单独认定检索饱和。
原始响应、查询、页码、hash、异常保留；未下载全文，未调用模型生成生物学结论。


## 完整性审计与已发现问题

39式中6式完整返回两页，9式返回一页后失败，24式未拿到结果；共21页。1936条去重线索中222条预印本、381条综述，其余1333条仍待研究设计核查。不能称1333条均为原始研究。

缺基线结果的样本新增比较已在metrics.json改为null；表格早期值不应用于排名。任何不完整对照均不得宣称关键词改进幅度。

助理抽读泛癌功能前10条摘要发现3条预印本、公共数据复用、预测和生物标志物混入；见pilot_assistant_review.json。这是便利抽样初筛，不是人类审核或precision估计。

下一轮优化：保留宽检索线索组，同时另建原始研究组（排除Review/Preprint类型）；加入疾病背景及体内/救援词作为实验优先组，不把这些词当作实验真实性验证。先补齐基线与失败分页后再比较。
