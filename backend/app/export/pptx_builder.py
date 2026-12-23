from __future__ import annotations

import io

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

from ..models import Lecture


THEME_PALETTES = {
    "indigo": (RGBColor(15, 23, 42), RGBColor(99, 102, 241), RGBColor(226, 232, 240), RGBColor(148, 163, 184)),
    "emerald": (RGBColor(6, 30, 27), RGBColor(16, 185, 129), RGBColor(236, 253, 245), RGBColor(167, 243, 208)),
    "slate": (RGBColor(17, 24, 39), RGBColor(56, 189, 248), RGBColor(241, 245, 249), RGBColor(148, 163, 184)),
    "academic": (RGBColor(248, 250, 252), RGBColor(67, 56, 202), RGBColor(15, 23, 42), RGBColor(71, 85, 105)),
}


def build_pptx_bytes(lecture: Lecture, theme: str = "indigo") -> bytes:
    """Generates a cleanly spaced 16:9 PowerPoint (.pptx) deck with zero text overlap."""
    bg_color, accent_color, text_color, muted_color = THEME_PALETTES.get(theme, THEME_PALETTES["indigo"])
    is_light = theme == "academic"

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    slides = lecture.presentation_slides or []
    total = len(slides)

    for idx, slide_data in enumerate(slides):
        slide = prs.slides.add_slide(blank_layout)

        bg = slide.background
        fill = bg.fill
        fill.solid()
        fill.fore_color.rgb = bg_color

        # Top accent stripe
        stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.12))
        stripe.fill.solid()
        stripe.fill.fore_color.rgb = accent_color
        stripe.line.fill.background()

        # Course & slide metadata chip
        meta_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.42), Inches(9.5), Inches(0.35))
        meta_tf = meta_box.text_frame
        meta_tf.word_wrap = True
        p = meta_tf.paragraphs[0]
        ref = slide_data.timestamp_ref or (slide_data.citation.label if slide_data.citation else "")
        p.text = f"LEARNEASY  •  {lecture.course_code}" + (f"  •  REF: {ref}" if ref else "")
        p.font.size = Pt(11)
        p.font.bold = True
        p.font.color.rgb = accent_color

        # Slide number top-right
        num_box = slide.shapes.add_textbox(Inches(11.3), Inches(0.42), Inches(1.2), Inches(0.35))
        num_p = num_box.text_frame.paragraphs[0]
        num_p.text = f"{idx + 1} / {total}"
        num_p.font.size = Pt(12)
        num_p.font.color.rgb = muted_color

        # Title + Subtitle inside ONE flowing text frame so they NEVER overlap
        header_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.95), Inches(11.7), Inches(1.55))
        htf = header_box.text_frame
        htf.word_wrap = True

        tp = htf.paragraphs[0]
        tp.text = slide_data.title
        is_long_title = len(slide_data.title) > 42
        tp.font.size = Pt(26 if is_long_title else (32 if idx == 0 else 28))
        tp.font.bold = True
        tp.font.color.rgb = text_color
        tp.space_after = Pt(6)

        if slide_data.subtitle:
            sp = htf.add_paragraph()
            sp.text = slide_data.subtitle
            sp.font.size = Pt(15)
            sp.font.color.rgb = muted_color
            sp.space_after = Pt(4)

        # Bullet points positioned cleanly below header
        body_top = 2.65 if is_long_title else 2.45
        bullets_box = slide.shapes.add_textbox(Inches(0.9), Inches(body_top), Inches(11.4), Inches(3.15))
        btf = bullets_box.text_frame
        btf.word_wrap = True
        for b_idx, bullet in enumerate(slide_data.bullets):
            bp = btf.paragraphs[0] if b_idx == 0 else btf.add_paragraph()
            bp.text = f"▸  {bullet}"
            bp.font.size = Pt(17)
            bp.font.color.rgb = text_color
            bp.space_after = Pt(12)

        # Key takeaway banner
        card_color = RGBColor(238, 242, 255) if is_light else RGBColor(30, 41, 59)
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(5.85), Inches(11.7), Inches(1.05))
        card.fill.solid()
        card.fill.fore_color.rgb = card_color
        card.line.color.rgb = accent_color
        card.line.width = Pt(1.0)

        tk_box = slide.shapes.add_textbox(Inches(1.05), Inches(6.02), Inches(11.2), Inches(0.75))
        tk_tf = tk_box.text_frame
        tk_tf.word_wrap = True
        tk_p = tk_tf.paragraphs[0]
        tk_p.text = f"KEY TAKEAWAY:  {slide_data.key_takeaway}"
        tk_p.font.size = Pt(13)
        tk_p.font.bold = True
        tk_p.font.color.rgb = accent_color if is_light else text_color

        if slide_data.speaker_notes:
            notes_slide = slide.notes_slide
            notes_slide.notes_text_frame.text = slide_data.speaker_notes

    stream = io.BytesIO()
    prs.save(stream)
    return stream.getvalue()


def build_notes_markdown(lecture: Lecture) -> str:
    """Renders the lecture's study notes as downloadable Markdown."""
    lines = [
        f"# {lecture.title}",
        f"**Course:** {lecture.course_code} | **Instructor:** {lecture.instructor} | **Type:** {lecture.type.upper()}",
        "",
        "## Overview",
        lecture.notes.overview,
        "",
        "## Key Takeaways",
    ]
    for tk in lecture.notes.key_takeaways:
        lines.append(f"- {tk}")

    lines.extend(["", "## Study Topics"])
    for topic in lecture.notes.topics:
        lines.append(f"### {topic.title} (`{topic.citation.label}`)")
        lines.append(topic.summary)
        lines.append("")
        for b in topic.bullets:
            lines.append(f"- {b}")
        if topic.eli5_explanation:
            lines.append(f"\n> **Simple Analogy (ELI5):** {topic.eli5_explanation}")
        lines.append("")

    if lecture.notes.formulas:
        lines.append("## Key Formulas")
        for f in lecture.notes.formulas:
            lines.append(f"### {f.name} (`{f.citation.label}`)")
            lines.append(f"`{f.formula}`")
            lines.append(f"\n{f.explanation}\n")

    lines.append("## Study Checklist")
    for item in lecture.notes.checklist:
        mark = "x" if item.done else " "
        lines.append(f"- [{mark}] {item.text} (`{item.citation.label}`)")

    return "\n".join(lines) + "\n"
