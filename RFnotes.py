#! /anaconda3/bin/python
# -*- coding: utf-8 -*-

import sys, argparse
import pandas as pd
from os import path
from sys import argv
from tqdm import tqdm
from lxml import etree

#############################################################################
#
# Reads in .tree files from specified folder and makes an XML containing all the files
#
# Example command: python createTreeXML.py /Users/theasandmael/trees /Users/theasandmael/trees
#
# Author:  Thea Sandmael - 20190826
#
#############################################################################


def main(pickleFile, outdir, fileType = "csv"):

   # Read in pickle and store as a dataframe
   try:
      rf = pd.read_pickle(pickleFile)
   except OSError as err:
      print("***ERROR READING PICKLE FILE***: {}\n{}\nEXITING......".format(pickleFile,err))
      exit()  
   
   #lookupTable = ["AzShear_mean_positive","AzShear_min","DivShear_mean_positive","DivShear_min",\
   #               "PhiDP_AzGradient_mean_positive","PhiDP_AzGradient_mean_negative","PhiDP_Gradient_min",\
   #               "PhiDP_MedianFiltered_mean","PhiDP_MedianFiltered_max","RhoHV_AzGradient_mean_positive",\
   #               "RhoHV_Gradient_min","RhoHV_MedianFiltered_max","SpectrumWidth_AzGradient_mean_positive",\
   #               "SpectrumWidth_AzGradient_mean_negative","SpectrumWidth_DivGradient_mean_positive",\
   #               "SpectrumWidth_DivGradient_mean_negative","SpectrumWidth_Gradient_min",\
   #               "SpectrumWidth_MedianFiltered_mean","SpectrumWidth_MedianFiltered_min","Velocity_Gradient_min",\
   #               "Velocity_MedianFiltered_absmean","Zdr_AzGradient_mean_positive","Zdr_Gradient_min",\
   #               "Zdr_MedianFiltered_mean","Zdr_MedianFiltered_max","Zdr_MedianFiltered_min","rngint"]
   
   lookupTable = ["RangeInterval","AzShear_max","AzShear_min","AzShear_25th_percentile",
                  "AzShear_median","DivShear_max","DivShear_min","DivShear_median",
                  "DivShear_75th_percentile","PhiDP_AzGradient_median",
                  "PhiDP_DivGradient_min","PhiDP_DivGradient_25th_percentile",
                  "PhiDP_DivGradient_median","PhiDP_DivGradient_75th_percentile",
                  "PhiDP_Gradient_max","PhiDP_Gradient_min","PhiDP_Gradient_median",
                  "PhiDP_MedianFiltered_max","PhiDP_MedianFiltered_min",
                  "Reflectivity_AzGradient_max","Reflectivity_AzGradient_min",
                  "Reflectivity_AzGradient_median","Reflectivity_DivGradient_min",
                  "Reflectivity_DivGradient_median","Reflectivity_Gradient_max",
                  "Reflectivity_Gradient_min","Reflectivity_MedianFiltered_max",
                  "Reflectivity_MedianFiltered_min","RhoHV_AzGradient_25th_percentile",
                  "RhoHV_AzGradient_median","RhoHV_AzGradient_75th_percentile",
                  "RhoHV_DivGradient_median","RhoHV_Gradient_max","RhoHV_Gradient_min",
                  "RhoHV_MedianFiltered_max","RhoHV_MedianFiltered_min",
                  "RhoHV_MedianFiltered_median","SpectrumWidth_AzGradient_min",
                  "SpectrumWidth_AzGradient_25th_percentile",
                  "SpectrumWidth_AzGradient_median",
                  "SpectrumWidth_AzGradient_75th_percentile",
                  "SpectrumWidth_DivGradient_min",
                  "SpectrumWidth_DivGradient_25th_percentile",
                  "SpectrumWidth_DivGradient_median",
                  "SpectrumWidth_DivGradient_75th_percentile",
                  "SpectrumWidth_Gradient_min","SpectrumWidth_MedianFiltered_max",
                  "SpectrumWidth_MedianFiltered_min","Velocity_Gradient_min",
                  "Velocity_Gradient_25th_percentile","Velocity_MedianFiltered_max",
                  "Velocity_MedianFiltered_min","Velocity_MedianFiltered_median",
                  "Zdr_AzGradient_median","Zdr_DivGradient_min",
                  "Zdr_DivGradient_25th_percentile","Zdr_DivGradient_median",
                  "Zdr_DivGradient_75th_percentile","Zdr_Gradient_min",
                  "Zdr_MedianFiltered_max","Zdr_MedianFiltered_min",
                  "Zdr_MedianFiltered_median"]
   
   
   if fileType == "xml":
      table = etree.Element("table")
      product = etree.SubElement(table, "product")
      product.set("name", "ProbabilityTornado")
      data = etree.SubElement(table, "data")
         
      for tree in tqdm(range(rf.n_estimators)):
         for node in range(rf[tree].tree_.node_count):
            prob = rf[tree].tree_.value[node][0][1]/rf[tree].tree_.weighted_n_node_samples[node]
   
            item = etree.SubElement(data, "item")
            item.set("tableNumber", "{}".format(tree))
            item.set("node",        "{}".format(node))
            if rf[tree].tree_.feature[node] == -2: 
               item.set("featureName", "leaf")
            else:
               item.set("featureName", "{}".format(lookupTable[rf[tree].tree_.feature[node]]))
            item.set("leftChild",   "{}".format(rf[tree].tree_.children_left[node]))
            item.set("rightChild",  "{}".format(rf[tree].tree_.children_right[node]))
            item.set("threshold",   "{}".format(rf[tree].tree_.threshold[node]))
            item.set("probability", "{}".format(prob))
      
      et = etree.ElementTree(table)
      et.write("{}.csv".format(pickleFile[:-4]), pretty_print=True, xml_declaration=True)
   
   elif fileType == "csv":
      probs   = [rf[tree].tree_.value[node][0][1]/rf[tree].tree_.weighted_n_node_samples[node] for tree in range(rf.n_estimators) for node in range(rf[tree].tree_.node_count)]
      treeNum = [tree for tree in range(rf.n_estimators) for node in range(rf[tree].tree_.node_count)]
      nodeNum = [node for tree in range(rf.n_estimators) for node in range(rf[tree].tree_.node_count)]
      feature = ["leaf" if rf[tree].tree_.feature[node] == -2 else lookupTable[rf[tree].tree_.feature[node]] for tree in range(rf.n_estimators) for node in range(rf[tree].tree_.node_count)]
      left    = [rf[tree].tree_.children_left[node] for tree in range(rf.n_estimators) for node in range(rf[tree].tree_.node_count)]
      right   = [rf[tree].tree_.children_right[node] for tree in range(rf.n_estimators) for node in range(rf[tree].tree_.node_count)]
      thresh  = [rf[tree].tree_.threshold[node] for tree in range(rf.n_estimators) for node in range(rf[tree].tree_.node_count)]
      
      df = pd.DataFrame({'tableNumber':treeNum, 'node':nodeNum, 'featureName':feature, 'leftChild':left, 'rightChild':right, 'threshold':thresh, 'probability':probs})
      df.to_csv(path_or_buf = str('{}.csv'.format(pickleFile[:-4])), index=False)
   
   return 0

files = glob.glob("TORP_models/*/*.pkl")

for x in files:
   print(x)
   addf(x)
   files.remove(x)
   
   files = glob.glob("/data/thea.sandmael/data/HWT_radar/HWT_RCA_2024/*/*/K*/netcdf/torp/TORPcsvAWIPS/QC")
   
   system("cp -r {}/* {}2/.".format(x,x))
def addf(rfFile):
   rf = pd.read_pickle(rfFile)
   rf.feature_names_ = predictors
   pickle.dump(rf, open(rfFile, "wb"))
   return 0
for x in files:
   print("python telework_code/python/addRFprobabilities.py {}2 /home/thea.sandmael/TORP_models/25/0-25preTor_recall_TORPrandomForest.pkl {}2 -n Probability_25".format(x,x))
   system("python telework_code/python/addRFprobabilities.py {}2 /home/thea.sandmael/TORP_models/25/0-25preTor_recall_TORPrandomForest.pkl {}2 -n Probability_25".format(x,x))


if __name__ == "__main__":    
   parser = argparse.ArgumentParser(description='Reads in random forest pickle file, and makes an XML or CSV file.')
   parser.add_argument('-f', metavar='fileType', type=str, nargs='?', default="csv", help='Specify output file type.')
   parser.add_argument('pickleFile', type=str, nargs=1, help='Path to random forest pickle file')
   parser.add_argument('outputDir',  type=str, nargs=1, help='Output directory where the output file will be saved')
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.pickleFile[0]):
      print("***INPUT FILE DOES NOT EXIST*** Exiting.....")
      exit()
      
   if not path.exists(args.outputDir[0]):
      print("***OUTPUT DIRECTORY DOES NOT EXIST***")
      system("mkdir {}".format(args.outputDir[0]))
      

   main(args.pickleFile[0], args.outputDir[0], fileType = args.f)

   import argparse, os, sys
import pandas as pd
import pickle
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import GridSearchCV
from sklearn.model_selection import cross_val_score
from sklearn.metrics import roc_auc_score

#############################################################################
#
# Creates random forest pickle file for the TORP 
#
# Example command: python createRF.py /Users/thea.sandmael/Downloads/20200211_ExtractedVariables/2011-2016_Storm_Reports_Dual-pol_Only_Expanded_radar_RF_10000_nocor_nmiss_imputed.csv /Users/thea.sandmael/Downloads/20200211_ExtractedVariables/2017-2018_Storm_Reports_Dual-pol_Only_Expanded_radar_RF_10000_nocor_nmiss_imputed.csv /Users/thea.sandmael
#
# Author:  Thea Sandmael - 20200214
#
#############################################################################


def main(inputData, outputDir,
         predictCol = 'tornado',
         predictRangeStart = 18,
         predictRangeEnd = -15,
         outputFile = ''):
   
   if outputFile == '':
      outputFile = 'TORPrandomForest'

   # Open a logfile and store the script output
   #logfile = open(str('rf_log.txt'),'w')
   #sys.stdout = logfile

   print('This is the output file name: {}'.format(outputFile), flush=True)
   
   # Read in CSV and store as a dataframe
   try:
      dfi = pd.read_csv(inputData, encoding='utf8')
   except OSError as err:
      print('Error reading CSV file: {}\n{}\nExiting.'.format(inFile, err), flush=True)
      exit() 

   dftrain = dfi[dfi["year"] < 2017]
   dftest = dfi[dfi["year"] >= 2017]


   param_grid = [{'max_depth': [10,30,50], 'min_samples_leaf': [2,4,6]}]
   
   grid_search = GridSearchCV(RandomForestClassifier(bootstrap=True,
                                    class_weight='balanced_subsample',
                                    criterion='entropy',
                                    max_features=None,
                                    max_leaf_nodes=None,
                                    min_impurity_decrease=0.0,
                                    min_impurity_split=None,
                                    min_samples_split=5,
                                    min_weight_fraction_leaf=0.0,
                                    n_jobs=12,
                                    oob_score=False,
                                    random_state=None,
                                    verbose=1,
                                    n_estimators=500,
                                    warm_start=False), param_grid, scoring=['roc_auc', 'accuracy', 'balanced_accuracy'])
   
   grid_search.fit(dftrain[predictors], dftrain[predictCol])
   
   rf = RandomForestClassifier(max_leaf_nodes=None,
                               min_impurity_decrease=0.0,
                               min_impurity_split=None,
                               min_weight_fraction_leaf=0.0,
                               n_jobs=12,
                               oob_score=False,
                               random_state=None,
                               verbose=1,
                               warm_start=False)
   
   
   random_grid={'bootstrap': [True, False],
                'max_depth': [10, 20, 30, 50, 70, 90, 100, None],
                'max_features': [None, 'sqrt'],
                'min_samples_leaf': [1, 2, 4],
                'min_samples_split': [2, 5, 10],
                'n_estimators': [200, 400, 600, 800, 1000, 1200, 1400, 1600, 1800, 2000],
                'class_weight': ['balanced', 'balanced_subsample'],
                'criterion': ['gini', 'entropy']
                }
   
   rf_random = RandomizedSearchCV(estimator = rf, param_distributions = random_grid, n_iter = 100, cv = 5, verbose=2, random_state=42, n_jobs = 12, scoring='roc_auc')
   
   print("RFC:")
   
   print(grid_search.best_params_)
   {'n_estimators': 800, 'min_samples_split': 10, 'min_samples_leaf': 4, 'max_features': 'sqrt', 'max_depth': 10, 'criterion': 'entropy', 'class_weight': 'balanced_subsample', 'bootstrap': False}
   
   best_n = grid_search.best_estimator_
   
   print(best_n)
   
   
   grid_search = GridSearchCV(GradientBoostingRegressor(verbose = 1), param_grid, scoring='neg_mean_absolute_error')
   #
   grid_search.fit(dftrain[dftrain.columns[predictRangeStart:predictRangeEnd]], dftrain[predictCol])
   #
   print("GBR:")
   #
   print(grid_search.best_params_)
   #
   best_n = grid_search.best_estimator_
   #
   print(best_n)
   #
   #
      
   # Close logfile
   #logfile.close()
   
   exit()

   torpRFC = GradientBoostingClassifier(n_estimators = 250,
                                    max_depth = 6,
                                    min_samples_split = 2,
                                    max_features="sqrt",
                                    verbose = 1)
   
   dfi["ef"] = [x if y == -99900 or y == -99 or np.isnan(y) else y for x, y in zip(dfi["magnitude"], dfi["DATmaxRating"])]
   dfnou = dfi[dfi["ef"] != "U"]
   dfnou["efabove2"] = [1 if x > 3 else 0 for x in dfnou["ef"]]
   dfnou["efabove3"] = [1 if x > 3 else 0 for x in dfnou["ef"]]
   dfnou["efabove2"] = [1 if x > 2 else 0 for x in dfnou["ef"]]
   torpRFC = RandomForestClassifier(bootstrap=False,
                                    class_weight='balanced_subsample',
                                    criterion='log_loss',
                                    max_depth=80,
                                    max_features='sqrt',
                                    max_leaf_nodes=None,
                                    min_impurity_decrease=0.0,
                                    min_impurity_split=None,
                                    min_samples_leaf=4,
                                    min_samples_split=10,
                                    min_weight_fraction_leaf=0.0,
                                    n_estimators=1800,
                                    n_jobs=12,
                                    oob_score=False,
                                    random_state=None,
                                    verbose=1,
                                    warm_start=False)
   
   torpRFC.fit(train[predictors], train[predictCol])
   
   predictions = torpRFC.predict(test[predictors])
   probs = torpRFC.predict_proba(test[predictors])[:,1]

   #scores = cross_val_score(torpRFC, dftest[dftest.columns[predictRangeStart:predictRangeEnd]], dftest[predictCol], cv=5)

   #print(scores.mean())

   print(probs[:50], flush=True)

   roc_value = roc_auc_score(test[predictCol], probs)

   print("ROC AUC = {}".format(roc_value), flush=True)

   confusion = confusion_matrix(test[predictCol], predictions)
  
   print(confusion, flush=True)
  
   tn, fp, fn, tp = confusion.ravel()
   
   print(tn, flush=True)
   print(fp, flush=True)
   print(fn, flush=True)
   print(tp, flush=True)
  
   print("POD      = {}".format(tp/(tp+fn)), flush=True)
   print("FAR      = {}".format(fp/(tp+fp)), flush=True)
   print("POFD     = {}".format(fp/(fp+tn)), flush=True)
   print("CSI      = {}".format(tp/(tp+fn+fp)), flush=True)
   print("Bias     = {}".format((tp+fp)/(tp+fn)), flush=True)
   print("Accuracy = {}".format((tp+tn)/(tp+fp+fn+tn)), flush=True)
   print("GSS      = {}".format(((tp * tn)-(fp * fn))/(((fp + fn) * (tp + fp + fn + tn))+((tp * tn) - (fp * fn)))), flush=True)
   print("HSS      = {}".format(2*((tp*tn)-(fp*fn))/(((tp+fn)*(fn+tn))+((tp+fp)*(fp+tn)))), flush=True)
   print("PSS      = {}".format(((tp*tn)-(fp*fn))/((tp+fn)*(fp+tn))), flush=True)


   for pred in preds:                                                    
      predictors=predictors.drop(pred)
      torpRFC.fit(dftrain[predictors], dftrain[predictCol]) 
      predictions = torpRFC.predict(dftest[predictors])     
      probs = torpRFC.predict_proba(dftest[predictors])[:,1]
      confusion = confusion_matrix(dftest[predictCol], predictions)
      tn, fp, fn, tp = confusion.ravel()
      
      POD      = ((tp/(tp+fn)))
      FAR      = ((fp/(tp+fp)))
      POFD     = ((fp/(fp+tn)))
      CSI      = ((tp/(tp+fn+fp)))
      Bias     = (((tp+fp)/(tp+fn)))
      Accuracy = (((tp+tn)/(tp+fp+fn+tn)))
      GSS      = ((((tp * tn)-(fp * fn))/(((fp + fn) * (tp + fp + fn + tn))+((tp * tn) - (fp * fn)))))
      HSS      = ((2*((tp*tn)-(fp*fn))/(((tp+fn)*(fn+tn))+((tp+fp)*(fp+tn)))))
      PSS      = ((((tp*tn)-(fp*fn))/((tp+fn)*(fp+tn))))
      
      PODs     .append(POD     )
      FARs     .append(FAR     )
      POFDs    .append(POFD    )
      CSIs     .append(CSI     )
      Biass    .append(Bias    )
      Accuracys.append(Accuracy)
      GSSs     .append(GSS     )
      HSSs     .append(HSS     )
      PSSs     .append(PSS     )
      numPreds .append(len(predictors))


   #POD      -  origPOD    
   #FAR      -  origFAR    
   #POFD     -  origPOFD   
   #CSI      -  origCSI    
   #Bias     -  origBias   
   #Accuracy -  origAccuracy
   #GSS      -  origGSS    
   #HSS      -  origHSS    
   #PSS      -  origPSS   
   
   #PODs     = [origPOD     ]
   #FARs     = [origFAR     ]
   #POFDs    = [origPOFD    ]
   #CSIs     = [origCSI     ]
   #Biass    = [origBias    ]
   #Accuracys= [origAccuracy]
   #GSSs     = [origGSS     ]
   #HSSs     = [origHSS     ]
   #PSSs     = [origPSS     ]


   importance_scores = torpRFC.feature_importances_
   rankings = np.argsort((-importance_scores))
   
   for r in rankings:
      print(predictors[r], importance_scores[r])
   
   torpRFC.feature_names_ = list(dftrain.columns[predictRangeStart:predictRangeEnd])
   
   pickle.dump(torpRFC, open('{}/{}_{}.pkl'.format(outputDir, outputFile,
                                                   inputData[inputData.rfind('/')+1:inputData.rfind('.')]), "wb"))

   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='Creates random forest for the TORP.')
   parser.add_argument('-c', metavar='predictCol',        type=str,  nargs='?', default='tornado', help='Column name of the variable to predict.')
   parser.add_argument('-s', metavar='predictRangeStart', type=int,  nargs='?', default=18,        help='Start index of the predictor range.')
   parser.add_argument('-e', metavar='predictRangeEnd',   type=int,  nargs='?', default=-15,        help='End index of the predictor range.')
   parser.add_argument('-o', metavar='outputFile',        type=str,  nargs='?', default='',        help='Output file name (default: [inFile]_imputed.csv)')    
   parser.add_argument('inputData',    type=str, nargs=1, help='Storm report csv with training data.')
   parser.add_argument('outputDir',    type=str, nargs=1, help='Output directory where the output file will be saved')
   args = parser.parse_args(sys.argv[1:])
   
   # Check if required input paths are valid
   if not os.path.exists(args.inputData[0]):
      print("***trainingFile DOES NOT EXISTS*** Exiting.....")
      exit()    # Check if required input paths are valid

   if not os.path.exists(args.outputDir[0]):
      print("***OUTPUT DIRECTORY DOES NOT EXISTS*** Exiting.....")
      exit()
      
   main(args.inputData[0], args.outputDir[0], predictCol = args.c, predictRangeStart = args.s, predictRangeEnd = args.e, outputFile = args.o)