# your_app/utils.py
from django.utils import timezone
from xml.etree import ElementTree as ET
from case.models import Case
def extract_case_from_xml(xml_content):
    ns = {'phillaw': 'redphil/resources/schema'}
    root = ET.fromstring(xml_content)

    # Find nodes safely with namespace
    judgment = root.find('phillaw:judgment', ns)
    if judgment is None:
        raise ValueError("Missing <judgment> element")

    judgment_body = judgment.find('phillaw:judgmentBody', ns)
    if judgment_body is None:
        raise ValueError("Missing <judgmentBody> element")

    allhg = ''.join(judgment_body.itertext())
    decision = judgment_body.find('phillaw:decision', ns)
    level = decision.find('phillaw:level', ns)
    content = level.find('phillaw:content', ns)
    citation = content.find('phillaw:citation', ns)
    caseTitle = content.find('phillaw:caseTitle',ns)
    judge = content.find('phillaw:judge',ns)
    court = content.find('phillaw:court',ns)

    gr_number = None
    decision_date = None

    if citation is not None:
        for elem in citation.iter():
            tag = elem.tag.split('}')[-1]  # Removes namespace
            if tag == 'ref':
                gr_number = elem.text.strip()
            elif tag == 'date':
                decision_date = elem.attrib.get('date')

    print('GR NUMBER:', gr_number)
    print('DECISION DATE:', decision_date)
    print('CASE TITLE:', ''.join(caseTitle.itertext()))
    print('PONENTE:', ''.join(judge.itertext()))
    print('COURT:', ''.join(court.itertext()))



    case_data = {
        'title':''.join(caseTitle.itertext()),
        'number': gr_number,
        'decision_date': decision_date,
        'full_text': ''.join(judgment_body.itertext()),
        'ponente': ''.join(judge.itertext()),
        'division': ''.join(court.itertext()),
    }

    case = Case(
        id=judgment.attrib['name'],
        title=case_data['title'],
        number=case_data['number'],
        decision_date=case_data['decision_date'],
        full_text=case_data['full_text'],
        ponente=case_data['ponente'],
        division=case_data['division'],
    )

    case.save()
    return case
