# 手机规格参数知识库（v3双库）

## 目标

双库为全部安兔兔手机榜单共用。结构化库负责快速取字段，原始库负责保留官网与备用来源证据。两个库必须拥有相同的机型集合和相同的 `official_url` 字段和值，禁止只更新一边。

```text
$ANTUTU_RANKING_DIR/specs/
├── phone_specs.json
└── phone_raw.json
```

## URL语义

- `official_url`：对应中国市场机型的品牌官网、官方商城或品牌所属公司的官方产品页；两个库必须都有该字段且值一致。确认暂未找到官方页时才允许两边都写空字符串。
- `source_url`：实际支撑参数的页面。官网字段完整时与 `official_url` 相同；官网反爬、下架或缺字段时可使用可信备用来源。
- `official_status`：`verified`表示官网字段足以核验，`partial`表示官网可达但字段不全，`blocked`表示官网反爬，`not-found`表示已尝试但页面不存在。
- `official_checked_at`：最后一次检查官方页面的日期，格式 `YYYY-MM-DD`。

不得把备用来源URL写进 `official_url`。官网反爬但URL已知时仍保留该URL；只有查遍品牌官网、官方商城和品牌所属公司官方产品页仍无结果时，才能留空，并同时写入 `official_status=not-found`、`official_checked_at`、`official_search_notes`或`official_error`以及可信的`source_url`。

## 结构化库schema（v3）

```json
{
  "_meta": {
    "description": "安兔兔手机榜单共用核心参数",
    "version": 3,
    "updated": "2026-08-06"
  },
  "示例手机": {
    "model": "示例手机",
    "brand": "示例品牌",
    "market": "CN",
    "processor": "示例处理器",
    "screen_size": "6.78英寸",
    "screen_type": "AMOLED",
    "resolution": "2800×1260",
    "refresh_rate": "144Hz",
    "battery": "7000mAh",
    "wired_charging": "120W",
    "wireless_charging": "",
    "rear_camera": "50MP+8MP",
    "ram": "12GB/16GB",
    "rom": "256GB/512GB",
    "official_url": "https://brand.example.cn/phone/specs",
    "source_url": "https://brand.example.cn/phone/specs",
    "official_status": "verified",
    "official_checked_at": "2026-08-06",
    "field_sources": {
      "processor": "https://brand.example.cn/phone/specs",
      "screen_size": "https://brand.example.cn/phone/specs",
      "screen_type": "https://brand.example.cn/phone/specs",
      "resolution": "https://brand.example.cn/phone/specs",
      "refresh_rate": "https://brand.example.cn/phone/specs",
      "battery": "https://brand.example.cn/phone/specs",
      "wired_charging": "https://brand.example.cn/phone/specs",
      "rear_camera": "https://brand.example.cn/phone/specs",
      "ram": "https://brand.example.cn/phone/specs",
      "rom": "https://brand.example.cn/phone/specs"
    },
    "updated": "2026-08-06"
  }
}
```

新记录统一使用 `wired_charging`、`wireless_charging`、`rear_camera`。读取旧库时兼容 `charging`和`camera`，但一旦更新该机型就写回v3字段。价格和榜单分数属于当月Excel，不作为跨月静态规格的必填字段。

## 原始页面库schema（v2）

```json
{
  "_meta": {
    "description": "官网页面原始文本与访问状态",
    "version": 2,
    "updated": "2026-08-06"
  },
  "示例手机": {
    "official_url": "https://brand.example.cn/phone/specs",
    "source_url": "https://brand.example.cn/phone/specs",
    "official_status": "verified",
    "official_checked_at": "2026-08-06",
    "field_sources": {
      "processor": "https://brand.example.cn/phone/specs"
    },
    "capture_method": "crawl4ai+chrome-cdp",
    "capture_artifacts": {
      "manifest": "/path/to/evidence/example/manifest.json",
      "rendered_html": "/path/to/evidence/example/page.html",
      "tables": "/path/to/evidence/example/tables.json",
      "images": "/path/to/evidence/example/images.json",
      "image_review_index": "/path/to/evidence/example/image-review-index.json",
      "screenshot": "/path/to/evidence/example/screenshot.png"
    },
    "raw_text": "官网页面可见文本……",
    "fetched_at": "2026-08-06"
  }
}
```

为兼容旧读取器，可以暂时保留`url`，但其值必须与`official_url`相同。使用备用来源时，`raw_text`保存实际被解析的页面文本，并在记录中增加`official_raw_text`或`official_error`，避免混淆证据。

新增或刷新记录必须填写`capture_method`和`capture_artifacts`。`capture_method`按实际情况记录`crawl4ai+chrome-cdp`、`crawl4ai`、`chrome-cdp`或`provided-file`；官网复杂页面只有同时通过Crawl4AI证据包和Chrome CDP二次核查才能写`verified`。`capture_artifacts`至少保存manifest、渲染HTML、表格、图片清单和截图路径；网络元数据文件已自动脱敏时可以一并保存。旧记录在尚未重新入榜或刷新前允许缺少这两个字段，但一旦更新该机型就必须补齐。

## 可复用门槛

只有同时满足以下条件才把旧条目视为“已核验”：

1. 两库都有同名机型。
2. 两库 `official_url` 非空且完全一致。
3. `market`为CN或原始页面能明确确认中国版本。
4. 本次文章需要的字段非空，每个字段都在`field_sources`中至少记录一个可访问证据URL，并能在对应原始文本中找到依据。
5. `official_status=verified`。状态为`partial`、`blocked`或`not-found`时，即使缺失字段已有可信备用来源，也不得视为官网完整核验。
6. 新增或本次刷新的记录有`capture_method`和可访问的`capture_artifacts`，复杂页面已经完成Chrome CDP核查。

只要有一项不满足，就重新查询官网并更新双库。`partial`、`blocked`和`not-found`条目每次入榜都要重新检查官方页面；官网参数仍不完整、仍无法读取或仍未找到时，可以继续使用已核实的可信来源，但必须在稿件正文下方输出“官方页面待核查”。配置库优先于重复抓取，但不能优先于来源完整性。

## 新增或更新事务

1. 确定规范机型名和中国版本。
2. 找到并访问 `official_url`，保存官网状态和页面文本。
3. 生成Crawl4AI证据包；复杂页面再用Chrome CDP核查，保存`capture_method`和证据文件路径。
4. 提取统一字段；官网缺字段时再访问备用来源，并保留每个URL的真实身份。
5. 在内存中同时更新两个JSON对象。
6. 写入同目录临时文件，完成JSON解析、机型集合、URL一致性和字段异常检查。
7. 先备份旧文件，再用原子替换提交两个新文件。任一检查失败时两个库都不替换。
8. 运行`scripts/verify_phone_specs_db.py`。本次文章还必须传入`--models-file`做逐台强校验。

## 必查异常

- 分辨率误抓到照片或视频尺寸。
- 刷新率误抓到触控采样率或PWM频率。
- 双电芯只记录单芯容量，或把额定容量当典型容量。
- OLED、AMOLED、pOLED混写。
- 摄像头像素或镜头数量靠推断补全。
- 国际版、运营商版或相近机型覆盖中国版记录。
- 两库机型数量不同或URL不同。
- 空 `official_url` 未同时满足：两库都有该字段、状态均为`not-found`、有检查日期、搜索说明和可信`source_url`。
- `partial`或`blocked`记录缺少官网URL、检查日期、官网不完整/不可读原因或当前参数来源。

具体正则和品牌陷阱继续读取 `brand-spec-extraction-rules.md`、`spec-extraction-pitfalls.md` 与 `brand-extraction-functions.md`。
