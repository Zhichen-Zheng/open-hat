from pathlib import Path

from fpdf import FPDF

from config import CONFIG


def _find_font() -> str:
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        "/Library/Fonts/Arial Unicode.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return path
    raise FileNotFoundError("Arial Unicode font not found.")


def _read_report_text(report_path: Path) -> str:
    if not report_path.exists():
        raise FileNotFoundError(f"Missing report: {report_path}")
    return report_path.read_text(encoding="utf-8")


def _add_images(pdf: FPDF, image_paths: list[Path]) -> None:
    for image in image_paths:
        if not image.exists():
            continue
        pdf.add_page()
        pdf.set_font("ArialUnicode", "", 12)
        pdf.cell(0, 10, f"图表：{image.name}", ln=True)
        pdf.ln(4)
        pdf.image(str(image), x=10, y=25, w=190)


def main() -> None:
    report_path = CONFIG.output_dir / "full_report.md"
    output_pdf = CONFIG.output_dir / "full_report.pdf"

    font_path = _find_font()
    text = _read_report_text(report_path)

    pdf = FPDF()
    pdf.add_page()
    pdf.add_font("ArialUnicode", "", font_path, uni=True)
    pdf.set_font("ArialUnicode", "", 12)
    pdf.multi_cell(0, 6, text)

    image_paths = [
        CONFIG.output_dir / "price_bbands.png",
        CONFIG.output_dir / "macd.png",
        CONFIG.output_dir / "kdj.png",
        CONFIG.output_dir / "equity_curve.png",
    ]
    _add_images(pdf, image_paths)

    pdf.output(str(output_pdf))
    print(f"[DONE] PDF saved: {output_pdf}")


if __name__ == "__main__":
    main()
