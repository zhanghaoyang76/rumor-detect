import os
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "downloads")


def generate_strategy_doc(rumor_text: str, rumor_type: str, confidence: float,
                          risk_level: str, strategy: str, spread_range: str = "",
                          official_info: dict = None) -> str:
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    doc = Document()

    style = doc.styles['Normal']
    style.font.name = 'Microsoft YaHei'
    style.font.size = Pt(11)

    title = doc.add_heading('气象谣言防控策略报告', level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in title.runs:
        run.font.color.rgb = RGBColor(102, 126, 234)

    doc.add_paragraph()

    table = doc.add_table(rows=4, cols=2, style='Light Grid Accent 1')
    cells = table.rows[0].cells
    cells[0].text = '识别内容'
    cells[1].text = rumor_text
    cells = table.rows[1].cells
    cells[0].text = '谣言类型'
    cells[1].text = rumor_type
    cells = table.rows[2].cells
    cells[0].text = '置信度'
    cells[1].text = f'{confidence:.1%}'
    cells = table.rows[3].cells
    cells[0].text = '风险等级'
    cells[1].text = risk_level

    for row in table.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(11)

    if official_info and official_info.get("found"):
        doc.add_heading('官方发布信息', level=2)
        p = doc.add_paragraph()
        p.add_run('该内容已在官方平台发布，属于非谣言信息：').bold = True
        if official_info.get("publish_time"):
            doc.add_paragraph(f'发布时间：{official_info["publish_time"]}')
        if official_info.get("platform"):
            doc.add_paragraph(f'发布平台：{official_info["platform"]}')
        if official_info.get("url"):
            doc.add_paragraph(f'官方网址：{official_info["url"]}')

    doc.add_heading('防控策略', level=2)
    for line in strategy.split('\n'):
        line = line.strip()
        if not line:
            continue
        if line.startswith('谣言内容：') or line.startswith('置信度：') or line.startswith('谣言类型：'):
            p = doc.add_paragraph()
            run = p.add_run(line)
            run.bold = True
        elif line.startswith('防控策略：'):
            p = doc.add_paragraph()
            run = p.add_run(line)
            run.bold = True
            run.font.color.rgb = RGBColor(118, 75, 162)
        elif line and line[0].isdigit() and '.' in line[:3]:
            doc.add_paragraph(line, style='List Number')
        else:
            doc.add_paragraph(line)

    if spread_range:
        doc.add_heading('传播范围分析', level=2)
        for line in spread_range.split('\n'):
            line = line.strip()
            if line:
                doc.add_paragraph(line)

    import time
    filename = f'strategy_{int(time.time())}.docx'
    filepath = os.path.join(OUTPUT_DIR, filename)
    doc.save(filepath)
    return filename
