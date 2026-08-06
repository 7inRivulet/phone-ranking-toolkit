# Phone Ranking Toolkit

手机榜单写作工具包：整合安兔兔榜单写作、官网参数抓取注意事项和批量扩库流程。

## 包含技能

1. **antutu-ranking**：安兔兔榜单写作（好评榜、性价比榜、性能榜、偏好榜）
2. **phone-site-scraping-quirks**：官网参数页抓取注意事项（小米/荣耀/一加/OPPO/vivo/realme）
3. **phone-spec-expansion**：批量扩展手机参数知识库流程

## 功能特性

### 榜单写作
- 支持四类安兔兔榜单：好评榜、性价比榜、性能榜、用户偏好榜
- 自动从 Excel/XLSX 或榜单图片提取数据
- 逐机官网配置核验与双库更新
- 月度对比与变化追踪
- 按唯一 profile 写稿，确保格式一致

### 参数抓取
- 针对不同品牌官网的抓取策略
- 懒加载页面处理（小米、荣耀等）
- 反爬降级策略（nubia、魅族、摩托罗拉等）
- 屏幕类型推断规则（AMOLED/OLED/LCD）

### 批量扩库
- 从官网导航页自动发现机型
- Playwright 批量抓取参数
- 异常数据检测与验证
- 进度汇报与批次控制

## 安装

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
# 如果有测试
python3 -B -m unittest discover -s tests -v
```

## 使用方法

### 榜单写作
1. 准备数据：Excel 文件、榜单图片或安兔兔月度数据
2. 运行写作流程：按照 antutu-ranking 技能的 Step 1-5
3. 核验与交付：逐台核对参数，保存稿件

### 批量扩库
1. 机型发现：从官网导航页提取机型列表
2. 参数抓取：Playwright 批量抓取参数页
3. 数据验证：异常检测与字段覆盖率统计
4. 保存入库：更新双库（phone_specs.json + phone_raw.json）

### 官网抓取
1. 品牌识别：根据 URL 推断品牌
2. 抓取策略：选择适合品牌的抓取方式
3. 参数提取：解析页面文本，提取关键参数
4. 异常处理：反爬降级、懒加载处理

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

## 运行时配置

### 环境变量
- `ANTUTU_RANKING_DIR`：榜单数据目录（默认 `/Volumes/MyD/Hermes/榜单`）
- `PLAYWRIGHT_BROWSERS_PATH`：Playwright 浏览器路径

### 依赖
- Python 3.9+
- Playwright（用于网页抓取）
- 相关 Python 包（见 requirements.txt）

## 注意事项

1. **官网抓取限制**：部分品牌官网反爬严重，需要降级策略
2. **数据一致性**：双库必须同时更新，保持原子性
3. **参数验证**：所有参数必须经过官网核验，不能依赖搜索摘要
4. **进度汇报**：批量扩库时只在启动和完成时汇报，中间静默执行

## 相关资源

- 安兔兔官网：https://www.antutu.com/
- 品牌官网：小米、荣耀、一加、OPPO、vivo、realme
- 数据来源：安兔兔月度榜单、品牌官网参数页

## 许可证

MIT License