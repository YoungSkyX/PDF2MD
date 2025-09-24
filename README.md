# PDF2MD

Convert PDFs into clean, well-structured Markdown using DeepSeek/OpenAI.

将 PDF 转换为清晰、结构化的 Markdown，使用 DeepSeek/OpenAI。

- Extracts text from PDFs with `pypdf`
- Splits long documents into chunks for reliable LLM processing
- Generates Markdown notes(headings, lists, code blocks, and LaTeX)
- Batch mode for converting all PDFs in a folder

---

- 使用 `pypdf` 提取 PDF 文本
- 将较长文档拆分为块，以便稳定地发送给大模型处理
- 生成 Markdown 笔记（标题、列表、代码块与 LaTeX 公式）
- 支持批量将文件夹内所有 PDF 转换

## 1. Folder layout 文件结构
- `pdf_files/`: put your input PDFs here
- `markdown_files/`: generated Markdown files
- `pdf_to_markdown.py`: main script
- `.env.example`: example environment file

---

- `pdf_files/`：将输入 PDF 放在此目录下
- `markdown_files/`：生成的 Markdown 文件输出到此目录
- `pdf_to_markdown.py`：主脚本
- `.env.example`：环境变量示例文件

## 2. Requirements 依赖
- Python 3.9+ (Windows, macOS, or Linux)
- An API key for DeepSeek/OpenAI compatible endpoint

---

- Python 3.9 及以上（支持 Windows、macOS、Linux）
- 需要 DeepSeek/OpenAI 兼容接口的 API Key

> Dependencies are listed in `requirements.txt`.

> 依赖在 `requirements.txt` 中列出。

## 3. Quick start 快速开始 (Windows/PowerShell)
1. Copy the example env file and set your key:

    复制示例环境文件并设置密钥：
```powershell
Copy-Item .env.example .env
# Edit .env and set DEEPSEEK_API_KEY=sk-...
```

**change the file `.env.example`**

**修改`.env.example`**

2. Install dependencies (use either Conda or venv):

    安装依赖（使用 Conda 或 venv）

- Conda
```powershell
conda create -n PDF2MD python=3.10 -y
conda activate PDF2MD
pip install -r requirements.txt
```
- Or built-in venv
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

3. Put PDFs into `pdf_files/` and run:

    将 PDFs 放入 `pdf_files/` 并运行
```powershell
# Convert all PDFs
python .\pdf_to_markdown.py --all

# Convert a single file
python .\pdf_to_markdown.py --file "MySlides.pdf"

# Convert all and comment out processed PDFs
python .\pdf_to_markdown.py --all --comment-out
```

Tip: On Windows you can also adapt `Start.bat` to your setup (ensuring the Python path matches your folder structure).

提示：在 Windows 下你也可以根据需要调整 `Start.bat`，确保 Python 环境/路径正确。

## 4. Configuration 配置
The script reads environment variables from (in order):
- `.env` in the current working directory
- Parent `.env`
- `deepseek.env` in the project root

Required:
- `DEEPSEEK_API_KEY`: your API key

Optional:
- `DEEPSEEK_API_BASE`: API base URL (default `https://api.deepseek.com`)
- `DEEPSEEK_MODEL`: model name (default `deepseek-chat`)

## 5. CLI options 命令行参数
```text
--file, -f         Convert a single PDF under pdf_files

--all              Convert all PDFs under pdf_files

--model            Model name (env default: DEEPSEEK_MODEL or deepseek-chat)

--chunk-size       Chunk size in characters (default 12000)

--overlap          Overlap between chunks in characters (default 400)

--suffix           Output file suffix (default .md, e.g., .mdx)

--comment-out      After successful conversion, rename processed PDFs to '*.pdf.done'
```

Output files are saved to `markdown_files/`, named after the PDF (e.g., `MySlides.md`).

输出文件保存在 `markdown_files/`，文件名基于原 PDF（例如 `MySlides.md`）。

## 6. Notes & limitations
- Text extraction relies on a selectable text layer. Scanned/image-only PDFs need OCR first (e.g., run OCR to PDF with text before using this tool).
- LLM calls may incur cost and be rate-limited; adjust `--chunk-size`/`--overlap` to balance quality, speed, and cost.
- Mathematical formulas are emitted in LaTeX within `$...$` or `$$...$$`.
- The results may not be perfect and may require manual fine-tuning.

---

- 文本提取依赖 PDF 中可选取的文本层。仅图片/扫描的 PDF 需要先做 OCR（将文本写入 PDF）后再使用该工具。
- 大模型调用可能产生费用并受速率限制；可通过调整 `--chunk-size`/`--overlap` 在质量、速度和成本间权衡。
- 数学公式以 LaTeX 形式输出，使用 `$...$` 或 `$$...$$` 包裹。
- 结果可能并非完美，通常需要人工微调。

## Troubleshooting 故障排查
- "No DEEPSEEK_API_KEY found": create `.env` (or `deepseek.env`) and set `DEEPSEEK_API_KEY`.
- "File not found": ensure the file exists under `pdf_files/` and the name matches (including extension).
- Empty or partial output: some PDFs have poor text extraction; try OCR or a different PDF source.

---

- “No DEEPSEEK_API_KEY found”：创建 `.env`（或 `deepseek.env`）并设置 `DEEPSEEK_API_KEY`。
- “File not found”：确认文件存在于 `pdf_files/` 且文件名（含后缀）正确。
- 输出为空或不完整：部分 PDF 的文本提取效果差，建议先做 OCR 或更换 PDF 源。

