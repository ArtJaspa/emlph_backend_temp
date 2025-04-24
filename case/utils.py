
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
        id=judgment.attrib['name'],#change this to format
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
def extract_case_data_from_xml(xml_content):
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
            print('Content None')
            return []

        gr_pairs = []
        paragraphs = []
        notes = []
        current_number = None




        for child in content:
            tag = child.tag.split('}')[-1]  # get tag name without namespace

            if tag == 'court' or tag == 'caseNumber'  or tag == 'judge':
                continue
            elif tag == 'citation':
                ref = child.find('.//phillaw:ref', ns)
                if ref is not None:
                    number = ''.join(ref.itertext()).strip()
                    current_number = number

            elif tag == 'caseTitle' and current_number:
                title = ''.join(child.itertext()).replace('\n', ' ').strip()
                gr_pairs.append({
                    "number": current_number,
                    "title": title
                })
                current_number = None
            else:

                html = element_to_html(child, ns)
                paragraphs.append(html)

        for note in note_list:
            content = note.find('phillaw:content',ns)
            eid = note.attrib.get('eId')
            print('eid',eid)
            for item in content:
                sup = item.findall('.//phillaw:sup',ns)
                for s in sup:
                    s.attrib['data-eid'] = eid
                note_html = element_to_html(item, ns, note_eid=eid)
                print(note_html)
                notes.append(note_html)





        return gr_pairs, paragraphs, notes

    except ET.ParseError:
        return []
def element_to_html(elem, ns, note_eid = None):
    tag = elem.tag.split('}')[-1]
    content = elem.text or ''

    for child in elem:
        content += element_to_html(child, ns, note_eid=note_eid)
        if child.tail:
            content += child.tail

    if tag == 'p':
        return f"<p>{content}</p>"
    elif tag == 'heading':
        return f"<h2>{content}</h2>"
    elif tag == 'noteRef':
        href = elem.attrib.get('href', '#')
        href_without_hash = href.replace("#","")
        return f'<a href="{href}" id="ref{href_without_hash}"  class="note-ref">{content}</a>'
    elif tag == 'ref':
        href = elem.attrib.get('href', '#')
        return f'<a href="{href}" class="citation">{content}</a>'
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
    else:
        return content

def wrap_text_with_ref(elem, target_text, ns, href="dummy"):
    for child in list(elem):
        wrap_text_with_ref(child, target_text, ns, href)

    if elem.text and target_text in elem.text:
        if elem.tag.endswith('ref'):
            return  # already a ref, skip

        parts = elem.text.split(target_text, 1)
        if len(parts) == 2:
            before, after = parts

            ref_elem = ET.Element('{redphil/resources/schema}ref')
            ref_elem.set('href', href)
            ref_elem.text = target_text

            # Insert the new structure
            elem.text = before
            elem.insert(0, ref_elem)
            ref_elem.tail = after


def create_new_ref_to_xml(case, target_text):
    ns = {'phillaw': 'redphil/resources/schema'}
    try:
        root = ET.fromstring(case.raw_xml)
        judgment = root.find('phillaw:judgment', ns)

    except ET.ParseError as e:
        return None
