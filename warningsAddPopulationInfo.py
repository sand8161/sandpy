#############################################################################
#
# Description: Add population count to warning polygons.
#
# Example command: python data/NWS_warnings/
#
# Author:    Thea Sandmael - 20231117
# Last edit: Thea Sandmael - 20250527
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

def main(warningsFolder, popfiles = ""):
   paths  = sorted(glob.glob(warningsFolder + "/*/*.csv", recursive=True))
   existing = glob.glob(warningsFolder + "/*/*pop.csv", recursive=True)
   existing = [x.replace("_pop",'') for x in existing]
   paths = [x for x in paths if "_tags.csv" in x and "torwarnings" not in x and x not in existing]
   #paths = paths[5:]
   print("Files to process:")
   for i in paths: print(i)
   if ".csv" in warningsFolder: paths = [warningsFolder]

   if len(paths) == 0:
      print("No warning csvs found in {}. Exiting.".format(warningsFolder))
      exit()
   print("Reading warning files:")
   warnshps = {p[:p.rfind('.')]: pd.read_csv(p, encoding = "utf8", na_values=[-99900, "-99900"]) for p in tqdm(paths)}

   popfilesList = sorted([f for f in listdir(popfiles) if f.endswith(".tif")])
   years = [int((re.match(r".*([1-2][0-9]{3})", popfile[popfile.rfind('/')+1:])).group(1)) for popfile in popfilesList]
   
   if not years:
      print("No year found in population count file path name: {}\n{}\n".format(popfile, err))
      try:
         years = [int(input("Enter a valid year to continue: "))]
      except ValueError as err:
         print("Not a valid input year.\n{}\nExiting.\n".format(err))
         exit()
   warnyears = [p[p.rfind('/')+1:p.rfind('/')+5] for p in paths]
   closestYear = [min(years, key=lambda x:abs(x-int(y))) for y in warnyears]
   years=list(set(closestYear))
   popfilesList = [popfile
                   for year in years
                   for popfile in popfilesList if str(year) in popfile]
   if not popfilesList:
      print("Population file names do not include year valid.")
      exit() 
   
   popcount = {}
   print("Reading population density file(s):")
   for popfile in tqdm(popfilesList):
      year = [year for year in years if str(year) in popfile]       
      if len(year) != 1:
         print("Multiple or no years found in name of population file ({}). Please include one year in file.".format(popfile))
         exit()
      year = year[0]
      res  = popfile[popfile.rfind('_', 0, popfile.rfind('_')):popfile.rfind('.')]
      if not res in popcount.keys():
         popcount[res] = {}
      popgrid = rxr.open_rasterio(popfiles + '/' + popfile)
      data = popgrid.where(popgrid != popgrid._FillValue)
      popcount[res][year] = [data.rio.transform(), data.shape, data.values]
      popcols = ["populationCount_15_min", "populationCount_2pt5_min", "populationCount_30_sec"]
   for p, df in tqdm(warnshps.items()):
      df["SIGNATURE"] = df["SIGNATURE"].str.strip()
      if not any(col in df.columns for col in popcols):
         polys = [shapely.wkt.loads(p) if pd.notnull(p) else pd.NA for p in df["geometry"]]
      warnyear = p[p.rfind('/')+1:p.rfind('/')+5]
      for key in popcount.keys():
         colname = "populationCount" + key
         years = list(popcount[key].keys())
         closestYear = min(years, key=lambda x:abs(x-int(warnyear)))
         print("Calculating population count for {} {}:".format(p, colname))
         tr, shp, val = popcount[key][closestYear]
         if colname in df.columns:
            dftemp = df[df[colname].isna()].copy()
            polys = [shapely.wkt.loads(p) if pd.notnull(p) else pd.NA for p in dftemp["geometry"]]
            dftemp[colname] = [clipToPolyMask(tr, shp, val, poly) if pd.notnull(poly) else np.nan for poly in tqdm(polys)]
            df.loc[dftemp.index, colname] = dftemp[colname]
         else:
            df[colname] = [clipToPolyMask(tr, shp, val, poly) if pd.notnull(poly) else np.nan for poly in tqdm(polys)]
         #df[colname] = [clipToPolyMask(popcount[key][closestYear], poly) for poly in tqdm(polys)]

      print("Writing file: {}".format(p))
      df.to_csv("{}_pop2.csv".format(p), index = False, na_rep=-99900)

   return 0

def clipToPolyMask(transform, shape, values, poly):#data, poly):
   try:
      #transform = data.rio.transform()
      #shape = data.shape
      mask = geometry_mask([poly], transform=transform, out_shape=(shape[1], shape[2]), invert=True)
      inside_values = np.where(mask, values, np.nan)#data.values, np.nan)
      sum_inside_values = np.nansum(inside_values)
      return round(sum_inside_values)
   except:
      return -99900

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Reads in warning csvs and adds population count to each polygon.\
   \n Usage: {} <path_to_folder_with_csv(s)> <path_to_population_count_data_folder>")
   parser.add_argument("warningsFolder",         type=str, nargs=1,   help="Folder to warning files.")
   parser.add_argument("-p", metavar="popfiles", type=str, nargs='?', default="/Users/thea.sandmael/data/population_count",   help="Folder with population density files.")
   args = parser.parse_args(argv[1:])
   
   # Check if required input path is valid
   if not path.exists(args.warningsFolder[0]):
      print("Input directory {} does not exist. Exiting.".format(args.warningsFolder[0]))
      exit()   
   main(args.warningsFolder[0], popfiles = args.p)