import argparse, sys
from os import path, system, listdir
import glob

def main(radarfolder = "/data/thea.sandmael/data/radar"):
   
   if not path.exists(radarfolder):
      print("{} does not exist.".format(radarfolder), flush = True)
      exit()
      
   cases = listdir(radarfolder)
   cases.sort()

   for case in cases:
      dates = listdir("{}/{}".format(radarfolder, case))
      if len(dates) != 2:
         print("Only 1 date or more than 2 dates.")
         print(dates)
         continue
      dates.sort()
      radars = listdir("{}/{}/{}".format(radarfolder, case, dates[1]))
      radars.sort()
      for radar in radars:
         if (radar[0] != 'K' and radar[0] != 'P' and radar[0] != 'T') or len(radar) != 4:
            continue
         folders1 = listdir("{}/{}/{}/{}/netcdf".format(radarfolder, case, dates[0], radar))
         products1 = set([s for s in folders1 if "xml" not in s and "torp" not in s])
         folders2 = listdir("{}/{}/{}/{}/netcdf".format(radarfolder, case, dates[1], radar))
         products2 = set([s for s in folders2 if "xml" not in s and "torp" not in s])
         prods = list(products1.intersection(products2))
         prods.sort()
         for prod in prods:
            print("cp -r {}/{}/{}/{}/netcdf/{}/* {}/{}/{}/{}/netcdf/{}/.".format(radarfolder, case, dates[1], radar, prod, radarfolder, case, dates[0], radar, prod))
            system("cp -r {}/{}/{}/{}/netcdf/{}/* {}/{}/{}/{}/netcdf/{}/.".format(radarfolder, case, dates[1], radar, prod, radarfolder, case, dates[0], radar, prod))

   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Lists cases with missing dual-pol data.") 
   parser.add_argument("-r", metavar = "radarfolder", type = str, nargs = '?',
                       default = "/data/thea.sandmael/data/radar",
                       help = "Folder to search.")

   args = parser.parse_args(sys.argv[1:])
          
   main(radarfolder = args.r)
   