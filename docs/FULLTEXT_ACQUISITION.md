# 多入口全文获取（2026-11-27）

批量采集与自主 agent 的 `read_document(full_text=true)` 共用 `target_agent/fulltext_sources.py`。

## 获取顺序

1. Europe PMC fullTextXML。
2. PMC OAI-PMH（当前 API 地址），JATS XML。
3. PMC efetch XML。
4. NCBI BioC XML（结构化文本，不是图片）。
5. PMC HTML。
6. 有 DOI 时，通过 Unpaywall（配置 `TARGET_AGENT_UNPAYWALL_EMAIL` 后启用）及 Crossref 查询其他版本/出版商链接，再有界尝试 HTTPS HTML（最多3条）。

Crossref 的链接不保证开放权限。PDF链接仅保存为待核验线索，不算正文成功；尚未接入通用 PDF/OCR、Semantic Scholar 或需要密钥的出版商 API。HTML仅接受可确认身份、含 article 和足够正文的页面；不自动操作验证码或机构登录。没有配置邮箱也可使用前五条路线及 Crossref。

## 内容与验证

- XML/OAI正文、BioC正文段落、HTML文章正文统一为 paragraphs；保留章节和来源。
- JATS保留图注、图片引用及补充材料链接；agent可读取独立标记的图注。BioC/HTML当前不输出完整图表或SI清单，不能将空列表解释为原文没有图表。
- 要求核对PMCID或DOI，出现身份冲突或撤稿文章类型即停止。
- 拒绝元数据占位、受限XML、验证码、无正文或过短正文。1000字符是工程完整性门槛，短文可能需人工处理，不代表科学质量。
- 每次尝试记录来源、URL、状态、错误；成功保留原始文件和SHA256。失败不记为阴性证据。
- 正文成功与图/SI成功分开。现有Europe PMC资源包路径仍会尝试；失败保留正文，不能声称图/SI齐全。

## 批量运行

沿用 `data/fulltext/batch_choice.json` 已有SI选择；程序不再自行写入“用户已确认”。未有明确布尔选择则拒绝开始。`--prepare`仅准备队列，不下载。默认每批10篇、并发2，最多并发4。

```sh
.venv/bin/python -m target_agent.fulltext_acquisition --limit 10 --workers 2
.venv/bin/python -m target_agent.fulltext_acquisition --retry-failed --limit 10
.venv/bin/python -m target_agent.fulltext_acquisition --retry-failed --article-id MED:15057823 --limit 1
```

失败重试为显式操作，历史attempts保留；不自动重试身份冲突/撤稿记录。没有启动常驻worker或全库无限重试。尚无PMCID的记录可凭DOI走版本发现；原元数据补全函数仍保留，但本轮批处理不再先扫描全库解析PMCID。

## 状态

`retryable_failure`：连接/接口错误；`restricted_xml`：至少一个来源明确限制XML；`challenge_page`：网页验证拦截；`fulltext_unavailable`：未取得可验证正文。这是本轮结果摘要，不能替代逐入口trace；多种原因可能同时存在。旧的混合失败状态仍可重试。

## 验证

协议单元测试覆盖OAI封装、元数据/摘要不晋级、身份冲突、验证码、BioC分段、PDF仅发现、原始文件与采集持久化。真实小批量结果保存在采集数据库及逐篇manifest中；仅对指定两篇重试，不代表全库成功率。

### 本轮实测结果

- PMC2665288：Europe PMC超时后，OAI取得并保存XML，27段、24278字符正文（当时采集版本），3个图注条目。
- PMC4599349：OAI 400、efetch受限XML、BioC 429后，PMC HTML实际返回正文，通过DOI核验，30段、20144字符。此前的浏览器验证页不是恒定结果，不能承诺后续请求始终成功。
- 两篇正文原始文件hash均通过；图/SI资源包未成功，均维持待补齐。
- 55项单元测试通过；Streamlit基因库初始页与全文采集进度页AppTest无异常。
- 明细：`output/interface_probe_20261127/updated_pipeline_validation.json`。

## 全库补采增量（2026-11-27）

- NCBI ID Converter按PMID/DOI批量补齐PMCID，每批100条，保存原始响应并核对DOI；本轮新增658个PMCID，覆盖提升至2135/3624。
- 全库进程：`--limit 3624 --workers 4 --retry-failed --retry-assets`；逐篇提交SQLite和manifest，任务日志为`data/fulltext/full_library.log`。
- 故障来源连续3次失败后冷却5分钟；请求按主机限速，避免每篇重复耗尽同一个故障入口。
- 配置可选依赖`.[fulltext]`后，Crossref/Unpaywall发现的PDF可尝试下载及pypdf文字解析。验证PDF文件头与前两页DOI/题名；保留页码，不执行OCR、不读取图片。此前“仅发现PDF地址”的限制已更新为此行为。
- 已保存的正文会重新验证后复用，补图/SI不必重下正文。
- 第二阶段`python -m target_agent.fulltext_assets --follow-pid <正文进程PID> --workers 2`跟随已完成的正文，读取身份核验后的PMC HTML，保存明确标注的figure图像及补充附件。仅跟随官方NCBI/CDN链接，原始文件校验后入库，失败不晋级成功。
- `fulltext_assets_obtained`只表示正文和该PMC页面列出的链接均取得，不等于出版商全部SI完整性、图片科学内容或实验结论已审核。
- 单次资源响应上限12MB，超过上限、验证码、受限/非全文响应均保留缺口；视频或大文件可能需后续专门采集。
- 全库任务覆盖全部记录，不保证受限文章都能从公开接口取得。未取得与无证据严格区分。

### 开放版本二次补缺

OpenAlex按DOI批量查询，保留原始响应，只使用其标记为OA且DOI匹配的版本地址。最新发现集合为 `data/fulltext/openalex_locations.json`；来源标记为OA不代表文件已实际取得。主采集结束后，`scripts/recover_openalex_fulltext.py` 对未取得正文的记录进行一次有界补缺，仍执行相同身份与正文校验，并保留失败记录。不因来源标记开放而计入成功。Semantic Scholar本轮探测返回429，未加入持续批量请求。

补采时修复JATS内嵌审稿信覆盖主文DOI的问题：只读取主文front/article-meta中的标识，并处理XML命名空间。对应回归测试已加入。身份冲突仍需真实主文匹配后才可接受。

## 本轮全库接口补采结果

已处理全部3624条记录，待处理队列为0。2483条正文通过校验，6000张图像入库；另保留13份待身份/文本核验的真实PDF及1份DOI差异原文，不计入正文校验成功。初次网络中断的记录已通过PDF路线恢复。原始文件校验通过，62项单元测试通过，全文进度及待核验PDF页面AppTest无异常。

浏览器单篇实测：当前新建Chrome访客实例可正常打开并保存PMC4599349的6页、460859字节补充PDF；文件已校验并登记。因此接口返回下载准备页不能解释为附件不存在。批量浏览器连接尚未开启；远程调试开关未改动，等待用户确认。队列准备不代表下载已执行。

本轮报告及待办：`output/full_library_acquisition/REPORT.md`、`unresolved.tsv`、`assets_missing.tsv`、`browser_queue.tsv`、`inventory.jsonl`、`validation.json`。候选PDF独立标记为review_pending；大候选文件通过流式下载保留（上限150MB），不放宽正文解析的身份门槛。
