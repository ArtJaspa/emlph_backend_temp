import os
import zipfile
import shutil
import argparse
import tempfile

def extract_and_rename_xml(source_root, destination):
    if not os.path.exists(source_root):
        print(f"❌ Source path does not exist: {source_root}")
        return

    print(f"✅ Scanning source: {source_root}")
    os.makedirs(destination, exist_ok=True)

    # Traverse year folders
    for year in os.listdir(source_root):
        year_path = os.path.join(source_root, year)
        if not os.path.isdir(year_path):
            print(f"⏭️ Skipping non-directory: {year_path}")
            continue

        print(f"📁 Found year: {year}")

        # Traverse month folders
        for month in os.listdir(year_path):
            month_path = os.path.join(year_path, month)
            if not os.path.isdir(month_path):
                print(f"⏭️ Skipping non-directory: {month_path}")
                continue

            print(f"📂 Found month: {month}")

            # Traverse zip files
            for zip_name in os.listdir(month_path):
                if not zip_name.lower().endswith(".zip"):
                    continue

                docket = zip_name.replace(".zip", "")
                zip_path = os.path.join(month_path, zip_name)

                print(f"📦 Found zip: {zip_name}")

                try:
                    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                        for zip_entry in zip_ref.namelist():
                            if zip_entry.endswith("Case/index.xml"):
                                with tempfile.TemporaryDirectory() as tmpdirname:
                                    zip_ref.extract(zip_entry, tmpdirname)
                                    extracted_path = os.path.join(tmpdirname, zip_entry)

                                    new_filename = f"{docket}_{year}_{month}.xml"
                                    new_path = os.path.join(destination, new_filename)

                                    shutil.copy(extracted_path, new_path)
                                    print(f"✅ Copied: {new_filename}")
                                break  # Done with this zip
                        else:
                            print(f"⚠️ index.xml not found in {zip_name}")
                except Exception as e:
                    print(f"❌ Error processing {zip_name}: {e}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract and rename index.xml files from zipped folders")
    parser.add_argument("source", help="Path to the source folder (sample xml)")
    parser.add_argument("destination", help="Path to the destination folder for renamed XMLs")
    args = parser.parse_args()

    extract_and_rename_xml(args.source, args.destination)
