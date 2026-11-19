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
      radars = listdir("{}/{}".format(radarfolder, case))
      radars.sort()
      for radar in radars:
         if (radar[0] != 'K' and radar[0] != 'P' and radar[0] != 'T') or len(radar) != 4:
            continue
         folders = listdir("{}/{}/{}".format(radarfolder, case, radar))
         #if not "raw" in folders:
         #   print("Missing raw data for ", flush = True)
         #   print("{}/{}/{}".format(radarfolder, case, radar), flush = True)
         try:
            variables = listdir("{}/{}/{}/netcdf".format(radarfolder, case, radar))
         except:
            print("Missing netcdf data for ", flush = True)
            print("{}/{}/{}".format(radarfolder, case, radar), flush = True)
            
         if not "Zdr" in variables:
            print("Missing data for ", flush = True)
            print("{}/{}/{}/netcdf".format(radarfolder, case, radar), flush = True)

   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Lists cases with missing dual-pol data.") 
   parser.add_argument("-r", metavar = "radarfolder", type = str, nargs = '?',
                       default = "/data/thea.sandmael/data/radar",
                       help = "Folder to search.")

   args = parser.parse_args(sys.argv[1:])
          
   main(radarfolder = args.r)
   