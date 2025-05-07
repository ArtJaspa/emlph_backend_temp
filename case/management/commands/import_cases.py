# # case/management/commands/import_cases.py

# from django.core.management.base import BaseCommand
# from case.utils import extract_case_from_xml  # adjust this import if your app isn't named "case"

# class Command(BaseCommand):
#     help = 'Import case from XML file'

#     def add_arguments(self, parser):
#         parser.add_argument('file_path', type=str, help='Path to the XML file')

#     def handle(self, *args, **options):
#         file_path = options['file_path']

#         try:
#             with open(file_path, 'r', encoding='utf-8') as f:
#                 xml_content = f.read()
#                 case = extract_case_from_xml(xml_content)
#                 case.save()
#                 self.stdout.write(self.style.SUCCESS(f"Case '{case.title}' imported successfully."))
#         except Exception as e:
#             self.stderr.write(self.style.ERROR(f"Error importing case: {e}"))

# case/management/commands/import_cases.py

import os
from django.core.management.base import BaseCommand
import xml.etree.ElementTree as ET
from datetime import date, datetime
from case.models import Case

class Command(BaseCommand):
    help = 'Import all XML case files from a directory'

    def add_arguments(self, parser):
        parser.add_argument('directory_path', type=str, help='Path to the directory containing XML files')

    def handle(self, *args, **options):
        directory_path = options['directory_path']

        if not os.path.isdir(directory_path):
            self.stderr.write(self.style.ERROR(f"'{directory_path}' is not a valid directory."))
            return

        xml_files = [f for f in os.listdir(directory_path) if f.lower().endswith('.xml')]

        if not xml_files:
            self.stdout.write(self.style.WARNING("No XML files found in the directory."))
            return

        for file_name in xml_files:
            file_path = os.path.join(directory_path, file_name)
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    xml_content = f.read()
                    case = migrate_case_from_xml(xml_content)
                    case.save()
                    self.stdout.write(self.style.SUCCESS(f"✅ Imported '{file_name}' as case: {case.primary_title}"))
            except Exception as e:
                self.stderr.write(self.style.ERROR(f"❌ Failed to import '{file_name}': {e}"))

def migrate_case_from_xml(xml_content):
    ns = {'phillaw': 'redphil/resources/schema'}
    root = ET.fromstring(xml_content)

    judgment = root.find('phillaw:judgment', ns)
    judgment_body = judgment.find('phillaw:judgmentBody', ns)
    meta = judgment.find('phillaw:meta', ns)

    # Reverse the order: move judgmentBody before meta
    if judgment_body is not None and meta is not None:
        judgment.remove(judgment_body)
        judgment.remove(meta)
        judgment.insert(0, judgment_body)
        judgment.insert(1, meta)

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
                primary_gr = ''.join(elem.itertext()).strip().translate(str.maketrans('', '', '[,]'))
            if tag == 'date':
                decision_date = elem.attrib.get('date')
    if decision_date is None:
        print('NO DECISION DATE')
        decision_date = date.today()
    print("Raw decision date:", decision_date, "Type:", type(decision_date))
    case_data = {
        'decision_date': parse_decision_date(decision_date),
        'full_text': ''.join(line.strip() for line in judgment_body.itertext()).strip(),
        'ponente': ''.join(judge.itertext()).strip() if judge is not None else None,
        'division': ''.join(court.itertext()).strip() if court is not None else None,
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
        raw_xml = ET.tostring(root, encoding='unicode')
    )

    new_case.save()
    return new_case

def parse_decision_date(raw_date):
    if isinstance(raw_date, date):  # already a date
        return raw_date
    try:
        # Try ISO format first: "2023-05-01"
        return datetime.strptime(raw_date, "%Y-%m-%d").date()
    except ValueError:
        try:
            # Try full month format: "April 5, 2023"
            return datetime.strptime(raw_date, "%B %d, %Y").date()
        except ValueError:
            # fallback
            return date.today()
