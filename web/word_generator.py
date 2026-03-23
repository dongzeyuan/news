import io
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_LINE_SPACING, WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def set_paragraph_spacing(para, before=0, after=0, line_spacing_rule=None, line_spacing=None):
    """统一设置段落间距"""
    para.paragraph_format.space_before = Pt(before)
    para.paragraph_format.space_after = Pt(after)
    if line_spacing_rule == 'exactly' and line_spacing:
        para.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        para.paragraph_format.line_spacing = Pt(line_spacing)
    elif line_spacing_rule == 'multiple' and line_spacing:
        para.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
        para.paragraph_format.line_spacing = line_spacing
    else:
        para.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE

def set_font(run, size, name_eastasia=None, name_latin=None, color=None):
    """设置字体，支持中英文分别指定，不加粗"""
    run.font.size = Pt(size)
    run.font.bold = False
    if color:
        run.font.color.rgb = RGBColor(*color)
    if name_eastasia:
        run.font.name = name_eastasia
        run._element.rPr.rFonts.set(qn('w:eastAsia'), name_eastasia)
    if name_latin:
        run.font.name = name_latin

def number_to_chinese(num):
    """将数字转换为中文数字（1→一，2→二，…，10→十，11→十一，以此类推）"""
    chinese_digits = ["零", "一", "二", "三", "四", "五", "六", "七", "八", "九"]
    if num <= 10:
        return chinese_digits[num]
    elif num < 20:
        return "十" + (chinese_digits[num-10] if num != 10 else "")
    elif num < 100:
        tens = num // 10
        ones = num % 10
        if ones == 0:
            return chinese_digits[tens] + "十"
        else:
            return chinese_digits[tens] + "十" + chinese_digits[ones]
    else:
        return str(num)  # 超过100简单返回数字

def generate_report(topics, topic_news_map, issue, deadline):
    """生成工作提醒 Word 文档，返回 BytesIO 对象"""
    doc = Document()

    # ================= 页面设置 =================
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(2.8)   # 28mm
    section.right_margin = Cm(2.6)  # 26mm
    section.top_margin = Cm(3.6)    # 36mm
    section.bottom_margin = Cm(3.6) # 36mm

    # ================= 标题 =================
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_paragraph_spacing(p, before=0, after=0, line_spacing_rule='multiple', line_spacing=1)
    run = p.add_run('政务信息报送要点提示')
    set_font(run, size=35, name_eastasia='方正小标宋简体', color=(255,0,0))

    # ================= 空行1（固定行距） =================
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_paragraph_spacing(p, before=0, after=0, line_spacing_rule='exactly', line_spacing=28.95)
    run = p.add_run(' ')
    run.font.size = Pt(1)

    # ================= 期数 =================
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_paragraph_spacing(p, before=0, after=0, line_spacing_rule='exactly', line_spacing=28.95)
    for char in issue:
        if char.isdigit():
            run = p.add_run(char)
            set_font(run, size=16, name_latin='Times New Roman', name_eastasia='仿宋_GB2312')
        else:
            run = p.add_run(char)
            set_font(run, size=16, name_eastasia='仿宋_GB2312')

    # ================= 红色横线 =================
    p = doc.add_paragraph()
    set_paragraph_spacing(p, before=0, after=0, line_spacing_rule='exactly', line_spacing=0.1)
    run = p.add_run('')
    pPr = p._element.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '18')
    bottom.set(qn('w:space'), '0')
    bottom.set(qn('w:color'), 'FF0000')
    pBdr.append(bottom)
    pPr.append(pBdr)

    # ================= 空行2（固定行距） =================
    p = doc.add_paragraph()
    set_paragraph_spacing(p, before=0, after=0, line_spacing_rule='exactly', line_spacing=28.95)
    run = p.add_run(' ')
    run.font.size = Pt(1)

    # ================= 开头说明正文 =================
    intro_text = f"为进一步提升政务信息报送质量，办公室梳理了近期上级关注的部分重点工作及相关参考样例，供大家参考。请各科室、各单位围绕上述重点及本领域其他重点工作，及时总结工作措施、进展及成效，于{deadline}前将相关稿件通过邮箱报送至办公室。"
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Pt(28)
    set_paragraph_spacing(p, before=0, after=0, line_spacing_rule='exactly', line_spacing=28.95)
    for char in intro_text:
        if char.isdigit() or char.isalpha():
            run = p.add_run(char)
            set_font(run, size=16, name_latin='Times New Roman', name_eastasia='仿宋_GB2312')
        else:
            run = p.add_run(char)
            set_font(run, size=16, name_eastasia='仿宋_GB2312')

    # ================= 各报送要点 =================
    for idx, topic in enumerate(topics, 1):
        # 中文序号
        chinese_num = number_to_chinese(idx)
        # ----- 要点标题（一、XXX）-----
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.first_line_indent = Pt(28)
        set_paragraph_spacing(p, before=0, after=0, line_spacing_rule='exactly', line_spacing=28.95)
        run = p.add_run(f'{chinese_num}、{topic["title"]}')
        set_font(run, size=16, name_eastasia='黑体')

        # ----- 报送提示 -----
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.first_line_indent = Pt(28)
        set_paragraph_spacing(p, before=0, after=0, line_spacing_rule='exactly', line_spacing=28.95)
        hint_text = f'【报送提示】{topic["department"]}总结报送。'
        for char in hint_text:
            if char.isdigit() or char.isalpha():
                run = p.add_run(char)
                set_font(run, size=16, name_latin='Times New Roman', name_eastasia='仿宋_GB2312')
            else:
                run = p.add_run(char)
                set_font(run, size=16, name_eastasia='仿宋_GB2312')

        # ----- 参考样例 -----
        news_list = topic_news_map.get(topic['id'], [])
        if news_list:
            # 第一个新闻与【参考样例】在同一行
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.first_line_indent = Pt(28)
            set_paragraph_spacing(p, before=0, after=0, line_spacing_rule='exactly', line_spacing=28.95)
            # 添加“【参考样例】”
            for char in '【参考样例】':
                if char.isdigit() or char.isalpha():
                    run = p.add_run(char)
                    set_font(run, size=16, name_latin='Times New Roman', name_eastasia='仿宋_GB2312')
                else:
                    run = p.add_run(char)
                    set_font(run, size=16, name_eastasia='仿宋_GB2312')
            # 添加第一个新闻标题
            first_news = news_list[0]
            for char in first_news['title']:
                if char.isdigit() or char.isalpha():
                    run = p.add_run(char)
                    set_font(run, size=16, name_latin='Times New Roman', name_eastasia='仿宋_GB2312')
                else:
                    run = p.add_run(char)
                    set_font(run, size=16, name_eastasia='仿宋_GB2312')
            # 第一个新闻的链接单独一段
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.first_line_indent = Pt(28)
            set_paragraph_spacing(p, before=0, after=0, line_spacing_rule='exactly', line_spacing=28.95)
            run = p.add_run(first_news['url'])
            set_font(run, size=16, name_latin='Times New Roman')

            # 处理剩余的新闻（如果有）
            for news in news_list[1:]:
                # 标题
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                p.paragraph_format.first_line_indent = Pt(28)
                set_paragraph_spacing(p, before=0, after=0, line_spacing_rule='exactly', line_spacing=28.95)
                for char in news['title']:
                    if char.isdigit() or char.isalpha():
                        run = p.add_run(char)
                        set_font(run, size=16, name_latin='Times New Roman', name_eastasia='仿宋_GB2312')
                    else:
                        run = p.add_run(char)
                        set_font(run, size=16, name_eastasia='仿宋_GB2312')
                # 链接
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                p.paragraph_format.first_line_indent = Pt(28)
                set_paragraph_spacing(p, before=0, after=0, line_spacing_rule='exactly', line_spacing=28.95)
                run = p.add_run(news['url'])
                set_font(run, size=16, name_latin='Times New Roman')
        else:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.first_line_indent = Pt(28)
            set_paragraph_spacing(p, before=0, after=0, line_spacing_rule='exactly', line_spacing=28.95)
            empty_text = '【参考样例】（暂无参考样例）'
            for char in empty_text:
                if char.isdigit() or char.isalpha():
                    run = p.add_run(char)
                    set_font(run, size=16, name_latin='Times New Roman', name_eastasia='仿宋_GB2312')
                else:
                    run = p.add_run(char)
                    set_font(run, size=16, name_eastasia='仿宋_GB2312')

    # 保存到内存
    file_stream = io.BytesIO()
    doc.save(file_stream)
    file_stream.seek(0)
    return file_stream