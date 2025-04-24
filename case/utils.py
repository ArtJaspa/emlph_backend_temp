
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

        if content is None:
            print('Content None')
            return []

        gr_pairs = []
        paragraphs = []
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

        for p in paragraphs:
            print(p)



        return gr_pairs, paragraphs

    except ET.ParseError:
        return []
def element_to_html(elem, ns):
    tag = elem.tag.split('}')[-1]
    inner_html = ''.join(element_to_html(child, ns) for child in elem)
    text = (elem.text or '') + inner_html + (elem.tail or '')

    if tag == 'p':
        return f"<p>{text}</p>"
    elif tag == 'heading':
        return f"<h2>{text}</h2>"
    elif tag == 'noteRef':
        href = elem.attrib.get('href', '#')
        return f'<a href="{href}" class="note-ref">{text}</a>'
    elif tag == 'ref':
        href = elem.attrib.get('href', '#')
        return f'<a href="{href}" class="ref citation">{text}</a>'
    elif tag == 'sup':
        return f"<sup>{text}</sup>"
    elif tag == 'i':
        return f"<i>{text}</i>"
    elif tag == 'b':
        return f"<b>{text}</b>"
    elif tag in ['ol', 'ul']:
        items = ''.join(element_to_html(child, ns) for child in elem)
        return f"<{tag}>{items}</{tag}>"
    elif tag == 'li':
        return f"<li>{text}</li>"
    elif tag == 'table':
        rows = ''.join(element_to_html(child, ns) for child in elem)
        return f"<table>{rows}</table>"
    elif tag == 'tr':
        cells = ''.join(element_to_html(child, ns) for child in elem)
        return f"<tr>{cells}</tr>"
    elif tag == 'td':
        return f"<td>{text}</td>"
    elif tag == 'th':
        return f"<th>{text}</th>"
    else:
        return text  # fallback for unknown tags
