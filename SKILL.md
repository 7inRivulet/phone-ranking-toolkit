---
name: phone-ranking-toolkit
description: |
  手机榜单写作工具包：整合安兔兔榜单写作、官网参数抓取注意事项和批量扩库流程。
  适用于撰写安卓好评榜、性价比榜、性能榜、用户偏好榜，以及维护手机参数知识库。
  包含三个子技能：antutu-ranking（榜单写作）、phone-site-scraping-quirks（官网抓取注意事项）、phone-spec-expansion（批量扩库流程）。
  
  触发词：榜单写作、安兔兔榜单、手机参数、官网抓取、批量扩库、参数库维护。
---

# 手机榜单写作工具包

本工具包整合了手机榜单写作所需的三个核心技能：

## 包含技能

### 1. antutu-ranking（榜单写作）
撰写安兔兔安卓好评榜、性价比榜、性能榜和国内/海外用户偏好榜。
- 根据 Excel/XLSX、榜单截图或安兔兔月度数据写榜单文章
- 核对全部入选机型、补品牌官网参数
- 维护手机配置库、做月度对比
- 支持四类榜单：好评榜、性价比榜、性能榜、用户偏好榜

### 2. phone-site-scraping-quirks（官网抓取注意事项）
官网参数页抓取的站点特定注意事项，覆盖主流品牌：
- 小米/REDMI、荣耀、一加、OPPO、vivo/iQOO、realme
- 参数页结构差异、snapshot 模式选择
- URL 格式陷阱、屏幕类型标注差异
- 懒加载页面处理、反爬策略

### 3. phone-spec-expansion（批量扩库流程）
批量扩展手机参数知识库的标准流程：
- 从 Excel 榜单提取未入库设备
- 按品牌批量抓取官网参数页
- 写入双库（结构化 phone_specs.json + 原始文本 phone_raw.json）
- 支持增量扩库、异常检测、进度汇报

## 使用场景

1. **每月榜单写作**：根据安兔兔月度数据撰写榜单文章
2. **参数库维护**：定期扩充和更新手机参数知识库
3. **官网参数抓取**：针对不同品牌官网的抓取策略和注意事项
4. **数据验证**：确保参数准确性和一致性

## 工作流程

### 榜单写作流程（antutu-ranking）
1. 读取并锁定榜单数据（Excel/图片）
2. 逐机官网配置核验与双库更新
3. 核对上月与当月官网范式
4. 按唯一profile写稿（好评榜/性价比榜/性能榜/偏好榜）
5. 逐台核对后保存交付

### 批量扩库流程（phone-spec-expansion）
1. 机型发现（官网导航页 → 机型列表 + 真实 URL）
2. 参数抓取（Playwright 逐个访问 → body text → 解析字段）
3. 数据验证（异常检测 + 字段覆盖率统计）

### 官网抓取注意事项（phone-site-scraping-quirks）
- 针对不同品牌的抓取策略
- 懒加载页面处理
- 反爬降级策略

## 数据架构

### 双库结构
| 库 | 路径 | 内容 | 用途 |
|---|---|---|---|
| 结构化库 | `specs/phone_specs.json` | 13 个核心扁平字段 | 写文章时快速查询 |
| 原始文本库 | `specs/phone_raw.json` | 官网参数页完整文本 | 查特殊字段 |

### 结构化库 schema（v2 扁平格式）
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

## 安装与使用

### 从 GitHub 安装
```bash
git clone --depth 1 --branch main \
  https://github.com/7inRivulet/phone-ranking-toolkit.git \
  ~/.hermes/skills/phone-ranking-toolkit
```

### 更新
```bash
git -C ~/.hermes/skills/phone-ranking-toolkit pull --ff-only
```

### 验证
```bash
cd ~/.hermes/skills/phone-ranking-toolkit
python3 -B -m unittest discover -s tests -v  # 如果有测试
```

## 运行时配置

### 环境变量
- `ANTUTU_RANKING_DIR`：榜单数据目录（默认 `/Volumes/MyD/Hermes/榜单`）
- `PLAYWRIGHT_BROWSERS_PATH`：Playwright 浏览器路径

### 依赖
- Python 3.9+
- Playwright（用于网页抓取）
- 相关 Python 包（见 requirements.txt）

## 注意事项

1. **官网抓取限制**：部分品牌官网（如 nubia、魅族、摩托罗拉）反爬严重，需要降级策略
2. **数据一致性**：双库必须同时更新，保持原子性
3. **参数验证**：所有参数必须经过官网核验，不能依赖搜索摘要
4. **进度汇报**：批量扩库时只在启动和完成时汇报，中间静默执行

## 相关资源

- 安兔兔官网：https://www.antutu.com/
- 品牌官网：小米、荣耀、一加、OPPO、vivo、realme
- 数据来源：安兔兔月度榜单、品牌官网参数页