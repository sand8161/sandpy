#############################################################################
#
# Description: Add population count to watch polygons.
#
# Example command: python data/SPC_watches/
#
# Author:    Thea Sandmael - 20250929
# Last edit: Thea Sandmael - 20250929
#
#############################################################################

import argparse, glob, re
import numpy as np
import pandas as pd
import shapely.wkt
import rioxarray as rxr
from rasterio.features import geometry_mask
from os import listdir, path
from sys import argv
from tqdm import tqdm

def main(watchFolder):
   paths  = sorted(glob.glob(watchFolder + "/*/*.csv", recursive=True))
   paths = [x for x in paths if "rep" in x]
   # paths = paths[:1]
   # print(paths)

   if len(paths) == 0:
      print("No watch csvs found in {}. Exiting.".format(watchFolder))
      exit()
   print("Reading watch files:")
   watches = {p[:p.rfind('.')]: pd.read_csv(p, na_values=["-99900",-99900]) for p in tqdm(paths)}
   probcols = ["prob2+tor", "prob1+sigtor", "prob10+wind", "prob1+sigwind", "prob10+hail", "prob1+sighail", "prob6+windhail"]
   dfo = pd.DataFrame()

   for p, df in tqdm(watches.items()):
      dftemp = {}
      dftemp["year"] = df["year"].values[0]
      dftemp["totalWatches"]         = len(df)
      dftemp["tornadoWatches"]       = df["type"].eq("Tornado").sum()
      dftemp["nonPDStornadoWatches"] = (df["type"].eq("Tornado") & df["PDS"].eq(0)).sum()
      dftemp["PDStornadoWatches"]    = (df["type"].eq("Tornado") & df["PDS"].eq(1)).sum()
      dftemp["severeWatches"]        = df["type"].eq("Severe Thunderstorm").sum()
      dftemp["nonPDSsevereWatches"]  = (df["type"].eq("Severe Thunderstorm") & df["PDS"].eq(0)).sum()
      dftemp["PDSsevereWatches"]     = (df["type"].eq("Severe Thunderstorm") & df["PDS"].eq(1)).sum()
      dftemp["tornadoWatchTP"]       = (df["type"].eq("Tornado") & ~df["tornado"].eq(0)).sum()
      dftemp["tornadoWatchFP"]       = (df["type"].eq("Tornado") & df["tornado"].eq(0)).sum()
      dftemp["PDStornadoWatchFP"]    = (df["type"].eq("Tornado") & df["PDS"].eq(1) & df["tornado"].eq(0)).sum()
      dftemp["severeWatchTP"]     = (df["type"].eq("Severe Thunderstorm") & (~df["hail"].eq(0) | ~df["wind"].eq(0))).sum()
      dftemp["severeWatchFP"]     = (df["type"].eq("Severe Thunderstorm") & (df["hail"].eq(0) & df["wind"].eq(0))).sum()
      dftemp["PDSsevereWatchFP"]  = (df["type"].eq("Severe Thunderstorm") & df["PDS"].eq(1) & (df["hail"].eq(0) & df["wind"].eq(0))).sum()
      for col in probcols:
         cats = df[col].value_counts().sort_index()
         for cat, val in cats.items():
            strcat = cat
            if isinstance(strcat, (int, float)):
               strcat = str(int(cat))
            dftemp[col + ":" + strcat]  = val
      forecasters = df["forecaster"].unique().astype(str)
      forecasters.sort()
      for forecaster in forecasters:
         dftemp["forecaster:" + forecaster] = ";;".join([str((df["type"].eq("Tornado") & df["forecaster"].eq(forecaster)).sum()), str((df["type"].eq("Severe Thunderstorm") & df["forecaster"].eq(forecaster)).sum())])
      
      dfo = pd.concat([dfo, pd.DataFrame([dftemp])], ignore_index = True)

   cols = dfo.columns.tolist()
   split_idx = cols.index("PDSsevereWatchFP") + 1
   fixed = cols[:split_idx]
   to_sort = sorted(cols[split_idx:])
   dfo = dfo[fixed + to_sort]
   
   print("Writing file: {}/yearlyWatchCounts.csv".format(watchFolder))
   dfo.to_csv("{}/yearlyWatchCounts.csv".format(watchFolder), index = False, na_rep=-99900)

   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Reads in watch csvs and adds population count to each polygon.\
   \n Usage: {} <path_to_folder_with_csv(s)> <path_to_population_count_data_folder>")
   parser.add_argument("watchFolder",         type=str, nargs=1,   help="Folder to watch files.")
   args = parser.parse_args(argv[1:])
   
   # Check if required input path is valid
   if not path.exists(args.watchFolder[0]):
      print("Input directory {} does not exist. Exiting.".format(args.watchFolder[0]))
      exit()   
   main(args.watchFolder[0])