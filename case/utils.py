from lxml import etree as ET
from case.models import Case
from .helpers import  convert_xml_to_html
import re
from bs4 import BeautifulSoup

def extract_citations_from_xml(xml_content):
    ns = {'phillaw': 'redphil/resources/schema'}
    citations = []
    try:
        root = ET.fromstring(xml_content.encode('utf-8'))
        refs = root.findall('.//phillaw:ref',ns)
                # Process citations
        duplicate_citations = set()
        for citation in refs:
            text = ''.join(citation.itertext()).strip()
            citation_data = {
                "text": text,
                "href": citation.attrib.get('href', 'dummy'),
                "treatment": citation.attrib.get('treatment', ''),
                "doc_id": citation.attrib.get('doc-id', ''),
                "type": citation.attrib.get('type', '')
            }

            if text not in duplicate_citations:
                duplicate_citations.add(text)
                citations.append(citation_data)
        return citations
    except ET.ParseError as e:
        return []


def extract_html_content_from_xml(xml_content):
    ns = {'phillaw': 'redphil/resources/schema'}
    try:
        root = ET.fromstring(xml_content)
        judgment = root.find('phillaw:judgment', ns)
        judgment_body = judgment.find('phillaw:judgmentBody', ns)
        decision = judgment_body.find('phillaw:decision', ns)
        level = decision.find('phillaw:level', ns)
        content = level.find('phillaw:content', ns)
        meta = judgment.find('phillaw:meta', ns)
        notes_xml = meta.find('phillaw:notes', ns)
        note_list = notes_xml.findall('phillaw:note', ns)
        if content is None:
            return [], ''
        paragraphs_html = ''
        # Process content and generate HTML
        for idx, child in enumerate(content):
            html = convert_xml_to_html(child, ns)
            soup = BeautifulSoup(html, 'html.parser')
            first_tag = soup.find(True)
            if first_tag:
                first_tag['data-content-idx'] = str(idx)
            paragraphs_html += str(soup)

        for note in note_list:
            content = note.find('phillaw:content', ns)
            eid = note.attrib.get('eId')
            for item in content:
                for s in item.findall('.//phillaw:sup', ns):
                    s.attrib['data-eid'] = eid
                note_html = convert_xml_to_html(item, ns, note_eid=eid)
                paragraphs_html += str(note_html)

        return paragraphs_html
    except ET.ParseError as e:
        print('PARSE ERROR', e)
        return [], ''


def extract_case_data_from_xml(xml_content):
    ns = {'phillaw': 'redphil/resources/schema'}
    try:
        root = ET.fromstring(xml_content)
        judgment = root.find('phillaw:judgment', ns)
        judgment_body = judgment.find('phillaw:judgmentBody', ns)
        decision = judgment_body.find('phillaw:decision', ns)
        level = decision.find('phillaw:level', ns)
        content = level.find('phillaw:content', ns)
        meta = judgment.find('phillaw:meta', ns)
        notes_xml = meta.find('phillaw:notes', ns)
        note_list = notes_xml.findall('phillaw:note', ns)

        if content is None:
            return [], ''

        paragraphs_html = ''
        citations = []

        citation_list = content.findall('.//phillaw:ref', ns)

        # Process content and generate HTML
        for idx, child in enumerate(content):
            html = convert_xml_to_html(child, ns)
            soup = BeautifulSoup(html, 'html.parser')
            first_tag = soup.find(True)
            if first_tag:
                first_tag['data-content-idx'] = str(idx)
            paragraphs_html += str(soup)

        for note in note_list:
            content = note.find('phillaw:content', ns)
            eid = note.attrib.get('eId')
            for item in content:
                for s in item.findall('.//phillaw:sup', ns):
                    s.attrib['data-eid'] = eid
                note_html = convert_xml_to_html(item, ns, note_eid=eid)
                paragraphs_html += str(note_html)

        # Process citations
        duplicate_citations = set()
        for citation in citation_list:
            text = ''.join(citation.itertext()).strip()
            citation_data = {
                "text": text,
                "href": citation.attrib.get('href', 'dummy'),
                "treatment": citation.attrib.get('treatment', ''),
                "doc_id": citation.attrib.get('doc-id', ''),
                "type": citation.attrib.get('type', '')
            }

            if text not in duplicate_citations:
                duplicate_citations.add(text)
                citations.append(citation_data)

        return citations, paragraphs_html

    except ET.ParseError as e:
        print('PARSE ERROR', e)
        return [], ''


def linkify_case_citations(xml_content):
    citations=[]
    ns = {'phillaw': 'redphil/resources/schema'}
    try:
        root = ET.fromstring(xml_content.encode('utf-8'))
    except ET.ParseError as e:
        return []
    judgment = root.find('phillaw:judgment', ns)
    if judgment is not None:
        citations = judgment.findall('.//phillaw:ref', ns)

    for c in citations:
        text = ''.join(c.itertext()).strip()
        case_found = Case.objects.filter(primary_case_number__icontains=text).first()
        if case_found:
            c.set('href', f'{case_found.slug}')
            c.set('doc-id', str(case_found.pk))
            c.set('title', case_found.primary_title)
            c.set('gr_number', case_found.primary_case_number)
            if case_found.ponente is not None:
                c.set('ponente', case_found.ponente)
            c.set('decision_date', str(case_found.decision_date))
            c.set('treatment', 'cited')
        c.set('type', determine_citation_type(text))

    updated_xml = ET.tostring(root, encoding='utf-8').decode('utf-8')
    return updated_xml


def determine_citation_type(text):
    text = re.sub(r'\[[^\]]*\]', '', text).replace(',', '').strip().lower()

    # Patterns for different citation types
    patterns = {
        'case': [r'\b(g\.r\.|gr)\s*no\.?\s*\d+', r'\b(a\.c\.|b\.m\.|udk|adm|case)\s*no\.?\s*\d+'],
        'statute': [r'\b(republic act|ra)\s*(no\.?\s*)?\d+', r'\b(article)\s*\d+', r'\brpc\b', r'\b(administrative order|ao)\s*\d+', r'\bsection\s*\d+'],
        'rule': [r'\brule\s*\d+', r'rules of court'],
    }

    # Check text against patterns
    for citation_type, patterns_list in patterns.items():
        if any(re.search(pattern, text) for pattern in patterns_list):
            return citation_type

    return 'none'
