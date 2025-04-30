
from django.utils import timezone
from lxml import etree as ET
from datetime import date
import re
from bs4 import BeautifulSoup
from case.models import (
    Case,

)
from .helpers import (
    extract_citations_from_xml,
    create_new_ref_to_xml,
    convert_xml_to_html
)
def migrate_case_from_xml(xml_content):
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
        primary_case_number =case_data['primary_gr'],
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
            return []

        paragraphs_html = ''
        citations = []

        citation_list = content.findall('.//phillaw:ref',ns)

        for idx, child in enumerate(content):
            html = convert_xml_to_html(child, ns)

            soup = BeautifulSoup(html, 'html.parser')
            first_tag = soup.find(True)
            if first_tag:
                first_tag['data-content-idx'] = str(idx)

            paragraphs_html += str(soup)


        for note in note_list:
            content = note.find('phillaw:content',ns)
            eid = note.attrib.get('eId')
            for item in content:
                sup = item.findall('.//phillaw:sup',ns)
                for s in sup:
                    s.attrib['data-eid'] = eid
                note_html = convert_xml_to_html(item, ns, note_eid=eid)
                paragraphs_html += str(note_html)

        duplicate_citations = set()
        for citation in citation_list:
            text = ''.join(citation.itertext()).strip()
            href = citation.attrib.get('href','dummy')
            treatment = citation.attrib.get('treatment', '')
            doc_id = citation.attrib.get('doc-id', '')
            citation_type = citation.attrib.get('type', '')

            if text not in duplicate_citations:
                duplicate_citations.add(text)
                citations.append({
                    "text":text,
                    "href":href,
                    "treatment":treatment,
                    "doc_id": doc_id,
                    "type":citation_type
                })


        return citations, paragraphs_html
    except ET.ParseError:
        return []


def linkify_case_citations(case_obj):
    xml_content = case_obj.raw_xml
    try:
        root = ET.fromstring(xml_content)
    except ET.ParseError:
        return

    # Get citations from the root
    citations = extract_citations_from_xml(root)

    for c in citations:
        text = ''.join(c.itertext()).strip()
        case_found = Case.objects.filter(primary_case_number__icontains=text).first()
        if case_found:
            c.set('href', f'{case_found.pk}')
            c.set('doc-id', str(case_found.pk))
            c.set('title', case_found.primary_title)
            c.set('gr_number', case_found.primary_case_number)
            c.set('ponente', case_found.ponente)
            c.set('decision_date', str(case_found.decision_date))
            c.set('treatment', 'cited')
        c.set('type', determine_citation_type(text))

    # Serialize the modified XML back to string
    updated_xml = ET.tostring(root, encoding='unicode')

    # Save it back to the case
    case_obj.raw_xml = updated_xml
    case_obj.save()

def determine_citation_type(text):
    text = re.sub(r'\[[^\]]*\]', '', text).replace(',', '').strip().lower() #c Remove [6], [RA], etc., and extra commas

    # STATUTES
    statute_patterns = [
        r'\b(republic act|ra)\s*(no\.?\s*)?\d+',     # RA 3019 or Republic Act No. 3019
        r'\b(article)\s*\d+',                         # Article 171
        r'\brpc\b',                                   # Revised Penal Code
        r'\b(administrative order|ao)\s*\d+',         # AO 239
        r'\bsection\s*\d+',                           # Section 3(e)
    ]

    # RULES
    rule_patterns = [
        r'\brule\s*\d+',                              # Rule 65
        r'rules of court'
    ]

    # CASES
    case_patterns = [
        r'\b(g\.r\.|gr)\s*no\.?\s*\d+',               # G.R. No. 253531
        r'\b(a\.c\.|b\.m\.|udk|adm|case)\s*no\.?\s*\d+'  # A.C. No., B.M. No.
    ]

    for pattern in case_patterns:
        if re.search(pattern, text):
            return 'case'

    for pattern in statute_patterns:
        if re.search(pattern, text):
            return 'statute'

    for pattern in rule_patterns:
        if re.search(pattern, text):
            return 'rule'

    return 'none'
