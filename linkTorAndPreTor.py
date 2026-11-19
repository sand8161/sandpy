#############################################################################
#
# Reads tornado reports and pre-tornadic files to determine tornado storm type
# and links tornadoes to pre-tornadic storm tracks.
#
# Example command: python 
#
# Author:    Thea Sandmael - 20240910
# Last edit: Thea Sandmael - 20241012
#
#############################################################################

import argparse
import pandas as pd
from os import listdir, makedirs, path
from sys import argv

def main(preTor, torFile, outputDir, outputFile = ''):
   try:
      dftor = pd.read_csv(torFile, encoding="utf8", na_values=[-99900,"-99900"])
   except OSError as err:
      print("Error reading tornado report file \"{}\". Error:\n{}\n".format(torFile, err), flush=True)
      exit()
   
   if path.isdir(preTor):
      if outputFile == '':
         outputFile = preTor[preTor.rfind('/')+1:-9] + "_pretorinfo"
   
      files = listdir(preTor)
      
      if ".DS_Store" in files: files.remove(".DS_Store")
      
      files.sort()
   
      dfpre = pd.DataFrame()
   
      dfs = [pd.read_csv("{}/{}".format(preTor, file), encoding='utf8', na_values=[-99900,"-99900"])
          for file in files if file[-4:] == ".csv"]
      
      dfpre = pd.concat(dfs, ignore_index=True)
   else:
      try:
         dfpre = pd.read_csv(preTor, encoding="utf8")
      except OSError as err:
         print("Error reading pre-tornadic file \"{}\". Error:\n{}\n".format(preTor, err), flush=True)
         exit()
         
      dfpre.dropna(axis = 0, how = 'all', inplace = True)
         
      if outputFile == '':
         outputFile = preTor[preTor.rfind('/')+1:preTor.rfind('.')] + "_pretorinfo"

   tpe = [dfpre["stormType"][dfpre["tornadoID"] == id].values[-1] if id in dfpre["tornadoID"].values else st for st, id in zip(dftor["stormType"], dftor["oneTorID"])]
   sid  = [dfpre["stormID"][dfpre["tornadoID"] == id].values[0] if id in dfpre["tornadoID"].values else st for st, id in zip(dftor["stormID"], dftor["oneTorID"])]
   
   #difft = ["ID = {} - type tor: {} - tpe pre: {}".format(id, st, ty) for st, ty, id in zip(dftor["stormType"], tpe, dftor["oneTorID"]) if st != ty and not pd.isna(st)]
   #diffs = ["ID = {} - sid tor: {} - sid pre: {}".format(tid, st, id) for st, id, tid in zip(dftor["stormID"], sid, dftor["oneTorID"]) if st != id and not pd.isna(st)]
   
   #if len(difft) > 0:
   #   print("These have different storm types across the different files:")
   #   for x in difft: print(x)
   #if len(diffs) > 0:
   #   print("\nThese have different storm IDs across the different files:")
   #   for x in diffs: print(x)

   if True:#len(diffs) + len(difft) > 0:
      dftor["stormType"] = tpe
      dftor["stormID"] = sid
      pretracked = dfpre["tornadoID"].unique()
      dftor["preTornadoTracked"] = [1 if ((id in pretracked) or (tr == 1)) else 0 for id, tr in zip(dftor["oneTorID"], dftor["preTornadoTracked"])]
      dftor["QCd"] = [1 if ((id in pretracked) or (qc == 1)) else 0 for id, qc in zip(dftor["oneTorID"], dftor["QCd"])]
      # Write out dataframe to csv
      dftor.to_csv(path_or_buf = str("{}/{}.csv".format(outputDir,outputFile)), index=False, na_rep="-99900")

   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Links tornado reports to pre-tornadic storm information.\
   \n Usage: {} <path_to_pre-tornadic_files> <path_to_report_csv> <output_directory>")
   parser.add_argument("-o",  metavar="outputFile",    type=str, nargs="?", default='', help="Output file name (default: [torFile]_pretorinfo.csv)")    
   parser.add_argument("preTor",    type=str, nargs=1, help="Directory or file with pre-tornadic csvs.")
   parser.add_argument("torFile",   type=str, nargs=1, help="File with tornado reports.")
   parser.add_argument("outputDir", type=str, nargs=1, help="Output directory where the output file will be saved.")
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.preTor[0]):
      print("Pre-tornadicc file {} does not exist. Please restart with valid path.".format(args.preTor[0]))
      exit()
   if not path.exists(args.torFile[0]):
      print("Tornado report file {} does not exist. Please restart with valid file.".format(args.torFile[0]))
      exit()
   # Check if the directory exists
   if not path.exists(args.outputDir[0]):
      # Ask the user if they want to create the directory
      create_dir = input("The directory {} does not exist. Would you like to create it? (y/n): ".format(args.outputDir[0])).strip().lower()
      if create_dir == 'y':
         try:
            makedirs(args.outputDir[0])
            print("Directory {} created successfully.".format(args.outputDir[0]))
         except Exception as e:
            print("An error occurred while creating the directory: {}".format(e))
            exit()
      else:
         print("Directory creation was canceled. Restart with valid output directory. Exiting.")
         exit()
      
   main(args.preTor[0], args.torFile[0], args.outputDir[0], outputFile = args.o)