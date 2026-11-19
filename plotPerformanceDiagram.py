#############################################################################
#
# Reads in StormEvent reports with processed single-radar from NCEI from a specified folder and year range and writes
# a comma separated .csv file to specified output directory of tornado, severe hail and severe thunderstorm wind.
# You can set a time threshold to not include severe reports within a certain time of a tornado.
#
# Example command: python expandReports.py /Users/theasandmael/2011_Severe_Storm_Reports_Dual-pol_Only.csv /Users/theasandmael/Documents/nexrad-stations.csv /Users/theasandmael
#
# Author:  Thea Sandmael - 20250821
#
#############################################################################

import argparse, glob, re
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from os import makedirs, path
from sys import argv
from tqdm import tqdm
from matplotlib.font_manager import FontProperties
from sklearn.metrics import confusion_matrix

def main(inFile, variable, outputDir = '', figType = 'pdf', plotType = 'tornado', category = 'all', ostd = 0, stats = False, subset = '', plotNans = ''):#ks = False, anova = False):    
   if outputDir != '':
      # Check if the directory exists
      if not path.exists(outputDir):
         # Ask the user if they want to create the directory
         createDir = input("The directory {} does not exist. Would you like to create it? (y/n): ".format(outputDir)).strip().lower()

         if createDir == 'y':
            try:
               makedirs(outputDir)
               print("Directory {} created successfully.".format(outputDir))
            except Exception as e:
               print("An error occurred while creating the directory: {}".format(e))
               exit()
         else:
            print("Directory creation was canceled. Restart with valid output directory. Exiting.")
            exit()
   else:
      outputDir = "/Users/thea.sandmael/Pictures"
   # Read in CSV and store as a dataframe
   if '.csv' in inFile:
      try:
         data = pd.read_csv(inFile,encoding='ISO-8859-1', na_values=['-99900',-99900], low_memory=False)
      except OSError as err:
         print("Error reading file {}:\n{}\nExiting.".format(inFile, err))
         exit()
   else:
      files = sorted(glob.glob("{}/*.csv".format(inFile)))
      dfs = pd.DataFrame()
      print("Combining files in {}:".format(inFile))
      for f in tqdm(files):
         try:
            dfsAdd = pd.read_csv(f, encoding="utf8", na_values=[-99900, "-99900"], low_memory=False)
         except OSError as err:
            print("Error reading file {}:\n{}\nExiting.".format(f, err))
            exit()
         dfs = pd.concat([dfs, dfsAdd], ignore_index=True)
      data = dfs
   
   data = data[data["stormType"] == "TC"].copy()
   torpdata = pd.read_csv("/Users/thea.sandmael/data/2011-2024_tc_torp_detections.csv", encoding="utf8", na_values=[-99900, "-99900"], low_memory=False)
   data = pd.concat([data, torpdata], ignore_index=True)

   units = {"AzShear" : " (·10$^{-3}$ s$^{-1}$)", "DivShear" : " (·10$^{-3}$ s$^{-1}$)", "$V_R$ Gradient" : " (·10$^{-3}$ s$^{-1}$)", "$V_R$ MedianFiltered" : " (m s$^{-1}$)",
            "$\sigma_V$ MedianFiltered" : " (·10$^{-3}$ m s$^{-1}$)", "$\sigma_V$ Gradient" : " (·10$^{-3}$ s$^{-1}$)",
            "$Z_H$ MedianFiltered" : " (dBZ)",     "$Z_H$ Gradient" : " (dBZ km$^{-1}$)",
            "$Z_{DR}$ MedianFiltered" : " (dB)",   "$Z_{DR}$ Gradient" : " (dB km$^{-1}$)",
            "$\Phi_{DP}$ MedianFiltered" : " (°)", "$\Phi_{DP}$ Gradient" : " (° km$^{-1}$)",
            "$\\rho_{HV}$ MedianFiltered" : "", "$\\rho_{HV}$ Gradient" : " (km$^{-1}$)",
            "$V_{ROT}$" : " (kts)", "$V_{ROT}$ Distance" : " (m)"}
   replDict = {'_' : ' ',
               'Zdr': '$Z_{DR}$',
               'SpectrumWidth': '$\sigma_V$',
               'PhiDP': '$\Phi_{DP}$',
               'Velocity': '$V_R$',
               'Reflectivity': '$Z_H$',
               'RhoHV': '$\\rho_{HV}$',
               'V rotDistance': '$V_{ROT}$ Distance',
               'V rot': '$V_{ROT}$'}

   if subset:
      col, val = subset.split(',')
      data = data[data[col].astype('string') == val]

   for k, r in replDict.items():
      data.columns = data.columns.str.replace(k, r, regex=False)

   if variable[0] == "all":
      products = ["AzShear", "DivShear", "$\Phi_{DP}$", "$Z_H$", "$\\rho_{HV}$", "$\sigma_V$", "$V_R$", "$V_{ROT}$", "$Z_{DR}$"]
      
      vars = [col for col in data.columns for var in products if col.startswith(var)]
      unitvars = {v : re.sub(r' (min|max|mean|median|std|[0-9]+(th|st|nd|rd) percentile)$', '', v).replace(" Ran"," ").replace(" Az", " ") for v in vars}
      data["$V_{ROT}$"] = data["$V_{ROT}$"] * 1.94384
      grad = [v for v in vars if "Shear" in v or "Gradient" in v]
      data[grad] = data[grad] * 1000
   else:
      variable = [v.replace('_', ' ') for v in variable]
      vars = variable
      for k, r in replDict.items():
         vars = [v.replace(k, r) for v in vars]
      grad = [v for v in vars if "Shear" in v or "Gradient" in v]
      unitvars = {v : re.sub(r' (min|max|mean|median|std|[0-9]+(th|st|nd|rd) percentile)$', '', v).replace(" Ran"," ").replace(" Az", " ") for v in vars}
      if len(grad) > 0:
         data[grad] = data[grad] * 1000
      if "$V_{ROT}$" in variable:
         data["$V_{ROT}$"] = data["$V_{ROT}$"] * 1.94384
         
   
   setdpi = 96
   fp = FontProperties(fname='/Users/thea.sandmael/Library/Fonts/Montserrat-Regular.ttf')

   plt.rcParams['text.usetex'] = False  # MathText (default)
   plt.rcParams.update({
    'font.family': 'Montserrat',
    'mathtext.fontset': 'custom',
    'mathtext.rm': 'Montserrat',
    'mathtext.it': 'Montserrat:italic',
    'mathtext.bf': 'Montserrat:bold',})
   plt.rcParams['font.weight'] = "regular"
   plt.rcParams['font.size'] = 20
   plt.rcParams['axes.edgecolor'] = '#595959'       # axes spines
   plt.rcParams['axes.labelcolor'] = '#595959'      # axis labels
   plt.rcParams['xtick.color'] = '#595959'          # tick lines on x-axis
   plt.rcParams['ytick.color'] = '#595959'          # tick lines on y-axis
   plt.rcParams['xtick.labelcolor'] = '#595959'     # tick labels on x-axis
   plt.rcParams['ytick.labelcolor'] = '#595959'     # tick labels on y-axis
   plt.rcParams['axes.titlecolor'] = '#595959'      # title text color
   plt.rcParams['text.color'] = '#595959'            # default text color

   # AzShear
   values = list(np.arange(1, 25 + 1, 1))
   # Vrot
   # values = list(np.arange(30, 70 + 1, 5))
   
   #performance_metrics = calculate_performance_metrics(data, variable, plotType, values)
   #
   #print("POD:", performance_metrics[0], flush=True)
   #print("FAR:", performance_metrics[1], flush=True)
   #print("POFD:", performance_metrics[2], flush=True)
   #print("CSI:", performance_metrics[3], flush=True)
   #print("Bias:", performance_metrics[4], flush=True)
   #print("Accuracy:", performance_metrics[5], flush=True)
   #print("HSS:", performance_metrics[6], flush=True)
   #print("PSS:", performance_metrics[7], flush=True)
   #print()
   
   con = calculateContingencyTables(data, vars[0], plotType, values)
   xlabel = "Success Ratio (1-FAR)"
   ylabel = "Probability of Detection"
   ticks = np.arange(0, 1.1, 0.1)
   setdpi = 96
   dpi = 700
   csiCmap = ["#FAFDFF","#EDF6FA","#DFEFF6","#D1E8F2","#C2E1EE","#B4DAEB","#A6D2E7","#98CBE3","#89C4DF","#7BBDDB"]
   csiLabel = "Critical Success Index"
   title = re.sub(r'(\$|\_\{|\{|\}|\\)', '', vars[0]).replace('/',"(div)").title() + "(·10$^{{-3}}$ s$^{{-1}}$)" + " Performance Diagram"
   plt.figure(figsize=(2000/setdpi, 1500/setdpi))
   grid_ticks = np.arange(0, 1.01, 0.01)
   srG, podG = np.meshgrid(grid_ticks, grid_ticks)
   bias = podG / srG
   csi = 1.0 / (1.0 / srG + 1.0 / podG - 1.0)
   csiContour = plt.contourf(srG, podG, csi, np.arange(0.0, 1.1, 0.1), extend="max", colors=csiCmap, fontproperties=fp)
   biasContour = plt.contour(srG, podG, bias, [0.5, 1, 1.5, 2, 4], colors="#595959", alpha=0.4,linestyles="dashed", linewidth=0.2, fontproperties=fp)
   biasContour.set_linestyle((0, (10, 20)))
   plt.clabel(biasContour, fmt="%1.1f", manual=[(0.2, 0.9), (0.4, 0.9), (0.6, 0.9), (0.7, 0.7)])
   for i, v in enumerate(values):
      plt.plot(1 - con["far"][i], con["pod"][i], marker="D", color="#E391A7")
      plt.text(1 - con["far"][i], con["pod"][i]+0.013, "{}".format(v), ha = "left", va = "bottom", fontproperties=fp, fontsize=20)
      
   cbar = plt.colorbar(csiContour)
   cbar.set_label(csiLabel, fontproperties=fp, fontsize=20)
   plt.xlabel(xlabel, fontproperties=fp, fontsize=20)
   plt.ylabel(ylabel, fontproperties=fp, fontsize=20)
   plt.xticks(ticks)
   plt.yticks(ticks)
   plt.title(title, fontproperties=fp, fontsize=20, fontweight="bold")
   plt.text(0.48,0.5,"Frequency Bias",fontdict=dict(fontsize=16, rotation=45))
   if ',' in figType:
      names = [outputDir + '/' + vars[0] + '_' + plotType + "_performanceDiagram." + x for x in figType.split(',')]
   else:
      names = [outputDir + '/' + vars[0] + '_' + plotType + "_performanceDiagramTC." + figType]
   for n in names:
      plt.savefig(n, bbox_inches='tight', pad_inches=0.2, dpi=dpi, transparent=True)
      
   plt.close()
   return 0

def calculateContingencyTables(df, variable, predictCol, values):
   confusions = [confusion_matrix(df[predictCol], df[variable] >= i) for i in values]
   allTN = []
   allFP = []
   allFN = []
   allTP = []
   pod  = []
   far  = []
   pofd = []
   csi  = []
   bias = []
   accuracy = []
   hss      = []
   pss      = []
   
   for confusion in confusions:
      tn, fp, fn, tp = confusion.ravel()
      
      allTN.append(tn)
      allFP.append(fp)
      allFN.append(fn)
      allTP.append(tp)
      pod.append(tp/(tp+fn))
      far.append(fp/(tp+fp))
      pofd.append(fp/(fp+tn))
      csi.append(tp/(tp+fn+fp))
      bias.append((tp+fp)/(tp+fn))
      accuracy.append((tp+tn)/(tp+fp+fn+tn))
      hss.append(2*((tp*tn)-(fp*fn))/(((tp+fn)*(fn+tn))+((tp+fp)*(fp+tn))))
      pss.append(((tp*tn)-(fp*fn))/((tp+fn)*(fp+tn)))
   
   return {"tn": allTN, "fp" : allFP, "fn" : allFN, "tp" : allTP,
           "pod" : pod, "far" : far, "pofd" : pofd, "csi" : csi,
           "bias" : bias, "accuracy" : accuracy, "hss" : hss, "pss" : pss}

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='Reads in filtered storm reports and processed single-radar values to make violin plots and calculate statistical values. \
   The data can be separated by binary 1/0 tornado, hail, or wind, or by categorical severe type, as well as be split by region or season.')
   parser.add_argument('-c',  metavar='category',   type=str,  nargs='?', default="all",     help='Filter data by categories. Options: region, season, in_peak_season?, in_peak_area?, peak_status')  
   parser.add_argument('-f',  metavar='figureType', type=str,  nargs='?', default='pdf',     help='File type for saved figure')      
   parser.add_argument('-n',  metavar='plotNans',   type=str,  nargs='?', default='',        help='Specify nan value label for the plot type (if nothing is specified, will not plot when nan).')
   parser.add_argument('-o',  metavar='outputDir',  type=str,  nargs='?', default='',        help='Output directory for figures. Default is to open the plot without saving it.')
   parser.add_argument('-os', metavar='outlierSTD', type=float, nargs='?', default=0,        help='Set number of standard deviations for excluding outliers.')   
   parser.add_argument('-p',  metavar='plotType',   type=str,  nargs='?', default='tornado', help='Type of plot. Options: tornado, hail, wind, severe_type, type, torscale, SPC_label, SPC_RM, SPC_QLCS')  
   parser.add_argument('-s',  metavar='subset',     type=str,  nargs='?', default='',        help='[columnName],[value]')  
   parser.add_argument('-st', metavar='stats',      type=bool, nargs='?', default=False,     help='Do statistical tests')  
   parser.add_argument('inFile',   type=str, nargs=1,   help='Storm report csv data')
   parser.add_argument('variable', type=str, nargs='+', help='Variable to plot')
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.inFile[0]):
      print("***inFile DOES NOT EXIST*** Exiting.....")
      exit()
       
   main(args.inFile[0], args.variable, outputDir = args.o, figType = args.f, plotType = args.p, category = args.c, ostd = args.os, stats = args.st, subset = args.s, plotNans = args.n)#, ks = args.k, anova = args.a)