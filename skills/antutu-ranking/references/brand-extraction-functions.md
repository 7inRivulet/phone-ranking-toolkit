# 品牌专用参数提取函数（已优化，2026-07-02）

基于历史错误修正后的候选提取规则。每个函数只负责产生候选值，写库前仍须回到字段所在的官方页面区块核验。核心差异在于：
- 官网对屏幕材质的实际表述
- 电池"典型容量"优先级
- 充电功率空格处理
- 刷新率 vs 触控采样率区分
- 分辨率来源限定

## 通用原则

1. **屏幕类型保留当前官网原文**，品牌历史用词只能帮助定位，不能作为默认映射
2. **电池只取"典型容量"**，忽略额定值和双电芯单芯值
3. **充电正则允许空格**：`\d+\s*W`
4. **刷新率排除触控采样率**：匹配"刷新率/显示帧率"后的 Hz，排除"触控/采样/瞬时"
5. **分辨率限定屏幕段**：在"屏幕/显示"关键词附近匹配，排除"摄像头/后置"段
6. **后摄不猜**：必须从官网文本提取，没有就不写

## REDMI/小米提取函数

```python
def extract_redmi(text):
    specs = {}
    # 屏幕 - 小米用"尺寸：X 英寸"格式
    m = re.search(r'尺寸[：:]\s*(\d+\.?\d*)\s*英寸', text)
    if m: specs['screen_size'] = m.group(1) + '英寸'
    # 保留当前页面实际出现的材质词，不按品牌强制改写
    m = re.search(r'类型[：:]\s*(OLED|AMOLED|LCD|IPS)', text)
    if m: specs['screen_type'] = m.group(1)  # 不强制覆盖，以官网为准
    m = re.search(r'分辨率[：:]\s*(\d+\s*[x×]\s*\d+)', text)
    if m: specs['resolution'] = m.group(1).replace(' ', '')
    # 刷新率 - 小米用"显示帧率：最高 XHz"
    m = re.search(r'显示帧率[：:]\s*(?:最高\s*)?(\d+)\s*Hz', text)
    if m: specs['refresh_rate'] = m.group(1) + 'Hz'
    # 电池只接受明确带 typ/典型容量标签的值；找不到就留空待核
    m = re.search(r'(\d{4,5})\s*mAh[（(]typ', text)
    if not m: m = re.search(r'典型容量[^\d]{0,20}(\d{4,5})\s*mAh', text)
    if m: specs['battery'] = m.group(1) + 'mAh'
    # 充电 - 小米用"XW 有线快充"
    m = re.search(r'(\d+W)\s*有线快充', text)
    if m: specs['wired_charging'] = m.group(1)
    # 后摄 - 小米用"主摄：X万像素"格式
    rear_parts = []
    for label in ['主摄', '长焦', '超广角']:
        m = re.search(rf'{label}[：:]\s*(\d+万像素|\d+MP)', text, re.IGNORECASE)
        if m: rear_parts.append(m.group(1).replace('万像素', 'MP'))
    if rear_parts: specs['rear_camera'] = '+'.join(rear_parts)
    # 前摄
    m = re.search(r'前置\s*(\d+万像素|\d+MP)', text, re.IGNORECASE)
    if m: specs['front_camera'] = m.group(1).replace('万像素', 'MP')
    # 重量
    m = re.search(r'重量[：:]\s*(\d+g)', text)
    if m: specs['weight'] = m.group(1)
    # 防护
    m = re.search(r'(IP\d+[+]?(?:IP\d+)?)', text)
    if m: specs['ip_rating'] = m.group(1)
    # 蓝牙
    m = re.search(r'BT(\d+\.\d+)', text)
    if m: specs['bluetooth'] = m.group(1)
    # 指纹
    if '超声波指纹' in text: specs['fingerprint'] = '超声波'
    elif '光学指纹' in text: specs['fingerprint'] = '光学'
    return specs
```

## OPPO 提取函数

```python
def extract_oppo(text):
    specs = {}
    m = re.search(r'(\d+\.?\d*)\s*英寸', text)
    if m: specs['screen_size'] = m.group(1) + '英寸'
    m = re.search(r'(AMOLED|OLED|LCD|LTPS)', text)
    if m: specs['screen_type'] = m.group(1)
    m = re.search(r'(\d+\s*[x×]\s*\d+)\s*(?:像素|px)', text)
    if m: specs['resolution'] = m.group(1).replace(' ', '')
    # 刷新率 - 排除触控采样率
    m = re.search(r'(\d+)\s*Hz\s*(?:刷新|屏幕)', text)
    if not m: m = re.search(r'(?:刷新率|屏幕刷新率)\s*(?:最高支持)?\s*(\d+)\s*Hz', text)
    if m: specs['refresh_rate'] = m.group(1) + 'Hz'
    # 电池只在明确的典型容量标签附近取值
    m = re.search(r'(?:典型容量[^\d]{0,20}(\d{4,5})\s*mAh|(\d{4,5})\s*mAh[^\n]{0,20}典型)', text)
    if m: specs['battery'] = next(group for group in m.groups() if group) + 'mAh'
    # 充电 - OPPO 用"X W"（有空格）或"XW"
    m = re.search(r'(\d+)\s*W\s*(?:超级闪充|闪充|快充|SUPERVOOC)', text)
    if m: specs['wired_charging'] = m.group(1) + 'W'
    # 后摄必须先定位“后置摄像头”区块，再按镜头标签提取；通用首个像素值不入库
    m = re.search(r'前置.*?(\d+万像素)', text)
    if m: specs['front_camera'] = m.group(1)
    m = re.search(r'重量.*?(\d+\.?\d*g)', text)
    if m: specs['weight'] = m.group(1)
    m = re.search(r'(IP\d+[X]?(?:IP\d+[X]?)?)', text)
    if m: specs['ip_rating'] = m.group(1)
    return specs
```

## 一加提取函数（类似 OPPO，URL 格式不同）

一加参数页 URL：`https://www.oneplus.com/cn/{model}/specs`
model 格式：小写+连字符（如 ace-6、ace-5-pro、15t）

提取逻辑与 OPPO 基本一致，复用 `extract_oppo`。

## 荣耀提取函数

```python
def extract_honor(text):
    specs = {}
    m = re.search(r'屏幕尺寸[^\d]*?(\d+\.?\d*)\s*英寸', text)
    if m: specs['screen_size'] = m.group(1) + '英寸'
    # 保留当前官网的实际材质词
    m = re.search(r'屏幕类型\s*(AMOLED|OLED|LCD|IPS)', text)
    if m: specs['screen_type'] = m.group(1)
    m = re.search(r'屏幕分辨率\s*FHD\+\s*(\d+[\*×]\d+)', text)
    if m: specs['resolution'] = m.group(1).replace('*', '×')
    # 荣耀刷新率可能不在 spec page 标注，需从评测文章补充
    # 电池 - 只取带“典型值”的容量
    m = re.search(r'(\d{4,5})\s*mAh[（(]典型', text)
    if m: specs['battery'] = m.group(1) + 'mAh'
    # 充电 - 荣耀用"有线充电支持最大XW"
    m = re.search(r'(?:有线充电支持最大|有线快充)\s*(\d+)\s*W', text)
    if m: specs['wired_charging'] = m.group(1) + 'W'
    # 后摄 - 荣耀用"X万主摄" + "X万像素长焦" + "X万像素超广角"
    rear = []
    m = re.search(r'(\d+)万主摄', text)
    if m: rear.append(m.group(1) + 'MP')
    m = re.search(r'(\d+)万像素长焦', text)
    if m: rear.append(m.group(1) + 'MP')
    m = re.search(r'(\d+)万像素超广角', text)
    if m: rear.append(m.group(1) + 'MP')
    if rear: specs['rear_camera'] = '+'.join(rear)
    return specs
```

## realme 提取函数

```python
def extract_realme(text):
    specs = {}
    m = re.search(r'(\d+\.?\d*)\s*英寸', text)
    if m: specs['screen_size'] = m.group(1) + '英寸'
    m = re.search(r'(AMOLED|OLED|LCD)', text)
    if m: specs['screen_type'] = m.group(1)
    m = re.search(r'分辨率.*?(\d+\s*[x×]\s*\d+)', text)
    if m: specs['resolution'] = m.group(1).replace(' ', '')
    # realme 刷新率可能在"屏幕"段
    m = re.search(r'(?:刷新率|屏幕刷新率).*?(\d+)\s*Hz', text)
    if m: specs['refresh_rate'] = m.group(1) + 'Hz'
    # 电池 - 只取明确的“典型值”
    m = re.search(r'(\d{4,5})\s*mAh.*?典型', text)
    if m: specs['battery'] = m.group(1) + 'mAh'
    m = re.search(r'(\d+)\s*W\s*(?:闪充|快充|SUPERVOOC)', text)
    if m: specs['wired_charging'] = m.group(1) + 'W'
    return specs
```

## vivo/iQOO 提取函数

已验证可用，使用 `vivo.com.cn/vivo/param/{code}` URL。按仓库根目录`references/web-capture-pipeline.md`生成Crawl4AI证据包，并用Chrome CDP核查SPA运行时DOM、折叠参数和动态接口；字段解析规则见`spec-extraction-methods.md`。

## 红魔/努比亚提取函数

优先使用 `shop.nubia.com` 官方商品页或参数对比页并保存为 `official_url`。页面参数常在图片中，正文提取不足时记录 `official_status=partial`，再用IT之家、百度百科或GSMArena补字段并把实际页面记为 `source_url`。

```python
def extract_nubia(text):
    specs = {}
    # 保留当前官方页面的实际材质词
    m = re.search(r'(AMOLED|OLED|LCD)', text)
    if m: specs['screen_type'] = m.group(1)
    m = re.search(r'(\d+\.?\d*)\s*英寸', text)
    if m: specs['screen_size'] = m.group(1) + '英寸'
    m = re.search(r'(?:屏幕|显示)[^\n]{0,80}(\d+\s*[x×]\s*\d+)', text)
    if m: specs['resolution'] = m.group(1).replace(' ', '')
    m = re.search(r'(?:典型容量[^\d]{0,20}(\d{4,5})|(\d{4,5})\s*(?:毫安时|mAh)[^\n]{0,20}典型)', text)
    if m: specs['battery'] = next(group for group in m.groups() if group) + 'mAh'
    m = re.search(r'(?:有线充电|快充|闪充)[^\d]{0,20}(\d+)\s*W', text)
    if m: specs['wired_charging'] = m.group(1) + 'W'
    return specs
```

## 品牌 → URL 映射（已验证）

| 品牌 | 参数页 URL 模式 | 提取质量 |
|---|---|---|
| vivo/iQOO | `vivo.com.cn/vivo/param/{code}` | ⭐⭐⭐ 完美 |
| 小米/REDMI | `mi.com/prod/{model}/specs` | ⭐⭐⭐ 良好 |
| 一加 | `oneplus.com/cn/{model}/specs` | ⭐⭐ 良好 |
| OPPO | `oppo.com/cn/smartphones/series-k/{model}/specs` | ⭐⭐ 部分字段 |
| 荣耀 | `honor.com/cn/phones/{model}/spec/` | ⭐⭐ 部分字段（刷新率常缺失） |
| realme | `realme.com/cn/realme-{model}/specs` | ⭐⭐ 部分字段 |
| 红魔 | `shop.nubia.com` 商品页/参数对比页 | ⭐ 图片参数，必要时用可信备用来源补缺 |
