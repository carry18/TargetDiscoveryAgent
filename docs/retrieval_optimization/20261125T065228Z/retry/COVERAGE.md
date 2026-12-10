# 续检覆盖与限制

33式重试；5式取得新页，531条新增去重线索；累计2467条。17次明确撤稿相关命中已排除。32式仍报错（部分已返回一页），网络恢复不是完整。

|疾病|关键词组|累计线索|
|---|---|---|
|breast|baseline|198|
|breast|expanded_function|196|
|breast|expanded_rna|90|
|colorectal|expanded_function|196|
|colorectal|expanded_rna|178|
|gastric|expanded_function|100|
|glioma|expanded_function|100|
|glioma|expanded_rna|91|
|hematologic|baseline|96|
|hematologic|expanded_function|98|
|liver|baseline|92|
|liver|expanded_function|199|
|melanoma|baseline|99|
|ovarian|expanded_function|199|
|ovarian|expanded_rna|91|
|pan_cancer|baseline|100|
|pan_cancer|expanded_function|200|
|pan_cancer|expanded_rna|99|
|prostate|baseline|97|
|prostate|expanded_function|98|

基线完整度不同，累计条数不能直接用于比较检索式优劣。重试原始页hash及检查点已保留；未修改有效证据库。网络反复失败，应优先解决数据源可达性或转回WoS机构入口，不盲目放大API并发。
