#! /bin/bash

import argparse, time
import numpy as np
import pandas as pd
from calendar import timegm
from math import sin, cos, sqrt, atan2, radians
from os import path, listdir
from sys import argv
from tqdm import tqdm
import xarray as xr
import re
import rioxarray as rxr
import sys

import matplotlib.pyplot as plt
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix, roc_auc_score


#############################################################################
#
# Plots performance diagram from SciKit-Learn RF pickle
#
# Example command: python plotPerformance.py testdata.csv rf.pkl /Users/theasandmael
#
# Author:  Thea Sandmael - 20210910
#          Adapted from DJ Gagne's performance_diagram.py from 2015
#
#############################################################################

def main(entryFile, rfFile, outputDir, outputFile = '', imputationFile = '',
         probName = 'probability', printPerf = False, testData = '', popfiles = []):
   
   if path.isdir(entryFile):
      entryfiles = ["{}/{}".format(entryFile, file) for file in listdir(entryFile) if ".csv" in file]
   else:
      entryfiles = [entryFile]
   
   rf = pd.read_pickle(rfFile)
   print("Predictors in RF:")
   print(rf.feature_names_)

   
   if printPerf:
      try:
         dftest = pd.read_csv(testData,encoding='ISO-8859-1',low_memory=False)
      except OSError as err:
         print('***ERROR READING RADAR CSV FILE***: {}\n{}\nEXITING......'.format(testData,err))
         exit()
      dftest = dftest[dftest["year"] >= 2017]
      
      for pred in dftest.columns:
         if "abs" not in pred: continue
         dftest[pred.replace("abs","")] = dftest[pred]
      
      for pred in rf.feature_names_:
         if pred not in dftest.columns:
            print("RF requires predictor that is not found: {}".format(pred))
      
      performance_metrics = calculate_performance_metrics(dftest[probName], rf.predict(dftest[rf.feature_names_]))
      
      print("POD:", performance_metrics[0], flush=True)
      print("FAR:", performance_metrics[1], flush=True)
      print("POFD:", performance_metrics[2], flush=True)
      print("CSI:", performance_metrics[3], flush=True)
      print("Bias:", performance_metrics[4], flush=True)
      print("Accuracy:", performance_metrics[5], flush=True)
      print("HSS:", performance_metrics[6], flush=True)
      print("PSS:", performance_metrics[7], flush=True)
      print()
   
   print("Running through files:")
   for entry in tqdm(entryfiles):   
      outputFile = entry[entry.rfind('/')+1:-4] #+ '_' + probName
   
      if "AWIPS" in entry:
         sp = ":"
      else:
         sp = ","
   
      #print('This is the output file name: ' + outputFile)
      #pip install scikit-learn==0.20 if not working
   
      try:
         df = pd.read_csv(entry,encoding='ISO-8859-1',low_memory=False, sep = sp)
      except OSError as err:
         print('***ERROR READING CSV FILE***: {}\n{}\nEXITING......'.format(entry,err))
         exit()
               
      dfo = df.copy()
      count = 0
      for pred in df.columns:
         if "abs" not in pred: continue
         df[pred.replace("abs","")] = df[pred]
      for pred in rf.feature_names_:
         if pred not in df.columns:
            print("RF requires predictor that is not found: {}".format(pred))
            count+=1
      
      if count > 0: continue
      
      missingData = [1 for x in rf.feature_names_ if len(df[df[x] == -99900]) > 0]
      
      if len(missingData) > 0:
         if imputationFile == '':
            print("Missing predictor data, but no imputation file specified. Exiting.")
            exit()
         else:
            try:
               dfimpute = pd.read_csv(imputationFile,encoding='ISO-8859-1',low_memory=False)
            except OSError as err:
               print('***ERROR READING imputationFile CSV FILE***: {}\n{}\nEXITING......'.format(imputationFile,err))
               exit()
            for name in tqdm(dfimpute.columns):
               if name in df.columns:
                  #print("name = {}, val = {}".format(name,dfimpute[name][0]))
                  df[name].replace(to_replace=-99900,value=dfimpute[name][0],inplace=True)
            
      if probName == "ProbabilityEF2+":
         predictorAdd = ["populationDensity_15_min", "populationDensity_2pt5_min", "populationDensity_30sec"]
         
         if not popfiles and ("populationDensity_15_min" not in df.columns or "populationDensity_2pt5_min" not in df.columns or "populationDensity_30_sec" not in df.columns):
            print("Trying to run EF probabilities without population density information. Exiting.")
            exit()
         
         if popfiles:
            popfilesList = sorted([f for f in listdir(popfiles) if f.endswith(".tif")])
            years = [int((re.match(r".*([1-2][0-9]{3})", popfile[popfile.rfind('/')+1:])).group(1)) for popfile in popfilesList]
            
            if not years:
               print("No year found in population density file path name: {}\n{}\n".format(popfile, err))
               try:
                  years = [int(input("Enter a valid year to continue: "))]
               except ValueError as err:
                  print("Not a valid input year.\n{}\nExiting.\n".format(err))
                  exit()
                  
            closestYear = [min(years, key=lambda x:abs(x-int(y))) for y in dfo["year"]]
            years=list(set(closestYear))
            popfilesList = [popfile for year in years for popfile in popfilesList if str(year) in popfile]
            if not popfilesList:
               print("Population file names do not include year valid.")
               exit()
            
            #print(popfilesList)
            popden = {}
            print("Reading population density file(s):")
            for popfile in tqdm(popfilesList):
               year = [year for year in years if str(year) in popfile]       
               if len(year) != 1:
                  print("Multiple or no years found in name of population file ({}). Please include one year in file.".format(popfile))
                  exit()
               year = year[0]
               res  = popfile[popfile.rfind('_', 0, popfile.rfind('_')):popfile.rfind('.')]
               
               if not res in popden.keys():
                  popden[res] = {}
                  
               popgrid = rxr.open_rasterio(popfiles + '/' + popfile)
               popden[res][year] = popgrid.where(popgrid != popgrid._FillValue)
            
            #print(popden.keys())
            lons = xr.DataArray(dfo["longitude"], dims="points")
            lats = xr.DataArray(dfo["latitude"], dims="points")
            
            #print("Interpolating population density:")
            for key in popden.keys():
               colname = "populationDensity" + key
               years = list(popden[key].keys())
               closestYear = [min(years, key=lambda x:abs(x-int(y))) for y in dfo["year"]]
               print("Calculating population density:")
               popinterp = {}
               for year in tqdm(years):
                  popyearinterp = np.nan_to_num(popden[key][year].interp(x=lons, y=lats, method="linear").values[0], nan=-99900)
                  popinterp[year] = {(la, lo) : val for la, lo, val in zip(dfo["latitude"], dfo["longitude"], popyearinterp)}
                  
               dfo[colname] = [round(popinterp[year][(lat, lon)], 4) for lat, lon, year in zip(dfo["latitude"], dfo["longitude"], closestYear)]
               #dfo[colname] = [popden[key][year].interp(x=lon, y=lat, method="linear").values[0] for lat, lon, year in tqdm(zip(dfo["latitude"], dfo["longitude"], closestYear))]
      
      dfo[probName] = rf.predict_proba(df[rf.feature_names_])[:,1]
      
      dfo.to_csv(path_or_buf = str('{}/{}.csv'.format(outputDir,outputFile)), index=False, sep=sp)
   
   return 0

def calculate_performance_metrics(y_true, y_pred):
   cm = confusion_matrix(y_true, y_pred)
   tn, fp, fn, tp = cm.ravel()

   pod = tp/(tp+fn)
   far = fp/(tp+fp)
   pofd = fp/(fp+tn)
   csi = tp/(tp+fn+fp)
   bias = (tp+fp)/(tp+fn)
   accuracy = (tp+tn)/(tp+fp+fn+tn)
   hss = 2*((tp*tn)-(fp*fn))/(((tp+fn)*(fn+tn))+((tp+fp)*(fp+tn)))
   pss = ((tp*tn)-(fp*fn))/((tp+fn)*(fp+tn))

   return pod, far, pofd, csi, bias, accuracy, hss, pss

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='Calculates TORP probability.')
   parser.add_argument("-d", metavar="popfiles",       type=str,  nargs="?", default='',            help="Folder with population density files.")
   parser.add_argument('-i', metavar='imputationFile', type=str,  nargs='?', default='',            help='Imputation file if missing data.')    
   parser.add_argument('-n', metavar='probName',       type=str,  nargs='?', default='probability', help='New probability column name.')    
   parser.add_argument('-o', metavar='outputFile',     type=str,  nargs='?', default='',            help='Output file name (default: [inFile]_PretorInfo.csv)')    
   parser.add_argument('-p', metavar='printPerf',      type=bool, nargs='?', default=False,         help='Boolean to decide whether to calculate and print performance metrics of RF.')    
   parser.add_argument('-t', metavar='testData',       type=str,  nargs='?', default='',            help='RF test data.')    
   parser.add_argument('entryFile', type=str, nargs=1, help='Input csv or folder of csvs.')
   parser.add_argument('rfFile',    type=str, nargs=1, help='RF pickle file')
   parser.add_argument('outputDir', type=str, nargs=1, help='Output directory where the output file will be saved')
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.entryFile[0]):
      print("{} does not exist. Please restart with valid data.".format(args.entryFile[0]))
      exit()
   if not path.exists(args.rfFile[0]):
      print("{} does not exist. Please restart with valid RF model.".format(args.rfFile[0]))
      exit()
   if not path.exists(args.outputDir[0]):
      #print("{} does not exist. Please restart with valid output directory.".format(outputDir))
      print("Creating {}.".format(args.outputDir[0]))
      print("mkdir {}".format(args.outputDir[0]))
      #exit()
   if args.p and not path.exists(args.t):
      print("{} does not exist. You attempted to run script with printing performance"
            " metrics on without providing valid test data.".format(args.t))
      exit()
   if args.d and not path.exists(args.d):
      print("{} does not exist. Please restart with valid population density"
            " directory.".format(args.d))
      exit()
      
   main(args.entryFile[0], args.rfFile[0], args.outputDir[0], outputFile = args.o,
        imputationFile = args.i,  probName = args.n,  printPerf = args.p,
        testData = args.t, popfiles = args.d)