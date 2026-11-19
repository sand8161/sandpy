import argparse, sys, time
import numpy as np
import pandas as pd
import re
from calendar import timegm
from datetime import date, datetime, timedelta
from glob import glob
from os import path, listdir, stat, system
from tqdm import tqdm

def main(folder, inDate, variable):   
   if not path.exists(folder):
      print("Directory {} does not exist.".format(folder), flush = True)
      exit()
   
   dateformat  = re.compile("^\d{4}(0[1-9]|1[0-2])(0[1-9]|1[0-9]|2[0-9]|3[0-1])$")
   radarformat = re.compile("^[K|P|T][A-Z]{3}$")
      
   paths = list(set(["{}/{}/{}/netcdf/{}".format(folder, yyyymmdd, radar, variable)
                for yyyymmdd in listdir(folder) if dateformat.match(yyyymmdd)
                for radar in listdir("{}/{}".format(folder, yyyymmdd)) if radarformat.match(radar)
                for file in listdir("{}/{}/{}/netcdf/{}".format(folder, yyyymmdd, radar, variable))
                if re.search("\d{4}(0[1-9]|1[0-2])(0[1-9]|1[0-9]|2[0-9]|3[0-1])", file) and
                (datetime.fromtimestamp(stat("{}/{}/{}/netcdf/{}/{}".format(folder, yyyymmdd, radar, variable, file)).st_mtime) < datetime.strptime(inDate, '%Y%m%d'))
                ]))

   paths.sort()
   
   if len(paths) == 0:
      print("No files found.", flush = True)
      return 0
   
   print("Files not updated:", flush = True)
   
   for file in paths: print(file, flush = True)
      
   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description = "Checks modified date against indate.")

   parser.add_argument('folder',   type = str, nargs = 1, help = "Path to folder.")
   parser.add_argument('inDate',   type = str, nargs = 1, help = "Date to check before.")
   parser.add_argument('variable', type = str, nargs = 1, help = "Path to variable folder.")

   args = parser.parse_args(sys.argv[1:])
       
   main(args.folder[0], args.inDate[0], args.variable[0])
   