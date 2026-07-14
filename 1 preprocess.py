import html
import re
import unicodedata
from pathlib import Path

import pandas as pd


files = [
    r"data/1.parquet",
    r"data/2.parquet",
    r"data/3.parquet",
]

output_csv = Path(r"data/cleaned_books.csv")


START_RE = re.compile(
    r"\*\*\*\s*START OF (?:THE|THIS) PROJECT GUTENBERG EBOOK.*?\*\*\*",
    re.I | re.S
)
END_RE = re.compile(
    r"\*\*\*\s*END OF (?:THE|THIS) PROJECT GUTENBERG EBOOK.*?\*\*\*",
    re.I | re.S
)

LEADING_PATTERNS = [
    re.compile(r"^\s*The Project Gutenberg eBook,.*?(?:\n\s*\n|$)", re.I | re.S),
    re.compile(r"^\s*This eBook is for the use of anyone anywhere at no cost.*?(?:\n\s*\n|$)", re.I | re.S),
    re.compile(r"^\s*Title:\s*.*?(?:\n\s*\n|$)", re.I | re.S),
    re.compile(r"^\s*Author:\s*.*?(?:\n\s*\n|$)", re.I | re.S),
    re.compile(r"^\s*Release Date:\s*.*?(?:\n\s*\n|$)", re.I | re.S),
    re.compile(r"^\s*Language:\s*.*?(?:\n\s*\n|$)", re.I | re.S),
    re.compile(r"^\s*Character set encoding:\s*.*?(?:\n\s*\n|$)", re.I | re.S),
    re.compile(r"^\s*(?:Produced by|E-text prepared by).*?(?:\n\s*\n|$)", re.I | re.S),
    re.compile(r"^\s*Transcriber's note:.*?(?:\n\s*\n|$)", re.I | re.S),
    re.compile(r"^\s*Note:\s*.*?(?:\n\s*\n|$)", re.I | re.S),
]

FOOTER_PHRASES = [
    "End of the Project Gutenberg",
    "End of Project Gutenberg",
    "Project Gutenberg Literary Archive Foundation",
    "Project Gutenberg-tm eBooks are often created",
    "Project Gutenberg-tm",
    "Most people start at our Web site",
    "Most people start at our website",
    "This Web site includes information about Project Gutenberg",
    "This website includes information about Project Gutenberg",
]

ILLUSTRATION_PATTERNS = [
    re.compile(r"(?im)^\s*\[Illustration:[^\n]*\]\s*$"),
    re.compile(r"(?im)^\s*\[Frontispiece:[^\n]*\]\s*$"),
    re.compile(r"(?im)^\s*\[Picture:[^\n]*\]\s*$"),
]

CATALOG_TOKEN_RE = re.compile(
    r"\b(?:8vo|4to|16mo|18mo|12mo|cloth|gilt|illustrated|illustrations|"
    r"vols?\.|vol\.|edition|guineas?|price|net|boards|paper|post\s+8vo|"
    r"demy\s+8vo|crown\s+8vo|royal\s+8vo|imperial\s+16mo)\b",
    re.I
)

PRICE_TOKEN_RE = re.compile(
    r"\b(?:\d+\s*s\.?\s*\d*\s*d?\.?|\d+\s*d\.?|\d+\s*guineas?|\$\d+(?:\.\d+)?)\b",
    re.I
)

TOC_HEADER_RE = re.compile(r"(?im)^\s*(?:contents|table of contents)\.?\s*$")
ILLUS_HEADER_RE = re.compile(r"(?im)^\s*(?:illustrations|list of illustrations)\.?\s*$")

TITLE_LIKE_RE = re.compile(r"^[A-Z][A-Z0-9'’.,;:!?()\- ]{3,}$")
ROMAN_RE = re.compile(r"^(?:[IVXLCDM]+|\d+)\.?$", re.I)
CHAPTER_HEADING_RE = re.compile(r"^(?:chapter|book|part)\s+(?:[IVXLCDM]+|\d+)\.?(?:\s+.*)?$", re.I)
ROMAN_TITLE_RE = re.compile(r"^(?:[IVXLCDM]+|\d+)\s+[A-Z].*$")
ITALIC_TITLE_RE = re.compile(r"^_[^_]{2,}_$")


def normalize_basic(text: str) -> str:
    if not isinstance(text, str):
        return ""
    text = html.unescape(text)
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("—", " ")
    text = text.replace("–", " ")
    text = text.replace("―", " ")
    text = text.replace("“", '"').replace("”", '"')
    text = text.replace("‘", "'").replace("’", "'")
    text = text.replace("…", "...")
    text = text.replace("\ufeff", "")
    text = re.sub(r"[\u200b-\u200f\u2060]+", "", text)
    text = text.replace("\t", " ")
    text = re.sub(r"[ ]{2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def fix_escaped_utf8_sequences(text: str) -> str:
    if not isinstance(text, str) or not text:
        return ""
    if re.search(r"(\\x[0-9a-fA-F]{2}){2,}", text):
        try:
            repaired = text.encode("utf-8", errors="ignore").decode("unicode_escape")
            repaired = repaired.encode("latin1", errors="ignore").decode("utf-8", errors="ignore")
            text = repaired
        except Exception:
            pass
    return text


def fix_mojibake_latin1_utf8(text: str) -> str:
    if not isinstance(text, str) or not text:
        return ""
    suspicious = ("Ã", "Â", "â€", "â€™", "â€œ", "â€\x9d", "â€“", "â€”", "æ", "œ")
    if any(x in text for x in suspicious):
        try:
            repaired = text.encode("latin1", errors="ignore").decode("utf-8", errors="ignore")
            if repaired and repaired.count("�") <= text.count("�"):
                text = repaired
        except Exception:
            pass
    return text


def repair_text_encoding(text: str) -> str:
    text = fix_escaped_utf8_sequences(text)
    text = fix_mojibake_latin1_utf8(text)
    return text


def remove_inline_formatting(text: str) -> str:
    if not isinstance(text, str):
        return ""
    text = re.sub(r"_([^_\n]+)_", r"\1", text)
    text = re.sub(r"\*{1,2}([^*\n]+)\*{1,2}", r"\1", text)
    return text


def remove_inline_footnote_markers(text: str) -> str:
    if not isinstance(text, str):
        return ""
    text = re.sub(r"\[(\d{1,3})\]", " ", text)
    text = re.sub(
        r"\[(illustration|frontispiece|picture|plate):[^\]]*\]",
        " ",
        text,
        flags=re.I,
    )
    return text


def is_residual_heading_line(line: str) -> bool:
    s = line.strip()
    if not s:
        return False
    if re.fullmatch(r"(?i)(?:[ivxlcdm]+|\d{1,4})\.?", s):
        return True
    if re.fullmatch(r"(?i)(chapter|book|part)\s+(?:[ivxlcdm]+|\d+)\.?(?:\s+.*)?", s):
        return True
    if re.fullmatch(r"(?i)(contents|table of contents|illustrations|list of illustrations)\.?", s):
        return True
    if re.fullmatch(r"[A-Z][A-Z0-9'’.,;:!?()\- ]{2,}\s+\d{1,4}", s):
        return True
    if (
        len(s) <= 80
        and len(s.split()) <= 10
        and any(ch.isalpha() for ch in s)
        and s.upper() == s
        and not re.search(r"[a-z]", s)
    ):
        return True
    if re.fullmatch(r"(?i)\[(illustration|frontispiece|picture|plate):[^\]]*\]", s):
        return True
    if re.fullmatch(r"[*=_\-~·•#\s]{5,}", s):
        return True
    if re.fullmatch(r"\[\d{1,3}\]\s+.*", s):
        return True
    if re.fullmatch(r"(page\s+)?\d{1,4}", s, flags=re.I):
        return True
    return False


def remove_residual_noise_lines(text: str) -> str:
    if not isinstance(text, str):
        return ""
    lines = text.split("\n")
    kept = []
    for line in lines:
        if is_residual_heading_line(line):
            continue
        kept.append(line)
    return "\n".join(kept)


def merge_wrapped_lines(text: str) -> str:
    if not isinstance(text, str):
        return ""
    lines = text.split("\n")
    paragraphs = []
    buffer = []
    for line in lines:
        s = line.strip()
        if not s:
            if buffer:
                paragraphs.append(" ".join(buffer).strip())
                buffer = []
            continue
        buffer.append(s)
    if buffer:
        paragraphs.append(" ".join(buffer).strip())
    return "\n\n".join(paragraphs)


def normalize_newlines(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = "\n".join(line.rstrip() for line in text.split("\n"))
    return text


def remove_explicit_markers(text: str) -> str:
    text = normalize_newlines(text)
    m1 = START_RE.search(text)
    if m1:
        text = text[m1.end():]
    m2 = END_RE.search(text)
    if m2:
        text = text[:m2.start()]
    return text.strip()


def remove_leading_boilerplate(text: str, max_rounds: int = 20) -> str:
    text = text.lstrip()
    for _ in range(max_rounds):
        changed = False
        for pat in LEADING_PATTERNS:
            m = pat.match(text)
            if m:
                text = text[m.end():].lstrip()
                changed = True
        if not changed:
            break
    return text


def strip_illustration_lines(text: str) -> str:
    text = normalize_newlines(text)
    for pat in ILLUSTRATION_PATTERNS:
        text = pat.sub("", text)
    return text


def remove_decorative_separator_lines(text: str) -> str:
    lines = text.split("\n")
    out = []
    for ln in lines:
        s = ln.strip()
        if re.fullmatch(r"[*=_\-~·•\s]{5,}", s or ""):
            continue
        out.append(ln)
    return "\n".join(out)


def is_catalog_line(line: str) -> bool:
    s = line.strip()
    if len(s) < 8:
        return False
    token_hits = len(CATALOG_TOKEN_RE.findall(s))
    price_hits = len(PRICE_TOKEN_RE.findall(s))
    semis = s.count(";")
    commas = s.count(",")
    if token_hits >= 2:
        return True
    if token_hits >= 1 and price_hits >= 1:
        return True
    if price_hits >= 1 and (semis >= 1 or commas >= 3):
        return True
    if semis >= 2 and any(k in s.lower() for k in ["vol", "cloth", "illustrated", "edition"]):
        return True
    return False


def remove_footer_without_marker(text: str, tail_window: int = 50000) -> str:
    if len(text) <= tail_window:
        tail = text
        offset = 0
    else:
        tail = text[-tail_window:]
        offset = len(text) - tail_window
    positions = []
    tail_lower = tail.lower()
    for phrase in FOOTER_PHRASES:
        pos = tail_lower.find(phrase.lower())
        if pos != -1:
            positions.append(offset + pos)
    if positions:
        text = text[:min(positions)]
    return text.rstrip()


def remove_publisher_catalog_tail(text: str, lookback_lines: int = 800) -> str:
    lines = text.split("\n")
    start_idx = max(0, len(lines) - lookback_lines)
    for i in range(start_idx, len(lines)):
        window = lines[i:i + 12]
        if len(window) < 8:
            continue
        hits = sum(is_catalog_line(ln) for ln in window)
        if hits >= 5:
            return "\n".join(lines[:i]).rstrip()
    return text


def remove_the_end_tail(text: str) -> str:
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        s = ln.strip()
        if s.upper() == "THE END":
            tail = "\n".join(lines[i + 1:i + 16]).strip()
            if re.search(r"(?im)^\s*by\s+[A-Z]", tail) or re.search(
                r"(?i)(company|publisher|press|new york|london)", tail
            ):
                return "\n".join(lines[:i]).rstrip()
    return text


def is_toc_like_line(s: str) -> bool:
    s = s.strip()
    if not s:
        return False
    if re.match(r"^.+?\s{2,}\d+\s*$", s):
        return True
    if CHAPTER_HEADING_RE.match(s):
        return True
    if ROMAN_TITLE_RE.match(s) and len(s) <= 150:
        return True
    if TITLE_LIKE_RE.match(s) and len(s.split()) <= 14 and len(s) <= 120:
        return True
    return False


def remove_named_front_block(
    text: str,
    header_regex: re.Pattern,
    min_hits: int = 4,
    search_window: int = 30000
) -> str:
    text = normalize_newlines(text)
    for _ in range(3):
        head = text[:search_window]
        m = header_regex.search(head)
        if not m:
            break
        start = m.start()
        after = text[m.end():]
        lines = after.split("\n")
        hits = 0
        consumed = 0
        blank_run = 0
        for line in lines:
            s = line.strip()
            consumed += len(line) + 1
            if not s:
                blank_run += 1
                if hits >= min_hits and blank_run >= 2:
                    break
                continue
            blank_run = 0
            if header_regex is ILLUS_HEADER_RE:
                if len(s) <= 160:
                    hits += 1
                    continue
                break
            if is_toc_like_line(s):
                hits += 1
                continue
            if len(s) <= 120 and hits == 0:
                continue
            if hits >= min_hits:
                break
            else:
                break
        if hits >= min_hits:
            text = (text[:start] + text[m.end() + consumed:]).lstrip()
        else:
            break
    return text


def remove_inline_contents_blob(text: str, search_window: int = 12000) -> str:
    head = text[:search_window]
    m = re.search(r"(?i)\bcontents\b", head)
    if not m:
        return text
    tail = text[m.end():m.end() + 4000]
    chapter_hits = len(re.findall(r"(?i)\bchapter\s+(?:[ivxlcdm]+|\d+)\b", tail))
    illus_hits = len(re.findall(r"(?i)\billustrations?\b", tail))
    if chapter_hits >= 3 or (chapter_hits >= 1 and illus_hits >= 1):
        after = text[m.end():]
        candidates = [
            mm.start()
            for mm in re.finditer(r"(?i)\bchapter\s+(?:[ivxlcdm]+|\d+)\b", after[:15000])
        ]
        if candidates:
            cut = m.start()
            text = text[:cut] + after[max(candidates):]
    return text


def remove_front_matter_blocks(text: str) -> str:
    text = remove_inline_contents_blob(text)
    text = remove_named_front_block(text, TOC_HEADER_RE, min_hits=4)
    text = remove_named_front_block(text, ILLUS_HEADER_RE, min_hits=3)
    return text


def looks_like_prose_paragraph(s: str) -> bool:
    s = s.strip()
    if not s:
        return False
    if len(s) < 180:
        return False
    words = s.split()
    if len(words) < 25:
        return False
    alpha = [ch for ch in s if ch.isalpha()]
    if not alpha:
        return False
    lower_ratio = sum(ch.islower() for ch in alpha) / len(alpha)
    return lower_ratio > 0.45


def is_body_heading_line(s: str) -> bool:
    s = s.strip()
    if not s:
        return False
    return (
        CHAPTER_HEADING_RE.match(s) is not None
        or ROMAN_RE.match(s) is not None
        or ROMAN_TITLE_RE.match(s) is not None
        or ITALIC_TITLE_RE.match(s) is not None
    )


def find_body_start_by_lines(text: str, max_lines: int = 400) -> int | None:
    text = normalize_newlines(text)
    lines = text.split("\n")
    offsets = []
    cur = 0
    for ln in lines:
        offsets.append(cur)
        cur += len(ln) + 1
    limit = min(max_lines, len(lines))
    for i in range(limit):
        s = lines[i].strip()
        if not is_body_heading_line(s):
            continue
        heading_block = [s]
        for j in range(i + 1, min(i + 8, limit)):
            sj = lines[j].strip()
            if not sj:
                continue
            heading_block.append(sj)
            short_heading_like = sum(
                is_body_heading_line(x) or (TITLE_LIKE_RE.match(x) is not None and len(x) <= 120)
                for x in heading_block
            )
            if short_heading_like >= 5:
                break
            if looks_like_prose_paragraph(sj):
                return offsets[i]
    return None


def fallback_first_prose(text: str, search_window: int = 30000) -> int | None:
    head = text[:search_window]
    pos = 0
    for ln in head.split("\n"):
        s = ln.strip()
        if looks_like_prose_paragraph(s):
            return pos + ln.find(s)
        pos += len(ln) + 1
    return None


def trim_to_body_start(text: str) -> str:
    pos = find_body_start_by_lines(text)
    if pos is not None and pos > 0:
        return text[pos:].lstrip()
    pos = fallback_first_prose(text)
    if pos is not None and pos > 0:
        return text[pos:].lstrip()
    return text


def finalize_whitespace(text: str) -> str:
    text = normalize_newlines(text)
    text = re.sub(r"(?m)^[ \t]+$", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def clean_book_text(text: str) -> str:
    if not isinstance(text, str):
        return ""
    text = remove_explicit_markers(text)
    text = strip_illustration_lines(text)
    text = remove_leading_boilerplate(text)
    text = remove_front_matter_blocks(text)
    text = trim_to_body_start(text)
    text = remove_footer_without_marker(text)
    text = remove_the_end_tail(text)
    text = remove_publisher_catalog_tail(text)
    text = remove_decorative_separator_lines(text)
    text = finalize_whitespace(text)
    return text


def clean_for_word2vec(text: str) -> str:
    if not isinstance(text, str):
        return ""
    text = normalize_basic(text)
    text = repair_text_encoding(text)
    text = remove_inline_formatting(text)
    text = remove_inline_footnote_markers(text)
    text = remove_residual_noise_lines(text)
    text = merge_wrapped_lines(text)
    text = text.lower()
    text = re.sub(r"[^\S\n]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = text.strip()
    return text


if __name__ == "__main__":
    frames = []

    for file in files:
        file_path = Path(file)
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在: {file}")

        df = pd.read_parquet(file_path)
        print(f"读取成功: {file_path.name} -> {df.shape}")

        if "text" not in df.columns:
            raise ValueError(f"{file} 中没有 text 列，实际列名为: {df.columns.tolist()}")

        frames.append(df)

    all_df = pd.concat(frames, ignore_index=True)
    print(f"\n合并后维度: {all_df.shape}")
    print("列名:", all_df.columns.tolist())

    all_df = all_df.copy()
    all_df["cleanedtext"] = (
        all_df["text"]
        .fillna("")
        .astype(str)
        .apply(lambda x: clean_for_word2vec(clean_book_text(x)))
    )

    before_rows = len(all_df)
    all_df = all_df[all_df["cleanedtext"].str.strip().ne("")].copy()
    after_rows = len(all_df)

    print(f"\n删除 cleanedtext 为空的行数: {before_rows - after_rows}")
    print(f"保留行数: {after_rows}")

    all_df.to_csv(output_csv, index=False, encoding="utf-8-sig")
    print(f"\n已保存到: {output_csv}")