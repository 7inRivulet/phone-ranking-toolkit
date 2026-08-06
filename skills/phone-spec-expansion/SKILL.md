---
name: phone-spec-expansion
description: |
  批量扩展手机参数知识库的标准流程。从 Excel 榜单（性价比/好评/性能榜）提取未入库设备，按品牌批量抓取官网参数页，写入双库（结构化 phone_specs.json + 原始文本 phone_raw.json）。
  
  适用场景：用户说"自动抓取更多机型"/"丰富数据库"/"入库更多设备"/"扩充参数库"时。
  
  触发词：扩充数据库、抓取机型、入库、扩展知识库、phone spec expansion、抓参数、补全设备。
---

# 批量扩展手机参数知识库 SOP

## 适用场景

- 新月份榜单发布，需要补全新机入库
- 季度补全：性价比/好评/性能榜 Top 100
- 特定品牌补全（用户指定品牌或价位段）
- 新发布旗舰首发入库

## 双库架构

| 库 | 路径 | 内容 | 用途 |
|---|---|---|---|
| 结构化库 | `/Volumes/MyD/Hermes/榜单/specs/phone_specs.json` | 13 个核心扁平字段 | 写文章时快速查询 |
| 原始文本库 | `/Volumes/MyD/Hermes/榜单/specs/phone_raw.json` | 官网参数页完整文本 | 查特殊字段（IP/马达/蓝牙等） |

**结构化库 schema（v2 扁平格式）**：
```json
{
  "model": "iQOO Z11i",
  "brand": "iQOO",
  "screen_size": "6.74英寸",
  "screen_type": "LCD",
  "resolution": "1600×720",
  "refresh_rate": "120Hz",
  "processor": "第二代骁龙4移动平台",
  "battery": "6500mAh",
  "ram": "6GB/8GB",
  "rom": "128GB/256GB",
  "price": 1299,
  "source_url": "https://...",
  "updated": "2026-07-01"
}
```

**为什么不用嵌套对象**：不同品牌/定位的设备字段差异大（入门机没有无线充电/IP等级/长焦），嵌套 schema 会导致 80%+ 的 `null` 值。扁平核心字段覆盖写文章需要的 90% 查询场景。

## 目标设备来源（按优先级）

1. **性价比榜前 100 名**（最高优先级，每月最常引用）
2. **好评榜前 30 名**（次高，top 15 文章常提到）
3. **特定品牌补全**（用户指定）
4. **新发布旗舰**（季度补全）

## 整体流程

```
Phase 0: 机型发现（官网导航页 → 机型列表 + 真实 URL）
    ↓ 输出 /tmp/discovered_models.json
Phase 1: 参数抓取（Playwright 逐个访问 → body text → 解析 13 字段）
    ↓ 输出 phone_specs.json + phone_raw.json
Phase 2: 数据验证（异常检测 + 字段覆盖率统计）
```

## 抓取优先级（Phase 1 失败时的降级策略）

按品牌成功率排序（2026-07-03 实测）：

| 优先级 | 品牌 | 成功率 | wait 模式 | 备注 |
|---|---|---|---|---|
| 1 | vivo/iQOO | 100% | networkidle | Phase 0 从导航页发现，最可靠 |
| 2 | OPPO | 100% | networkidle | Phase 0 从导航页发现 |
| 3 | 一加 | 90% | networkidle | |
| 4 | realme | 90% | networkidle | |
| 5 | 荣耀 | 70% | networkidle | URL 带连字符被路由，去掉连字符重试 |
| 6 | 小米/REDMI | 60% | **domcontentloaded** + 5s 等待 | 用 networkidle 会超时 |
| 7 | nubia/魅族/摩托/华为 | 0-30% | — | 反爬严重，跳过 |

**Phase 0 发现失败时的降级**：
1. **商城搜索**（vivo 专属）→ `shop.vivo.com.cn` 产品详情页的"包装及规格参数"标签（SPA，需点击标签加载）
2. **web_search** `"机型名" site:官网域名 参数` → 从搜索结果取 URL
3. **URL 猜测** → 用 Playwright 试候选 URL（body text > 500 字符才算成功）
4. **IT之家/中关村在线** → 第三方参数页（格式统一，解析容易）
5. **跳过** → 反爬品牌不浪费时间

**⚠️ web_extract 域名封锁**：`vivo.com.cn`、`honor.com`、`mi.com` 都会被 `web_extract` 当"内网/私有地址"拦截。必须用 Playwright 脚本抓取，不能用 `web_extract`。发现和抓取都走 Phase 0/1 的 Playwright 流程。

**品牌名识别规则**（从 URL 推断，扩库时按这个统一）：

| URL 包含 | brand 字段 |
|---|---|
| vivo.com.cn | iQOO（机型名以 iQOO 开头）或 vivo（其他） |
| mi.com | 小米（型号以小米开头）或 Redmi（其他） |
| oppo.com | OPPO |
| oneplus.com | 一加 |
| realme.com | realme |
| honor.com | 荣耀 |
| meizu.com | 魅族 |
| huawei.com | 华为 |
| nubia.com | 努比亚 |
| motorola.com | 摩托罗拉 |

## 批次规模

每批 8-10 台。理由：
- 单台 Playwright 抓取 10-25s，10 台约 2-4 分钟
- 失败重试不要超过 2 个 fallback URL
- 单批超时不要超过 5 分钟

## Phase 0: 机型发现（先找 URL 再抓参数）

**不要猜 URL**。正确的流程是先从官网导航页发现机型列表和真实 URL，再批量抓取参数。

### 品牌导航页 URL 和提取逻辑

| 品牌 | 导航页 URL | 机型链接提取方式 |
|---|---|---|
| vivo | `vivo.com.cn` → 导航栏"X系列""S系列""Y系列""iQOO手机"各有一个"全部X机型"链接 | 遍历 4 个系列的"全部机型"页面，提取每个机型卡片的 href |
| OPPO | `oppo.com/cn/smartphones/` | 所有系列的机型卡片链接 |
| 一加 | `oneplus.com/cn` → 导航栏"手机" | 机型列表页的链接 |
| realme | `realme.com/cn` → "智能手机" | 机型列表页 |
| 荣耀 | `honor.com/cn/phones/` | 机型列表页 |
| 小米 | `mi.com` → 导航栏"手机" | 小米/Redmi 各自的列表页 |

### 发现脚本模板

```python
"""
Phase 0: 从官网导航页发现所有在售机型的真实参数页 URL
输出: dict[机型名] = 参数页URL
"""
from playwright.sync_api import sync_playwright
import re, json

def discover_vivo_models(browser):
    """vivo 有 X/S/Y/iQOO 四个系列，每个系列有'全部X机型'入口"""
    models = {}
    series_urls = [
        ("X系列", "https://www.vivo.com.cn/vivo/xseries.html"),
        ("S系列", "https://www.vivo.com.cn/vivo/sseries.html"),
        ("Y系列", "https://www.vivo.com.cn/vivo/yseries.html"),
        ("iQOO", "https://www.vivo.com.cn/vivo/iqooseries.html"),
    ]
    for series_name, url in series_urls:
        try:
            page = browser.new_page()
            page.goto(url, wait_until="networkidle", timeout=20000)
            page.wait_for_timeout(2000)
            # 提取所有机型链接: <a href="/vivo/xxx"> 或 <a href="/vivo/param/xxx">
            links = page.evaluate("""() => {
                const results = [];
                document.querySelectorAll('a[href*="/vivo/"]').forEach(a => {
                    const href = a.getAttribute('href');
                    const text = a.innerText.trim();
                    if (text && href && !href.includes('series') && !href.includes('service')) {
                        results.push({name: text, href: href});
                    }
                });
                return results;
            }""")
            page.close()
            for item in links:
                name = item['name'].strip()
                href = item['href'].strip()
                if name and len(name) > 2 and len(name) < 30:
                    # 尝试构造参数页 URL
                    param_url = f"https://www.vivo.com.cn{href}"
                    if '/param/' not in href:
                        # 产品页 → 参数页可能在 /param/ 子路径
                        code = href.rstrip('/').split('/')[-1]
                        param_url = f"https://www.vivo.com.cn/vivo/param/{code}"
                    models[name] = param_url
        except Exception as e:
            print(f"[WARN] vivo {series_name} 发现失败: {e}")
    return models

def discover_oppo_models(browser):
    """OPPO 所有系列在 /cn/smartphones/ 下"""
    models = {}
    try:
        page = browser.new_page()
        page.goto("https://www.oppo.com/cn/smartphones/", wait_until="networkidle", timeout=20000)
        page.wait_for_timeout(2000)
        links = page.evaluate("""() => {
            const results = [];
            document.querySelectorAll('a[href*="/smartphones/"]').forEach(a => {
                const href = a.getAttribute('href');
                const text = a.innerText.trim();
                if (text && href && text.length > 2 && text.length < 30) {
                    results.push({name: text, href: href});
                }
            });
            return results;
        }""")
        page.close()
        for item in links:
            name = item['name'].strip()
            href = item['href'].strip()
            if name and '/series-' in href:
                # 产品页 → specs 页
                specs_url = f"https://www.oppo.com{href.rstrip('/')}/specs"
                models[name] = specs_url
    except Exception as e:
        print(f"[WARN] OPPO 发现失败: {e}")
    return models

def discover_honor_models(browser):
    """荣耀 /cn/phones/ 列表页"""
    models = {}
    try:
        page = browser.new_page()
        page.goto("https://www.honor.com/cn/phones/", wait_until="networkidle", timeout=20000)
        page.wait_for_timeout(2000)
        links = page.evaluate("""() => {
            const results = [];
            document.querySelectorAll('a[href*="/phones/"]').forEach(a => {
                const href = a.getAttribute('href');
                const text = a.innerText.trim();
                if (text && href && text.length > 2 && text.length < 30) {
                    results.push({name: text, href: href});
                }
            });
            return results;
        }""")
        page.close()
        for item in links:
            name = item['name'].strip()
            href = item['href'].strip()
            if name and '/phones/' in href:
                # 去掉连字符（honor 的坑）
                code = href.rstrip('/').split('/')[-1].replace('-', '')
                models[name] = f"https://www.honor.com/cn/phones/{code}/spec"
    except Exception as e:
        print(f"[WARN] 荣耀 发现失败: {e}")
    return models

# 使用示例
with sync_playwright() as p:
    browser = p.chromium.launch()
    all_models = {}
    all_models.update(discover_vivo_models(browser))
    all_models.update(discover_oppo_models(browser))
    all_models.update(discover_honor_models(browser))
    browser.close()
    
    # 保存发现结果
    with open('/tmp/discovered_models.json', 'w') as f:
        json.dump(all_models, f, ensure_ascii=False, indent=2)
    print(f"发现 {len(all_models)} 个机型")
```

### 发现结果去重和校验

发现的机型列表需要：
1. **去重**：同名机型可能出现在多个系列页面
2. **过滤非手机**：排除"智能硬件""配件""全部X机型"等导航文字
3. **URL 校验**：发现的 URL 不一定都是参数页，需要在 Phase 1 抓取时验证（body text > 500 字符）
4. **和已有库对比**：跳过 `phone_specs.json` 中已有的机型

### 商城降级路径（shop-only 机型，2026-07-06 实测 vivo G5i）

**某些机型在官网导航页完全不存在**（不在 X/S/Y/iQOO 任何系列里），但商城有售。这类"shop-only"机型的规格参数只在 `shop.vivo.com.cn` 的产品详情页里。

**发现方式**：
1. 导航页找不到 → 搜 `site:shop.vivo.com.cn "机型名"` 或从商城列表页 JS 提取所有产品链接
2. 商城产品 URL 格式：`shop.vivo.com.cn/product/{productId}`
3. 用 `document.querySelectorAll('a[href*="/product/"]')` 从商城列表页提取产品 ID

**抓取方式**（和普通参数页不同）：
- 商城是 SPA，需要 `wait_until="domcontentloaded"` + `wait_for_timeout(8000)`
- 参数在"包装及规格参数"标签下，需要点击标签才加载
- 点击后等 3 秒再读 `document.body.innerText`

```python
def fetch_shop_specs(browser, product_url):
    """从商城产品页抓取规格参数（shop-only 机型）"""
    page = browser.new_page()
    page.goto(product_url, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(8000)  # SPA 加载

    # 点击"包装及规格参数"标签
    tabs = page.query_selector_all('text=包装及规格参数')
    if not tabs:
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(2000)
        tabs = page.query_selector_all('text=包装及规格参数')

    if tabs:
        tabs[0].click()
        page.wait_for_timeout(3000)

    text = page.evaluate("document.body.innerText")
    page.close()
    return text
```

**已知 shop-only 机型**：vivo G5i、vivo G5z（同系列）
**识别信号**：Phase 0 导航页遍历后，如果某品牌有已知在售机型但导航页找不到，降级到商城搜索。

### 发现结果 → 批量抓取的衔接

```python
# 从发现结果构造 BATCH dict
with open('/tmp/discovered_models.json') as f:
    discovered = json.load(f)

# 过滤已有
existing = {d['model'] for d in phone_specs}
batch = {name: url for name, url in discovered.items() if name not in existing}

# 进入 Phase 1 批量抓取
```

## 抓取脚本模板（Phase 1: 参数抓取）

```python
from playwright.sync_api import sync_playwright
from datetime import datetime

BATCH = {
    '机型名': 'https://主URL',  # 来自 Phase 0 发现结果
    # ...
}
FALLBACKS = {
    '机型名': ['https://备用1', 'https://备用2'],
}

with sync_playwright() as p:
    browser = p.chromium.launch()
    for name, url in BATCH.items():
        urls_to_try = [url] + FALLBACKS.get(name, [])
        for try_url in urls_to_try:
            try:
                # mi.com 用 domcontentloaded，其他用 networkidle
                wait = "domcontentloaded" if "mi.com" in try_url else "networkidle"
                page = browser.new_page()
                page.goto(try_url, wait_until=wait, timeout=25000)
                page.wait_for_timeout(3000 if "mi.com" not in try_url else 5000)
                text = page.evaluate("document.body.innerText")
                page.close()
                if has_specs(text) and not is_404(text):
                    save(name, try_url, text)
                    break
            except:
                continue
    browser.close()
```

## 反爬处理

| 类型 | 表现 | 降级策略 |
|---|---|---|
| **nubia.com**（红魔系列）| Playwright + web_extract 全失败，返回 354 字符导航栏 | 用 GSMArena 或百度百科，但 GSMArena 也被 `web_extract` 拦截 |
| **meizu.com** | 只返回 42 字符 | 跳过 |
| **motorola.com.cn** | 437 字符导航栏 | 跳过 |
| **huawei.com** | 频繁超时 | 重试 1 次后跳过 |
| **mi.com 部分页** | 884 字符只含导航+页脚 | 换 URL 模式或放弃 |
| **honor.com 部分页** | 852 字符 | URL 带连字符被路由，去掉连字符重试 |

**降级顺序**：官网 → IT之家 → 百度百科 → GSMArena → 跳过

## 异常数据检测

每台设备提取后做以下检查：

```python
def is_valid(specs):
    res = specs.get('resolution', '')
    if res:
        w, h = res.replace('×','x').split('x')
        if int(w) > 4000 or int(h) > 4000:
            return False, f"resolution={res} 异常高"
    rr = specs.get('refresh_rate', '')
    if rr and int(rr.replace('Hz','')) > 200:
        return False, f"refresh_rate={rr} 异常高"
    if specs.get('screen_size') and '英' not in specs['screen_size']:
        return False, "screen_size 缺单位"
    return True, None
```

## 进度汇报规范

**不要每批汇报一次**。批量扩库时只在以下节点汇报：

1. **启动时**：说"开始批量抓 N 批约 X 台设备"
2. **完成时**：一次性给总进度（成功/失败/反爬分类）

中间过程静默执行。

## 完成后必做的 3 件事

1. **保存两个 JSON**（结构化库 + 原始文本库）
2. **运行 ad-hoc 验证脚本**（见 `database-verification.md`）
3. **汇报数据指标**（设备数、字段覆盖率、品牌分布）

## 节奏控制（实战模式）

不要每批同步等待再下一批。**后台批处理 + 立即启动下一批**：

1. 写 batch 脚本到 `/tmp/expand_batch{N}.py`
2. 用 `terminal(background=true, notify_on_complete=true)` 启动
3. `process(action="wait", timeout=120)` 阻塞等待（实际会很快完成）
4. **不汇报**中间结果，直接构造下一批脚本并启动
5. 全部批次完成后**一次性汇报**总进度

```python
# 启动批次的伪代码
import subprocess
for i, batch_devices in enumerate(all_batches, 1):
    script = build_batch_script(i, batch_devices)
    script_path = f"/tmp/expand_batch{i}.py"
    script.write_text(script)
    # 后台启动 + 通知
    subprocess.Popen(["/usr/bin/python3", script_path], ...)
```

**预期单批耗时**：2-4 分钟（10 台，含失败重试）

**总时长估算**：
- 8 批 × 3 分钟 = ~25 分钟
- 实际扩库 60 台 (24→84)：约 30 分钟

**进度汇报规范**：

启动时说一次"开始批量抓 N 批约 X 台设备"，完成后一次性给：
- 总成功数 / 总失败数
- 按品牌分类的失败原因
- 字段覆盖率提升对比
- 已知反爬机型清单

中间**静默执行**。详见 `references/batch-spec-expansion-sop.md`（antutu-ranking skill 内）的对应章节。

## 实战数据参考（2026-07-03 一夜扩库 24→84）

- 8 批 × 10 台 = 80 次抓取
- 60 台成功入库（成功率 71%）
- 耗时：约 30 分钟（含失败重试）
- 字段覆盖率提升：RAM/ROM 从 12% → 63%，价格从 12% → 27%
- 主要失败：nubia/魅族/摩托/华为（反爬）+ 部分小米/荣耀 URL 错误

## 与 antutu-ranking skill 的关系

- **本 skill**（phone-spec-expansion）：数据采集 + 知识库维护
- **antutu-ranking**：写榜单文章时用知识库查询参数
- **工作流**：扩库（一次性，季度/月度）→ 写作（高频）

## 增量扩库 vs 全量重抓

**不要重抓已入库的设备**。每次扩库前先查 `phone_specs.json`，跳过已有的。`source_url` 为空或 `raw_text` 长度 ≤500 的设备是"不完整"状态，需要重抓。

## Playwright 安装与路径

```bash
pip install playwright
/usr/bin/python3 -m playwright install chromium
# macOS 沙箱里可能需要指定路径
export PLAYWRIGHT_BROWSERS_PATH=~/Library/Python/3.9/lib/python/site-packages/playwright
```

## 清理临时文件

抓取脚本写在 `/tmp/expand_batch{N}.py`，跑完后立即清理：

```bash
rm -v /tmp/expand_batch*.py
```

验证日志写在 OS-safe tempfile（`/var/folders/.../hermes-verify-*.log`），跑完清理。
