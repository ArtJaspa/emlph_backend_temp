
from django.utils import timezone
from xml.etree import ElementTree as ET
from datetime import date
from case.models import (
    Case,

)
def extract_case_from_xml(xml_content):
    ns = {'phillaw': 'redphil/resources/schema'}
    root = ET.fromstring(xml_content)

    judgment = root.find('phillaw:judgment', ns)
    judgment_body = judgment.find('phillaw:judgmentBody', ns)

    decision = judgment_body.find('phillaw:decision', ns)
    level = decision.find('phillaw:level', ns)
    content = level.find('phillaw:content', ns)
    citation = content.find('phillaw:citation', ns)
    judge = content.find('phillaw:judge',ns)
    court = content.find('phillaw:court',ns)
    primary_title = content.find('phillaw:caseTitle',ns)



    decision_date = None
    primary_gr = ''
        # Debugging info
    if judgment_body is None:
        print("DEBUG: judgment_body is None")
    if judge is None:
        print("DEBUG: judge is None")
    if court is None:
        print("DEBUG: court is None")


    if citation is not None:
        for elem in citation.iter():
            tag = elem.tag.split('}')[-1]  # Removes namespace
            if tag == 'ref':
                primary_gr = ''.join(elem.itertext()).strip()
            if tag == 'date':
                decision_date = elem.attrib.get('date')

    case_data = {
        'decision_date': decision_date,
        'full_text': ''.join(judgment_body.itertext()).strip(),
        'ponente': ''.join(judge.itertext()),
        'division': ''.join(court.itertext()),
        'primary_title':''.join(primary_title.itertext()).strip(),
        'primary_gr':primary_gr
    }


    new_case = Case(
        id=judgment.attrib['name'],
        primary_docket =case_data['primary_gr'],
        primary_title = case_data['primary_title'],
        decision_date=case_data['decision_date'] or date.today(),
        full_text=case_data['full_text'],
        ponente=case_data['ponente'],
        division=case_data['division'],
        raw_xml = xml_content
    )

    new_case.save()
    return new_case


def extract_case_data_from_xml(xml_content, is_staff = False):
    print('isStaff', is_staff)
    ns = {'phillaw': 'redphil/resources/schema'}
    try:
        root = ET.fromstring(xml_content)
        judgment = root.find('phillaw:judgment', ns)
        judgment_body = judgment.find('phillaw:judgmentBody', ns)
        decision = judgment_body.find('phillaw:decision', ns)
        level = decision.find('phillaw:level', ns)
        content = level.find('phillaw:content', ns)
        meta = judgment.find('phillaw:meta',ns)
        notes_xml = meta.find('phillaw:notes',ns)
        note_list = notes_xml.findall('phillaw:note', ns)

        if content is None:
            return []

        gr_pairs = []
        paragraphs = []
        paragraphs_html = ''
        notes = []
        citations = []

        citation_list = content.findall('.//phillaw:ref',ns)

        for idx, child in enumerate(content):
            html = element_to_html(child, ns, is_staff=is_staff)
            paragraphs.append({"html_content":html, "position":idx})
            paragraphs_html += html

        for note in note_list:
            content = note.find('phillaw:content',ns)
            eid = note.attrib.get('eId')
            for item in content:
                sup = item.findall('.//phillaw:sup',ns)
                for s in sup:
                    s.attrib['data-eid'] = eid
                note_html = element_to_html(item, ns, note_eid=eid, is_staff=is_staff)
                notes.append(note_html)

        duplicate_citations = set()
        for citation in citation_list:
            text = ''.join(citation.itertext()).strip()
            href = citation.attrib.get('href',"#")
            opinion = citation.attrib.get('opinion', '')
            jurisdiction = citation.attrib.get('jurisdiction', '')
            alt_cite = citation.attrib.get('alt-cite', '')
            treatment = citation.attrib.get('treatment', '')
            doc_id = citation.attrib.get('doc-id', '')

            if text not in duplicate_citations:
                duplicate_citations.add(text)
                citations.append({
                    "text":text,
                    "href":href,
                    "opinion":opinion,
                    "jurisdiction":jurisdiction,
                    "alt_cite":alt_cite,
                    "treatment":treatment,
                    "doc_id": doc_id
                })


        return gr_pairs, paragraphs, notes, citations, paragraphs_html
    except ET.ParseError:
        return []


def element_to_html(elem, ns, note_eid = None, is_staff=False):
    tag = elem.tag.split('}')[-1]
    content = elem.text or ''

    for child in elem:
        content += element_to_html(child, ns, note_eid=note_eid, is_staff=is_staff)
        if child.tail:
            content += child.tail

    if tag == 'caseTitle':
        return f"<h1 class='case-title'>{content}</h1>"
    elif tag == 'caseNumber':
        return f"<p class='phil-no'>{content}</p>"
    elif tag == 'judge':
        return f"<h3 class='judge'>{content}</h3>"
    elif tag == 'court':
        return f"<div class='court'><strong>{content}</strong></div>"
    elif tag == 'citation':

        has_date_tag = any(descendant.tag.split('}')[-1] == 'date' for descendant in elem.iter())
        print(has_date_tag)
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
        href = elem.attrib.get('href', '#')
        opinion = elem.attrib.get('opinion', '')
        jurisdiction = elem.attrib.get('jurisdiction', '')
        alt_cite = elem.attrib.get('alt-cite', '')
        treatment = elem.attrib.get('treatment', '')

        # Build attributes string
        attrs = f' href="{href}"'
        if opinion: attrs += f' data-opinion="{opinion}"'
        if jurisdiction: attrs += f' data-jurisdiction="{jurisdiction}"'
        if alt_cite: attrs += f' data-alt-cite="{alt_cite}"'
        if treatment: attrs += f' data-treatment="{treatment}"'

        return f'<a class="{"staff-citation" if is_staff else "citation"}" {attrs} target="_blank" rel="noopener noreferrer">{content}</a>'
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
        # Handle img tag: you can capture attributes such as 'src', 'alt', 'width', 'height'
        src = elem.attrib.get('src', '')
        alt = elem.attrib.get('alt', '')
        width = elem.attrib.get('width', '')
        height = elem.attrib.get('height', '')

        img_tag = f"<img src='{src}'"

        # Add alt text if present
        if alt:
            img_tag += f" alt='{alt}'"

        # Optionally add width and height if present
        if width:
            img_tag += f" width='{width}'"
        if height:
            img_tag += f" height='{height}'"

        img_tag += " />"

        return img_tag
    else:
        return content


def wrap_text_with_ref(elem, target_text, ns, href="dummy"):
    children = list(elem)  # snapshot since we modify it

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
            # print_text_and_tail(judgment)
            return ET.tostring(root, encoding='unicode')
        else:
            return None
    except ET.ParseError as e:
        return None


def print_text_and_tail(elem, depth=0):
    indent = "  " * depth
    if elem.text and elem.text.strip():
        print(f"{indent}.text: {repr(elem.text)}")

    for child in elem:
        print(f"{indent}<{child.tag}>")
        print_text_and_tail(child, depth + 1)
        if child.tail and child.tail.strip():
            print(f"{indent}tail: {repr(child.tail)}")
