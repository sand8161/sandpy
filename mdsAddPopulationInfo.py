#############################################################################
#
# Description: Add population count to md polygons.
#
# Example command: python data/SPC_mds/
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

def main(mdFolder, popfiles = "", inputYears = None):
   paths  = sorted(glob.glob(mdFolder + "/*/*MDs.csv", recursive=True))
   #paths = paths[5:]

   if inputYears:
      paths = [p for p in paths if int(p[p.rfind('/')+1:p.rfind('/')+5]) in inputYears]

   if len(paths) == 0:
      print("No md csvs found in {}. Exiting.".format(mdFolder))
      exit()
   print("Reading md files:")
   mds = {p[:p.rfind('.')]: pd.read_csv(p, na_values=["-99900",-99900]) for p in tqdm(paths)}

   popfilesList = sorted([f for f in listdir(popfiles) if f.endswith(".tif")])
   years = []
   for popfile in popfilesList:
      m = re.match(r".*([1-2][0-9]{3})", popfile[popfile.rfind('/')+1:])
      if m:
         years.append(int(m.group(1)))
   
   if not years:
      print("No year found in population count file path names in {}. Exiting.".format(popfiles))
      try:
         years = [int(input("Enter a valid year to continue: "))]
      except ValueError as err:
         print("Not a valid input year.\n{}\nExiting.\n".format(err))
         exit()
   mdyears = [p[p.rfind('/')+1:p.rfind('/')+5] for p in paths]
   closestYear = [min(years, key=lambda x:abs(x-int(y))) for y in mdyears]
   years=list(set(closestYear))
   popfilesList = [popfile
                   for year in years
                   for popfile in popfilesList if str(year) in popfile and "sec" not in popfile]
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

   for p, df in tqdm(mds.items()):
      polys = [shapely.wkt.loads(p) if not pd.isnull(p) else np.nan for p in df["geometry"]]
      mdyear = p[p.rfind('/')+1:p.rfind('/')+5]
      
      for key in popcount.keys():
         colname = "populationCount" + key
         years = list(popcount[key].keys())
         closestYear = min(years, key=lambda x:abs(x-int(mdyear)))
         print("Calculating population count for {} {}:".format(p, colname))
         tr, shp, val = popcount[key][closestYear]
         df[colname] = [clipToPolyMask(tr, shp, val, poly) if not pd.isnull(poly) else np.nan for poly in tqdm(polys)]
         #df[colname] = [clipToPolyMask(popcount[key][closestYear], poly) for poly in tqdm(polys)]

      print("Writing file: {}".format(p))
      df.to_csv("{}_pop.csv".format(p), index = False, na_rep=-99900)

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

def parseYearsInput(yearsArg):
   if yearsArg is None:
      return None
   years = []
   for token in yearsArg:
      for part in str(token).split(','):
         part = part.strip()
         if not part:
            continue
         if not re.fullmatch(r"[1-2][0-9]{3}", part):
            raise ValueError("Invalid year value: {}".format(part))
         years.append(int(part))
   return sorted(list(set(years))) if years else None


if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Reads in md csvs and adds population count to each polygon.\
   \n Usage: {} <path_to_folder_with_csv(s)> <path_to_population_count_data_folder>")
   parser.add_argument("mdFolder",         type=str, nargs=1,   help="Folder to md files.")
   parser.add_argument("-p", metavar="popfiles", type=str, nargs='?', default="/Users/thea.sandmael/data/population_count",   help="Folder with population density files.")
   parser.add_argument("-y", "--years", nargs='+', default=None,
                       help="Optional year(s) to process for md files (space/comma separated), e.g., -y 2023 2024 or -y 2023,2024")
   args = parser.parse_args(argv[1:])
   
   # Check if required input path is valid
   if not path.exists(args.mdFolder[0]):
      print("Input directory {} does not exist. Exiting.".format(args.mdFolder[0]))
      exit()   
   try:
      inputYears = parseYearsInput(args.years)
   except ValueError as err:
      print("{}\nExiting.".format(err))
      exit()
   main(args.mdFolder[0], popfiles = args.p, inputYears = inputYears)