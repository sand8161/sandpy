import argparse, sys
from os import path, system
import glob

def main(garbagefolder = "/data/thea.sandmael/data/garbage",
         radarfolder = "/data/thea.sandmael/data/radar",
         years = ["2011", "2012", "2013", "2014", "2015", "2016", "2017", "2018"]):
   
   if not path.exists(radarfolder):
      print("{} does not exist.".format(radarfolder), flush = True)
      exit()
   
   variables = ["Reflectivity*","AliasedVelocity*","SpectrumWidth*"]
   
   tilts = ["*1", "*2", "*3", "*4", "*6", "*7", "*8", "*9"]
   
   months = ["01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "11", "12"]
   
   paths = ["{}/{}{}*/K*/netcdf/{}/{}".format(radarfolder, year, month, variable, tilt)
            for year in years for month in months for variable in variables for tilt in tilts]
   
   for wildpath in paths:
      for dir in glob.glob(wildpath):
         print(dir, flush = True)
         system("ls -l {}".format(dir))
         system("mv {}/* {}".format(dir, garbagefolder))
         system("rmdir {}".format(dir))

   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Lists bad data.")
   parser.add_argument("-g", metavar = "garbagefolder", type = str, nargs = '?',
                       default = "/data/thea.sandmael/data/garbage",
                       help = "Folder to put bad folders/files in.") 
   parser.add_argument("-r", metavar = "radarfolder", type = str, nargs = '?',
                       default = "/data/thea.sandmael/data/radar",
                       help = "Folder to search.")    
   parser.add_argument("-y", metavar = "years", type = int, nargs='?', 
                       default = ["2011", "2012", "2013", "2014", "2015", "2016", "2017", "2018"],
                       help="Years to search through.")  

   args = parser.parse_args(sys.argv[1:])
          
   main(garbagefolder = args.g, radarfolder = args.r, years = args.y)
   