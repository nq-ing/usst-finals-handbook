# 更新打印件

Markdown 是源稿。保留分页注释，手册的纸质页码由浏览器生成。章节名、关键词与标签配色在构建脚本中维护，目录和 PDF 书签使用同一份配置。

在仓库根目录运行以下命令。需要 Python 3.9+、Pandoc、Chrome 或 Chromium 131+，pypdf 5+，以及可打印的简体中文字体。

    python3 -m pip install 'pypdf>=5'
    python3 tools/build-pdfs.py
    python3 tools/check-counts.py

没有系统 Pandoc 时，可用 uv 临时提供 Pandoc。

    uv run --no-project --with pypandoc-binary --with pypdf python tools/build-pdfs.py

非标准路径下的 Chrome 可以通过 CHROME_BIN 指定。渲染后抽查横向公式、表格、页码、目录跳转、PDF 书签、右侧标签和彩色打印效果。速查手册若改了分页，需要同步更新首页索引和课程 README。
