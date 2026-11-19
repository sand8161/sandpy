#############################################################################
#
# Description: Download year of SPC outlooks.
#
# Example command: python downloadSPCmds.py 2003 data/SPC_mds
#
# Author:    Thea Sandmael - 20250505
# Last edit: Thea Sandmael - 20260901
#
#############################################################################

import argparse, re, requests
from sys import argv
from os import listdir, makedirs, path
from datetime import datetime
from tqdm import tqdm

def main(year, outdir, endMDnum = -1):
   currentYear = datetime.now().year
   # Build a regex pattern for years 2001 to current
   pattern = rf"\b(200[1-9]|20[1-9][0-9]|{currentYear})\b"
   matches = re.findall(pattern, str(year))
   if len(matches) == 0:
      print("{} is not a valid year. Need year between 2001 to present.".format(year))
      exit()
   
   # Web directory URL
   base_url = 'https://www.spc.noaa.gov/products/md/{}/'.format(year)

   if endMDnum < 0:
      endMDnum = getHighestMD(year)
      print("Highest MD number for {} is {}. Downloading all MDs.".format(year, endMDnum))
      exit()

   if endMDnum > 0:
      matches = ["md{}.html".format(str(x).zfill(4)) for x in range(1, endMDnum + 1)]
   else:
      # Fetch the directory listing page
      response = requests.get(base_url)
      html = response.text

      # Find all links to .html files containing "md"
      matches = re.findall(r'href=["\'](.*?md.*?\.html?)["\']', html, re.IGNORECASE)

      if len(matches) == 0:
         print("Couldn't find any mesoscale discussions.")
         exit()

      # Check if the directory exists
      fulloutdir = "{}/{}".format(outdir, str(year))
      if not path.exists(fulloutdir):
         makedirs(fulloutdir)
      else:
         existingFiles = listdir(fulloutdir)
         matches = [x for x in matches if x not in existingFiles]
      # Fetch the directory listing page
      response = requests.get(base_url)
      html = response.text

      # Find all links to .html files containing "md"
      matches = re.findall(r'href=["\'](.*?md.*?\.html?)["\']', html, re.IGNORECASE)

      if len(matches) == 0:
         print("Couldn't find any mesoscale discussions. Try providing an end MD number with -e.")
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
      file_response = requests.get("{}{}".format(base_url, filename))
      with open("{}/{}".format(fulloutdir, filename), 'w', encoding='utf-8') as f:
         f.write(file_response.text)

def getHighestMD(year):
   # Finds the highest issued SPC watch number for a given year using 
   # exponential and binary search with HTTP HEAD requests.
   session = requests.Session()
   
   def mdExists(num):
      url = f"https://www.spc.noaa.gov/products/md/{year}/md{num:04d}.html"
      try:
         # Use HEAD instead of GET to download only headers, not the full HTML
         response = session.head(url, timeout=5)
         return response.status_code == 200
      except requests.RequestException:
         return False

   # 1. Exponential Search: Find a range [low, high] where the highest watch lives
   low = 1
   high = 1
   
   if not mdExists(low):
      return 0  # No MDs issued yet for this year
      
   while mdExists(high):
      low = high
      high *= 2
      
      # Hard limit: The SPC has never issued >2000 MDs in a single year.
      if high > 7096: 
         break

   # 2. Binary Search: Pinpoint the exact highest number between low and high
   highest = low
   left = low
   right = high
   
   while left <= right:
      mid = (left + right) // 2
      if mdExists(mid):
         highest = mid
         left = mid + 1  # Search higher
      else:
         right = mid - 1 # Search lower
         
   return highest

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Download year of SPC outlooks.")
   parser.add_argument("year",      type=str, nargs=1, help="Year to download data for.")
   parser.add_argument("outputDir", type=str, nargs=1, help="Output directory where the output files will be saved.")
   parser.add_argument("-e", metavar="endMDnum", type=int, default=-1, help="The highest MD number to download. If not specified, all MDs will be downloaded.")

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
      
   main(args.year[0], args.outputDir[0], endMDnum = args.e)