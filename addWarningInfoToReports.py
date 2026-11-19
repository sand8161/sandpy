import argparse, glob, time
from shapely.wkt import loads
import numpy as np
import pandas as pd
from calendar import timegm
from os import path
from shapely.geometry import Point
from sys import argv
from tqdm import tqdm

#############################################################################
#
# Adds warning information to point data.
#
# Example command: python addWarnings.py /Users/thea.sandmael/2011_Severe_Storm_Reports_Dual-pol_Only.csv /Users/thea.sandmael/warnings /Users/thea.sandmael
#
# Author:  Thea Sandmael - 20240705
#
#############################################################################


def main(inFile, warningsFolder, outputDir, outputFile = '', timeThreshold = 5):
   if outputFile == '':
      outputFile = inFile[inFile.rfind('/')+1:-4] + '_warnings'

   pd.options.mode.chained_assignment = None
   print('This is the output file name: ' + outputFile)   
   # Read in CSV and store as a dataframe
   try:
      reports = pd.read_csv(inFile, encoding='utf8', low_memory=False)
   except OSError as err:
      print('***ERROR READING RADAR CSV FILE***: {}\n{}\nEXITING......'.format(inFile,err))
      exit()
      
   print('Total number of lines:')
   print(len(reports))

   try:
      paths = sorted(glob.glob(warningsFolder + "/*/*_withText_tags.csv", recursive=True))
      years = []
      for year in tqdm(pd.unique(reports["year"])):
         years.append(year)
         if abs(timegm(time.strptime(min(reports[reports["year"] == year]["timestamp"].values), "%Y%m%d-%H%M")) - timegm(time.strptime("{}0101-0000".format(year), "%Y%m%d-%H%M"))) < 3600:
            years.append(year-1)
      
      finalpaths = [p for y in years for p in paths if "{}_warnings".format(y) in p]
      dfwarn = pd.concat([pd.read_csv(p, encoding='utf8', low_memory=False) for p in tqdm(finalpaths)], ignore_index=True)
   except OSError as err:
      print("***ERROR READING WARNING FILES***:\n{}\nEXITING......".format(err))
      exit()
   
   reports["point"] = np.array(list([Point(lon, lat) for lon, lat in zip(reports["longitude"], reports["latitude"])]), dtype = object)
   yearmonths = np.array(list(set([t[:6] for t in reports["timestamp"]])))
   print(yearmonths)
   print("Creating list of valid warnings...")
   validwarns = dfwarn[dfwarn.apply(
    lambda row: any(
        ((row['BEGIN_TIME'][:4] == d[:4]) and (row['BEGIN_TIME'][4:6] == d[4:6] or row['END_TIME'][4:6] == d[4:6]))
        for d in yearmonths), axis=1)]
   print("Done creating warning list.")
   validwarns["ID"] = ["{}{}{}{:04d}".format(i[:4], c, p, int(etn)) for i, c, p, etn in zip(validwarns["BEGIN_TIME"], validwarns["WFO"], validwarns["PHENOMENA"], validwarns["ETN"])]
   validwarns['geometry'] = validwarns['geometry'].apply(lambda x: loads(x))
   reports["warned"] = 0
   reports["warningID"] = "-99900"
   reports["warningType"] = "-99900"
   reports["warningArea"] = "-99900"
   reports["warningTornadoTag"] = "-99900"
   reports["warningDamageTag"] = "-99900"
   reports["warningLeadTime"] = "-99900"
   print("Linking warnings to reports:")
   for index, row in tqdm(reports.iterrows()):
      warns = validwarns[validwarns.apply(lambda row2: (row2['BEGIN_TIME_UNIX'] - (timeThreshold * 60) <= row["unixTime"] <= row2['END_TIME_UNIX'] + (timeThreshold * 60)) and (row2["geometry"].contains(row["point"])), axis=1)]
      warns["leadtime"] = [row["unixTime"] - t for t in warns["BEGIN_TIME_UNIX"]]
      if len(warns) > 0:
         reports.at[index, "warned"] = 1
         reports.at[index, "warningID"] = ':'.join(map(str, warns["ID"].tolist()))
         reports.at[index, "warningType"] = ':'.join(map(str, warns["PHENOMENA"].tolist()))
         reports.at[index, "warningArea"] = ':'.join(map(str, warns["AREAKM2"].tolist()))
         reports.at[index, "warningTornadoTag"] = ':'.join(map(str, warns["TORNADOTAG"].tolist()))
         reports.at[index, "warningDamageTag"] = ':'.join(map(str, warns["DAMAGETAG"].tolist()))
         reports.at[index, "warningLeadTime"] = ':'.join(map(str, warns["leadtime"].tolist()))
                 
   # Write out dataframe to csv
   reports.drop(columns = ["point"], inplace=True)
   reports.to_csv(path_or_buf = str('{}/{}.csv'.format(outputDir,outputFile)), index=False)

   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='Reads in filtered storm reports and adds climate region.')
   parser.add_argument('-o', metavar='outputFile',        type=str,   nargs='?', default='', help='Output file name (default: [inFile]_Info.csv)')    
   parser.add_argument('-t', metavar='timeThreshold',     type=int,   nargs='?', default=5,  help='Time threshold for linking reports (default: 5 min)')    
   parser.add_argument('inFile',         type=str, nargs=1, help='Storm report csv')
   parser.add_argument('outputDir',      type=str, nargs=1, help='Output directory where the output file will be saved')
   parser.add_argument("warningsFolder", type=str, nargs=1, help="Folder to warning shapefiles")
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.outputDir[0]):
      print("***OUTPUT DIRECTORY DOES NOT EXIST*** Exiting.....")
      exit()
   if not path.exists(args.inFile[0]):
      print("{} does not exist. Please restart with report file.".format(args.inFile[0]))
      exit()
   if not path.exists(args.warningsFolder[0]):
      print("{} does not exist. Please restart with valid folder.".format(args.warningsFolder[0]))
      exit()
   if not path.exists(args.outputDir[0]):
      print("{} does not exist. Please restart with valid folder.".format(args.outputDir[0]))
      exit()
   main(args.inFile[0], args.warningsFolder[0], args.outputDir[0], outputFile = args.o,
        timeThreshold = args.t)