#############################################################################
#
# Runs combineCSVs on all cases in folder.
#
# Example command: python runCombineCSVsTORP.py /Users/theasandmael/files
#
# Author:    Thea Sandmael - 20210222
# Last edit: Thea Sandmael - 20250513
#
#############################################################################

import argparse, re
from os import path, system, listdir
from sys import argv
from tqdm import tqdm

def main(indir, monthly = False):
   dateformat  = re.compile("^\d{4}(0[1-9]|1[0-2])(0[1-9]|1[0-9]|2[0-9]|3[0-1])$")
   if monthly:
      dates = listdir(indir)
      dates.sort()
      dates = [f[:-2] for f in dates if dateformat.match(f)]
      dates = sorted(list(set(dates)))
      for d in dates:
         try:
            print("python ~/telework_code/python/combineCSVs.py {} /swat/data/thea.sandmael/TORP -f {}_tracks -s '{}*/*/netcdf/torp'".format(indir, d, d))
            system("python ~/telework_code/python/combineCSVs.py {} /swat/data/thea.sandmael/TORP -f {}_tracks -s '{}*/*/netcdf/torp'".format(indir, d, d))
         except OSError as err:
            print("Error combining CSVs for directory {}/{}*:\n{}".format(indir, d, err))
            continue
   else:
      radarformat = re.compile("^[K|P|T][A-Z]{3}$")

      dates = listdir(indir)
      dates.sort()
      dates = [x for x in dates]
         
      for yyyymmdd in tqdm(dates):
         if not dateformat.match(yyyymmdd): continue
               
         for radar in listdir("{}/{}".format(indir, yyyymmdd)):
            if not radarformat.match(radar): continue
            try:
               system("python ~/telework_code/python/combineCSVs.py {}/{}/{}/netcdf/torp/TORPcsv {}/{}/{}/netcdf/torp -f {}_{}_tracks -t True".format(indir, yyyymmdd, radar, indir, yyyymmdd, radar, yyyymmdd, radar))
            except OSError as err:
               print("Error combining CSVs for directory {}:\n{}".format(indir, err))
               continue

   return 0

if __name__ == "__main__":    
   parser = argparse.ArgumentParser(description='Runs combine CSVs on TORP CSVs.')
   parser.add_argument('inputDir', type=str, nargs=1, help='Input directory where the CSVs to be combined are located.')
   parser.add_argument('-m', metavar='monthly',  type=bool, nargs='?', default=False,  help='Combine into monthly files.')
   args = parser.parse_args(argv[1:])
    
   # Check if required input path is valid
   if not path.exists(args.inputDir[0]):
      print("Input directory {} does not exist. Exiting.".format(args.inputDir[0]))
      exit()

   main(args.inputDir[0], monthly = args.m)