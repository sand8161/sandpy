#############################################################################
#
# Description: Download year of SPC outlooks.
#
# Example command: python downloadSPCoutlooks.py 2015 data/SPC_outlooks
#
# Author:    Thea Sandmael - 20250502
# Last edit: Thea Sandmael - 20250508
#
#############################################################################

import argparse, re, requests
from sys import argv
from os import listdir, makedirs, path
from datetime import datetime, date, timedelta
from tqdm import tqdm

def main(year, outdir):
   currentYear = datetime.now().year
   # Build a regex pattern for years 2005 to current
   pattern = rf"\b(200[5-9]|20[1-9][0-9]|{currentYear})\b"
   matches = re.findall(pattern, str(year))
   if len(matches) == 0:
      print("{} is not a valid year. Need year between 2005 to present.".format(year))
      exit()
   base_url = 'https://www.spc.noaa.gov/products/exper/day4-8/archive/{}'.format(year)
   if int(year) < 2008:
      # Fetch the directory listing page
      response = requests.get(base_url)
      html = response.text

      # Find all links to .html files containing "otlk"
      matches = re.findall(r'href=\"(day\d{1}\-\d{1}_\d{8}?\.html)', html, re.IGNORECASE)

      if len(matches) == 0:
         print("Couldn't find any outlooks.")
         exit()

      # Check if the directory exists
      fulloutdir = "{}/{}".format(outdir, str(year))
      if not path.exists(fulloutdir):
         makedirs(fulloutdir)
      else:
         existingFiles = listdir(fulloutdir)
         matches = [x for x in matches if x not in existingFiles]

      print("Downloading htmls:")
      for filename in tqdm(matches):
         file_response = requests.get("{}/{}".format(base_url, filename))
         with open("{}/{}".format(fulloutdir, filename), 'w', encoding='utf-8') as f:
            f.write(file_response.text)
   else:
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
         file = "day4-8_{}.html".format(currentDate.strftime('%Y%m%d'))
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

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Download year of SPC day 4-8 outlooks.")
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