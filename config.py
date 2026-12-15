OUT_DIR = "out"
CSV_DIR = "csv"
PNG_DIR = "png"
SVG_DIR = "svg"
PNG_PATH = f"{OUT_DIR}/{PNG_DIR}"
SVG_PATH = f"{OUT_DIR}/{SVG_DIR}"
CSV_PATH = f"{OUT_DIR}/{CSV_DIR}"
DEFAULT_SCALE = 2
DEFAULT_WIDTH = 640
DEFAULT_HEIGHT = 420
CACHE_DIR = "queries"
USE_CACHED_IMG = False
SAVE_SVG = True
SAVE_PNG = True
TYPE_LABEL_MAP = {
    "article": "Articolo",
    "dataset": "Dataset",
    "Software": "Software",
    "dataset/software": "Dataset e Software",
    "monograph": "Monografia",
    "conference_item": "Documento relativo a convegno o altro evento",
    "book_section": "Estratto da libro",
    "preprint/working paper": "Preprint o Working Paper"
}