# 更新打印件

在仓库根目录使用 uv 和 Python 3.11 或更新版本构建，依赖声明在脚本内。

    uv run tools/build-pdfs.py --course 组合数学
    python3 tools/check-counts.py

组合数学按合订清单从 XML 和离线原件生成一份 A4 PDF。各分册在临时目录排版，合订成功后更新本课 `print/` 内的唯一成品。调整顺序后，脚本会重算总目录、分册目录、纸质页码和 PDF 书签。缺少原件时，构建会显示路径。 [合订清单](../组合数学/src/print-pack.json) · [组合数学资料来源](../组合数学/references/来源.md)

本班 PPT 使用 Microsoft PowerPoint 原生 PDF。构建复用 `references/原件/PowerPoint导出/` 中与原稿同名的 PDF。缓存缺失或过期时，macOS 会通过 AppleScript 在 PowerPoint 的本地容器里打开临时副本，显示所有隐藏页并导出。合订前核对总张数，第 1 份在 PDF 中去掉蓝底并将浅色文字改为深色。清单中的 `extra_slide_margins` 以 PDF 点为单位扩展指定幻灯片的左、右裁切边界，以收回已有的越界内容。四份统一去白边后按 A4 每页八张排列，索引保留原稿张号。

PDF 原件可在合订清单的分组中指定 `page_grid`，按「列数、行数」排列。教材、天津大学讲义和出版社样章用 `[2, 2]`，格间用细线分隔。启用 `trim_white_margins` 时，构建用 Poppler 的 `pdftoppm` 测量可见内容范围，再按该范围裁切和缩放 PDF 原页。扫描教材的 `scan_edge_mm` 按左、下、右、上的顺序指定已核实的空边宽度，测量时跳过该区域内的扫描痕迹。

索引条目按 `标题 | 检索词 | 分册编号:起页-止页` 填写。多个去处用逗号分隔。PPT 用原稿张号，教材用原书印刷页码，其余分册用本次收录版本的内部页码。合订时自动换算并检查总册链接。 [索引条目](../组合数学/src/topic-index.txt)

其他课程可分别通过 `--course` 指定。省略 `--course` 会构建全部课程，包括依赖本地原件的组合数学。

macOS 默认使用系统简体黑体。在其他系统上，将 `HANDBOOK_FONT` 和 `HANDBOOK_BOLD_FONT` 分别指向简体中文常规和粗体 TrueType 字体文件。

每个 XML `<page>` 对应一张 A4。其 `label`、`keywords` 和 `color` 用于分册索引。行内公式写成 `<m>n^2</m>`，独立公式用 `<eq>...</eq>`。公式支持 MathText 语法及答案方框 `\boxed{...}`。分册内的页码引用用 `<pageref first="1" last="3"/>`，构建时自动换算为合订页码。XML 文本中的 `<` 和 `&` 分别写成 `&lt;` 和 `&amp;`。

用 Poppler 将成品渲染为 PNG 检查打印效果。

    pdftoppm -f 1 -l 1 -png -r 144 "组合数学/print/组合数学期末开卷资料.pdf" /tmp/combinatorics-contents
