# case/management/commands/import_cases.py

from django.core.management.base import BaseCommand
from case.utils import extract_case_from_xml  # adjust this import if your app isn't named "case"

class Command(BaseCommand):
    help = 'Import case from XML file'

    def add_arguments(self, parser):
        parser.add_argument('file_path', type=str, help='Path to the XML file')

    def handle(self, *args, **options):
        file_path = options['file_path']

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                xml_content = f.read()
                case = extract_case_from_xml(xml_content)
                case.save()
                self.stdout.write(self.style.SUCCESS(f"Case '{case.title}' imported successfully."))
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"Error importing case: {e}"))
