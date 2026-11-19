#############################################################################
#
# Description: Download year of SPC outlooks.
#
# Example command: python downloadSPCoutlooks.py 2015 data/SPC_outlooks
#
# Author:    Thea Sandmael - 20250502
# Last edit: Thea Sandmael - 20250707
#
#############################################################################

import argparse, re, requests
from datetime import datetime, date, timedelta
from os import listdir, makedirs, path
from sys import argv
from tqdm import tqdm

def main(year, outdir):
   currentYear = datetime.now().year
   # Build a regex pattern for years 2003 to current
   pattern = rf"\b(200[3-9]|20[1-9][0-9]|{currentYear})\b"
   matches = re.findall(pattern, str(year))
   if len(matches) == 0:
      print("{} is not a valid year. Need year between 2003 to present.".format(year))
      exit()
   # Web directory URL
   base_url = 'https://www.spc.noaa.gov/products/outlook/archive/{}'.format(year)

   currentDate = date(int(year), 1, 1)
   endDate = date(int(year) + 1, 1, 1)  # first day of next year
   totalDays = (endDate - currentDate).days

   d3times = ["0730", "0830"]
   if int(year) >= 2025:
      d3times.extend(["1930"])

   # Check if the directory exists
   fulloutdir = "{}/{}".format(outdir, str(year))
   if not path.exists(fulloutdir):
      makedirs(fulloutdir)
      existingFiles = []
   else:
      existingFiles = listdir(fulloutdir)
      existingFiles = [x for x in existingFiles if ".html" in x]
      existingFiles.sort()

   for _ in tqdm(range(totalDays)):
      for dy in ["day1otlk", "day2otlk", "day3otlk"]:
         times = []
         if dy == "day1otlk":
            times.extend(["0100", "1200", "1300", "1630", "2000"])
         elif dy == "day2otlk":
            times.extend(["0600", "0700", "1730"])
         elif dy == "day3otlk":
            times.extend(d3times)
         for t in times:
            file = "{}_{}_{}.html".format(dy, currentDate.strftime('%Y%m%d'), t)
            if file in existingFiles:
               continue
            try:
               # Fetch the directory listing page
               response = requests.get(base_url + '/' + file)
               if response.status_code < 400:
                  res = response.text
                  with open("{}/{}".format(fulloutdir, file), 'w', encoding='utf-8') as f:
                     f.write(res)
               else:
                  if response.status_code > 500:
                     print(f"Error occurred for file {file}: {response.status_code}")
            except:
               print("Unable to download {}".format(base_url + '/' + file))
      currentDate += timedelta(days=1)

   downloadOutlookTextFromHtml(year, outdir, outdir)

def downloadOutlookTextFromHtml(year, htmlBaseDir, txtBaseDir):
   if int(year) < 2005:
      print("No SPC outlook text files available before {}".format(year))
      return

   htmlYearDir = "{}/{}".format(htmlBaseDir, year)
   if not path.exists(htmlYearDir):
      print("HTML directory does not exist: {}".format(htmlYearDir))
      return

   files = listdir(htmlYearDir)
   files = [x for x in files if ".html" in x]
   files.sort()

   base_url = 'https://www.spc.noaa.gov/products/outlook/archive/{}'.format(year)
   base_url48 = 'https://www.spc.noaa.gov/products/exper/day4-8/archive/{}'.format(year)
   dt = lambda s: ''.join(re.findall(r'\d{8}|\d{4}(?=\.html)', s)) if re.search(r'\d{8}.*\d{4}', s) else None
   dt48 = lambda s: ''.join(re.findall(r'\d{8}(?=\.html)', s)) if re.search(r'\d{8}', s) else None

   txtYearDir = "{}/{}".format(txtBaseDir, str(year))
   if not path.exists(txtYearDir):
      makedirs(txtYearDir)
      existingTxt = []
   else:
      existingTxt = listdir(txtYearDir)
      existingTxt = [x for x in existingTxt if ".txt" in x]
      existingTxt.sort()

   for olHTML in tqdm(files, desc="Text", leave=False):
      try:
         if int(year) == 2005 and int(dt(olHTML)) < 200503240100:
            continue
      except:
         continue

      if "day4-8" in olHTML.lower():
         url = base_url48
      else:
         url = base_url

      txtstr = "KWNSPTSD"
      if "day1" in olHTML.lower():
         txtstr += "Y1_"
      elif "day2" in olHTML.lower():
         txtstr += "Y2_"
      elif "day3" in olHTML.lower():
         txtstr += "Y3_"
      elif "day4-8" in olHTML.lower():
         txtstr += "48_"
      else:
         print("No day specified in file name {}".format(olHTML))
         continue

      try:
         if "day4-8" in olHTML.lower():
            txtstr += dt48(olHTML) + ".txt"
         else:
            txtstr += dt(olHTML) + ".txt"
      except:
         print("Issue with time in {}".format(olHTML))
         continue

      if txtstr in existingTxt:
         continue
      try:
         response = requests.get(url + '/' + txtstr)
         if response.status_code < 400:
            with open("{}/{}".format(txtYearDir, txtstr), 'w', encoding='utf-8') as f:
               f.write(response.text)
         else:
            print(f"Error occurred for file {txtstr}: {response.status_code}")
      except:
         print("Unable to download {}".format(url + '/' + txtstr))

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Download year of SPC outlooks.")
   parser.add_argument("year",      type=str, nargs=1, help="Year to download data for.")
   parser.add_argument("outputDir", type=str, nargs=1, help="Output directory where the output files will be saved")
   args = parser.parse_args(argv[1:])

   # Check if the directory exists
   if not path.exists(args.outputDir[0]):
      # Ask the user if they want to create the directory
      create_dir = input("The directory {} does not exist. Would you like to create it? (y/n): ".format(args.outputDir[0])).strip().lower()
      
      if create_dir == 'y':
         try:
            makedirs(args.outputDir[0])
            print("Directory {} created successfully.".format(args.outputDir[0]))
         except Exception as e:
            print("An error occurred while creating the directory: {}".format(e))
            exit()
      else:
         print("Directory creation was canceled. Restart with valid output directory. Exiting.")
         exit()

   main(args.year[0], args.outputDir[0])