from lxml import etree as ET
from .helpers import convert_xml_to_html
# from case.utils import determine_citation_type
from case.helpers import wrap_text_with_ref

class CaseXMLHandler:
    def __init__(self, xml_content):
        self.ns = {'phillaw': 'redphil/resources/schema'}
        self.xml_content = xml_content
        self.root = self._parse_xml()

    def _parse_xml(self):
        try:
            return ET.fromstring(self.xml_content.encode('utf-8'))
        except ET.ParseError as e:
            print(f"Error parsing XML: {e}")
            return None

    def get_court_division(self):
        try:
            return self.root.find('.//phillaw:court/phillaw:b', namespaces=self.ns).text
        except AttributeError:
            return None

    def get_gr_number(self):
        try:
            return self.root.find('.//phillaw:ref', namespaces=self.ns).text
        except AttributeError:
            return None

    def get_decision_date(self):
        try:
            return self.root.find('.//phillaw:date', namespaces=self.ns).text
        except AttributeError:
            return None

    def get_case_title(self):
        try:
            parties = self.root.findall('.//phillaw:party', namespaces=self.ns)
            connector = self.root.find('.//phillaw:connector', namespaces=self.ns).text
            party_names = ' '.join([p.text for p in parties if p.text])
            return f"{party_names} {connector}"
        except AttributeError:
            return None

    def update_ref(self, ref_text=None, new_href=None, doc_id=None, treatment=None, citation_type=None):
        """
        Find <ref> tags and update attributes. Optionally filter by inner text (ref_text).
        """
        refs = self.root.findall('.//phillaw:ref', namespaces=self.ns)
        updated = False

        for ref in refs:
            if ref_text and ref.text != ref_text:
                continue

            if any([new_href, doc_id, treatment, citation_type]):
                if new_href:
                    ref.set('href', new_href)
                if doc_id:
                    ref.set('doc-id', doc_id)
                if treatment:
                    previous_treatment = ref.get('treatment')
                    if not previous_treatment == treatment:
                        if previous_treatment == "cited":
                            pass
                        ref.set('treatment', treatment)
                if citation_type:
                    ref.set('type', citation_type)
                updated = True

        return updated

    def create_new_ref(self, target_text, href="dummy"):
        wrap_text_with_ref(self.root, target_text, href)

    def get_citations(self):
        citations = []
        refs = self.root.findall('.//phillaw:ref',self.ns)
        ref_texts = set()
        for ref in refs:
            text = ''.join(ref.itertext()).strip()
            href = ref.attrib.get('href', 'dummy')
            treatment = ref.attrib.get('treatment', '')
            doc_id = ref.attrib.get('doc-id', '')
            citation_type = ref.attrib.get('type', '')
            ref_data = {"text": text, "href": href, "treatment": treatment, "doc_id": doc_id, "type": citation_type}

            if text not in ref_texts:
                ref_texts.add(text)
                citations.append(ref_data)
        return citations

    def to_html(self):
        return convert_xml_to_html(self.root, self.ns)

    def get_updated_xml(self):
        """Return the modified XML as a pretty string."""
        return ET.tostring(self.root, pretty_print=True, encoding='utf-8').decode('utf-8')

    def get_refs(self):
       return self.root.findall('.//phillaw:ref', namespaces=self.ns)
