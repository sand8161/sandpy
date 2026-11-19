#############################################################################
#
# Downloads warning text from warning shapefiles.
#
# Example command: python addWarningID.py /path/to/warning/folder
#
# Author:    Thea Sandmael - 20240614
# Last edit: Thea Sandmael - 20240614
#
#############################################################################

import argparse, glob, time, traceback
import numpy as np
import pandas as pd
from calendar import timegm
from os import path
from sys import argv
from tqdm import tqdm


def main(warningsFolder):
   paths  = sorted(glob.glob(warningsFolder + "/*/*.csv", recursive=True))
   paths = [x for x in paths if "withText" in x]
   
   print("Reading warning files:")
   warnshps = {p[:p.rfind('.')]: pd.read_csv(p) for p in tqdm(paths)}
   pwfos = np.array(["AFC", "AFG", "AJK", "HFO", "GUM"])
   twfos = np.array(["JSJ"])

   for path, file in tqdm(warnshps.items()):
      try:
         dates = np.array([i.replace("-","") for i in file["ISSUED"]])
         wfo = np.array(["P{}".format(i) if i in pwfos else "T{}".format(i) if i in twfos else "{}{}".format("K", i) for i in file["WFO"]])
         phenom = np.array(["TOR" if i == "TO" else "SVR" if i == "SV" else "SMW" if i == "MA" else "UNK" for i in file["PHENOM"]])
         code = np.array(["WUAK59" if w[:2] == "PA" and p == "SVR" else "WHAK59" if w[:2] == "PA" and p == "SMW" else "WFUS52" if p == "TOR" else "WUUS52" if p == "SVR" else "WHUS52" if p == "SMW" else "UNK" for p, w in zip(phenom, wfo)])
         searchstr = np.array(["{}-{}-{}-{}GUM".format(d, w, c, p)
                              if w == "PGUM" else
                              "{}-{}-{}-{}SJU".format(d, w, c, p)
                              if w == "TJSJ" else
                              "{}-{}-{}-{}{}".format(d, w, c, p, w[-3:]) for d, w, p, c in zip(dates, wfo, phenom, code)])
         file["URLs"]    = ["https://mesonet.agron.iastate.edu/api/1/nwstext/{}".format(id) for id in searchstr]

         position = file.columns.get_loc('URLs') - 1
         file.insert(position, "PROD_ID", searchstr) 
         position = file.columns.get_loc('DURATION_MINUTES') + 1
         file.insert(position, "UNIX_INIT_ISS", [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in file["INIT_ISS"]]) 
         position = file.columns.get_loc('UNIX_INIT_ISS') + 1
         file.insert(position, "UNIX_INIT_EXP", [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in file["INIT_EXP"]]) 
         position = file.columns.get_loc('UNIX_INIT_EXP') + 1
         file.insert(position, "DURATION_INIT_MINUTES", [(e-i)/60.0 for i, e in zip(file["UNIX_INIT_ISS"], file["UNIX_INIT_EXP"])]) 

         file.sort_values(['UNIX_ISS', 'UNIX_EXP'], ascending=[1, 1], inplace=True, ignore_index=True)
         print("Writing file: {}".format(path))
         file.to_csv("{}_test.csv".format(path), index = False, na_rep=-99900)
      except Exception as e:
         print("Something went wrong with {}.\nSkipping.".format(path))
         traceback.print_exc()
         print("{}".format(e))      
   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Reads in filtered storm reports and expands them in time.\
   \n Usage: {} <path_to_warningsFolder>")
   parser.add_argument("warningsFolder", type=str, nargs=1, help="Folder to warning files")
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.warningsFolder[0]):
      print("Warnings folder {} does not exist. Exiting.".format(args.warningsFolder[0]))
      exit()
      
   main(args.warningsFolder[0])#, args.outputDir[0])