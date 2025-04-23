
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



def extract_title_numbers_from_xml(xml_content):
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
        current_number = None

        for child in content:
            tag = child.tag.split('}')[-1]  # get tag name without namespace

            if tag == 'citation':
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
                current_number = None  # reset after pairing

        return gr_pairs

    except ET.ParseError:
        return []
