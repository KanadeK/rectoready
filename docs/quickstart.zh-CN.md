# RectoReady 中文快速开始

RectoReady 用于在 OCR 之前核对装订册的拍摄完整性：你先声明实体叶片，
它生成确定的拍摄顺序；拍摄后再用 CSV 和真实文件进行核对。源照片不会被
改名、移动或修改。

## 安装

支持 Python 3.11–3.14。在仓库目录中可以直接安装：

```console
python -m pip install .
rectoready --version
```

正式 v0.1.0 也可从 GitHub Release 的 wheel 安装；该版本不发布到 PyPI。

## 60 秒示例

```console
rectoready plan examples/field-notes/manifest.json --out output/plan
rectoready reconcile examples/field-notes/manifest.json examples/field-notes/complete.csv --capture-root examples/field-notes/captures --out output/reconcile
```

成功时会得到 8 个拍摄位，并输出 `reconcile.json`、`rename.csv` 和一个可
直接打开的 `report.html`。`rename.csv` 只是建议，不会被自动执行。

## 实际使用

先生成一份可编辑的实体叶片清单：

```console
rectoready init --volume-id my-volume --leaves 24 --output volume.json
```

修改每个正面/背面的标签，并按需加入“展开折页”等额外拍摄。随后执行：

```console
rectoready plan volume.json --out output/plan
```

按 `shot-list.csv` 拍摄，再制作 UTF-8 CSV：

```csv
filename,shot_id
IMG_1001.pgm,shot-0001
IMG_1002.pgm,shot-0002
```

最后核对：

```console
rectoready reconcile volume.json captures.csv --capture-root captures --out output/reconcile
```

- 退出码 `0`：核对完整。
- 退出码 `1`：报告有效，但存在缺拍、重复、乱序、缺文件等问题。
- 退出码 `2`：输入或 I/O 无法形成可信报告，请按 `Fix:` 修复。

当前版本仅支持从左到右的装订册结构；不识别页码，不执行 OCR，也不检查
清晰度、分辨率、曝光或裁切质量。完整格式见
[formats-and-repairs.md](formats-and-repairs.md)。
