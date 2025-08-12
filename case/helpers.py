
from lxml import etree as ET


import html
import re
from highlight.models import Highlight
from django.utils.html import escape
from lxml import etree, html as lxml_html
from lxml.html import tostring

def convert_xml_to_html(elem, ns, note_eid=None, is_footnote_ref=False, citation_counter=None):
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
        content += convert_xml_to_html(child, ns, note_eid=note_eid, is_footnote_ref=is_footnote_ref, citation_counter=citation_counter)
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
        elif citation_type == 'case':
            return f"<h2 class='case-date'>{content}</h2>"
        else:
            return content
    elif tag == 'division':
        return f"<div class='court' ><strong>{content}</strong></div>"
    elif tag == 'docTitle':
        return f"<h1 class='case-title'>{content}</h1>"
    elif tag == 'ponente':
        return f"<h3 class='ponente'>{content}</h3>"
    elif tag == 'p':
        return f"<p>{content}</p>"
    elif tag == 'heading':
        return f"<h2>{content}</h2>"
    elif tag == "notes":
        return f"<div class='notes-container'>{content}</div>"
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
        citation_index = next(citation_counter) if citation_counter else -1
        href = elem.attrib.get('href', '#')
        doc_id = elem.attrib.get('doc-id', '')
        treatment = elem.attrib.get('treatment', '')
        ponente = elem.attrib.get('ponente', '')
        title = elem.attrib.get('title', '')
        decision_date = elem.attrib.get('decision_date', '')
        gr_number = elem.attrib.get('primary_case_number', '')
        cite_type = elem.attrib.get('type', '')

        attrs = f' href="/empowerlaph/{href}"'
        if doc_id: attrs += f' data-doc-id="{doc_id}"'
        if treatment: attrs += f' data-treatment="{treatment}"'
        if title: attrs += f' data-title="{title}"'
        if gr_number: attrs += f' data-gr-number="{gr_number}"'
        if decision_date: attrs += f' data-decision-date="{decision_date}"'
        if ponente: attrs += f' data-ponente="{ponente}"'
        if cite_type: attrs += f' data-citation-type="{cite_type}"'
        if not is_footnote_ref:
            return f'<span class="citation" id="citation-{doc_id}" data-index="{citation_index}" {attrs}>{content}</span>'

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
    elif tag == "summary":
        return f""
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

def embed_highlights_into_html_lxml_safe(html_text: str, highlights: list) -> str:
    """
    Safer method to embed <mark> tags using LXML, based on text offset
    while avoiding breaking HTML structure. Works well for generating PDFs.
    """
    parser = lxml_html.HTMLParser(encoding="utf-8")
    tree = lxml_html.fromstring(html_text, parser=parser)

    body = tree.find("body")
    if body is None:
        raise ValueError("No <body> tag found in HTML content.")

    # Gather all text nodes in the document in order
    text_nodes = []

    def gather_text_nodes(el):
        if el.tag in ("script", "style"):
            return
        for node in el:
            if isinstance(node, lxml_html.HtmlElement):
                gather_text_nodes(node)
            elif isinstance(node, lxml_html.HtmlComment):
                continue
            elif node.tail:
                text_nodes.append((node, "tail"))
            if node.text:
                text_nodes.append((node, "text"))

    gather_text_nodes(body)

    # Flatten the text
    full_text = ""
    node_offsets = []

    for node, attr in text_nodes:
        content = getattr(node, attr)
        start = len(full_text)
        full_text += content
        end = len(full_text)
        node_offsets.append((node, attr, start, end))

    # Sort highlights from last to first to avoid messing up offsets
    highlights_sorted = sorted(highlights, key=lambda h: h.start_offset, reverse=True)

    for h in highlights_sorted:
        start = h.start_offset
        end = start + h.length
        snippet = full_text[start:end]

        # Find the node that contains this snippet
        for node, attr, node_start, node_end in node_offsets:
            if start >= node_start and end <= node_end:
                content = getattr(node, attr)
                relative_start = start - node_start
                relative_end = end - node_start

                before = content[:relative_start]
                target = content[relative_start:relative_end]
                after = content[relative_end:]

                # Build new marked HTML
                marked = f'<mark style="background-color:{h.color or "yellow"}; padding:0 2px; border-radius:2px;" data-note="{html.escape(h.note or "")}">{html.escape(target)}</mark>'
                new_node = lxml_html.fragment_fromstring(f"{before}{marked}{after}", create_parent="span")

                # Replace the text content safely
                parent = node.getparent()
                if parent is not None:
                    parent.replace(node, new_node)
                break

    # Return modified HTML string
    return lxml_html.tostring(tree, encoding="unicode", pretty_print=True, method="html")
