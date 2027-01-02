# MangaLetter 漫字 · 0.1.0

[English](README.en.md) · [Agent 操作说明](SKILL.md) · [MIT](LICENSE)

给一张图或一组漫画添加用户写好的台词。看图的 Agent 标注主体与留白，CLI 测量字形、搜索整页布局并导出透明层。原图只读。全部计算在本地完成，无 GUI、OCR、翻译或绘图模型。

## 跑通一个两页样例

需要 Python 3.10+、[依赖](requirements.txt) 和有权用于作品的本地中文字体。未随包分发字体。以下 PowerShell 命令从仓库根目录运行，按实际情况替换字体与私有输出路径。若环境缺少依赖，可自行在虚拟环境运行 `python -m pip install -r requirements.txt`。

```powershell
$env:PYTHONUTF8="1"
$env:MANGALETTER_FONT="C:/Windows/Fonts/NotoSansSC-VF.ttf"
$out="D:/Codex/MangaLetter/outputs"
$manifest=python -B mangaletter.py demo $env:MANGALETTER_FONT $out
$pages=python -B mangaletter.py build $manifest $out
$pages
$project=Join-Path (($pages[0] | ConvertFrom-Json).path) project.json
python -B mangaletter.py edit $project examples/move.json $out
python -B mangaletter.py replay $project $out
$env:TMPDIR=$out
python -B -m unittest -v
```

demo 用几何图形生成两张 832 × 1176 的灯塔插画及对应清单。每次导出按页打印一行 JSON，path 指向独立目录。先看 final.png，再用 phone.png 检查默认缩至 390px 宽的效果。小图不会放大。frames.png、letters.png 和 overlay.png 分别是气泡、文字和合并透明层。project.json 存在且命令报告页成功后才视为完成。失败返回非零，检查 stderr 和已成功页，批量不是原子事务。

## 编写清单

使用 UTF-8 JSON，路径相对清单目录或为绝对路径。单图也使用 pages 数组。可在每页加 sha256 锁定文件，推荐像 demo 一样提供。仅接受正常方向的 8 位静态 RGB/RGBA PNG 或 RGB JPEG。建议使用 sRGB，程序保留 ICC 数据，不执行色彩空间转换。

```json
{
  "series": "海湾",
  "fonts": ["NotoSansSC-VF.ttf"],
  "style": {"preset":"dialog"},
  "pages": [{
    "id":"bay0", "source":"bay0.png", "flow":"rtl",
    "protect":[[96,310,564,778]],
    "bubbles":[
      {"id":"a","text":"看……是灯塔！","prefer":[695,130]},
      {"id":"b","text":"已经18:30了。","style":{"direction":"horizontal","preset":"dark"}}
    ]
  }]
}
```

- 坐标从左上角起算，单位为原图像素。protect 必填，每项为左、上、右、下，右下不含。明确检查无保护对象时才用空数组。margin 默认宽度的 2.5% 且至少 4px，显式值至少 3px。
- bubbles 数组决定顺序。flow 为 rtl 或 ltr，控制同一高度带的气泡推进方向。下一个框的顶部需至少下移一个 margin。prefer 是期望中心，at 是固定左上角，tail 是绝对尾尖，null 去尾。云形不支持尾巴。需要锁定分列时沿用工程 layout.lines 中的词组数数组。
- style 按系列、页、气泡依次覆盖同名字段，显式属性优先于预设。preset 可用 dialog、dark、whisper、thought、burst、caption、hand。shape 为 round、box、cloud、burst 或 hand。无箭头手绘可选 hand 并省略 tail。fill、border、ink 用 RGB 色值，alpha 为填充不透明度 0–255，wave 为轮廓波动 0–0.05。
- direction 为 rtl 或 ltr 竖排，horizontal 横排。size 默认约画宽 3%。weight 指定字体字重，可变字体默认选接近 400 的值，静态字体使用自身字重。bold 是额外笔画扩展，stroke、pad、gap、leading 分别控制轮廓线宽、内边距、字距及行列距，单位均为整数像素。
- fonts 按顺序提供 TTF/OTF 或 TTC 首个字面，按整个词组查 cmap，缺字报错。只处理单段台词，常用中文标点用竖排兼容字形，英文字母组和长数字侧转，短数字直立。禁则覆盖常见标点，未实现完整 CLREQ、复杂文字整形或 emoji 组合。请目检实际字形。

## 手机字号与分列

清单顶层可写 `"phone":{"width":390,"min_size":11.5}`，这也是默认值。显示字号按原图字号乘以预览宽度与画宽之比计算，倍率最多为 1。832px 宽的图至少需要 25px 字号。低于下限会报错，增大内边距无效。这个下限是排版起点，实际字重、设备和背景仍需目检。只有用户明确同意特殊小字时才下调 min_size。旧工程未记录 phone 时也应用默认门槛。

左右两种竖排都优先把 2–6 个非空白字符的短句放在一列，标点计入长度。程序先为整页寻找安全的单列位置，必要时回到前面的气泡重新选位。没有可行组合时，才逐步允许短句按语义分列。它不会为了单列缩字、压字距或越过保护区。若搜索预算耗尽仍无解，会明确报错。横排和长句沿用原有分行规则，整页重新布局时位置可能变化。指定 lines 或重放旧工程时保留既定分列。

程序从前后两个方向尝试分列，优先保留常用短语、标点停顿和均衡的列长。它不理解任意专名。要固定“再等一下。”为“再等 / 一下。”，在该气泡写 `"lines":[2,3]`。普通汉字和单个标点各算一项，连续英文、数字时间和连续省略号等按完整词组计数。分列不得违反禁则。已有工程可查看 layout.cells 中的 raw 确认计数。

## 修改与参考样图

edit 接受旧工程、补丁 JSON 和输出根目录。例见 [下移示例](examples/move.json)。补丁用 id 定位，支持 at、tail、text、style。修改字号可写 `{"id":"b","style":{"size":30}}`。修改 preset 会重新应用预设外观。锁定其他气泡，冲突时保留旧版。回退直接重放旧工程。工程保存源图与字体绝对路径及摘要，迁移时在副本中改路径，保留相同文件与摘要。跨系统精确重放还需相同渲染环境。工程含台词与本机路径，勿公开。

用 `python -X utf8 -B mangaletter.py sample sample.json` 读取参考图。下例仅说明字段，请按真实图片替换矩形。fill、ink、border 采样可见 RGB 中位值。glyph 的框高近似字号，shape 由看图者判断，字体名与透明度未知。将结果的 style 合入清单前核对比例与字形。

```json
{"source":"ref.png","fill":[30,30,40,40],"ink":[50,60,52,66],"border":[20,40,22,45],"glyph":[45,50,70,75],"shape":"round"}
```

## 适用边界

适合短对白和少量气泡。位置候选来自网格、保护框边缘和间隙中心，整页回溯最多考察 150000 次候选组合，亮度边缘只估算细节密度。尾巴按整个外接框避让，可能拒绝可行解。选位时用原图实际底色逐个检查文字边距及合成对比度（阈值 4.5）。底色仍透明、对比不足或文字贴边时继续尝试其他候选。固定 at 时只换分列，不会换位置。若失败，检查具体保护框、字号、位置、颜色和顺序。不会自动缩字、擦除已有气泡、导入图库或上传。手机图只是尺寸模拟，最终可读性仍需用户在实际设备和作品上确认。
