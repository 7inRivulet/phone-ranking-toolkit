# Ad-hoc 数据库验证脚本

扩库完成后用此脚本验证数据质量。**这是 ad-hoc 数据校验，不是单元测试套件**。

## 用法

```python
import json, tempfile
from pathlib import Path

KB = Path("/Volumes/MyD/Hermes/榜单/specs/phone_specs.json")
RAW = Path("/Volumes/MyD/Hermes/榜单/specs/phone_raw.json")

# 写到 OS-safe tempfile
tmp = tempfile.NamedTemporaryFile(
    mode='w', suffix='.log', prefix='hermes-verify-',
    dir='/var/folders/9x/vhmrslgs4sj1z3b76ztxn_z00000gn/T',
    delete=False
)
log_path = tmp.name
lines = []

def log(msg):
    print(msg)
    lines.append(msg)

# 1. 两个文件存在且有效
assert KB.exists() and RAW.exists()
kb = json.loads(KB.read_text())
raw = json.loads(RAW.read_text())
log("✓ Both JSON files valid")

# 2. 设备计数一致
kb_devices = {k for k in kb if k != '_meta'}
raw_devices = {k for k in raw if k != '_meta'}
assert len(kb_devices) == len(raw_devices)
log(f"✓ Device count: {len(kb_devices)}")

# 3. 异常值检测
issues = []
for name, entry in kb.items():
    if name == '_meta': continue
    res = entry.get('resolution', '')
    if res:
        try:
            w, h = res.replace('×','x').split('x')
            if int(w) > 4000 or int(h) > 4000:
                issues.append(f"BAD resolution: {name}={res}")
        except: pass
    rr = entry.get('refresh_rate', '')
    if rr:
        try:
            if int(rr.replace('Hz','')) > 200:
                issues.append(f"BAD refresh_rate: {name}={rr}")
        except: pass
    sz = entry.get('screen_size', '')
    if sz and '英' not in sz:
        issues.append(f"BAD screen_size: {name}={sz}")

if issues:
    log(f"✗ {len(issues)} anomalies:")
    for i in issues: log(f"  {i}")
    raise SystemExit(1)
log("✓ 0 data anomalies")

# 4. 原始文本质量
complete = sum(1 for k in raw_devices if len(raw[k].get('raw_text','')) > 500)
flat = sum(1 for k in raw_devices if 0 < len(raw[k].get('raw_text','')) <= 500)
empty = sum(1 for k in raw_devices if not raw[k].get('raw_text',''))
log(f"✓ Raw: {complete} complete, {flat} flat, {empty} empty")

# 5. 字段覆盖率
fields = ['screen_size', 'screen_type', 'resolution', 'refresh_rate',
          'processor', 'battery', 'ram', 'rom', 'price']
total = len(kb_devices)
for f in fields:
    filled = sum(1 for k in kb_devices if kb[k].get(f))
    log(f"  {f:<15} {filled:>3}/{total} ({filled/total*100:.1f}%)")

# 6. 品牌分布
brands = {}
for name in kb_devices:
    b = kb[name].get('brand', 'Unknown')
    brands[b] = brands.get(b, 0) + 1
log(f"\nBrands ({len(brands)}):")
for b, c in sorted(brands.items(), key=lambda x: -x[1]):
    log(f"  {b:<12} {c:>3}")

# 7. 交叉一致性
missing = kb_devices - raw_devices
extra = raw_devices - kb_devices
assert not missing and not extra
log("✓ Structured ↔ raw cross-check consistent")

tmp.write('\n'.join(lines))
tmp.close()
log(f"\nLog: {log_path}")
```

## 验证项清单

1. ✅ 两个 JSON 文件有效
2. ✅ 设备数一致
3. ✅ 0 个异常值（分辨率 >4000 / 刷新率 >200 / 屏幕缺"英"）
4. ✅ 原始文本质量分布
5. ✅ 字段覆盖率
6. ✅ 品牌分布
7. ✅ 结构化 ↔ 原始交叉一致

## 清理

```bash
rm -v /var/folders/9x/vhmrslgs4sj1z3b76ztxn_z00000gn/T/hermes-verify-*.log
```

## 为什么是 ad-hoc 不是单元测试

- 这是数据采集 + 验证流程，不是应用代码
- 爬虫需要真实 HTTP 抓取，单元测试需要 mock，意义不大
- 产出物是 JSON 数据库，验证标准是数据质量
- Ad-hoc 校验是合适的手段
