---
name: phone-site-scraping-quirks
description: |
  官网参数页抓取的站点特定注意事项。覆盖小米/REDMI、荣耀、一加、OPPO、vivo/iQOO、realme 品牌的参数页结构差异、snapshot 模式选择、URL 格式陷阱、屏幕类型标注差异。
  
  触发词：抓参数、抓规格、官网参数、spec scraping、手机参数抓取、屏幕类型、快充功率。
  关联 skill：phone-spec-expansion（批量扩库流程）、chinese-web-research（搜索策略）。
---

# 官网参数页抓取注意事项（实战积累）

## 小米/REDMI

- **产品概览页会超时**：`mi.com/prod/redmi-k90-ultra` 两次超时。必须用 `/specs` 后缀：`mi.com/prod/redmi-k90-ultra/specs`
- **lazy-loaded 内容，需要滚动**：小米参数页也是懒加载的，页面加载后 snapshot 只显示导航和 footer。需要通过 `browser_console` 执行 JS 滚动（15 次 `scrollBy(0, 1000)`，间隔 800ms），然后 `document.body.innerText` 提取
- **参数页格式**：长滚动页，参数以 key-value 对散布在各 section 中（"屏幕显示""续航充电""后置拍摄"等），不是标准表格
- **屏幕类型明确标注**：小米会直接写"类型：AMOLED直屏"
- **快充信息位置**：在"续航充电"段落中，有线快充和反向充电写在同一区块
- **后置摄像头为多行段落**：主摄和超广角分开描述在不同段落中，需要合并提取像素数

## 荣耀 Honor

- **lazy-loaded 内容，必须先滚动再提取**：荣耀 spec 页面的参数值（`<p>` 标签）是懒加载的。compact snapshot 只有 h2/h3 标题，`full=true` 如果内容未加载也只显示标题。**正确流程**：`browser_console` 执行 JS 滚动（`window.scrollBy(0, 800)` 循环 10 次，间隔 500ms），然后用 `document.body.innerText` 提取全文
- **屏幕类型明确标注**：直接写"屏幕类型：OLED"
- **刷新率位置不固定**：有的在独立 h3（"屏幕刷新率"），有的藏在"屏幕显示"描述里（如"120Hz LTPO自适应动态刷新率"）。Magic8 Pro Air 甚至完全没有标注刷新率。两个位置都检查
- **快充/无线分段**：有线快充和无线充电是独立 h3 标题，容易提取

## 一加 OnePlus

- **compact snapshot 可用**：一加参数页 compact 模式就能看到全部参数值
- **屏幕类型只写形状不写面板**：写"屏幕类型：直面屏"（flat screen shape），不写 AMOLED/OLED/LCD。需从其他特征推断：屏下超声指纹 + 高频PWM调光 + 10.7亿色 → AMOLED
- **快充段落格式**：有线快充、无线充电、反向充电写在同一段落，以"最大支持："开头

## OPPO

- **参数页结构**：长滚动页，参数在可折叠 section 中（"显示""摄像头""电池"等），每个 section 有展开/折叠按钮
- **屏幕类型只写形状不写面板**：和一加一样，写"类型：直面屏"，不写 AMOLED/OLED。推断依据同：屏下超声指纹 + 10.7亿色 + 高刷 → AMOLED
- **摄像头为描述段落**：后置/前置各一个段落，以"5000 万像素广角摄像头：f/1.8，..."格式列出，需自行提取像素数
- **快充格式**：以"最大支持："开头列出最高功率，后续"兼容："列出向下兼容协议
- **电池容量**：给出典型值和额定值两个数字（如"8000 mAh/30.08 Wh（典型值）"）

## vivo / iQOO

- **参数页直接可用**：compact snapshot 即可看到大部分参数，但超长页面会被截断（snapshot 保存到文件，用 read_file + offset 继续读取）
- **屏幕材质明确标注**：有独立字段"屏幕材质：AMOLED"，无需推断
- **电池有双电芯说明**：标注"本产品采用双电芯串联设计"，典型容量以"3500mAh（7.7V），等效于7000mAh（3.85V）"格式给出。提取时取等效值
- **后置摄像头格式**：字段值为"5000 万像素 全新索尼传感器 光喻 LYT-600 +800 万像素超广角"，像素数用"+"分隔
- **充电规格**：直接写"120W超快闪充"，后面跟兼容规格列表

## realme

- **参数页结构与 OPPO 相似**：同为可折叠长滚动页，参数在 h2/h3 标题下
- **屏幕类型明确标注**：写"AMOLED 柔性屏，全程DC"，面板类型一目了然
- **摄像头为多行段落**：后置以"5000万像素理光GR防眩光主摄：f/1.8，..."格式逐颗列出，注意可能有三摄（主摄+超广角+长焦）
- **快充格式**："100 W 超级闪充，兼容 55 W 超级闪充，..."，列出全部向下兼容协议
- **电池容量**：同 OPPO 格式，典型值+额定值

## 通用注意

- **OPPO/一加/realme 是同门品牌（BBK系）**：参数页结构相似（可折叠 section、长滚动页），屏幕类型字段都只写"直面屏"不写面板技术，快充格式都是"最大支持：X W ... 兼容：..."。vivo/iQOO 同属 BBK 但页面风格不同（更像标准参数表）
- **屏幕类型推断规则**：当页面只写"直面屏"不写面板时，有以下任意两项即可判定 AMOLED：屏下指纹（光学/超声波）、PWM/类DC调光、10.7亿色、AOD息屏显示、高对比度（>1000000:1）
- **web_extract 全部被拦截**：oppo.com、vivo.com.cn、realme.com、oneplus.com、honor.com、mi.com 都被 web_extract 当"内网/私有地址"拦截。必须用 browser_navigate + snapshot
- **Playwright 本地安装可能缺失**：如果 Playwright 浏览器二进制未下载（`playwright install` 超时），直接用 Hermes browser 工具（browser_navigate + browser_console）更可靠
- **懒加载页面通用滚动模式**：Honor 和小米的参数页都需要先滚动触发加载，再用 `document.body.innerText` 提取。通用 JS 模板：
  ```javascript
  (async () => {
    for (let i = 0; i < 10; i++) {
      window.scrollBy(0, 800);
      await new Promise(r => setTimeout(r, 500));
    }
    window.scrollTo(0, 0);
    await new Promise(r => setTimeout(r, 1000));
    return document.body.innerText;
  })()
  ```
- **小米标题层级不同**：小米用"屏幕显示""续航充电"等 h2 大段标题，参数在段落内的 text 节点中，不是 h3+段落的结构
- **Honor URL 连字符问题**：URL 带连字符可能被路由到错误页面，去掉连字符重试（已有记录在 phone-spec-expansion skill 中）
