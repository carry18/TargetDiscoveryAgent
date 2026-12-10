# WoS与直接查询互补执行

{
  "wos_new_export_records": 200,
  "wos_new_export_new_unique": 198,
  "combined_unique": 3384,
  "explicit_retraction_hits": 0,
  "dual_provider_documents": 9,
  "queue_jobs": 39,
  "wos_pending": 32,
  "background_worker_running": false,
  "active_evidence_library_modified": false
}

## 轮询规则

1. 同一检索目标先直接API分页，成功页逐页落盘。
2. 连续两轮失败，下一步切换WoS补主题/引文，不加大并发重复撞接口。
3. WoS完成后补API缺页或标识解析；WoS TS与API TITLE_ABS不等价，记录实际查询并单独评价。
4. 每轮按DOI/PMID/来源ID去重，保留双来源记录、页码与hash。撤稿记录排除，未知状态不晋级有效证据。
5. 对新增量、重叠、摘要覆盖和抽样相关性分别评价；失败不算零召回。

## 本次执行

API多次失败 → WoS肾癌/膀胱癌查询（2023条命中）→ 网站范围导出1–200 → 本地解析、筛查、与API及既有WoS合并。

队列支持断点接续，但尚未接成无人值守的WoS浏览器worker，也未设置定时任务。后续执行以queue.json为依据；本轮有界样本不是检索饱和。
