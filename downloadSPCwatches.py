#############################################################################
#
# Description: Download year of SPC outlooks.
#
# Example command: python downloadSPCwatches.py 2003 data/SPC_watches
#
# Author:    Thea Sandmael - 20250508
# Last edit: Thea Sandmael - 20250508
#
#############################################################################

import argparse, re, requests
from sys import argv
from os import listdir, makedirs, path
from datetime import datetime
from tqdm import tqdm

def main(year, outdir, endWatchNum = -1):
   currentYear = datetime.now().year
   # Build a regex pattern for years 2003 to current
   pattern = rf"\b(200[3-9]|20[1-9][0-9]|{currentYear})\b"
   matches = re.findall(pattern, str(year))
   if len(matches) == 0:
      print("{} is not a valid year. Need year between 2003 to present.".format(year))
      exit()
   
   # Web directory URL
   base_url = 'https://www.spc.noaa.gov/products/watch/{}'.format(year)
   fulloutdir = "{}/{}".format(outdir, str(year))
   # Check if the directory exists
   if not path.exists(fulloutdir):
      makedirs(fulloutdir)
   else:
      existingFiles = listdir(fulloutdir)

   if int(year) < 2007:   
      # Fetch the directory listing page
      response = requests.get(base_url)
      html = response.text

      matches = re.findall(r'href=\"(w(?:w|ou|s|wp)\d{4}(?:_[a-z]+)?\.html)', html, re.IGNORECASE)

      if len(matches) == 0:
         print("Couldn't find any watches.")
         exit()
      matches = [x for x in matches if x not in existingFiles]

      print("Downloading htmls:")
      for filename in tqdm(matches):
         file_response = requests.get("{}/{}".format(base_url, filename))
         with open("{}/{}".format(fulloutdir, filename), 'w', encoding='utf-8') as f:
            f.write(file_response.text)
   else:
      if endWatchNum < 0:
         endWatchNum = getHighestWatch(year)
         print("Highest watch number for {} is {}. Downloading all watches.".format(year, endWatchNum))
      existingFiles = listdir(fulloutdir)
      existingFiles.sort()
      if endWatchNum > 0:
         files = ["wou{}.html".format(str(x).zfill(4)) for x in range(1, endWatchNum + 1)]
         files += ["wwp{}.txt".format(str(x).zfill(4)) for x in range(1, endWatchNum + 1)]
         files += ["ww{}.html".format(str(x).zfill(4)) for x in range(1, endWatchNum + 1)]
         files += ["ws{}.html".format(str(x).zfill(4)) for x in range(1, endWatchNum + 1)]
         files += ["ww{}_prob.html".format(str(x).zfill(4)) for x in range(1, endWatchNum + 1)]
      else:
         print("No existing files found and no end watch number specified. Please specify an end watch number with -e.")
         exit()
      for file in tqdm(files):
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
               #if response.status_code > 500:
               print(f"Error occurred for file {base_url}/{file}: {response.status_code}")
         except:
            print("Unable to download {}".format(base_url + '/' + file))

def getHighestWatch(year):
   # Finds the highest issued SPC watch number for a given year using 
   # exponential and binary search with HTTP HEAD requests.
   session = requests.Session()
   
   def watchExists(num):
      url = f"https://www.spc.noaa.gov/products/watch/{year}/ww{num:04d}.html"
      try:
         # Use HEAD instead of GET to download only headers, not the full HTML
         response = session.head(url, timeout=5)
         return response.status_code == 200
      except requests.RequestException:
         return False

   # 1. Exponential Search: Find a range [low, high] where the highest watch lives
   low = 1
   high = 1
   
   if not watchExists(low):
      return 0  # No watches issued yet for this year
      
   while watchExists(high):
      low = high
      high *= 2
      
      # Hard limit: The SPC has never issued >2000 watches in a single year.
      if high > 5096: 
         break

   # 2. Binary Search: Pinpoint the exact highest number between low and high
   highest = low
   left = low
   right = high
   
   while left <= right:
      mid = (left + right) // 2
      if watchExists(mid):
         highest = mid
         left = mid + 1  # Search higher
      else:
         right = mid - 1 # Search lower
         
   return highest

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Download year of SPC watches.")
   parser.add_argument("year",      type=str, nargs=1, help="Year to download data for.")
   parser.add_argument("outputDir", type=str, nargs=1, help="Output directory where the output files will be saved.")
   parser.add_argument("-e", metavar="endWatchNum", type=int, default=-1, help="The highest watch number to download. If not specified, all watches will be downloaded.")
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
      
   main(args.year[0], args.outputDir[0], endWatchNum = args.e)