#! /bin/bash

import sys, argparse, time
import numpy as np
import pandas as pd
from calendar import timegm
from math import sin, cos, sqrt, atan2, radians
from os import path
from sys import argv
from tqdm import tqdm

import matplotlib.pyplot as plt
import numpy as np

#############################################################################
#
# Reads in StormEvent files from NCEI from a specified folder and year range and writes
# a comma separated .csv file to specified output directory of tornado, severe hail and severe thunderstorm wind.
# You can set a time threshold to not include severe reports within a certain time of a tornado.
#
# Example command: python expandReports.py /Users/theasandmael/2011_Severe_Storm_Reports_Dual-pol_Only.csv /Users/theasandmael/Documents/nexrad-stations.csv /Users/theasandmael
#
# Author:  Thea Sandmael - 20210910
#          Adapted from DJ Gagne's performance_diagram.py from 2015
#
#############################################################################

def main(inFile, rf, colors, markers, fileName = '', predictRangeStart = 18,
         predictRangeEnd = -15, predictCol = "tornado", binInterval = 1, figsize = (9, 8),
         xlabel = "Success Ratio (1-FAR)", ylabel = "Probability of Detection",
         ticks = np.arange(0, 1.1, 0.1), dpi = 300, csiCmap = "Blues",
         csiLabel = "Critical Success Index", title = "Performance Diagram",
         legendParams = dict(loc = 4, fontsize = 12,framealpha = 1, frameon = True)):

   try:
      dfi = pd.read_csv(inFile,encoding='ISO-8859-1',low_memory=False)
   except OSError as err:
      print('***ERROR READING RADAR CSV FILE***: {}\n{}\nEXITING......'.format(inFile,err))
      exit()

   prob = calculateContingencyTables(dfi[dfi["year"] >= 2017], rf,
                                          predictRangeStart, predictRangeEnd,
                                          predictCol, binInterval)

   if fileName == '':
      fileName = inFile[:-4] + "_performance_plot.pdf"

   plt.figure(figsize=figsize)
   grid_ticks = np.arange(0, 1.01, 0.01)
   srG, podG = np.meshgrid(grid_ticks, grid_ticks)
   bias = podG / srG
   csi = 1.0 / (1.0 / srG + 1.0 / podG - 1.0)
   csiContour = plt.contourf(srG, podG, csi, np.arange(0.1, 1.1, 0.1), extend="max", cmap=csiCmap)
   biasContour = plt.contour(srG, podG, bias, [0.5, 1, 1.5, 2, 4], colors="k", linestyles="dashed")
   plt.clabel(biasContour, fmt="%1.1f", manual=[(0.2, 0.9), (0.4, 0.9), (0.6, 0.9), (0.7, 0.7)])
   
   for r, roc_obj in enumerate(roc_objs):
      perf_data = roc_obj.performance_curve()
      plt.plot(1 - 0.536144578313253, 0.09502820874471087, marker=markers[r], color=colors[r], 
               label=obj_labels[r].replace("_dist", "").replace("-", " ").replace("_", " "))
   cbar = plt.colorbar(csiContour)
   cbar.set_label(csiLabel, fontsize=14)
   plt.xlabel(xlabel, fontsize=14)
   plt.ylabel(ylabel, fontsize=14)
   plt.xticks(ticks)
   plt.yticks(ticks)
   plt.title(title, fontsize=14, fontweight="bold")
   plt.text(0.48,0.6,"Frequency Bias",fontdict=dict(fontsize=14, rotation=45))
   plt.legend(**legendParams)
   plt.savefig(filename, dpi=dpi, bbox_inches="tight")

def calculateContingencyTables(test, rf, predictRangeStart, predictRangeEnd,
                               predictCol, binInterval):
      
   probs = rf.predict_proba(test[test.columns[predictRangeStart:predictRangeEnd]])[:,1]
   
   probValues = range(binInterval, 100, binInterval)
   rocValues  = [roc_auc_score(test[predictCol], probs >= i) for i in probValues]
   confusions = [confusion_matrix(test[predictCol], probs >= i) for i in probValues]
   
   allTN = []
   allFP = []
   allFN = []
   allTP = []
   
   for confusion in confusions:
      tn, fp, fn, tp = confusion.ravel()
      
      allTN.append(tn)
      allFP.append(fp)
      allFN.append(fn)
      allTP.append(tp)
   
   return {"prob": probValues, "roc": rocValues, "tn": allTN, "fp" : allFP,
           "fn" : allFN, "tp" : allTP}

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='Adds SPC labels.')
   parser.add_argument('-o', metavar='outputFile', type=str,  nargs='?', default='', help='Output file name (default: [inFile]_SPC.csv)')    
   parser.add_argument('inFile',      type=str, nargs=1, help='Storm report csv')
   parser.add_argument('fileName',    type=str, nargs=1, help='Storm report csv')
   parser.add_argument('SPCFilePath', type=str, nargs=1, help='SPC Label csv')
   parser.add_argument('outputDir',   type=str, nargs=1, help='Output directory where the output file will be saved')
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.inFile[0]):
      print("***inFile DOES NOT EXISTS*** Exiting.....")
      exit()

   if not path.exists(args.outputDir[0]):
      print("***OUTPUT DIRECTORY DOES NOT EXISTS*** Exiting.....")
      exit()
      
   main(args.inFile[0], figsize = (9, 8),
         xlabel = "Success Ratio (1-FAR)", ylabel = "Probability of Detection",
         ticks = np.arange(0, 1.1, 0.1), dpi = 300, csiCmap = "Blues",
         csiLabel = "Critical Success Index", title = "Performance Diagram",
         legendParams = dict(loc = 4, fontsize = 12, framealpha = 1, frameon = True))