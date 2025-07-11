from lxml import etree as ET

from .helpers import convert_xml_to_html
# from case.utils import determine_citation_type
from case.helpers import wrap_text_with_ref
from .models import Case
from typing import List
from itertools import count
class CaseXMLHandler:
    def __init__(self, case:Case):
        self.ns = {'phillaw': 'redphil/resources/schema'}
        self.xml_content = case.raw_xml
        self.case = case
        self.root = self._parse_xml()

    def _parse_xml(self):
        try:
            return ET.fromstring(self.xml_content.encode('utf-8'))
        except ET.ParseError as e:
            print(f"Error parsing XML: {e}")
            return None

    def get_court_division(self):
        if self.root is None:
            return None
        try:
            return self.root.find('.//phillaw:court/phillaw:b', namespaces=self.ns).text
        except AttributeError:
            return None

    def get_gr_number(self):
        if self.root is None:
            return None
        try:
            return self.root.find('.//phillaw:ref', namespaces=self.ns).text
        except AttributeError:
            return None

    def get_decision_date(self):
        if self.root is None:
            return None
        try:
            return self.root.find('.//phillaw:date', namespaces=self.ns).text
        except AttributeError:
            return None

    def get_case_title(self):
        if self.root is None:
            return None
        try:
            parties = self.root.findall('.//phillaw:party', namespaces=self.ns)
            connector = self.root.find('.//phillaw:connector', namespaces=self.ns).text
            party_names = ' '.join([p.text for p in parties if p.text])
            return f"{party_names} {connector}"
        except AttributeError:
            return None

    def update_ref(self, ref_text=None, new_href=None, doc_id=None, treatment=None, citation_type=None, title=None, primary_case_number=None, decision_date=None, ponente=None):
        print('CASENUJMBER', primary_case_number)
        """
        Find <ref> tags and update attributes. Optionally filter by inner text (ref_text).
        Sync changes with CaseCitation model. Create a new one if citation-id or doc-id is missing.
        """
        refs = self.root.xpath('.//phillaw:ref[not(ancestor::phillaw:note)]', namespaces=self.ns)
        updated = False



        for ref in refs:
            if ref_text and ref.text and ref.text.strip() != ref_text.strip():
                continue

            citation_id = ref.get('citation-id')
            prev_doc_id = ref.get('doc-id')
            prev_treatment = ref.get('treatment')

            ref_updated = False

            # Update XML attributes
            if new_href:
                ref.set('href', new_href)
                ref_updated = True

            if doc_id and (prev_doc_id != doc_id):
                ref.set('doc-id', doc_id)
                ref.set('title', title)
                ref.set('decision_date', decision_date)
                ref.set('primary_case_number', primary_case_number)
                ref.set('ponente', ponente)
                ref.set('treatment', treatment or 'cited')

                ref_updated = True

            if treatment and treatment != prev_treatment:
                ref.set('treatment', treatment)
                ref_updated = True

            if citation_type:
                ref.set('type', citation_type)
                ref_updated = True

            if ref_updated:
                # Create or update CaseCitation
                from case.models import Case, CaseCitation  # avoid circular import
                try:
                    citing_case = self.case  # from handler
                    cited_case = Case.objects.get(pk=doc_id) if doc_id else None

                    if not citation_id and cited_case:
                        citation = CaseCitation.objects.create(
                            citing_case=citing_case,
                            cited_case=cited_case,
                            treatment=treatment or 'cited',
                            citation_type=citation_type or 'case',
                            ref_text=ref_text or '',
                        )
                        ref.set('citation-id', str(citation.id))
                    elif citation_id:
                        citation = CaseCitation.objects.filter(pk=citation_id).first()
                        if citation:
                            if cited_case:
                                citation.cited_case = cited_case
                            if treatment:
                                citation.treatment = treatment
                            if citation_type:
                                citation.citation_type = citation_type
                            citation.ref_text = ref_text or citation.ref_text
                            citation.save()
                except Exception as e:
                    print(f"Error handling CaseCitation: {e}")

                updated = True

        return updated
    def remove_ref_tags(self, ref_text=None):
        """
        Removes all <ref> tags while preserving their text and tail.
        Does not add any new tags like <text>.
        """
        refs = self.root.findall('.//phillaw:ref', namespaces=self.ns)

        for ref in refs:
            if ref_text and (ref.text or '').strip() != ref_text.strip():
                continue

            parent = ref.getparent()
            index = parent.index(ref)

            # Handle ref.text
            if ref.text:
                # Add the text to the previous element's tail or to parent.text if it's the first child
                if index > 0:
                    prev = parent[index - 1]
                    prev.tail = (prev.tail or '') + ref.text
                else:
                    parent.text = (parent.text or '') + ref.text

            # Handle ref.tail
            if ref.tail:
                # Append tail to the previous element if possible
                if index > 0:
                    prev = parent[index - 1]
                    prev.tail = (prev.tail or '') + ref.tail
                else:
                    parent.text = (parent.text or '') + ref.tail

            parent.remove(ref)



    def unlink_ref(self, ref_text=None, dummy_href="#"):
        from case.models import CaseCitation
        refs = self.root.findall('.//phillaw:ref', namespaces=self.ns)
        updated = False

        for ref in refs:
            if ref_text and ref.text and ref.text.strip() != ref_text.strip():
                continue

            citation_id = ref.get('citation-id')
            if citation_id:
                CaseCitation.objects.filter(pk=citation_id).delete()
                ref.attrib.pop('citation-id', None)

            ref.attrib.pop('doc-id', None)
            ref.set('href', dummy_href)

            updated = True

        return updated


    def create_new_ref(self, target_text, href="dummy"):
        wrap_text_with_ref(self.root, target_text, href)
    def get_citations(self):
            citations = []
            refs = self.root.xpath('.//phillaw:ref[not(ancestor::phillaw:note)]', namespaces=self.ns)
            # ref_texts = set()
            ref_texts = set()
            for ref in refs:
                text = ''.join(ref.itertext()).strip()
                href = ref.attrib.get('href', 'dummy')
                treatment = ref.attrib.get('treatment', '')
                doc_id = ref.attrib.get('doc-id', '')
                citation_type = ref.attrib.get('type', '')
                ref_data = {"text": text, "href": href, "treatment": treatment, "doc_id": doc_id, "type": citation_type}
                # if text not in ref_texts:
                #     ref_texts.add(text)
                #     citations.append(ref_data)
                citations.append(ref_data)
            return citations

    def to_html(self):
        if self.root is None:
            return None
        citation_counter = count()
        return convert_xml_to_html(self.root, self.ns, citation_counter=citation_counter)

    def get_updated_xml(self):
        if self.root is None:
            return None
        """Return the modified XML as a pretty string."""
        return ET.tostring(self.root, pretty_print=True, encoding='utf-8').decode('utf-8')

    def get_refs(self) -> List[ET._Element]:
        if self.root is None:
            return []
        return self.root.findall('.//phillaw:ref', namespaces=self.ns)
