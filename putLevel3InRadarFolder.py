import argparse, pyL3, re, sys, time
import numpy as np
import pandas as pd
from calendar import timegm
from os import path, system, listdir
from sys import argv
from datetime import datetime
#from tqdm import tqdm

#############################################################################
#
# @description
#
# Example command: python /localdata/code/python/putLevel3InRadarFolder.py /raid/swat_work/thea.sandmael/data/csv/2017-2018_Severe_Storm_Reports_Dual-pol_Only_Expanded_radar_RF.csv /raid/swat_work/thea.sandmael/data/levelIII /raid/swat_work/thea.sandmael/data/radar
#
# @Author:  Thea Sandmael - 20190717
#
#############################################################################


def main(infile, indir, radardir):
   # Obtain the current date and time
   currDateHour = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

   # Open a logfile and store the script output
   logfile = open(str('/localdata/data/logfiles/level3_{}.txt'.format(currDateHour)),'w')
   sys.stdout = logfile

   # Read in CSV and store as a dataframe
   try:
      df = pd.read_csv(infile,encoding='ISO-8859-1',low_memory=False)
   except OSError as err:
      print("***ERROR READING CSV FILE***: {}\n{}\nEXITING......".format(infile,err))
      exit()

   for row in df.itertuples(index=True, name='Pandas'):           
      # Pull data for the row
      radar     = getattr(row, "radar")
      timeStamp = getattr(row, "timestamp")
      timeStr   = time.strftime("%Y%m%d", time.strptime(timeStamp, "%Y%m%d-%H%M"))
      searchStr = "{}/*{}_{}*.gz".format(indir,radar,timeStr)
      folder    = "{}/{}_{}".format(indir,radar,timeStr)
      
      print("\n~~~ Processing {} for radar {} ~~~\n".format(timeStamp,radar))

      if not path.exists(folder):
         print("Creating directory {}".format(folder))
         try:
            system("mkdir -p {}".format(folder))
         except OSError as err:
            print("***ERROR MAKING DIRECTORY***: {}\n{}\n".format(folder,err))
      
      # Get a list of files that were unzipped in the indir/radar_timestr folder
      files = listdir(folder)
      
      if not files:
         try:
            system("tar -xzf {} -C {}".format(searchStr,folder))
            files = listdir(folder)
         except OSError as err:
            print("***ERROR UNZIPPING/UNTARING***: tar -xzf {} -C {}\n{}\n".format(searchStr,folder,err))
            exit()

      if not path.exists("{}/{}/{}/NTV".format(radardir,timeStr,radar)):
         print("Creating directory {}/{}/{}/NTV".format(radardir,timeStr,radar))
         try:
            system("mkdir -p {}/{}/{}/NTV".format(radardir,timeStr,radar))
         except OSError as err:
            print("***ERROR MAKING DIRECTORY***: {}/{}/{}/NTV".format(radardir,timeStr,radar))
      else:
         existingFiles = listdir("{}/{}/{}/NTV".format(radardir,timeStr,radar))
         if existingFiles:
            timeDiff = []
            for item in existingFiles:
               try:
                  timeDiff.append(abs(timegm(time.strptime(timeStamp, "%Y%m%d-%H%M")) - timegm(time.strptime(item[-17:-4], "%Y%m%d-%H%M"))))
               except:
                  print("File not the right format: {}".format(item))
            if min(timeDiff) < 90:
               print("TDA detection already in folder for {} {}\n".format(radar,timeStamp))
               continue 
      
      # Filter out the files that do not contain "NTV"
      ntvFiles = [file for file in files if "NTV" in file]
      
      # Skip if no files were found
      if not ntvFiles:
         print("No TDA files found for this day. No TDA detection for {} {}\n".format(radar,timeStamp))
         continue
      
      # See if any of the files in the folder matches the time of the csv storm event within 1.5 min
      timeDiff = [abs(timegm(time.strptime(timeStamp, "%Y%m%d-%H%M")) - timegm(time.strptime(item[-12:], "%Y%m%d%H%M")))) for item in ntvFiles]
      if min(timeDiff) > 90:
         print("No TDA detection at this time for {} {}\n".format(radar,timeStamp))
         continue
       
      # Get the name of the file that 
      file = ntvFiles[np.argmin(timeDiff)]
            
      # Read level3 data and make csv
      msghdr,pdb,sym,grp,tab = pyL3.read_L3("{}/{}".format(folder,file))
       
      if "TORNADO VORTEX SIGNATURE ADAPTATION PARAMETERS" in str(tab["data"]):
         tabStr  = str((tab["data"])).partition("TORNADO VORTEX SIGNATURE ADAPTATION PARAMETERS")
         regex   = r'[-+]?\d+\.\d+|\d+'                     
         numbers = re.findall(regex, tabStr[2])
         customNumbers = [numbers[0], numbers[6], numbers[17], numbers[21], numbers[25], numbers[35]]
      else:
         print("There is something wrong with the file. Check file: {}/{}\n".format(folder,file))
         exit()
       
      if pdb["nTVS"] > 0:
         if "NO TVS" in str(grp["data"]): tvs = 0
         else: tvs = pdb["nTVS"]
      else: tvs = 0
             
      header = ["nTVS","TimeStamp","MinReflectivity","MaxPatternVectorRange","Min3DFeatureDepth","Min3DFeatLow-LvlDeltaVel","MinTVSDeltaVelocity","MaxNumElevatedTVSs"]
      data   = [tvs] + [pdb["vol_datestr"].replace('.', '-')] + customNumbers
      
      print("nTVS = {}".format(tvs))
      
      dict = {}
      i = 0
      
      subDict = {}
      for j in range(len(header)):
         subDict.update({header[j] : data[j]})
      
      if tvs > 0:
         az = []
         ran = []
         
         for row in tab["data"]:
            if "  TVS  " in str(row):
               regex   = r'[-+]?\d+\.\d+|\d+'
               numbers = re.findall(regex, str(row))
               az.append(float(numbers[1]))
               ran.append(1852.0 * float(numbers[2]))  
         
         if len(az) != len(ran):
            print("Something is wrong. There are not equal numbers of az and ran values.")
            exit()

         for k in range(len(az)):
            subDict.update({"Azimuth" : az[k], "Range" : ran[k]})
            dict[i] = subDict
            subDict = {}
            i += 1
      
      else: dict[i] = subDict
      
      dfTDA = pd.DataFrame.from_dict(dict,'index')
      dfTDA.to_csv(path_or_buf = str("{}/{}/{}/NTV/K{}-{}.csv".format(radardir,timeStr,radar,file[-16:-4],file[-4:])), index=False)
          
   # Close logfile
   logfile.close()

   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='Reads in storm reports and unzips level3 folder, gets NTV files and puts them in csvs in the corresponding radar folder.')
   parser.add_argument('infile',   type=str, nargs=1,   help='Storm report csv')
   parser.add_argument('inputDir', type=str, nargs=1,   help='Input directory where levelIII .gz files are saved')
   parser.add_argument('radarDir', type=str, nargs=1,   help='Output radar directory where the files will be saved (<output_directory>/radar)')
   args = parser.parse_args(argv[1:])
   
   # Check if required inputs are valid
   if not path.exists(args.infile[0]):
      print("***INFILE DOES NOT EXIST*** Exiting.....")
      exit()

   if not path.exists(args.inputDir[0]):
      print("***INPUT DIRECTORY DOES NOT EXIST*** Exiting.....")
      exit()
   
   if not path.exists(args.radarDir[0]):
      print("***OUTPUT DIRECTORY DOES NOT EXIST*** Exiting.....")
      exit()
       
   main(args.infile[0], args.inputDir[0],args.radarDir[0])
