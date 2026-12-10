# Target Discovery Agent · v0.1

macOS 一键启动：在 Finder 中双击本目录的 **启动靶点发现.command**。首次自动安装依赖，之后直接启动并打开浏览器。保持启动终端打开，Ctrl+C 停止；重复双击会打开已经运行的界面。无需每次执行 pip install。

一个主协调器、独立研究模块、统一证据库和确定性审查组成的靶点候选尽调原型。使用 Python 3.11+ 标准库即可运行。没有复制 Virtual Biotech 的实现代码；本项目按当前工作区的靶点发现规划独立搭建。

原有确定性尽调模式从**已有候选基因**开始，目标是把证据取得、导入、审查、归档与报告链路跑通。默认协调器是确定性工作流，不依赖 LLM；可选本地 Ollama 模型仅参与模块排序。另已新增独立的疾病驱动工具调用模式，参见下文；其科学结论仍需审核。

## 快速运行

在本目录执行，无需安装第三方依赖：

```bash
python3 -m target_agent demo
python3 -m target_agent run examples/question.json
python3 -m target_agent run examples/question.json --offline
python3 -m unittest discover -s tests -v
```

如需安装命令行入口：

```bash
python3 -m pip install -e .
target-agent run examples/question.json
```

`demo` 使用显式标记的合成数据：包含支持结果、相反结果及 QC 失败的扰动记录，用于软件验证，不可当作生物学结论。在线示例使用 EGFR/肺腺癌，并用用户配置的 osimertinib 作为试验检索词；这个配置本身不构成已经验证的药物靶点映射。

`run` 输出本次报告的绝对路径。退出码：`0` 完成；`1` 输入或运行错误；`2` 部分外部查询失败/被阻塞，仍保存已有结果。`--offline` 明确跳过远程查询。失败不能解释成没有证据。

## 模块边界

|模块|当前实现|未实现的部分|
|---|---|---|
|主协调器|计划、依赖执行、查询状态、报告、证据覆盖工作清单|自主候选生成、预算驱动补检|
|实体|Ensembl 人类基因 symbol lookup、记录 ENSG 与 assembly|疾病/细胞本体自动标准化、歧义交互消解|
|文献|Europe PMC 检索、PMID/DOI/摘要/文献类型、原始响应保存|全文证据抽取、引用链扩展、自动科学核验|
|临床|ClinicalTrials.gov v2，疾病+基因/药物词、阶段、状态、终止原因、终点、结果可用性|自动靶点—药物映射、临床结果效应提取|
|单细胞|CELLxGENE collection 标题/描述发现；接受已分析单细胞证据导入|Census 矩阵分析、供者 pseudobulk、统计差异分析|
|遗传|结构化证据导入、上下文及来源审查|GWAS/L2G/共定位在线分析|
|扰动|实验结果导入、对照/QC/生物学重复检查、方向冲突标记|原始实验数据处理、统计模型拟合|
|安全|结构化证据导入、保留反证与限制|毒理/药物警告在线聚合|
|审查|字段、上下文、干预方向、重复单位、来源独立组、claim 引用检查|独立专家或模型科学审稿|

检索适配器只产生 **unreviewed leads**，不能因为搜索结果多、论文标题积极或试验完成就输出有效靶点结论。单细胞数据集命中也不构成表达证据。检索有上限，报告显示截断信息；CELLxGENE 当前只做标题/描述子串发现，召回有限。

## 输入与研究上下文

修改 `examples/question.json`，提供疾病、候选基因、组织、细胞类型、表型和希望的干预方向。最多 50 个候选，每个在线查询最多 100 条结果。

证据匹配严格检查问题中非空的上下文字段；目前按标签/ID精确匹配（标签忽略大小写），不自动推断同义词或跨物种外推。未填上下文意味着该维度未被限定。`context` 在自动检索记录中是查询范围，不是已经从论文验证的实际实验背景。

`intervention`：`inhibit|activate|degrade|unknown`。`direction`：`supports|opposes|neutral|unknown`，含义是是否支持**该上下文与干预下的研究假设**，不是表达上/下调，也不是数值效应量的正负。方向必须由研究人员核验，系统不自动猜测。

## 导入实验及其他证据

支持 JSON 数组，每条记录与 `target_agent/models.py` 的 `Evidence` 对象一致。完整合成例子见 `examples/demo_evidence.json`。其他证据类型共用同一格式，`kind` 可选：

```text
genetic / single_cell / literature / clinical_trial / perturbation / safety
```

在问题中配置 `evidence_files`（相对于问题 JSON），或在命令行追加（相对于当前目录）：

```bash
python3 -m target_agent run my_question.json --evidence my_experiment.json --offline
```

`curated=true` 必须同时提供核验人 `curator` 和独立来源组 `independence_id`。同一论文/实验/队列在不同模块的记录应使用相同独立组，防止重复累计；队列重叠仍需人工判断。自动检索记录应在核查原文后转换为人工证据，不能只把 `curated` 改成 true。

扰动记录额外要求：

- `quality`：`qc_passed`、`controls_present`、`biological_replicates`、`replicate_unit`。
- `details`：`experiment_id`、`phenotype`、`timepoint`、`dose`、`effect_size`、`effect_scale`、`analysis_method`；可提供 `adjusted_p_value`。
- 重复单位接受 `donor|sample|independent_culture|animal`，不接受将单个细胞当作独立生物学重复。

默认 `min_biological_replicates=2` 只是可配置工作流最低门槛，不代表充分功效或通用实验标准。QC 字段来自上游管线/人工记录，本程序不重新验证原始测序或实验 QC。p 值保留供审查，不用一个任意阈值把不显著结果自动解释为阴性证据。

新实验加入后，用更新的证据文件重新执行；每次生成新目录，保留旧报告便于比较。当前无跨运行自动合并，用户须明确提供本次全部证据。

## 输出与审计

```text
runs/<run_id>/
├── question.json
├── plan.json
├── inputs/             # 导入文件原样快照、可选模型计划
├── artifacts/          # 在线原始响应、URL、获取时间
├── logs/trace.jsonl
├── evidence.jsonl
├── evidence.sqlite
├── review.json
├── decisions.json
├── claims.json
├── report.md
└── manifest.json       # 文件 SHA-256
```

```bash
python3 -m target_agent verify runs/<run_id>
```

校验检查文件 hash、证据文件及 claim 引用。manifest 不是外部签名，不提供防恶意篡改保证。缓存位于 `runs/cache/`；报告内保留响应的原始获取时间，`--refresh` 发起新请求。

状态包括 `success|empty|failed|blocked|skipped`。基因实体解析失败会阻止该基因的在线文献与临床查询；CELLxGENE 数据集发现按疾病上下文独立运行。`completed` 表示计划处理完毕，不能解释为证据齐全。

## 可选本地 LLM

如果本机已有运行中的 Ollama 和模型：

```bash
python3 -m target_agent run examples/question.json --model YOUR_INSTALLED_MODEL
```

该选项不自动安装模型。模型返回 JSON 模块顺序，程序检查白名单、禁止增删模块，并强制身份解析先于依赖查询；模型没有代码执行权限，也不能改动原始证据或生成最终疗效结论。请求与模型返回保存在运行目录。未配置模型时同一研究流程可直接执行。

## 下一阶段

1. 增加疾病本体与 Open Targets 适配器，使用标准化的疾病/基因 ID 获取遗传线索。
2. 增加文献全文片段、定位信息和人工核验界面。
3. 增加固定版本 Census、供者层级统计与原始实验分析管线。
4. 在可追溯证据基础上接入模型科学解读及独立审查，保留确定性质量门槛。

## Streamlit 界面

```bash
.venv/bin/streamlit run app.py --server.address 127.0.0.1
```

首次安装：`python3 -m venv .venv`，再执行 `.venv/bin/python -m pip install -e '.[ui]'`。
侧栏支持 OpenAI-compatible 的 Base URL、API Key、模型名和连接测试。密钥只保存在当前页面会话。填写研究表单、上传证据后执行，在结果页下载报告并围绕结果与模型对话。对话暂不自主调用研究工具；新检索通过表单发起。

macOS 推荐双击 `靶点发现.app`，直接后台启动并打开浏览器，避免终端 shell 更新提示干扰。日志在 `.launcher/app.log`。此入口使用已安装的 `.venv`。

## 后续设计：机制与非编码 RNA

[设计增量](docs/MECHANISM_AND_NCRNA_DESIGN.md) 规定候选类别、干预方向、ncRNA 专项来源与字段、机制审查和扰动反馈。仅文档设计，尚未接入本版程序。

## 证据整合数据库

已新增独立 SQLite 组件：文献在线检索、miRNA/其他实体、原子证据导入、查询与导出。使用方法和接入边界见 [证据库文档](docs/EVIDENCE_DATABASE.md)。运行 `python3 -m target_agent.evidence_db init` 初始化。

## 自主疾病研究智能体

现已支持支持工具调用的通用模型驱动检索与证据登记，入口为界面“自主疾病研究”或 `python3 -m target_agent research`。详见 [运行、工具范围及审核边界](docs/AUTONOMOUS_AGENT.md)。

## 对话式界面

当前app.py已改为聊天工作台：直接描述疾病，由助手在对话中澄清并开展研究。旧界面已备份，模型配置收进侧栏。交互、保存和恢复方式见 [对话界面说明](docs/CHAT_INTERFACE.md)。

## 多入口全文获取（2026-11-27）

批量采集及自主研究阅读工具已统一接入 Europe PMC、PMC OAI/efetch、BioC、PMC HTML 备用入口；DOI可通过Crossref及可选Unpaywall发现其他版本。记录逐次失败原因，拒绝验证码和元数据占位。正文成功与图/SI完整性分开，PDF地址仅为待处理线索。配置、运行和限制见[全文获取说明](docs/FULLTEXT_ACQUISITION.md)。
