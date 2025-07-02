def convert_statute_xml_to_html(elem, ns="redphil/resources/schema"):
    tag = elem.tag.split('}')[-1]
    content = elem.text or ''

    # Recurse through children
    for child in elem:
        content += convert_statute_xml_to_html(child, ns)
        if child.tail:
            content += child.tail

    # Element handling
    if tag == 'act':
        return f"<div class='statute'>{content}</div>"

    elif tag == 'meta':
        return f"<aside class='meta'>{content}</aside>"

    elif tag == 'practiceArea':
        return f"<span class='practice-area'>{content}</span>"

    elif tag == 'docTitle':
        return f"<h2 class='statute-title'>{content}</h2>"

    elif tag == 'citation':
        citation_type = elem.attrib.get('type', '')
        cls = f"citation-{citation_type}" if citation_type else "citation"
        return f"<h1 class='{cls}'>{content}</h1>"

    elif tag == 'heading':
        return f"<h2 class='heading'>{content}</h2>"

    elif tag == 'p':
        return f"<p>{content}</p>"

    elif tag == 'level':
        return f"<section class='statute-level'>{content}</section>"

    elif tag == 'note':
        eId = elem.attrib.get('eId', '')
        return f"<div class='note' id='{eId}'>{content}</div>"

    elif tag == 'noteRef':
        href = elem.attrib.get('href', '#')
        label = content.strip() or '*'
        return f'<sup><a class="note-ref" href="{href}">{label}</a></sup>'

    elif tag == 'ref':
        href = elem.attrib.get('href', '#')
        label = content.strip() or '[ref]'
        return f'<a class="cross-ref" href="{href}">{label}</a>'

    elif tag == 'b':
        return f"<strong>{content}</strong>"

    elif tag == 'i':
        return f"<em>{content}</em>"

    elif tag in ['ol', 'ul']:
        return f"<{tag}>{content}</{tag}>"

    elif tag == 'li':
        return f"<li>{content}</li>"

    elif tag == 'sup':
        return f"<sup>{content}</sup>"

    elif tag == 'table':
        return f"<table>{content}</table>"

    elif tag == 'tr':
        return f"<tr>{content}</tr>"

    elif tag == 'td':
        return f"<td>{content}</td>"

    elif tag == 'th':
        return f"<th>{content}</th>"

    elif tag == 'img':
        return ''  # ignore images for statutes

    else:
        return content.strip()
