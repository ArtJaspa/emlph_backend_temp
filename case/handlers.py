from lxml import etree as ET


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
