# 手机规格参数提取方法

## 优先级排序

| 优先级 | 来源 | 方法 | 可靠性 |
|---|---|---|---|
| 0 | **已通过本次校验的双库记录** | 查 `$ANTUTU_RANKING_DIR/specs/`，核对状态、日期和逐字段来源 | 可复用，不代表永久最新 |
| 1 | **品牌官网/官方商城/所属公司产品页** | Crawl4AI证据包 + Chrome CDP动态/图片核查 | 最高 |
| 2 | **用户提供并可核实的官方材料** | 对照页面身份、机型与中国版本后提取 | 高 |
| 3 | IT之家产品发布/上架文章 | 查询机型和具体字段 | 高（备用来源） |
| 4 | 百度百科产品页 | 查询机型和具体字段 | 中高（备用来源） |
| 5 | GSMArena | 读取静态页面 | 中高（英文，中国机型覆盖不全） |

本地库只有在本次运行通过双库一致性、时效、状态和逐字段来源检查后才能排在最前。截图是提取媒介，不自动等于官方证据；必须记录截图对应的页面URL或原始材料身份，且不能替代寻找官方页面。

## Crawl4AI + Chrome CDP

普通Playwright正文抓取只能得到`inner_text`，容易漏掉表格关系、图片文字、Canvas、折叠区和动态接口。官网刷新统一执行仓库根目录`references/web-capture-pipeline.md`：先用Crawl4AI生成证据包，再对复杂页面使用Chrome CDP核查交互区和网络响应。

从榜单子Skill运行根目录脚本时，路径如下：

```bash
# Codex / OpenClaw
uv run --python 3.12 {baseDir}/../../scripts/capture_web_evidence.py \
  "官网 URL" --output-dir /path/to/evidence/model-YYYYMMDD \
  --expand-common --capture-mhtml

# Hermes
uv run --python 3.12 "${HERMES_SKILL_DIR}/../../scripts/capture_web_evidence.py" \
  "官网 URL" --output-dir /path/to/evidence/model-YYYYMMDD \
  --expand-common --capture-mhtml
```

Chrome已通过隔离资料目录开启CDP时，加`--cdp-url http://127.0.0.1:9222`。不得连接默认Chrome资料目录，也不得把调试端口暴露到非本机地址。

## 已验证的 URL 模式

### vivo / iQOO
- **参数页 URL**: `https://www.vivo.com.cn/vivo/param/{code}`
- **code 规则**: 机型名去掉空格和特殊字符，全小写
  - X300 Ultra → `x300ultra`
  - iQOO 15 → `iqoo15`
  - iQOO Neo11 → `iqooneo11`
- **验证日期**: 2026-07-02
- **注意事项**: 
  - shop.vivo.com.cn 的产品页是 SPA，curl 抓不到数据
  - 必须用 `vivo.com.cn/vivo/param/{code}` 这个专用参数页
  - 参数表从"物理规格"开始到"进网信息"结束

### OPPO
- **参数页 URL**: `https://www.oppo.com/cn/smartphones/series-{series}/{model}/specs`
- **示例**: `oppo.com/cn/smartphones/series-k/k13-turbo-pro/specs`
- **验证日期**: 2026-07-02
- **提取质量**: ⚠️ 中等（4-5 个字段），HTML 结构与 vivo 不同

### 一加 (OnePlus)
- **参数页 URL**: `https://www.oneplus.com/cn/{model}/specs`
- **示例**: `oneplus.com/cn/ace-6/specs`, `oneplus.com/cn/ace-5-pro/specs`（Ace 5 至尊版已验证使用该slug）
- **验证日期**: 2026-07-02
- **提取质量**: ⚠️ 中等（1-6 个字段），部分页面 JS 渲染不完整

### realme
- **参数页 URL**: `https://www.realme.com/cn/realme-{model}/specs`
- **示例**: `realme.com/cn/realme-neo-8/specs`
- **验证日期**: 2026-07-02
- **提取质量**: ⚠️ 中等（5 个字段），刷新率可能误抓触控采样率

### 荣耀 (Honor)
- **参数页 URL**: `https://www.honor.com/cn/phones/{model}/spec`
- **示例**: `honor.com/cn/phones/honor-gt/spec`, `honor.com/cn/phones/honor-win-rt/spec`
- **验证日期**: 2026-07-02
- **提取质量**: ⚠️ 中等（5-9 个字段）

### REDMI / 小米
- **参数页 URL**: `https://www.mi.com/prod/{model}/specs`
- **示例**: `mi.com/prod/redmi-k90/specs`, `mi.com/prod/redmi-k90-max/specs`
- **验证日期**: 2026-07-02
- **提取质量**: ❌ 差（0-4 个字段），mi.com 结构最难解析
- **备选**: 先尝试同品牌官网其他入口、官方商城和页面图片，再按备用来源顺序补缺

### 红魔/努比亚
- **官方入口**: `shop.nubia.com` 官方商品页或参数对比页（已验证可作为官方URL）
- **注意事项**: 参数常在商品图中；正文不足时先读取图片文字，再把状态与缺失原因记入双库

## 普通抓取无法完整提取的品牌官网

以下品牌的官网参数页需要 JS 渲染、图片或动态接口，curl、web_extract和普通正文抓取经常只能拿到空壳或部分字段：
- vivo.com.cn（所有产品页）
- mi.com（大部分产品页）
- oppo.com/cn
- oneplus.com/cn

## 提取质量对比（2026-07-02 实测 17 台设备）

| 品牌 | 平均提取字段数 | 可靠性 |
|---|---|---|
| vivo / iQOO | 12-14 | ✅ 最好，param 页结构统一 |
| 荣耀 | 5-9 | ⚠️ 中等 |
| 一加 | 1-6 | ⚠️ 中等，部分页面 JS 渲染不完整 |
| realme | 5 | ⚠️ 中等 |
| OPPO | 4-5 | ⚠️ 中等 |
| REDMI / 小米 | 0-4 | ❌ 最差，mi.com 结构最难解析 |

## 已知陷阱

- **vivo shop 页面 vs 参数页**: `shop.vivo.com.cn/product/{id}` 是商城购买页（SPA，抓不到），`vivo.com.cn/vivo/param/{code}` 才是参数页
- **国际版 vs 中国版**: 同一机型的国际版和中国版参数可能不同（如 REDMI Note 15 屏幕：国际版 LCD，中国版 OLED），以中国官网为准
- **刷新率 vs 触控采样率**: realme 等品牌的参数页可能把触控采样率（如 360Hz/240Hz）误抓为刷新率。正确刷新率通常在 60-165Hz 范围内，超过这个范围的大概率是触控采样率
- **运行环境**: 使用仓库`capture_web_evidence.py`的PEP 723依赖和Python 3.12；优先连接隔离的Chrome CDP，不另行维护散落的品牌Playwright脚本
