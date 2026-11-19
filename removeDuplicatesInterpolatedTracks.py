#############################################################################
#
# Description:     
#
# Example command: python 
#
# Author:    Thea Sandmael - 20200402
# Last edit: Thea Sandmael - 20250804
#
#############################################################################

import argparse, sys, time
import numpy  as np
import pandas as pd
from calendar import timegm
from os   import makedirs, path 
from tqdm import tqdm

def main(inFile, outputDir, outputFile = '', removeMissing = True):
   if outputFile == '':
      outputFile = inFile[inFile.rfind('/')+1:-4] + "_nodup"

   # Read in CSV and store as a dataframe
   try:
      dfi = pd.read_csv(inFile, encoding = "utf8", low_memory = False, na_values=[-99900, "-99900"])
   except OSError as err:
      print("Error reading CSV: {}\n{}\nExiting.".format(inFile, err))
      exit()
   
   if "preTornado" in dfi.columns and dfi["preTornado"].isna().sum() == 0:
      pretor=True
   else:
      pretor=False
   if "stormID" not in dfi.columns or dfi["stormID"].isna().sum() > 0:
      if "stormEventsReportID" in dfi.columns:
         stormName = "stormEventsReportID"
         if "oneTorID" in dfi.columns:
            stormName = "IDwithOneTor"
            dfi["IDwithOneTor"] = [se if pd.isnull(ot) else ot for ot, se in zip(dfi["oneTorID"], dfi["stormEventsReportID"])]
            #print(dfi["IDwithOneTor"].isna().sum())
      else:
         stormName = "oneTorID"
   elif pretor:
      stormName = "stormID"
   else:
      print("Could not find IDs.")
      exit()
   dfi.columns = dfi.columns.str.replace('Div', 'Ran')
   dfi.columns = dfi.columns.str.replace('RanShear', 'DivShear')
   dfi["radarUnix"] = [timegm(time.strptime(r, "%Y%m%d-%H%M%S")) if not pd.isnull(r) else r for r in dfi["radarTimestamp"]]
   dfi["tdiff"] = [abs(r-u) if not pd.isnull(r) else r for r, u in zip(dfi["radarUnix"], dfi["unixTime"])]

   if removeMissing:
      dfo = pd.DataFrame()
   else:
      dfo = dfi[dfi["radarUnix"].isna()]

   dfi = dfi.dropna(subset=['radarUnix'])

   if pretor:
      dprangestr="dualpolRangeKm"
   else:
      dprangestr="dualpolRange"
   if "dualpol" in inFile.lower():
      dfi.loc[dfi["dualpolNotNearest"] == 1, "radar"]   = dfi.loc[dfi["dualpolNotNearest"] == 1, "dualpolRadar"]
      dfi.loc[dfi["dualpolNotNearest"] == 1, "rangeKm"] = dfi.loc[dfi["dualpolNotNearest"] == 1, dprangestr]
   for t in tqdm(dfi["radarUnix"].unique()):
      dfr = dfi[dfi["radarUnix"] == t]
      for s in dfr[stormName].unique():
         dfs = dfr[dfr[stormName] == s]
         if len(dfs[dfs["distToExtractCenter"] == min(dfs["distToExtractCenter"])]) > 1:
            dftemp = dfs[dfs["distToExtractCenter"] == min(dfs["distToExtractCenter"])].copy()
            dftemp = dftemp[dftemp["tdiff"] == min(dftemp["tdiff"])].copy()
            if len(dftemp) > 1:
               dftemp = dftemp.iloc[0:1]
               #print(dftemp)
            dfo = pd.concat([dfo, dftemp], ignore_index = True)
         else:
            dfo = pd.concat([dfo, dfs[dfs["distToExtractCenter"] == min(dfs["distToExtractCenter"])]], ignore_index = True)
   dfo = dfo.drop(["tdiff","radarUnix"], axis=1)
   if pretor:
      dfo.sort_values(by=[stormName, "timestamp"], inplace=True)  
      dfo["tortime"] = [t - m*60 for t, m in zip(dfo["unixTime"], dfo["minPreTornado"])]
      dfo["firsttortime"] = [min(dfo[dfo[stormName] == id]["tortime"].values) for id in dfo[stormName]]
      dfo.sort_values(["firsttortime", stormName, "timestamp"], ascending=[1, 1, 1], inplace=True, ignore_index=True)
      dropCols = ["tortime", "firsttortime"]
      if "IDwithOneTor" in dfo.columns:
         dropCols = ['IDwithOneTor']
   else:
      dfo.sort_values(by=["timestamp"], ascending=[1], inplace=True, ignore_index=True)  
      if "IDwithOneTor" in dfo.columns:
         dropCols = ['IDwithOneTor']
   if "dualpolNotNearest" in dfo.columns:
      dropCols += ["dualpol",'dualpolRadar', 'dualpolNotNearest', dprangestr] 
   dfo = dfo.drop(columns=dropCols)

   # Write out dataframe to csv
   print("This is the output file name: " + outputFile + ".csv")
   dfo.to_csv(path_or_buf = str("{}/{}.csv".format(outputDir, outputFile)), index = False, na_rep=-99900)

   return 0
#FIX min of empty
if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Removes duplicate radar data.")
   parser.add_argument("-o", metavar = "outputFile", type = str, nargs = '?',
                       default = '', help = "Output file name (default: [inFile]_nodup.csv)")
   parser.add_argument("-r", metavar = "removeMissing", type = bool, nargs = '?',
                       default = True, help = "Remove entries with missing radar data.")   
   parser.add_argument("inFile",  type = str, nargs = 1, help = "Path to CSV with reports.")
   parser.add_argument("outDir",  type = str, nargs = 1, help = "Path to output directory.")
   args = parser.parse_args(sys.argv[1:])
   
   if not path.exists(args.inFile[0]):
      print("Input file {} does not exist.\nExiting.".format(args.inFile[0]))
      exit()
       
   if not path.exists(args.outDir[0]):
      print("Output directory {} does not exist.".format(args.outDir[0]))
      userInput = input("Do you want to create directory {}? (y/n) ".format(args.outDir[0]))
            
      if (userInput.lower() == 'y') or ("yes" in userInput.lower()):
         print("Creating directory {}".format(args.outDir[0]))
         makedirs(args.outDir[0])
      elif (userInput.lower() == 'n') or ("no" in userInput.lower()):
         print("Not creating directory.\nExiting.")
         exit()
      else:
         print("Cannot interpret input.\nExiting.")
         exit()
       
   main(args.inFile[0], args.outDir[0], outputFile = args.o, removeMissing = args.r)
   