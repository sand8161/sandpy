import argparse, boto3, sys, time
import numpy as np
import pandas as pd
import re
from calendar import timegm
from datetime import date, datetime, timedelta
from glob import glob
from os import path, system, listdir
from tqdm import tqdm

def main(folder):   
   if not path.exists(folder):
      print("Directory {} does not exist.".format(folder), flush = True)
      exit()
   
   dateformat  = re.compile("^\d{4}(0[1-9]|1[0-2])(0[1-9]|1[0-9]|2[0-9]|3[0-1])$")
   radarformat = re.compile("^[K|P|T][A-Z]{3}$")
   
   opaths = list(set(["{}/NSE/SoundingTable/{}/{}-{}*".format(yyyymmdd, radar, yyyymmdd, re.search("_(.+?)\d{4}_", file).group(1))
               for yyyymmdd in listdir(folder) if dateformat.match(yyyymmdd)
               for radar in listdir("{}/{}".format(folder, yyyymmdd)) if radarformat.match(radar)
               for file in listdir("{}/{}/{}/raw".format(folder, yyyymmdd, radar)) if re.search("_(.+?)\d{4}_", file)
               ]))

   opaths.sort()

   dateformat  = re.compile("\d{4}(0[1-9]|1[0-2])(0[1-9]|1[0-9]|2[0-9]|3[0-1])")
   radarformat = re.compile("[K|P|T][A-Z]{3}")

   paths = [p for p in opaths if not glob("{}/{}".format(folder, p))]

   print("{} files to find and download.".format(len(paths)), flush = True)

   print("Downloading NSE files:", flush = True)
   
   for p in tqdm(paths, file = sys.__stdout__):                  
      index = False
      
      try:
         yyyymmdd = re.search(dateformat, p).group(0)
         radar    = re.search(radarformat, p).group(0)
      except:
         print("\nFormat not as expected: {}".format(p), flush = True)
         exit()
         
      if not path.exists("{}/{}/NSE/SoundingTable/{}".format(folder, yyyymmdd, radar)):
         try:
            system("mkdir -p {}/{}/NSE/SoundingTable/{} > /dev/null 2>&1".format(folder, yyyymmdd, radar))
         except OSError as err:
            print("\nError making directory: {}/{}/NSE/SoundingTable/{}\n{}\n".format(folder, yyyymmdd, radar, err), flush = True)
            exit()
      
      try:
         print("\nrsync -auq wdssii@hwtarchive:\"/data6/NSE/{}\" "
               "{}/{}/NSE/SoundingTable/{}/".format(p, folder, yyyymmdd, radar), flush = True)
         system("rsync -auq wdssii@hwtarchive:\"/data6/NSE/{}\" {}/{}/NSE/SoundingTable/{}/ "
                "> /dev/null 2>&1".format(p, folder, yyyymmdd, radar))
         
         index = True
      except (KeyboardInterrupt):
         break
      except OSError as err:
         print(err, flush = True)
       
      if not glob("{}/{}".format(folder, p)):
         print("{}/{}".format(folder, p))
         try:
            print("\nrsync -auq wdssii@hwtarchive:\"/data6/NSE_Rebuild/NSE_organized/{}\" "
                  "{}/{}/NSE/SoundingTable/{}/".format(p, folder, yyyymmdd, radar), flush = True)
            system("rsync -auq wdssii@hwtarchive:\"/data6/NSE_Rebuild/NSE_organized/{}\" "
                   "{}/{}/NSE/SoundingTable/{}/ > /dev/null 2>&1".format(p, folder, yyyymmdd, radar))
            
            index = True
         except (KeyboardInterrupt):
            break
         except OSError as err:
            print(err, flush = True)
         
         if not glob("{}/{}".format(folder, p)):
            try:
               p.replace("/NSE/SoundingTable", "/data6/NSE_Rebuild/NSE/SoundingTable")
               
               print("\nrsync -auq wdssii@hwtarchive:\"/data6/NSE_Rebuild/NSE_organized/{}\" "
                     "{}/{}/NSE/SoundingTable/{}/".format(p, folder, yyyymmdd, radar), flush = True)
               system("rsync -auq wdssii@hwtarchive:\"/data6/NSE_Rebuild/NSE_organized/{}\" "
                      "{}/{}/NSE/SoundingTable/{}/ > /dev/null 2>&1".format(p, folder, yyyymmdd, radar))
               
               index = True
            except (KeyboardInterrupt):
               break
            except OSError as err:
               print(err, flush = True)
               print("\nCould not find any SoundingTable for: \n{}\n".format(p))
            
            if not glob("{}/{}".format(folder, p)):
               print("Could not find {} at hwtarchive.".format(p))
               index = False
               
      if index: system("makeIndex.pl {}/{}/NSE code_index.xml > /dev/null 2>&1".format(folder, yyyymmdd))
   
   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description = "Gets sounding table data from "
                                    " hwtarchive.")

   parser.add_argument('folder', type = str, nargs = 1, help = "Path to folder.")

   args = parser.parse_args(sys.argv[1:])
       
   main(args.folder[0])
   
