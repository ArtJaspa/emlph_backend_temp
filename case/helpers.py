import uuid
import hashlib
import re
from lxml import etree as ET
from bs4 import BeautifulSoup

def generate_unique_case_id(decision_date, case_number, case_exists_func):
    """
    Generate a unique case ID using metadata:
    - Prefix from case number (G.R., A.M., etc.)
    - Last 2 digits of the decision year
    - Hash of the case number
    """

    # Extract prefix (e.g., "G.R.", "A.M.") using regex
    match = re.match(r"([A-Z.]+)\s+NO\.\s+([\d-]+)", case_number.upper())
    if match:
        prefix = match.group(1).replace(".", "")  # Remove dots (e.g., "GR")
    else:
        prefix = "CASE"  # Default if no prefix found

    # Extract last 2 digits of the year
    year_suffix = str(decision_date.year)[-2:]

    # Hash the case number (ensures uniqueness)
    case_hash = hashlib.sha256(case_number.encode()).hexdigest()[:8].upper()

    # Construct unique ID
    unique_id = f"{prefix}{year_suffix}{case_hash}"

    # Ensure uniqueness using the passed function
    while case_exists_func(unique_id):
        unique_id = f"{prefix}{year_suffix}{uuid.uuid4().hex[:8].upper()}"

    return unique_id


def extract_citations_from_xml(root):
    ns = {'phillaw': 'redphil/resources/schema'}
    judgment = root.find('phillaw:judgment', ns)
    if judgment is not None:
        citations = judgment.findall('.//phillaw:ref', ns)
        return citations
    return []

def convert_xml_to_html(elem, ns, note_eid = None):
    tag = elem.tag.split('}')[-1]
    content = elem.text or ''

    for child in elem:
        content += convert_xml_to_html(child, ns, note_eid=note_eid)
        if child.tail:
            content += child.tail

    if tag == 'caseTitle':
        return f"<h1 class='case-title'>{content}</h1>"
    elif tag == 'caseNumber':
        return f"<p class='phil-no'>{content}</p>"
    elif tag == 'judge':
        return f"<h3 class='judge'>{content}</h3>"
    elif tag == 'court':
        return f"<div class='court' ><strong>{content}</strong></div>"
    elif tag == 'citation':
        has_date_tag = any(descendant.tag.split('}')[-1] == 'date' for descendant in elem.iter())
        class_name = 'main-case-number' if has_date_tag else ''
        return f"<div class='case-number {class_name}'><strong>{content}</strong></div>"
    elif tag == 'p':
        return f"<p>{content}</p>"
    elif tag == 'heading':
        return f"<h2>{content}</h2>"
    elif tag == 'noteRef':
        href = elem.attrib.get('href', '#')
        href_without_hash = href.replace("#","")
        return f'<a href="{href}" id="ref{href_without_hash}"  class="note-ref">{content}</a>'
    elif tag == 'ref':
        if is_within_citation(elem):
            return content

        href = elem.attrib.get('href', '#')
        treatment = elem.attrib.get('treatment', '')
        ponente = elem.attrib.get('ponente', '')
        title = elem.attrib.get('title', '')
        decision_date = elem.attrib.get('decision_date', '')
        gr_number = elem.attrib.get('gr_number', '')
        cite_type = elem.attrib.get('type','')

        # Build attributes string
        attrs = f' href="{href}"'
        if treatment: attrs += f' data-treatment="{treatment}"'
        if title: attrs += f' data-title="{title}"'
        if gr_number: attrs += f' data-gr-number="{gr_number}"'
        if decision_date: attrs += f' data-decision-date="{decision_date}"'
        if ponente: attrs += f' data-ponente="{ponente}"'
        if cite_type: attrs += f' data-citation-type="{cite_type}"'

        return f'<a class="citation" {attrs} target="_blank" rel="noopener noreferrer">{content}</a>'

    elif tag == 'sup':
            if note_eid is not None:
                return f'<sup><a id="{note_eid}" href="#ref{note_eid}">{content}</a></sup>'
            return f"<sup>{content}</sup>"
    elif tag == 'i':
        return f"<i>{content}</i>"
    elif tag == 'b':
        return f"<b>{content}</b>"
    elif tag in ['ol', 'ul']:
        return f"<{tag}>{content}</{tag}>"
    elif tag == 'li':
        return f"<li>{content}</li>"
    elif tag == 'table':
        return f"<table>{content}</table>"
    elif tag == 'tr':
        return f"<tr>{content}</tr>"
    elif tag == 'td':
        return f"<td>{content}</td>"
    elif tag == 'th':
        return f"<th>{content}</th>"
    elif tag == 'img':
        src = elem.attrib.get('src', '')
        alt = elem.attrib.get('alt', '')
        width = elem.attrib.get('width', '')
        height = elem.attrib.get('height', '')

        img_tag = f"<img src='{src}'"

        if alt:
            img_tag += f" alt='{alt}'"

        if width:
            img_tag += f" width='{width}'"
        if height:
            img_tag += f" height='{height}'"

        img_tag += " />"

        return img_tag
    else:
        return content

def wrap_text_with_ref(elem, target_text, ns, href="dummy"):
    children = list(elem)

    for i, child in enumerate(children):
        wrap_text_with_ref(child, target_text, ns, href)

        # Handle child.tail
        if child.tail and target_text in child.tail:
            parts = child.tail.split(target_text, 1)
            if len(parts) == 2:
                before, after = parts

                ref_elem = ET.Element('{redphil/resources/schema}ref')
                ref_elem.set('href', href)
                ref_elem.text = target_text
                ref_elem.tail = after

                child.tail = before
                elem.insert(i + 1, ref_elem)

    # Handle elem.text
    if elem.text and target_text in elem.text:
        parts = elem.text.split(target_text, 1)
        if len(parts) == 2:
            before, after = parts
            ref_elem = ET.Element('{redphil/resources/schema}ref')
            ref_elem.set('href', href)
            ref_elem.text = target_text
            ref_elem.tail = after
            elem.text = before
            elem.insert(0, ref_elem)

def create_new_ref_to_xml(xml_content, target_text):
    ns = {'phillaw': 'redphil/resources/schema'}
    try:
        root = ET.fromstring(xml_content)
        judgment = root.find('phillaw:judgment', ns)

        if judgment is not None:
            wrap_text_with_ref(judgment, target_text, ns)
            return ET.tostring(root, encoding='unicode')
        else:
            return None
    except ET.ParseError as e:
        return None

def is_within_citation(elem):
    parent = elem.getparent()
    if parent is not None and parent.tag.endswith('citation'):
        return True
    grandparent = parent.getparent() if parent is not None else None
    if grandparent is not None and grandparent.tag.endswith('citation'):
        return True
    return False
