#!/usr/bin/env python3
"""Проверка папки перед тем, как ей поделиться.

Ищет: слова из вашего стоп-списка, почты, телефоны, длинные номера (карты, ИНН,
паспорта), похожие на ключи строки, внутренние адреса и слова, которые часто
означают выгрузку данных людей. Каждую находку разбирайте руками.

Запуск:
    python3 scripts/privacy_check.py <папка> [--stoplist путь] [--allow путь]

--stoplist  файл: одна строка = одно слово или фраза (регистр не важен).
            Держите его ВНЕ папки, которой делитесь.
--allow     файл с допустимыми находками (одна строка = точный текст находки),
            например ваша публичная почта.
Код выхода: 0 — находок нет, 1 — есть находки.
"""
import argparse, os, re, sys

TEXT_EXT = {".md", ".txt", ".csv", ".json", ".yml", ".yaml", ".toml", ".py", ".js", ".ts",
            ".html", ".css", ".sh", ".command", ".sql", ".ini", ".cfg", ".env", ""}
SKIP_DIRS = {".git", "node_modules", "venv", ".venv", "__pycache__"}
# файлы самого шаблона, где эти слова стоят как правила, а не как данные
SKIP_FILES = {"privacy_check.py", "privacy.md", "stoplist.example.txt"}

PATTERNS = [
    ("почта", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
    ("телефон", re.compile(r"(?<![\w])(?:\+\d{1,3}[\s\-()]*)?\(?\d{3}\)?[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}(?![\w])")),
    ("длинный номер", re.compile(r"(?<!\d)\d(?:[ \-]?\d){9,18}(?!\d)")),
    ("похоже на ключ", re.compile(r"\b(?:sk-[A-Za-z0-9_\-]{16,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|xox[abpr]-[A-Za-z0-9\-]{10,}|ya29\.[\w\-]{20,}|AIza[0-9A-Za-z_\-]{30,}|eyJ[\w\-]{10,}\.[\w\-]{10,}\.[\w\-]{10,})")),
    ("приватный ключ", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("внутренний адрес", re.compile(r"\b(?:localhost|127\.0\.0\.1|10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|[\w-]+\.(?:local|internal|corp|lan))\b")),
    ("признак данных людей", re.compile(r"(?i)\b(?:user_?id|personid|паспорт\w*|снилс|инн\b|выгрузк\w* (?:пользовател|клиент)\w*|база (?:пользовател|клиент)\w*)")),
]

def load_list(path):
    if not path:
        return []
    if not os.path.isfile(path):
        sys.exit(f"Не нашла файл: {path}. Проверьте путь.")
    with open(path, encoding="utf-8") as f:
        return [l.strip() for l in f if l.strip() and not l.lstrip().startswith("#")]

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--stoplist")
    ap.add_argument("--allow")
    a = ap.parse_args()
    # слова от 5 букв ищем как начало слова, чтобы ловить падежи: «Петров» найдёт «Петровым»
    stop = [(w, re.compile(r"(?<!\w)" + re.escape(w) + (r"" if len(w) >= 5 else r"(?!\w)"), re.I)) for w in load_list(a.stoplist)]
    allow = set(load_list(a.allow))
    found = 0
    for root, dirs, files in os.walk(a.folder):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            path = os.path.join(root, name)
            if os.path.splitext(name)[1].lower() not in TEXT_EXT or name in SKIP_FILES:
                continue
            try:
                lines = open(path, encoding="utf-8").read().splitlines()
            except (UnicodeDecodeError, OSError):
                continue
            for n, line in enumerate(lines, 1):
                hits = [("стоп-список", m.group(0)) for w, rx in stop for m in rx.finditer(line)]
                hits += [(cat, m.group(0)) for cat, rx in PATTERNS for m in rx.finditer(line)]
                seen = set()
                for cat, text in hits:
                    digits = re.sub(r"\D", "", text)
                    if text in allow or (cat == "длинный номер" and digits in seen):
                        continue
                    if cat == "телефон":
                        seen.add(digits)
                    found += 1
                    print(f"{path}:{n}: [{cat}] {text}")
    print(f"\nНаходок: {found}. " + ("Разберите каждую руками." if found else "Шаблонных утечек не найдено. Смысловые проверьте глазами по rules/privacy.md."))
    sys.exit(1 if found else 0)

if __name__ == "__main__":
    main()
