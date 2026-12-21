# 阅页 · 本地文档识别与图像问答

在同一网页上识别文档、校对文字，再分别用小型语言模型读文字和多模态模型看图。使用公开的预训练模型，推理在本机 CPU 上完成。网页只监听 `127.0.0.1:8505`，无需云端 API 密钥。

## 用 Codex 运行

下载并解压项目，在 Codex 本地模式中打开包含 `run.py` 的文件夹，或在 Codex 云端选择本项目的 GitHub 仓库。可直接输入以下任务。

> 阅读 AGENTS.md，运行项目的 demo，核对 PDF 文字页、扫描页和 PNG 的识别结果，给我生成的 HTML 报告。如果在本机运行，再启动交互网页并验证能访问。

| 场景 | 在项目根目录运行 | 结果 |
| --- | --- | --- |
| 无界面演示 | `python run.py demo` | 提取 PDF 文字，运行真实 OCR，核对样例时间和地点 |
| 本机交互网页 | `python run.py serve` | 运行服务并尝试打开本机浏览器，按 Ctrl+C 退出 |
| 本机验证全部功能 | `python run.py demo --models` | 在文档测试之后调用已有千问与 LLaVA，打印回答 |
| 云端依赖准备 | `python3 run.py setup` | 在云端环境设置的 Setup script 中填写此命令 |

- 建议使用 Python 3.12。Windows 可将命令中的 `python` 替换为 `py -3.12`，Linux 或 macOS 可用 `python3`。
- 演示命令不要求图形界面。运行结束后可打开 `output/report.html`，报告内嵌样例图片，可以离线查看。结构化输出为 `output/results.json`。每次演示都会更新这两个文件。
- 若使用 Codex 云端环境，设置阶段需要可以安装 requirements.txt 中的依赖。云端容器有自己的本机地址，无法直接使用学生电脑上的 Ollama 和模型。老师若要现场操作网页、询问文档和图片，请在装有 Ollama 的电脑上运行本项目。无需 OpenAI API 密钥。
- 报告中的通过项仅代表指定字段核对通过。默认演示不会下载或运行 Ollama 模型。加上 `--models` 后会尝试两次实际推理，模型缺失时会明确报告。

## 在 Windows 上启动

1. 安装 64 位 [Python](https://www.python.org/downloads/windows/) 和 [Ollama](https://ollama.com/download/windows)。建议 Python 3.12。若已经装好，直接继续。
2. 解压整个项目，在解压出来的文件夹中双击 **start.bat**。首次启动会在当前目录创建独立的 `.venv` 并联网安装依赖和 OCR 组件。保留黑色窗口。
3. 浏览器会打开 [本机文档助手](http://127.0.0.1:8505/)。打开后会显示两页示例通知的第一页。也可在 TRAE 打开项目目录后，在 PowerShell 运行 `.\start.bat`。
4. 点击“开始提问”时程序会查询本机 Ollama。如果模型确实缺少，会提示下载大小并征求确认。已下载到默认位置的千问和原独立目录的 LLaVA 可复用。无需同时打开两个旧网页。
5. 用完在启动窗口按 Ctrl+C。只退出本项目启动的 Ollama 子进程，已存在的本地服务保留。

依赖和模型齐备后可断网演示。首次联网下载时，问答和识别使用的文件不会作为下载参数提交给模型仓库。上传的原件只在内存中处理。保存校对结果请点“导出 TXT”，刷新网页会清空操作状态。

## 课堂演示

| 操作 | 核对项目 |
| --- | --- |
| 选择“通知 PDF” | 第一页直接读出文字层。讲座在 12 月 23 日 14:00，教学楼 302 教室。 |
| 点击页码右侧的箭头 | 第二页为扫描图，自动改用 RapidOCR。核对 12 月 25 日 09:30、图书馆 205 室。 |
| 选择“文字理解”，点击“开始提问” | 千问根据可编辑的识别文字作答。再问“参加活动需要带什么？”并核对笔记本电脑这一要求。 |
| 选择“扫描图” | 单独识别 PNG，修改文字后可复制或导出，检查 OCR 有没有漏字。 |
| 选择“人物照片”，点击“开始提问” | LLaVA 只接收画面和问题。可问“人物穿的衣服是什么颜色？画面右下方是什么物品？”并根据橙色航天服和头盔核对。 |

示例通知为虚构教学材料。表格中的描述用于人工核对，程序不会将参考答案拼入问题。可把问题改为“文中有没有写报名费用？”，观察模型在信息缺失时是否会编造答案。

## 模块分工

- `documents.py` 使用 PDFium 提取文字和渲染页面。没有文字层的页面或普通图片会调用 [RapidOCR](https://pypi.org/project/rapidocr/3.10.1/) 的检测、方向分类和文字识别模型。Word 读取 DOCX 正文段落和表格内的文字，TXT 支持 UTF-8 和 GB18030。
- `models.py` 调用本机 Ollama。文字理解使用 [Qwen2.5 0.5B](https://ollama.com/library/qwen2.5:0.5b)，图像理解使用 [LLaVA 7B](https://ollama.com/library/llava:7b)。每次提问独立，文字提问只使用校对后的文字或选区，图像提问只使用当前页图像。两种模式都会设置 `num_gpu=0`，并在推理前后检查 `/api/ps` 的 `size_vram`。
- `app.py` 和 `index.html` 提供本地服务、文件预览、识别校对、问答及导出。PDF 每次处理一页。OCR 与生成请求排队限制为一次一个任务。
- `launch.py`、`requirements.txt` 和 `start.bat` 管理本项目的运行环境。`samples/` 中包含两页 PDF、扫描图和 NASA 公开图片，人物图片来自 [scikit-image astronaut](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.astronaut)。

## 单独测试

首次启动成功后，在项目文件夹打开 PowerShell。第一条命令测试 PDF 和真实 OCR。第二条还会调用两个已安装的本地模型，等待回答后请人工核对。请勿一边运行测试一边操作网页。

```powershell
.\.venv\Scripts\python.exe -X utf8 check.py
.\.venv\Scripts\python.exe -X utf8 check.py --models
```

## 使用范围与排查

- 支持 PDF、DOCX、TXT、PNG、JPG、WEBP。文件最大 20 MB，TXT 最大 2 MB，图片最大 3200 万像素。PDF 按页预览，含少量文字和扫描图的混合页面可点“重新 OCR”。Word 中的嵌入图片请先另存为 PDF。加密 PDF 请使用有权打开的无密码副本。
- 文字理解每次最多 1500 字，超长时用鼠标选中需要分析的片段再提问。程序支持常见印刷体，不保证恢复手写公式、复杂表格或原始排版。模型可能误读数字或编造细节，请对照原件核实。
- 模型首次使用会检查本机 11434 和 11435 两个端口。千问优先使用 11434，LLaVA 优先使用 11435 和 `%LOCALAPPDATA%\LLaVA_Local\models`。若你刚才已经下载过模型却提示重新下载，可先取消，打开原来能用的模型程序后再提问。
- OCR 无需 Ollama。若仅问答报错，请检查 Ollama 是否安装、端口是否可用和内存是否充足。首次 CPU 推理可能较慢。若依赖安装失败，先确认 Python 版本及网络，保留错误信息再重试。
- GitHub 提交可用原始压缩包解压后的源码和示例，保留 samples 目录。不要上传个人文件、虚拟环境、缓存或模型权重。

