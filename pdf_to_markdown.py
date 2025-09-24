import os
import sys
import time
import argparse
from pathlib import Path
from typing import List, Optional, Any

from dotenv import load_dotenv
from tqdm import tqdm
from pypdf import PdfReader

from openai import OpenAI

BASE_DIR = Path(__file__).resolve().parent
PDF_DIR = BASE_DIR / "pdf_files"
MD_DIR = BASE_DIR / "markdown_files"

DEFAULT_CHUNK_SIZE = 12000
DEFAULT_CHUNK_OVERLAP = 400
MODEL_FALLBACK = "deepseek-chat"

def ensure_dirs():
	PDF_DIR.mkdir(parents=True, exist_ok=True)
	MD_DIR.mkdir(parents=True, exist_ok=True)
	
# process the pdf
def read_pdf_text(pdf_path: Path) -> List[str]:
	reader = PdfReader(str(pdf_path))
	pages: List[str] = []
	for page in reader.pages:
		text = page.extract_text() or ""
		pages.append(text.replace("\r", "\n").rstrip())
	return pages

def chunk_text(text: str, chunk_size: int = DEFAULT_CHUNK_SIZE, overlap: int = DEFAULT_CHUNK_OVERLAP) -> List[str]:
	if chunk_size <= 0:
		return [text]
	if not text:
		return []
	chunks: List[str] = []
	start = 0
	n = len(text)
	while start < n:
		end = min(start + chunk_size, n)
		chunks.append(text[start:end])
		if end == n:
			break
		start = max(0, end - overlap)
	return chunks

# prompt
def build_system_prompt() -> str:
	return (
		"You are a professional teaching assistant. Convert the given PDF slide content into clear, well-structured Markdown notes. Follow these rules strictly:\n\n"
		"Output format requirements:\n"
		"1. Hierarchy:\n"
		"- Use #, ##, ### for title levels to represent chapters, sections, and key points.\n"
		"- Use lists (- or 1.) and indentation to express hierarchical relationships.\n"
		"- Use **bold** to highlight important points. You may use <span style=\"color:...\">...</span> for emphasis if the renderer supports it.\n\n"
		"2. Content handling:\n"
		"- Keep core knowledge: concepts, formulas, principles, code examples; remove decorative wording, layout hints, watermarks, headers/footers, and page numbers.\n"
		"- Write formulas in LaTeX inside $...$ or $$...$$.\n"
		"- Keep code indentation and put code examples in fenced blocks with a language tag.\n\n"
		"3. Logical refinement:\n"
		"- Integrate slide bullets into coherent teaching notes; optionally add a short \"Summary\" at the end of each section.\n"
		"- Provide brief explanations or examples for difficult points and common pitfalls; avoid meaningless repetition.\n\n"
		"4. Style:\n"
		"- Professional, and clear. Use correct technical terms from the original PDF.\n"
		"- Produce teaching notes rather than page-by-page transcription; do not fabricate facts.\n\n"
		"Generation requirements:\n"
		"- Preserve paragraph order and original heading levels (#, ##, ###) where possible; you may add numbering like 1.0, 1.1 to improve readability.\n"
		"- Express lists, tables, formulas, and code using standard Markdown whenever possible.\n"
		"- If chunking causes sentence breaks, maintain continuity and continue appropriately in the next chunk (without inventing new facts).\n\n"
		"Example structure:\n"
		"# X. Title\n"
		"Short intro\n"
		"## X.X Sub-title A\n"
		"* Point AA\n"
		"* Point AB\n"
		"### X.X.X Sub-section\n"
		"- Detailed points\n\n"
		"## X.X Sub-title B\n"
		"* Point BA\n"
		"* Point BB\n"
		"Strictly follow the above rules and convert the input text into high-quality, structured Markdown teaching notes."
	)

# call ai
def call_gpt(client: Any, model: str, content: str, retry: int = 3, sleep: float = 2.0) -> str:
	last_err: Optional[Exception] = None
	for i in range(retry):
		try:
			resp = client.chat.completions.create(
				model=model,
				messages=[
					{"role": "system", "content": build_system_prompt()},
					{"role": "user", "content": f"请将以下内容转换为 Markdown：\n\n{content}"},
				],
				temperature=0.2,
			)
			return resp.choices[0].message.content or ""
		except Exception as e:
			last_err = e
			time.sleep(sleep * (i + 1))
	if last_err:
		raise last_err
	return ""

# pdf to markdown
def convert_pdf_to_markdown(
	pdf_path: Path,
	client: Any,
	model: str = MODEL_FALLBACK,
	chunk_size: int = DEFAULT_CHUNK_SIZE,
	overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> str:
	pages = read_pdf_text(pdf_path)
	full_text = "\n\n".join(pages)

	chunks = chunk_text(full_text, chunk_size=chunk_size, overlap=overlap)
	md_parts: List[str] = []
	with tqdm(total=len(chunks), desc=f"Processing {pdf_path.name}", unit="chunk", dynamic_ncols=True) as pbar:
		for idx, chunk in enumerate(chunks, start=1):
			prefix = f"Document: {pdf_path.stem}, chunk {idx}/{len(chunks)}. If a sentence is incomplete, continue in the next chunk.\n\n"
			md_chunk = call_gpt(client, model, prefix + chunk)
			md_parts.append(md_chunk.strip())
			pbar.set_postfix({"chunk": f"{idx}/{len(chunks)}", "chars": len(chunk)})
			pbar.update(1)

	md = "\n\n".join(md_parts).strip()

	title = f"# {pdf_path.stem}\n"
	if not md.startswith("# "):
		md = title + "\n" + md
	return md

# save markdown
def save_markdown(content: str, out_path: Path) -> None:
	out_path.parent.mkdir(parents=True, exist_ok=True)
	out_path.write_text(content, encoding="utf-8")

# rename processed pdf to skip next runs
def comment_out_pdf(pdf_path: Path) -> Optional[Path]:
	"""Rename a processed PDF to '<name>.pdf.done' (or with timestamp if exists)."""
	try:
		if not pdf_path.exists():
			return None
		target = pdf_path.with_name(pdf_path.name + ".done")
		if target.exists():
			stamp = time.strftime("%Y%m%d-%H%M%S")
			target = pdf_path.with_name(f"{pdf_path.name}.done.{stamp}")
		pdf_path.rename(target)
		return target
	except Exception:
		return None

# comfirm api
def get_client() -> Any:
	if OpenAI is None:
		raise RuntimeError("The 'openai' package is not installed. Please install required packages, e.g.: pip install python-dotenv pypdf openai tqdm")
	api_key = os.getenv("DEEPSEEK_API_KEY") or os.getenv("OPENAI_API_KEY")
	if not api_key:
		raise RuntimeError("No DEEPSEEK_API_KEY (or OPENAI_API_KEY) found in environment variables. Please configure it and run again.")
	base_url = os.getenv("DEEPSEEK_API_BASE", "https://api.deepseek.com")
	return OpenAI(api_key=api_key, base_url=base_url)

# read ALL
def list_pdfs() -> List[Path]:
	return sorted(PDF_DIR.glob("*.pdf"))

def main():
	# 依次尝试加载环境：当前工作目录的 .env、项目根目录 .env、backend/deepseek.env
	# 注意：argparse 的默认值依赖环境变量，应在 load_dotenv 之后计算
	load_dotenv()
	load_dotenv((BASE_DIR.parent / ".env"))
	load_dotenv((BASE_DIR / "deepseek.env"))
	ensure_dirs()

	parser = argparse.ArgumentParser(description="Convert PDF files into Markdown notes")
	group = parser.add_mutually_exclusive_group(required=True)
	group.add_argument("--file", "-f", type=str, help="Specify a single PDF filename (under pdf_files)")
	group.add_argument("--all", action="store_true", help="Batch convert all PDFs under pdf_files")
	# Read default model after loading .env
	model_default = os.getenv("DEEPSEEK_MODEL", MODEL_FALLBACK)
	parser.add_argument("--model", type=str, default=model_default, help="DeepSeek/OpenAI model name, e.g. deepseek-chat")
	parser.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE, help="Chunk size (characters)")
	parser.add_argument("--overlap", type=int, default=DEFAULT_CHUNK_OVERLAP, help="Overlap between adjacent chunks (characters)")
	parser.add_argument("--suffix", type=str, default=".md", help="Output file suffix, default .md")
	parser.add_argument(
		"--comment-out",
		action="store_true",
		help="After successful conversion, rename processed PDFs to '*.pdf.done' so they are skipped next runs",
	)
	args = parser.parse_args()

	# get the ai model
	client = get_client()

	# choose files
	targets: List[Path] = []
	if args.all:
		targets = list_pdfs()
		if not targets:
			print(f"No PDF files found in {PDF_DIR}.")
			sys.exit(1)
	else:
		pdf_path = (PDF_DIR / args.file).resolve()
		if not pdf_path.exists():
			print(f"File not found: {pdf_path}")
			sys.exit(1)
		targets = [pdf_path]

	# start pdf to md
	for pdf in targets:
		try:
			md = convert_pdf_to_markdown(
				pdf_path=pdf,
				client=client,
				model=args.model,
				chunk_size=args.chunk_size,
				overlap=args.overlap,
			)
			out_file = (MD_DIR / f"{pdf.stem}{args.suffix}").resolve()
			save_markdown(md, out_file)
			print(f"Saved: {out_file}")
			if args.comment_out:
				new_path = comment_out_pdf(pdf)
				if new_path:
					print(f"Commented out: {new_path}")
				else:
					print(f"Warning: failed to comment out {pdf}")
		except KeyboardInterrupt:
			print("Interrupted by user.")
			sys.exit(130)
		except Exception as e:
			print(f"Failed to process {pdf.name}: {e}")
			
if __name__ == "__main__":
	main()