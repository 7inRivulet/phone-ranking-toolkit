# 品牌官网路由

品牌官网是全部安兔兔榜单配置核验的必查来源。页面是否容易抓取只影响提取方式，不改变来源优先级。两库都必须保留 `official_url` 字段；只有查遍品牌官网、官方商城和品牌所属公司官方产品页仍无结果，且已完整记录 `not-found` 状态、检查日期、搜索说明及可信 `source_url` 时，该字段才允许写为空字符串。

| 品牌 | 中国版官网/官方商城 |
|---|---|
| 小米/REDMI | `mi.com/prod/{model}/specs` |
| OPPO | `oppo.com/cn/smartphones/.../specs` |
| 一加 | `oneplus.com/cn/{model}/specs` |
| vivo/iQOO | `vivo.com.cn/vivo/param/{code}` |
| realme | `realme.com/cn/realme-{model}/specs` |
| 荣耀 | `honor.com/cn/phones/{model}/spec` |
| 红魔/努比亚 | `shop.nubia.com` 官方商品页或参数对比页 |
| 摩托罗拉 | `lenovo.com.cn` 官方商城/知识库或 `motorola.com.cn` |
| 华为 | `consumer.huawei.com/cn/.../specs` |

官网参数刷新统一先按仓库根目录`references/web-capture-pipeline.md`生成Crawl4AI证据包；页面含JS渲染、交互区、图片参数、SVG、Canvas或动态接口时，再用Chrome CDP展开、截图和逐项核查。普通正文解析只能发现URL和静态预检，不能排在证据包之前，也不能据此标为`verified`。仍缺字段时保留官方URL、抓取状态、证据包路径和失败原因，再使用可靠备用来源逐字段补缺。
