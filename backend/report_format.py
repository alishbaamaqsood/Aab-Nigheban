"""
Small helpers that turn result tables into readable Markdown reports
(docs/*.md). They render as tables on GitHub / VS Code preview and stay
readable as plain text.
"""


def num(v, digits: int = 3) -> str:
    """Readable number: fixed decimals, scientific only for very small/large values."""
    if v is None:
        return "–"
    if isinstance(v, int):
        return str(v)
    if v == 0:
        return "0"
    a = abs(v)
    if a < 10 ** -(digits - 1) or a >= 1e6:
        return f"{v:.2e}"
    return f"{v:.{digits}f}"


def pct(v, digits: int = 1) -> str:
    return "–" if v is None else f"{v:.{digits}f}%"


def table(headers: list[str], rows: list[list], align: str | None = None) -> str:
    """Markdown table. align: one char per column, 'l' or 'r' (default: first left, rest right)."""
    align = align or "l" + "r" * (len(headers) - 1)
    cells = [[str(c) for c in r] for r in rows]
    widths = [max(len(h), *(len(r[i]) for r in cells)) if cells else len(h) for i, h in enumerate(headers)]

    def line(vals):
        out = []
        for v, w, a in zip(vals, widths, align):
            out.append(v.ljust(w) if a == "l" else v.rjust(w))
        return "| " + " | ".join(out) + " |"

    sep = "| " + " | ".join(("-" * (w - 1) + ":") if a == "r" else ("-" * w) for w, a in zip(widths, align)) + " |"
    return "\n".join([line(headers), sep] + [line(r) for r in cells])


class Report:
    """Collects Markdown blocks: title, intro, summary bullets, sections with tables and notes."""

    def __init__(self, title: str, intro: str):
        self.parts = [f"# {title}", "", intro.strip(), ""]

    def summary(self, bullets: list[str]):
        self.parts += ["## Main results", ""] + [f"- {b}" for b in bullets] + [""]

    def section(self, title: str, what: str = "", tbl: str = "", takeaway: str = ""):
        self.parts += [f"## {title}", ""]
        if what:
            self.parts += [what.strip(), ""]
        if tbl:
            self.parts += [tbl, ""]
        if takeaway:
            self.parts += [f"**What this shows:** {takeaway.strip()}", ""]

    def text(self, md: str):
        self.parts += [md.strip(), ""]

    def render(self) -> str:
        return "\n".join(self.parts).rstrip() + "\n"


def save(text: str, path: str | None):
    if path:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)


def show(text: str):
    """Print even on a Windows console that cannot show symbols like π (they become '?')."""
    import sys
    enc = sys.stdout.encoding or "utf-8"
    print(text.encode(enc, errors="replace").decode(enc, errors="replace"))
