
from lxml import etree as ET

def convert_xml_to_html(elem, ns, note_eid=None, is_footnote_ref=False):
    tag = elem.tag.split('}')[-1]
    content = elem.text or ''

    if tag == 'note':
        note_content = ''
        eId = elem.attrib.get('eId','#')
        for child in elem:
            note_content += convert_xml_to_html(child, ns, note_eid=eId, is_footnote_ref=True)
            if child.tail:
                note_content += (child.tail or '')
        return f"<div class='footnote'>{note_content}</div>"

    for child in elem:
        content += convert_xml_to_html(child, ns, note_eid=note_eid, is_footnote_ref=is_footnote_ref)
        if child.tail:
            content += (child.tail or '')

    if tag == 'decision':
        return f"<div class='decision'>{content}</div>"
    elif tag == 'level':
        return f"<section class='level'>{content}</section>"

    elif tag == 'citation':
        citation_type = elem.attrib.get('type')
        if citation_type == 'publication':
            return f"<p class='publication'>{content}</p>"
        else:
            return ''
    elif tag == 'division':
        return f"<div class='court' ><strong>{content}</strong></div>"
    elif tag == 'docNumber':
        return f"<div class='case-number'>{content}</div>"
    elif tag == 'docTitle':
        return f"<h1 class='case-title'>{content}</h1>"
    elif tag == 'ponente':
        return f"<h3 class='ponente'>{content}</h3>"
    elif tag == 'p':
        return f"<p>{content}</p>"
    elif tag == 'heading':
        return f"<h2>{content}</h2>"
    elif tag == 'noteRef':
        href = elem.attrib.get('href', '#')
        note_eid = href.lstrip('#')
        ref_content = ''
        for child in elem:
            ref_content += convert_xml_to_html(child, ns, note_eid=note_eid, is_footnote_ref=True)
            if child.tail:
                ref_content += child.tail
        return f'<a href="#ref{note_eid}" id="{note_eid}" class="note-ref" data-note-eid="{note_eid}">{ref_content}</a>'
    elif tag == 'ref':
        href = elem.attrib.get('href', '#')
        doc_id = elem.attrib.get('doc-id', '')
        treatment = elem.attrib.get('treatment', '')
        ponente = elem.attrib.get('ponente', '')
        title = elem.attrib.get('title', '')
        decision_date = elem.attrib.get('decision_date', '')
        gr_number = elem.attrib.get('primary_case_number', '')
        cite_type = elem.attrib.get('type', '')

        attrs = f' href="{href}"'
        if doc_id: attrs += f' data-doc-id="{doc_id}"'
        if treatment: attrs += f' data-treatment="{treatment}"'
        if title: attrs += f' data-title="{title}"'
        if gr_number: attrs += f' data-gr-number="{gr_number}"'
        if decision_date: attrs += f' data-decision-date="{decision_date}"'
        if ponente: attrs += f' data-ponente="{ponente}"'
        if cite_type: attrs += f' data-citation-type="{cite_type}"'
        if not is_footnote_ref:
            return f'<span class="citation" {attrs}>{content}</span>'
        return f'<a href="#{note_eid}" target="_blank" rel="noopener noreferrer">{content}</a>'

    elif tag == 'sup':
        parent = elem
        note_eid = None
        while parent is not None:
            note_eid = parent.attrib.get('eId')
            if note_eid:
                break
            try:
                parent = parent.getparent()
            except AttributeError:
                parent = None
        if note_eid:
            return f'<sup><a id="ref{note_eid}" href="#{note_eid}">{content}</a></sup>'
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
        return ''
    else:
        return content.strip()

def wrap_text_with_ref(elem, target_text, ns, href="dummy"):
    children = list(elem)

    for i, child in enumerate(children):
        wrap_text_with_ref(child, target_text, ns, href)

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

def is_within_citation(elem):
    parent = elem.getparent()
    if parent is not None and parent.tag.endswith('citation'):
        return True
    grandparent = parent.getparent() if parent is not None else None
    if grandparent is not None and grandparent.tag.endswith('citation'):
        return True
    return False
