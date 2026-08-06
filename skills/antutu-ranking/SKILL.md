---
name: antutu-ranking
description: |
  撰写安兔兔安卓好评榜、性价比榜、性能榜和国内/海外用户偏好榜。用户要求根据 Excel/XLSX、榜单截图或安兔兔月度数据写榜单文章、核对全部入选机型、补品牌官网参数、维护手机配置库、做月度对比或学习榜单改稿时使用。不要用于普通科技资讯、新品发布稿或真实体验评测。
---

# 安兔兔榜单写作工作流

## 运行时加载

先确定唯一文种，再按顺序加载：

1. 完整读取仓库根目录 `references/style.md`，作为通用语言规则。
2. 只读取一个命中的榜单 profile：
   - 好评榜：`references/profiles/good-rating.md`
   - 性价比榜：`references/profiles/value.md`
   - 安卓性能榜：`references/profiles/performance.md`
   - 用户偏好榜：`references/偏好榜格式规范.md`
3. 三类手机月榜还必须读取 `references/phone-specs-knowledge-base.md` 和 `references/榜单文章数据来源与结构.md`。
4. 查官网时读取 `references/brand-website-routing.md`；只读取本次命中品牌在 `references/brand-spec-extraction-rules.md` 中的对应段落。
5. 只有需要网页抓取、图片识别或字段解析时，才读取仓库根目录`references/web-capture-pipeline.md`，再读取`references/spec-extraction-methods.md`、`references/spec-extraction-pitfalls.md`、`references/brand-extraction-functions.md`和`references/brand-scrape-fallback-table.md`。批量补库时另读`references/batch-spec-expansion-sop.md`。

正常写稿不要加载 `references/style-archive.md`、旧格式兼容文件、未命中的 profile 或无关品牌提取段落。冲突优先级为：用户本轮明确要求 > 命中 profile > `references/style.md`。

## 运行目录

优先使用 `ANTUTU_RANKING_DIR`，未配置时回退到 `/Volumes/MyD/Hermes/榜单`。先验证目录；目录不存在时使用用户上传文件，并在落盘前询问目标位置，不写入猜测路径。

```bash
ranking_dir="${ANTUTU_RANKING_DIR:-/Volumes/MyD/Hermes/榜单}"
test -d "$ranking_dir"
```

配置库固定为：

- `$ranking_dir/specs/phone_specs.json`：结构化参数库。
- `$ranking_dir/specs/phone_raw.json`：官网原始页面库。

## Step 1：读取并锁定榜单数据

1. 读取用户提供的 Excel、榜单图片和补充材料，保留原始行号或机型 ID。
2. Excel 文件名中的 `YYYYMM` 同时是数据月份和文章标题月份；例如 `202607` 表示7月数据，标题写“7月”，发布时间可以在8月。
3. 好评榜按好评率排序；性价比榜按当月价位段和性价比值排序；性能榜按 Excel 已给类别和平均跑分排序。不要自行重算或跨版本拼接分数。
4. 性价比榜价位段每月重新读取，优先级为 Excel > 用户提供的榜单图片 > 同月安兔兔官网文章。禁止硬编码旧价位段。
5. 建立“最终成稿入选机型清单”。后续官网核验必须覆盖这份清单的每一台，不只核验需要详细点评的机型。

## Step 2：逐机官网配置核验与双库更新

好评榜、性价比榜、性能榜全部执行本步骤，用户偏好榜跳过。

### 统一研究字段

每台入选机型都必须形成完整研究记录：

- 机型与中国市场版本
- 处理器
- 屏幕尺寸、分辨率、刷新率、屏幕类型
- 电池典型容量、有线充电、无线充电（如有）
- 后置摄像头像素组合
- RAM、ROM
- 对应榜单字段：好评率，或参考售价/平均跑分/性价比值

5A规则：以上字段对所有入选机型都必须研究、核验并入库，但正文展示范围由命中 profile 决定；不得为了展示完整研究记录而破坏官网榜单范式。

### 官网与配置库门槛

1. 先查双库。只有同一机型在两个库中都存在、`official_url` 一致、原始库有官网页面文本或明确的官网访问状态、所需字段完整时，才可直接复用。
2. 两个库的每条机型记录都必须包含 `official_url` 字段。找到官方页面时必须非空，并指向品牌官网、品牌官方商城或品牌所属公司的官方产品页；确认暂未找到时，两库都写空字符串，并同时记录 `official_status=not-found`、检查日期、已查渠道和失败原因。
3. `source_url` 记录实际支撑参数的页面。官网字段完整时，`source_url` 与 `official_url` 相同；官网反爬、缺字段或下架时，保留 `official_url` 和访问状态，再让 `source_url` 指向可信备用来源。
4. 库中缺机型、缺字段、缺任一URL或双库不一致时，重新访问中国版品牌官网参数页并补齐。搜索摘要只能发现URL，不能作为参数证据。
5. 官网参数不完整、页面无法读取或始终找不到官方页面时，先继续查同品牌的其他官网、官方商城、规格页和页面图片；仍缺字段时，再按用户提供且可核验的信息源、IT之家产品发布/上架文章、百度百科、GSMArena 的顺序补缺，并记录 `official_status`、失败原因和逐字段来源；不得把备用来源标成官网。
6. 遇到以下任一情况，不再直接停止交稿：找不到品牌官网、官方商城或品牌所属公司的官方产品页；已找到官方页面，但参数不完整或页面无法读取。可依据已核实的可信来源完成正文，但必须在稿件正文下方追加“官方页面待核查”区块，逐台写明机型、已查询的官方渠道、未找到页面或参数的原因、当前参数来源；该区块不得省略或混入正文分析。
7. 同一次更新必须原子写入两个库；禁止只更新结构化库或只更新原始库。详见 `references/phone-specs-knowledge-base.md`。

重新访问官网时，普通HTTP抓取、搜索摘要或只返回正文的网页工具只能用于发现URL，不能据此把记录标为`verified`。至少用Crawl4AI保存渲染HTML、表格、图片清单、截图和网络元数据；页面含图片参数、交互区、Canvas、Shadow DOM或动态接口时，再用Chrome CDP逐项展开和核查。证据包路径与`capture_method`写入原始页面库。

图片参数页先读`image-review-index.json`，再用仓库根目录脚本`index_evidence_images.py`按`high`、`medium`顺序每批最多10张复核。完整图片库和网络日志只落盘，不整文件载入上下文；分类器只筛选商品详情说明图，不能替代原图/OCR复核。

各品牌提取时读取 `references/brand-spec-extraction-rules.md`、`references/spec-extraction-pitfalls.md` 和 `references/brand-extraction-functions.md`。必须区分 OLED/AMOLED、典型/额定容量、刷新率/触控采样率/PWM频率；摄像头不能猜。

## Step 3：核对上月与当月官网范式

1. 搜索安兔兔官网同文种上一个数据月的文章，提取名次变化和必要的上月数据。
2. 搜索同月或最新一期官方文章，确认固定说明、类别、价位段、展示数量和字段顺序；Excel仍是本月榜单数值的最高优先级。
3. 好评榜、性价比榜、性能榜都做月度对比，但只写能从两个月原始数据确认的变化。
4. 不跨安兔兔大版本比较性能分数；V10与V11等不同分数体系禁止直接比较。

## Step 4：按唯一profile写稿

- 好评榜严格执行 `references/profiles/good-rating.md`。
- 性价比榜严格执行 `references/profiles/value.md`。
- 安卓性能榜严格执行 `references/profiles/performance.md`；iOS只有用户明确要求时再采用同月官网iOS范式。
- 用户偏好榜继续执行 `references/偏好榜格式规范.md`。

榜单 profile 对参数表、榜单区块和必要说明的结构要求，可以覆盖通用 `style.md` 的“默认不用小标题/列表”；其他语言、信源、反AI腔和克制表达规则仍全部生效。

## Step 5：逐台核对后保存交付

交付前必须全部通过：

1. Excel核对：逐台比对文章中的机型、名次、好评率、配置、售价、跑分和性价比值。
2. 官网核对：逐台比对研究记录中的屏幕、处理器、电池、充电、摄像头、RAM/ROM，并确认两个库都有相同的 `official_url`。
3. 双库核对：运行 `scripts/verify_phone_specs_db.py --base-dir "$ranking_dir" --models-file <本次机型清单>`；配置、证据或双库一致性错误仍不得交付。规范记录的 `official_status=not-found`、`partial`或`blocked`可作为警告放行，但必须把校验器生成的“官方页面待核查”内容附在稿件正文下方。
4. 结构核对：只检查命中 profile，不把性价比榜的参数表强加到好评榜后续名次或性能榜简表。
5. 月度核对：上月变化、数据月、采集截止日期和性能版本说明均可追溯。
6. 风格核对：完整执行根目录 `references/style.md`，没有无来源结论、绝对化用语或旧档案语气。

保存时使用仓库根目录 `scripts/state.py save-draft`，profile 分别为 `ranking-good-rating`、`ranking-value`、`ranking-performance`、`ranking-preference`。`draft_id` 固定为 `YYYYMMDDNNN`；在榜单目录另存编辑副本时使用 `<draft_id>-YYYYMM-<类型>-初稿.md`，不得覆盖旧稿。

交付回执必须说明：数据月、profile、入选机型数、官网核验数、官网页面待核查数、双库新增/更新数、校验结果、`draft_id` 和文件路径。

## Step 5后：修改稿与学习

用户回传修改稿时，使用根目录 `scripts/state.py save-revision` 保存逐版diff，再按 `references/learning-policy.md` 记录候选规则：

- 四类榜单的profile专属规则分别累计，不互相混算：`ranking-good-rating`、`ranking-value`、`ranking-performance`、`ranking-preference`；确认属于跨文种通用风格时改按全局累计。
- 第1、2次只记录；同一规则达到3次时询问用户，不自动提升。
- 跨文种稳定语言规则经确认后写入根目录 `references/style.md`。
- 只属于某榜单的结构或表达规则经确认后写入对应 profile。
- 事实修正、当月价位段和单次选题处理不得学习成风格。

## 相关参考

- `references/phone-specs-knowledge-base.md`：双库schema、URL语义和写入事务。
- `references/榜单文章数据来源与结构.md`：统一字段与来源边界。
- `references/batch-spec-expansion-sop.md`：批量补库。
- `references/brand-scrape-fallback-table.md`：官网反爬与降级。
- 仓库根目录`references/web-capture-pipeline.md`：Crawl4AI、Chrome CDP与网页证据完整性门槛。
- `references/brand-spec-extraction-rules.md`：逐品牌参数陷阱。
- `scripts/verify_phone_specs_db.py`：全库或本次入选机型校验。
