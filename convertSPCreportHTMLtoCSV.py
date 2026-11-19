#############################################################################
#
# Description: Convert SPC htmls to reports
#
# Example command: python convertSPCreportHTMLtoCSV.py data/SPC_preliminary_reports/2004/htmls data/SPC_preliminary_reports/2004/unfiltered
#
# Author:    Thea Sandmael - 20251022
# Last edit: Thea Sandmael - 20251022
#
#############################################################################

import argparse, csv, os, re
from sys import argv
from tqdm import tqdm


def clean_text(cell):
   """Clean HTML tags and whitespace."""
   text = re.sub(r'<.*?>', '', cell)
   text = text.replace('&nbsp;', ' ')
   text = re.sub(r'\s+', ' ', text)
   return text.strip()


def extract_report_section(html):
   """Extract only up to 'Fields marked UNK are unknown'."""
   end_marker = "Fields marked UNK are unknown"
   end_index = html.find(end_marker)
   if end_index != -1:
      html = html[:end_index]
   return html


def detect_html_format(html):
   """
   Determine whether the HTML is modern or legacy SPC report.
   Legacy SPC files (early 2000s) use <th colspan="8">Section Reports</th>.
   """
   if re.search(r'<th[^>]*colspan=["\']?8["\']?[^>]*>.*Reports', html, re.IGNORECASE):
      return "legacy"
   return "modern"


def parse_section(html, section_name, header, html_format="modern"):
   """
   Extract rows for a given section (Tornado, Hail, Wind)
   Supports both modern and legacy SPC HTML structures.
   """
   # Find the section header
   pattern_section = re.compile(
      rf'<th[^>]*>{section_name}</th>|<th[^>]*colspan=["\']?8["\']?[^>]*>{section_name}.*?</th>',
      flags=re.DOTALL | re.IGNORECASE
   )
   match = pattern_section.search(html)
   if not match:
      return [header]

   # Determine section HTML bounds
   start = match.end()
   next_header = re.search(
      r'<th[^>]*colspan=["\']?8["\']?[^>]*>.*Reports.*?</th>',
      html[start:], re.DOTALL | re.IGNORECASE
   )
   end = start + next_header.start() if next_header else len(html)
   section_html = html[start:end]

   # Skip if "No reports received"
   if re.search(r'No reports received', section_html, re.IGNORECASE):
      return [header]

   # Extract nested table if it exists
   inner_match = re.search(r'<table[^>]*>(.*?)</table>', section_html, re.DOTALL | re.IGNORECASE)
   if inner_match:
      section_html = inner_match.group(1)

   # Extract <tr> rows
   rows = re.findall(r'<tr[^>]*>(.*?)</tr>', section_html, flags=re.DOTALL | re.IGNORECASE)
   data_rows = []

   for row_html in rows:
      # Skip header or non-data rows
      if '<th' in row_html:
         continue

      # Extract <td> cells
      cells = re.findall(r'<td[^>]*>(.*?)</td>', row_html, flags=re.DOTALL | re.IGNORECASE)
      clean_cells = [clean_text(cell) for cell in cells if cell.strip()]

      # Fallback for legacy rows using <font> only
      if not clean_cells and '<font' in row_html:
         clean_cells = [clean_text(c) for c in re.findall(r'<font[^>]*>(.*?)</font>', row_html)]

      # Skip unwanted "Full report..." lines
      if any("Full report in comma-separated values" in c for c in clean_cells):
         continue

      if clean_cells:
         data_rows.append(clean_cells)

   if not data_rows:
      return [header]

   return [header] + data_rows


def process_file(filepath, outputFolder):
   with open(filepath, 'r', encoding='utf-8') as f:
      html = f.read()

   html = extract_report_section(html)
   html_format = detect_html_format(html)

   tornado_header = ["Time", "F-Scale", "Location", "County", "State", "Lat", "Lon", "Comments"]
   hail_header = ["Time", "Size", "Location", "County", "State", "Lat", "Lon", "Comments"]
   wind_header = ["Time", "Speed", "Location", "County", "State", "Lat", "Lon", "Comments"]

   tornado_data = parse_section(html, "Tornado Reports", tornado_header, html_format)
   hail_data = parse_section(html, "Hail Reports", hail_header, html_format)
   wind_data = parse_section(html, "Wind Reports", wind_header, html_format)

   csv_filename = os.path.join(
      outputFolder,
      os.path.basename(filepath)[:os.path.basename(filepath).rfind('.')] + '.csv'
   )

   with open(csv_filename, 'w', newline='', encoding='utf-8') as csvfile:
      writer = csv.writer(csvfile)
      for row in tornado_data:
         writer.writerow(row)
      for row in hail_data:
         writer.writerow(row)
      for row in wind_data:
         writer.writerow(row)


def main(inputFolder, outputFolder):
   files = [f for f in os.listdir(inputFolder) if f.lower().endswith('.html')]

   print("Processing files:")
   for filename in tqdm(files):
      filepath = os.path.join(inputFolder, filename)
      process_file(filepath, outputFolder)


if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='Parse SPC HTML storm reports into CSV.')
   parser.add_argument('inputDir',  type=str, nargs=1, help='Input directory with HTML files')
   parser.add_argument('outputDir', type=str, nargs=1, help='Output directory for CSV files')
   args = parser.parse_args(argv[1:])

   if not os.path.exists(args.inputDir[0]):
      print(f"Input directory {args.inputDir[0]} does not exist. Exiting.")
      exit()

   if not os.path.exists(args.outputDir[0]):
      create_dir = input(f"The directory {args.outputDir[0]} does not exist. Create it? (y/n): ").strip().lower()
      if create_dir == 'y':
         try:
            os.makedirs(args.outputDir[0])
            print(f"Directory {args.outputDir[0]} created successfully.")
         except Exception as e:
            print(f"Error creating directory: {e}")
            exit()
      else:
         print("Directory creation canceled. Exiting.")
         exit()

   main(args.inputDir[0], args.outputDir[0])