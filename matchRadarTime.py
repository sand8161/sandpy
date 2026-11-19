import sys, time, argparse
import numpy as np
import pandas as pd
from calendar import timegm
from os import path,system,listdir
from sys import argv
from datetime import datetime, timedelta
from tqdm import tqdm
import re

#############################################################################
#
# Creates a csv with reports only within 1 min of a radar time
#
# Example command: python matchRadarTime.py /localdata/data/csv/2011-2016_Severe_Storm_Reports_Dual-pol_Only_Expanded.csv /localdata/data/csv /raid/swat_work/thea.sandmael/data/radar
#
# Author:  Thea Sandmael - 20190628
#
#############################################################################


def main(inFile, outDir, radarDir):    
   # Read in CSV and store as a dataframe
   try:
      df = pd.read_csv(inFile, encoding='ISO-8859-1')
   except OSError as err:
      print("***ERROR READING CSV FILE***: {}\n{}\nEXITING......".format(inFile,err))
      exit()

   # Find first and last date in csv
   minDate = int((datetime.strptime(min(np.array(df["timestamp"]))[:8], "%Y%m%d")-timedelta(days=1)).strftime("%Y%m%d"))
   maxDate = int((datetime.strptime(max(np.array(df["timestamp"]))[:8], "%Y%m%d")+timedelta(days=1)).strftime("%Y%m%d"))
   indexList = []
   
   dateformat  = re.compile("\d{4}(0[1-9]|1[0-2])(0[1-9]|1[0-9]|2[0-9]|3[0-1])")
   radarformat = re.compile("[K|P|T][A-Z]{3}")
   
   paths  = ["{}/{}/{}/raw".format(radarDir, yyyymmdd, radar)
             for yyyymmdd in listdir(radarDir) if dateformat.match(yyyymmdd)
             for radar in listdir("{}/{}".format(radarDir, yyyymmdd)) if radarformat.match(radar)]
   
   paths.sort()
   
   for timestamp, radar in zip(tqdm(df["timestamp"]), df["radar"]):
      if "{}/{}/{}/netcdf/AzShear/00.50".format(radarDir, timestamp, radar) in paths and \
      path.exists("{}/{}/{}/netcdf/AzShear/00.50".format(radarDir, timestamp, radar)):
         pathtimes = listdir("{}/{}/{}/netcdf/AzShear/00.50".format(radarDir, timestamp, radar))
         timeDiff = [abs(timegm(time.strptime(re.search("\d{8}-\d{6}", pathtime).group(0), "%Y%m%d-%H%M%S"))
                         - timegm(time.strptime(timestamp, "%Y%m%d-%H%M")))
                     for pathtime in pathtimes if dateformat.match(pathtime)]
         # find min timediff and put rad scan on list
         # think about ??
         # remove dupes
      else:
         print("Could not find data for {}/{}/{}/netcdf/AzShear/00.50".format(radarDir, timestamp, radar))
                   
         for radTime in listdir("{}/{}/{}/netcdf/AzShear/00.50".format(radarDir,date,radar)):
            timeDiff = [abs(timegm(time.strptime(radTime[:-7], "%Y%m%d-%H%M%S")) - timegm(time.strptime(csvTime, "%Y%m%d-%H%M"))) for csvTime, csvRadar in zip(df["timestamp"], df["radar"]) if csvRadar == radar]
            index = [ind for csvRadar, ind in zip(df["radar"], df.index) if csvRadar == radar]

            if timeDiff and min(timeDiff) <= 90:
               indexList.append([index[minind] for minind in np.where(np.array(timeDiff) == min(timeDiff))[0]])               
         
   indexList = [item for sublist in indexList for item in sublist]
   indexList = sorted(list(set(indexList)))
   
   dfo = df.filter(indexList, axis=0)
   
   dfo.to_csv(path_or_buf=str('{}_radar.csv'.format(inFile[:-4])), index=False)

   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='Creates a csv with reports only within 1.5 min of a radar time.')
   parser.add_argument('inFile',   type=str, nargs=1, help='Path to csv with reports')
   parser.add_argument('radarDir', type=str, nargs=1, help='Path to radar directory')
   parser.add_argument('outDir',   type=str, nargs=1, help='Path to output directory')
   args = parser.parse_args(argv[1:])
   
   if not path.exists(args.inFile[0]):
      print("***INPUT FILE DOES NOT EXISTS*** Exiting.....")
      exit()
       
   if not path.exists(args.outDir[0]):
      print("***OUTPUT PATH DOES NOT EXISTS*** Exiting.....")
      exit()
       
   main(args.inFile[0], args.outDir[0], args.radarDir[0])
