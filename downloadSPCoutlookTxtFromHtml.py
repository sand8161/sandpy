#############################################################################
#
# Description: Download year of SPC outlooks.
#
# Example command: python downloadSPCoutlooks.py 2015 data/SPC_outlooks
#
# Author:    Thea Sandmael - 20250706
# Last edit: Thea Sandmael - 20250706
#
#############################################################################

import argparse, re, requests
from sys import argv
from os import listdir, makedirs, path
from datetime import datetime
from tqdm import tqdm

def main(year, indir, outdir):
   if int(year) < 2005:
      print("No txt data available before {}".format(year))
      exit()
   files = listdir("{}/{}".format(indir, year))
   files = ["{}/{}/{}".format(indir, year, file) for file in files if "html" in file]
   files.sort()
   # Web directory URL
   base_url = 'https://www.spc.noaa.gov/products/outlook/archive/{}'.format(year)
   base_url48 = 'https://www.spc.noaa.gov/products/exper/day4-8/archive/{}'.format(year)
   dt = lambda s: ''.join(re.findall(r'\d{8}|\d{4}(?=\.html)', s)) if re.search(r'\d{8}.*\d{4}', s) else None
   dt48 = lambda s: ''.join(re.findall(r'\d{8}(?=\.html)', s)) if re.search(r'\d{8}', s) else None

   # Check if the directory exists
   fulloutdir = "{}/{}".format(outdir, str(year))
   if not path.exists(fulloutdir):
      makedirs(fulloutdir)
      existingFiles = []
   else:
      existingFiles = listdir(fulloutdir)
      existingFiles = [x for x in existingFiles if ".txt" in x]
      existingFiles.sort()

   for olHTML in tqdm(files):
      if int(year) == 2005:
         if int(dt(olHTML)) < 200503240100:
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
      try:
         if "day4-8" in olHTML.lower():
            txtstr += dt48(olHTML) + ".txt"
         else:
            txtstr += dt(olHTML) + ".txt"
      except:
         print("Issue with time in {}".format(olHTML))
         continue

      if txtstr in existingFiles:
         continue
      try:
         # Fetch the directory listing page
         response = requests.get(url + '/' + txtstr)
         if response.status_code < 400:
            res = response.text
            with open("{}/{}".format(fulloutdir, txtstr), 'w', encoding='utf-8') as f:
               f.write(res)
         else:
            print(f"Error occurred for file {txtstr}: {response.status_code}")
      except:
         print("Unable to download {}".format(url + '/' + txtstr))

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Download year of SPC outlook text files from htmls.")
   parser.add_argument("year",      type=str, nargs=1, help="Year to download data for.")
   parser.add_argument("inputDir",  type=str, nargs=1, help="Input directory where the input files are located.")
   parser.add_argument("outputDir", type=str, nargs=1, help="Output directory where the output files will be saved")
   args = parser.parse_args(argv[1:])

   # Check if required input directory path is valid
   if not path.exists(args.inputDir[0]):
      print("Input file {} does not exist. Exiting.".format(args.inputDir[0]))
      exit()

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
      
   main(args.year[0], args.inputDir[0], args.outputDir[0])