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
from case.utils import migrate_case_from_xml  # adjust if needed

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
