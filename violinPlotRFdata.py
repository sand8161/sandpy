#############################################################################
#
#
# Example command: python violinPlotRFdata.py /Users/theasandmael/2011_Severe_Storm_Reports.csv AzShear_max
#
# Author:    Thea Sandmael - 20200624
# Last edit: Thea Sandmael - 20251203
#
#############################################################################

import argparse, glob, math, re
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from os import makedirs, path
from sys import argv
from itertools import combinations
from scipy.stats import f_oneway, kruskal, ks_2samp, permutation_test, ttest_ind
from tqdm import tqdm
from matplotlib.font_manager import FontProperties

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

   # Read in CSV and store as a dataframe
   if '.' in inFile:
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

   if plotNans:
      data[plotType] = data[plotType].fillna(plotNans)
   
   if plotType == "hazard":
      data["hazard"] = data['hazard'].str.replace('Significant Wind', 'Significant\nSevere Wind', regex=False)
      data["hazard"] = data['hazard'].str.replace('Significant Hail', 'Significant\nSevere Hail', regex=False)
   units = {"AzShear" : " (·10$^{-3}$ s$^{-1}$)", "DivShear" : " (·10$^{-3}$ s$^{-1}$)", "$V_R$ Gradient" : " (·10$^{-3}$ s$^{-1}$)", "$V_R$ MedianFiltered" : " (m s$^{-1}$)",
            "$\sigma_V$ MedianFiltered" : " (·10$^{-3}$ m s$^{-1}$)", "$\sigma_V$ Gradient" : " (·10$^{-3}$ s$^{-1}$)",
            "$Z_H$ MedianFiltered" : " (dBZ)",     "$Z_H$ Gradient" : " (dBZ km$^{-1}$)",
            "$Z_{DR}$ MedianFiltered" : " (dB)",   "$Z_{DR}$ Gradient" : " (dB km$^{-1}$)",
            "$\Phi_{DP}$ MedianFiltered" : " (°)", "$\Phi_{DP}$ Gradient" : " (° km$^{-1}$)",
            "$\\rho_{HV}$ MedianFiltered" : "", "$\\rho_{HV}$ Gradient" : " (km$^{-1}$)",
            "$V_{ROT}$" : " (kts)", "$V_{ROT}$ Distance" : " (m)", "Probability" : ""}
   replDict = {'_' : ' ',
               'Zdr': '$Z_{DR}$',
               'SpectrumWidth': '$\sigma_V$',
               'PhiDP': '$\Phi_{DP}$',
               'Velocity': '$V_R$',
               'Reflectivity': '$Z_H$',
               'RhoHV': '$\\rho_{HV}$',
               'V rotDistance': '$V_{ROT}$ Distance',
               'V rot': '$V_{ROT}$'}
   #nested = any(";;" in x for x in data[plotType].dropna().astype('string').unique())
   #if nested:

   if subset:
      col, val = subset.split(',')
      data = data[data[col].astype('string') == val]

   for k, r in replDict.items():
      data.columns = data.columns.str.replace(k, r, regex=False)

   #for c in data.columns:
   #   print(c)
   #for col, count in data.nunique().items():
   #   print(f"{col}: {count}")
   #exit()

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
   if ostd != 0:
      for var in vars:
         if '/' in var: stdUse = 0.005
         else: stdUse = ostd
         
         data[var] = data[var].mask(np.abs((data[var] - data[var].mean())/data[var].std(ddof=0)) > ostd)
   
   setdpi = 96
   if len(variable) > 3: numRow = math.ceil(len(variable)/2)
   else: numRow = 1
   if len(variable) < 4: numCol = len(variable)
   else: numCol = 2
   if category == "region":
      numCol = 1
      numRow = len(variable)
      data = data[data.region != "Puerto Rico"]
      data = data[data.region != "Alaska"]
   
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
   #plt.rcParams.update({
   # 'figure.facecolor': '#ffffff',
   # 'axes.facecolor':   '#ffffff',})
   fig, axes = plt.subplots(numRow,numCol,figsize=(2000/setdpi, 1000/setdpi),dpi=setdpi)
   fig.patch.set_alpha(0)      # Make figure background fully transparent
   axes.set_alpha(0)           # Make axes background fully transparent

   if len(variable) != 1:
      axes = axes.flatten()
   
   if len(variable) == 1:
      fig.subplots_adjust(top=0.977,
                          bottom=0.14,
                          left=0.15,
                          right=0.85,
                          hspace=0.192,
                          wspace=0.113)
   elif len(variable) == 2:
      fig.subplots_adjust(top=0.977,
                          bottom=0.14,
                          left=0.037,
                          right=0.989,
                          hspace=0.192,
                          wspace=0.111)
   elif len(variable) > 2:
      fig.subplots_adjust(top=0.977,
                          bottom=0.059,
                          left=0.037,
                          right=0.989,
                          hspace=0.192,
                          wspace=0.176)
   else:
      fig.subplots_adjust(top=0.978,
                          bottom=0.077,
                          left=0.051,
                          right=0.989,
                          hspace=0.192,
                          wspace=0.113)
               
   name = outputDir + "/violinplot"
   #if plotType == "tornado" or plotType == "hail" or plotType == "wind" or plotType == "SPC_RM" or plotType == "SPC_QLCS":
   #   numViolins = 2
   #   sp = False
   #elif plotType == "severe_type":
   #   numViolins = 3
   #   sp = False
   #elif plotType == "SPC_label":
   #   numViolins = 4
   #   sp = False
   #elif plotType == "type":
   #   numViolins = 7
   #   sp = False
   #elif plotType == "minutes_before_tornado":
   #   numViolins = 6
   #   sp = False
   #else:
   #   print("Unrecognized grouping: {}. \tRecognized types are: 'tornado', 'hail', 'wind', 'severe_type', 'type', 'torscale', 'SPC_label', 'SPC_RM', 'SPC_QLCS'.".format(plotType))
   #   exit()
   colors = \
   [
    "#EDF6FA", "#C9E5F2", "#B7DAEB", "#91C9E3", "#7BBDDB", #blues 
    "#FAEDF1", "#F2D5DD", "#EBB7C5", "#E391A7", "#DB7B95", #pinks
    "#F1EDFA", "#D8CEF2", "#C6B7EB", "#A891E3", "#967BDB", #purples
    "#EDFAF1", "#D5F2DD", "#B5EBC3", "#91E3A7", "#7BDB95"  #greens
   ]
   # # Blues (extended darker)
   # "#EDF6FA", "#C9E5F2", "#B7DAEB", "#91C9E3", "#7BBDDB",
   # "#5AA9CF", "#3C95C3", "#247FB0",

   # # Pinks (extended darker)
   # "#FAEDF1", "#F2D5DD", "#EBB7C5", "#E391A7", "#DB7B95",
   # "#CF5F7C", "#C24463", "#AD2E4E",

   # # Purples (extended darker)
   # "#F1EDFA", "#D8CEF2", "#C6B7EB", "#A891E3", "#967BDB",
   # "#7F63CE", "#684AC0", "#5235A8",

   # # Greens (extended darker)
   # "#EDFAF1", "#D5F2DD", "#B5EBC3", "#91E3A7", "#7BDB95",
   # "#5FCE7C", "#44C063", "#2EAA4D"
   if plotType == "type":
      colors = \
      [
       "#EDF6FA", "#B7DAEB", "#7BBDDB", #blues 
       "#FAEDF1", "#F2D5DD", "#E391A7", "#DB7B95", #pinks
       "#F1EDFA", "#D8CEF2", "#C6B7EB", "#A891E3", "#967BDB", #purples
       "#EDFAF1", "#D5F2DD", "#B5EBC3", "#91E3A7", "#7BDB95"  #greens
      ]
      orderArr = ['Non-Severe', 'TORP Objects', 'Manual', 'Severe Non-Tornadic', 'Significant Severe Non-Tornadic', 'Landspout', 'Waterspout', 'Tornado', 'Significant Tornado']
      orderArr = [x for x in orderArr if x in data[plotType].unique()]
   elif plotType == "minPreTornado":
      colors = \
      [
       "#FAEDF1","#F4D6DF","#EEBFCC","#E7A9BA","#E192A7","#DB7B95"
      ]
      data["minutes_before_tornado"] = pd.cut(data["minPreTornado"], [0, 10, 20, 30, 40, 50, 60], labels = ["10-1", "20-11", "30-21", "40-31", "50-41", "60-51"])
      orderArr = ["60-51", "50-41", "40-31", "30-21", "20-11", "10-1"]
      plotType = "minutes_before_tornado"
   elif plotType == "hazard":
      colors = \
      [
       "#C9E5F2", "#B7DAEB", "#91C9E3", #blues
       "#D5F2DD", "#B5EBC3", "#91E3A7", #greens
       "#F2D5DD", "#EBB7C5", "#E391A7" #pinks
      ]
      orderArr = ['Sub-Severe Wind', 'Severe Wind', 'Significant\nSevere Wind', 'Sub-Severe Hail', 'Severe Hail', 'Significant\nSevere Hail', 'Spout', 'Tornado', 'Significant Tornado']
   elif plotType == "RangeInterval":
      colors = \
      [
       "#7BBDDB","#86C3DE","#92C8E1","#9DCEE4","#A9D4E7","#B4DAEB",
       "#BFDFEE","#CBE5F1","#D6EBF4","#E2F0F7","#EDF6FA"
      ]
      plotType = "Range Interval (km)"
      data["Range Interval (km)"] = data["RangeInterval"].astype(int)
      data["Range Interval (km)"] = [str(r) if r < 200 else "200+" for r in data["Range Interval (km)"]]
      orderArr = ["10", "30", "50", "70", "90", "110", "130", "150", "170", "190", "200+"]
   elif plotType == "warned_for_type":
      plotType = "warned for type"
      orderArr = ["Not Warned", "Not Severe Warned", "Not Tornado Warned", "Warned"]
      colors = \
      [
       "#F1EDFA", "#C6B7EB",  "#C6B7EB", "#967BDB"
      ]
   else:
      orderArr = sorted([str(item) for item in data[plotType].unique()], key=str.lower) 
      #orderArr.reverse()  
   print(plotType)
   numViolins = data[plotType].nunique()
   sp = False
   palette2 = sns.color_palette(colors, numViolins)
   #palette2.reverse()
   
   data["all"] = ""
      
   #print(data[plotType].unique())
   nonmissing = data.groupby([category,plotType]).count()
   print(nonmissing)

   if len(variable) > 1:
      for i, t in enumerate(variable):
         if category == "all":
            sns.violinplot(y=t, x=plotType, hue=plotType, hue_order=orderArr, data=data, order=orderArr, ax=axes[i], split=sp, palette=palette2, bw_method=0.2, cut=0, alpha=1, saturation=1, legend=False)
         else: 
            sns.violinplot(y=t, x=category, hue=plotType, hue_order=orderArr, data=data, order=orderArr, ax=axes[i], split=sp, palette=palette2, bw_method=0.2, cut=0, alpha=1, saturation=1)
         axes[i].tick_params(top=False, bottom=False)
         xTickLabels = []
         
         for tick, label in enumerate(axes[i].get_xticklabels()):
            xTickLabels.append(label.get_text().replace(",","\n"))
            if len(axes[i].get_legend_handles_labels()[1]) < 4:
               x_offset = ((-2.0/30.0)*(len(axes[i].get_legend_handles_labels()[1]))**2)+(0.4*len(axes[i].get_legend_handles_labels()[1]))-(1.0/3.0)
               for subtick, sublabel in enumerate(axes[i].get_legend_handles_labels()[1]):
                  if (len(axes[i].get_legend_handles_labels()[1]) % 2) == 0:
                     xval = (2.0*x_offset*subtick)-x_offset
                  else:
                     xval = (x_offset*subtick)-x_offset

                  axes[i].text(tick+xval, axes[i].get_ylim()[0], str(nonmissing[t].loc[(label.get_text(), orderArr[subtick])]),
                               horizontalalignment='center', verticalalignment = 'bottom', fontproperties=fp, fontsize=12)
            else: print("Number of variables in hue probably not supported for labeling sample size.")
         
         axes[i].set_ylabel(re.sub("(^|\s)(\S)", lambda m: m.group(1) + m.group(2).upper(), t) + units[unitvars[t]], labelpad=20, fontproperties=fp, fontsize=22)
         if category == "all":
            axes[i].set_xlabel("")
         else:
            axes[i].set_xlabel(re.sub("(^|\s)(\S)", lambda m: m.group(1) + m.group(2).upper(), category.replace("_", " ")), labelpad=20, fontproperties=fp, fontsize=22)
         axes[i].set_xticklabels(xTickLabels, fontsize=18, fontproperties=fp)
         name += '_' + t.replace('/',"(div)")
      # Customize grid
      axes.grid(True, which='major', axis='y', linestyle='--', color='#595959', linewidth=0.5)
      axes.set_axisbelow(True)  # ensures grid lines are behind the plot

      for line in axes.yaxis.get_gridlines():
         line.set_linestyle((0, (10, 20)))  # 10 pt dash, 20 pt space
      if category != "all":
         name += '_' + category
      if ostd != 0:
         name += "_std=" + str(ostd)
      
      if ',' in figType:
         names = [name + '.' + x for x in figType.split(',')]
      else:
         names = [name + '.' + figType]
      
      if len(variable) > 4 and len(variable)%2 != 0:
         fig.delaxes(axes[len(variable)])
         if len(variable)%2 == 1:
            fig.delaxes(axes[len(variable)+1])
             
      if len(variable) > 1:
         plt.legend(title=plotType.capitalize(), loc='best')
      
      if outputDir != '':
         for n in names:
            plt.savefig(n, bbox_inches='tight', pad_inches=0.2, dpi=700, transparent=True)
      else:
         plt.show()
   else:
      print("Plotting:")
      for var in tqdm(vars):
         namepre = name
         
         fig, axes = plt.subplots(numRow,numCol,figsize=(2000/setdpi, 1000/setdpi),dpi=setdpi)
         fig.subplots_adjust(top=0.977,
                             bottom=0.14,
                             left=0.15,
                             right=0.85,
                             hspace=0.192,
                             wspace=0.113)
         if category == "all":
            sns.violinplot(y=var, x=plotType, hue=plotType, hue_order=orderArr, data=data, order=orderArr, ax=axes, split=sp, palette=palette2, bw_method=0.2, cut=0, alpha=1, saturation=1, legend=False)
         else:
            sns.violinplot(y=var, x=category, hue=plotType, hue_order=orderArr, data=data, ax=axes, split=sp, palette=palette2, bw_method=0.2, cut=0, alpha=1, saturation=1)
         axes.tick_params(top=False, bottom=False)
         xTickLabels = []
   
         for tick, label in enumerate(axes.get_xticklabels()):
            xTickLabels.append("\n".join(label.get_text().replace(",","\n").rsplit(" ", 1)))

            if category == "all":
               print(orderArr[tick])
               axes.text(tick, axes.get_ylim()[0], str(nonmissing[var].loc[("", orderArr[tick])]),
                         horizontalalignment='center', verticalalignment = 'bottom', fontsize=12, fontproperties=fp)
            else:
               # Multi-category case with hue
               for subtick, hue_val in enumerate(orderArr):
                   try:
                       key = (label.get_text(), hue_val)
                       count_val = nonmissing[var].loc[key]

                       # Center the sub-violin offsets around the tick position
                       n = len(orderArr)
                       spacing = 0.8  # Total width of the cluster (adjust for spacing)
                       step = spacing / max(n - 1, 1)
                       center_offset = (step * (n - 1)) / 2
                       xval = tick + (subtick * step) - center_offset

                       axes.text(
                           xval, axes.get_ylim()[0],
                           str(count_val),
                           horizontalalignment='center',
                           verticalalignment='bottom',
                           fontsize=12, fontproperties=fp
                       )
                   except KeyError:
                       pass  # Skip missing combinations
         
         axes.set_ylabel(re.sub("(^|\s)(\S)", lambda m: m.group(1) + m.group(2).upper(), var) + units[unitvars[var]], labelpad=20, fontproperties=fp, fontsize=22)
         axes.set_xlabel(re.sub("(^|\s)(\S)", lambda m: m.group(1) + m.group(2).upper(), plotType.replace("_", " ")), labelpad=20, fontproperties=fp, fontsize=22)
         axes.set_xticks(range(len(xTickLabels)))
         axes.set_xticklabels(xTickLabels, fontproperties=fp, fontsize=18)

         # Customize grid
         axes.grid(True, which='major', axis='y', linestyle='--', color='#595959', linewidth=0.5)
         axes.set_axisbelow(True)  # ensures grid lines are behind the plot

         for label in axes.get_yticklabels():
            label.set_fontproperties(fp)
            label.set_fontsize(22)  # Optional, if you also want to control size
         
         axes.tick_params(axis='y', which='major', labelsize=20)
         for line in axes.yaxis.get_gridlines():
            line.set_linestyle((0, (10, 20)))  # 10 pt dash, 20 pt space
         for violin in axes.collections:
            violin.set_edgecolor('#595959')
            violin.set_linewidth(0.5)       
         
         namepre += '_' + re.sub(r'(\$|\_\{|\{|\}|\\)', '', var).replace('/',"(div)").replace(' ', '_') + '_' + plotType
   
         if category != "all":
            namepre += '_' + category
         if ostd != 0:
            namepre += "_std=" + str(ostd)
   
         if ',' in figType:
            names = [namepre + '.' + x for x in figType.split(',')]
         else:
            names = [namepre + '.' + figType]

         if category != "all":
            plt.legend(title=plotType.capitalize(), loc='best')
         for n in names:
            plt.savefig(n, bbox_inches='tight', pad_inches=0.2, dpi=700, transparent=True)
         plt.close()
   
   #hist = data.hist(column='AzShear_max', by = 'tornado')
   
   #cdf = pd.DataFrame({'tor': data.groupby('tornado').get_group(1).AzShear_max,'non-tor': data.groupby('tornado').get_group(0).AzShear_max}).plot.hist(stacked=True,normed=True,cumulative=True)
            
   #data.hist(column='AzShear_max', by = 'tornado', density = True, cumulative = True, stacked = True)
   #print(type(data[data['tornado']==1]))
   #dat = data[data['tornado']==1]
   
   #pd.DataFrame.hist(data = data[data['tornado']==1], column='AzShear_max')
   
   
   #plt.show()
   
   #pd.DataFrame.hist(data = data[data['tornado']==0], column='AzShear_max')
   
   #plt.show()
   
   
   #print("STD tor=1: {}".format(np.std(data[data['tornado']==1])))
   #print("STD tor=0: {}".format(np.std(data[data['tornado']==0])))
   
   
   #ax = sns.distplot(data[data['tornado']==0])
   
   # Do statistical analysis
   if stats:        
      # Perform analysis for each variable separately
      for var in variable:
         # Are we interested in differences across season or region?
         if category != "all":
            # Do test for differences in different types for each subgroup
            subgroup = data.groupby([category])
               
            for key in subgroup.groups.keys():
               # Group for current key
               keygroup = subgroup.get_group(key)
               # Group by type for current key
               typegroup = keygroup.groupby([plotType])
                              
               arglist = []
               for eventtype in typegroup.groups.keys():
                  grouparg = list((typegroup.get_group(eventtype)[var].values)[~np.isnan(typegroup.get_group(eventtype)[var].values)])
                  if len(grouparg) >= 5:
                     arglist.append(grouparg)
               print("Starting stats calculations:")
               # If we have more than 2 types, do ANOVA and KW H-test, if not, do KS test
               if len(arglist) > 2:
                  avalue, apvalue = f_oneway(*arglist)
                  kvalue, kpvalue = kruskal(*arglist)
                  
                  print("ANOVA test results comparing {}s for variable {} in {}:\n Value={} \tP-value={}".format(plotType,var,key,avalue,apvalue))
                  print("KW H-test results comparing {}s for variable {} in {}:\n Value={} \tP-value={}".format(plotType,var,key,kvalue,kpvalue))
      
               elif len(arglist) == 2:
                  ppvalue = permutation_test(*arglist,
                                             statistic=lambda a, b: np.abs(np.median(a) - np.median(b)),
                                             permutation_type='independent',
                                             alternative='two-sided',
                                             n_resamples=10000,   # Try 10000 for better accuracy
                                             random_state=0)
                  value, pvalue = ks_2samp(*arglist)
                  tvalue, tpvalue = ttest_ind(*arglist)
                  print("Permutation test results comparing {} to other severe types grouped together for variable {} in {}:\n P-value={}".format(plotType,var,key,ppvalue))
                  print("KS-test results comparing {} to other severe types grouped together for variable {} in {}:\n Value={} \tP-value={}".format(plotType,var,key,value,pvalue))
                  print("T-test results comparing {} to other severe types grouped together for variable {} in {}:\n Value={} \tP-value={}".format(plotType,var,key,tvalue,tpvalue))
                           
            # Do test for differences for the same type across subgroups
            typegroup = data.groupby([plotType])
            
            # Do stats for each type
            for key in typegroup.groups.keys():
               keygroup = typegroup.get_group(key)
               subgroup = keygroup.groupby([category])
            
               arglistForSecondTest = []
               for group in subgroup.groups.keys():
                  grouparg = list((subgroup.get_group(group)[var].values)[~np.isnan(subgroup.get_group(group)[var].values)])
                  if len(grouparg) >= 5:
                     arglistForSecondTest.append(grouparg)
               print("Starting stats calculations for {}:".format(key))
               #print(arglistForSecondTest)
               # If we have more than 2 types, do ANOVA and KW H-test, if not, do KS test
               if len(arglistForSecondTest) > 2:                  
                  avalue, apvalue = f_oneway(*arglistForSecondTest)
                  kvalue, kpvalue = kruskal(*arglistForSecondTest)
                  
                  print("ANOVA test results for {} for variable {} in {}:\n Value={} \tP-value={}".format(plotType,var,key,avalue,apvalue))
                  print("KW H-test results for {} for variable {} in {}:\n Value={} \tP-value={}".format(plotType,var,key,kvalue,kpvalue))
      
               elif len(arglistForSecondTest) == 2:
                  value, pvalue = ks_2samp(*arglistForSecondTest)
                  value, pvalue = ttest_ind(*arglistForSecondTest)
                  print("KS-test results for {} for variable {} in {}:\n Value={} \tP-value={}".format(plotType,var,key,value,pvalue))
                  print("T-test results for {} for variable {} in {}:\n Value={} \tP-value={}".format(plotType,var,key,tvalue,tpvalue))
         
         # Analyze differences between categories in the plotType column
         else:
            # Separate data into types depending on which column has been set
            typeGroup = data.groupby([plotType])

            # Loop through and save values for each type for the current variable
            argList = []
            groupNames = []
            for key in typeGroup.groups.keys():
                groupValues = typeGroup.get_group(key)[var].values
                cleanValues = groupValues[~np.isnan(groupValues)]
                if len(cleanValues) >= 5:
                    argList.append(cleanValues)
                    groupNames.append(key)

            print("Starting stats calculations new:")
            if len(argList) > 2:
                # More than 2 groups: run ANOVA and Kruskal-Wallis
                aValue, aPValue = f_oneway(*argList)
                kValue, kPValue = kruskal(*argList)

                print(f"ANOVA test results for {plotType} for variable {var}:\n Value={aValue} \tP-value={aPValue}")
                print(f"KW H-test results for {plotType} for variable {var}:\n Value={kValue} \tP-value={kPValue}")

                # Pairwise permutation tests between all groups
                print("\nPairwise permutation tests for median differences:")
                for (i, j) in combinations(range(len(argList)), 2):
                    pPValue = permutation_test(
                        (argList[i], argList[j]),
                        statistic=lambda a, b: np.abs(np.median(a) - np.median(b)),
                        permutation_type='independent',
                        alternative='two-sided',
                        n_resamples=2000,
                        random_state=0
                    ).pvalue
                    print(f"{groupNames[i]} vs {groupNames[j]}: p-value = {pPValue}")

            elif len(argList) == 2:
                # Exactly 2 groups: run permutation test, KS test, and T-test

                pPValue = permutation_test(
                    (argList[0], argList[1]),
                    statistic=lambda a, b: np.abs(np.median(a) - np.median(b)),
                    permutation_type='independent',
                    alternative='two-sided',
                    n_resamples=2000,
                    random_state=0
                ).pvalue

                value, pValue = ks_2samp(argList[0], argList[1])
                tValue, tPValue = ttest_ind(argList[0], argList[1], equal_var=False)  # Welch's t-test

                print(f"Two-sided permutation test for median results for {plotType} for variable {var}:\n P-value={pPValue}")
                print(f"KS-test results for {plotType} for variable {var}:\n Value={value} \tP-value={pValue}")
                print(f"T-test results for {plotType} for variable {var}:\n Value={tValue} \tP-value={tPValue}")

            else:
                print("Not enough groups with >=5 samples for statistical testing.")
   return 0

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
      print("Input file {} does not exist. Exiting.".format(args.inFile[0]))
      exit()
       
   main(args.inFile[0], args.variable, outputDir = args.o, figType = args.f, plotType = args.p, category = args.c, ostd = args.os, stats = args.st, subset = args.s, plotNans = args.n)#, ks = args.k, anova = args.a)