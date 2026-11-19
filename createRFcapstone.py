#! /anaconda3/bin/python
# -*- coding: utf-8 -*-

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
# Creates random forest pickle file for the NTDA 
#
# Example command: python createRF.py /Users/thea.sandmael/Downloads/20200211_ExtractedVariables/2011-2016_Storm_Reports_Dual-pol_Only_Expanded_radar_RF_10000_nocor_nmiss_imputed.csv /Users/thea.sandmael/Downloads/20200211_ExtractedVariables/2017-2018_Storm_Reports_Dual-pol_Only_Expanded_radar_RF_10000_nocor_nmiss_imputed.csv /Users/thea.sandmael
#
# Author:  Thea Sandmael - 20200214
#
#############################################################################


def main(inFile, outputDir, predictCol = 'magnitude', predictRangeStart = 13, predictRangeEnd = -6, outputFile = ''):
   if outputFile == '':
      outputFile = 'NTDArandomForest.pkl'

   # Open a logfile and store the script output
   #logfile = open(str('rf_log.txt'),'w')
   #sys.stdout = logfile

   print('This is the output file name: ' + outputFile)
   
   # Read in CSV and store as a dataframe
   try:
      dfcap = pd.read_csv(trainingFile, encoding='ISO-8859-1')
   except OSError as err:
      print('***ERROR READING TRAINING CSV FILE***: {}\n{}\nEXITING......'.format(inFile,err))
      exit() 
   

   dfcaptrain = dfcap[dfcap["year"] < 2017]
   dfcaptest = dfcap[dfcap["year"] >= 2017]

   #param_grid = [{'n_estimators': [490,500,510], 'max_depth': [10,15,20], 'min_samples_leaf': [2,3,4]}]
   #
   #grid_search = GridSearchCV(RandomForestClassifier(bootstrap=True,
   #                                 class_weight='balanced_subsample',
   #                                 criterion='entropy',
   #                                 max_features=None,
   #                                 max_leaf_nodes=None,
   #                                 min_impurity_decrease=0.0,
   #                                 min_impurity_split=None,
   #                                 min_samples_split=5,
   #                                 min_weight_fraction_leaf=0.0,
   #                                 n_jobs=8,
   #                                 oob_score=False,
   #                                 random_state=None,
   #                                 verbose=1,
   #                                 warm_start=False), param_grid, scoring='neg_mean_absolute_error')
   #
   #grid_search.fit(dftrain[dftrain.columns[predictRangeStart:predictRangeEnd]], dftrain[predictCol])
   #
   #print("RFC:")
   #
   #print(grid_search.best_params_)
   #
   #best_n = grid_search.best_estimator_
   #
   #print(best_n)
   
   
   #grid_search = GridSearchCV(GradientBoostingRegressor(verbose = 1), param_grid, scoring='neg_mean_absolute_error')
   ##
   #grid_search.fit(dftrain[dftrain.columns[predictRangeStart:predictRangeEnd]], dftrain[predictCol])
   ##
   #print("GBR:")
   ##
   #print(grid_search.best_params_)
   ##
   #best_n = grid_search.best_estimator_
   ##
   #print(best_n)
   ##
   ##
      
   # Close logfile
   #logfile.close()
   
   #exit()

   #ntdaRFC = GradientBoostingClassifier(n_estimators = 250,
   #                                 max_depth = 6,
   #                                 min_samples_split = 2,
   #                                 max_features="sqrt",
   #                                 verbose = 1)
   #
   
   efRFC = RandomForestClassifier(bootstrap=True,
                                  class_weight='balanced_subsample',
                                  criterion='entropy',
                                  max_depth=10,
                                  max_features=None,
                                  max_leaf_nodes=None,
                                  min_impurity_decrease=0.0,
                                  min_impurity_split=None,
                                  min_samples_leaf=3,
                                  min_samples_split=5,
                                  min_weight_fraction_leaf=0.0,
                                  n_estimators=500,
                                  n_jobs=8,
                                  oob_score=False,
                                  random_state=None,
                                  verbose=1,
                                  warm_start=False)
   
   efRFC.fit(dfcaptrain[dfcaptrain.columns[predictRangeStart:predictRangeEnd]], dfcaptrain[predictCol])
   
   predictions = efRFC.predict(dfcaptest[dfcaptest.columns[predictRangeStart:predictRangeEnd]])
   probs = efRFC.predict_proba(dfcaptest[dfcaptest.columns[predictRangeStart:predictRangeEnd]])[:,1]

   #scores = cross_val_score(ntdaRFC, dfcaptest[dfcaptest.columns[predictRangeStart:predictRangeEnd]], dfcaptest[predictCol], cv=5)

   #print(scores.mean())

   #print(probs[:50])

   confusion = confusion_matrix(dfcaptest[predictCol], predictions)
  
   print(confusion)
  
   #roc_value = roc_auc_score(dfcaptest[predictCol], probs, multi_class='ovr')
   #
   #print("ROC AUC = {}".format(roc_value))
   #
   #tn, fp, fn, tp = confusion.ravel()
   #
   #print(tn)
   #print(fp)
   #print(fn)
   #print(tp)
   #
   #print("POD      = {}".format(tp/(tp+fn)))
   #print("FAR      = {}".format(fp/(tp+fp)))
   #print("POFD     = {}".format(fp/(fp+tn)))
   #print("CSI      = {}".format(tp/(tp+fn+fp)))
   #print("Bias     = {}".format((tp+fp)/(tp+fn)))
   #print("Accuracy = {}".format((tp+tn)/(tp+fp+fn+tn)))
   #print("HSS      = {}".format(2*((tp*tn)-(fp*fn))/(((tp+fn)*(fn+tn))+((tp+fp)*(fp+tn)))))
   #print("PSS      = {}".format(((tp*tn)-(fp*fn))/((tp+fn)*(fp+tn))))
   #
   #importance_scores = ntdaRFC.feature_importances_
   #rankings = np.argsort((-importance_scores))
   #
   ##for r in rankings:
   ##   print((dfcaptest.columns[predictRangeStart:predictRangeEnd])[r], importance_scores[r])
   #
   #ntdaRFC.feature_names_ = list(dfcaptrain.columns[predictRangeStart:predictRangeEnd])
   #
   #pickle.dump(ntdaRFC, open(outputFile, "wb"))

   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='Creates random forest for the NTDA.')
   parser.add_argument('-c', metavar='predictCol',        type=str,  nargs='?', default='tornado', help='Column name of the variable to predict.')
   parser.add_argument('-s', metavar='predictRangeStart', type=int,  nargs='?', default=13,        help='Start index of the predictor range.')
   parser.add_argument('-e', metavar='predictRangeEnd',   type=int,  nargs='?', default=-6,        help='End index of the predictor range.')
   parser.add_argument('-o', metavar='outputFile',        type=str,  nargs='?', default='',        help='Output file name (default: [inFile]_imputed.csv)')    
   parser.add_argument('inFile', type=str, nargs=1, help='Storm report csv with training data.')
   parser.add_argument('outputDir',    type=str, nargs=1, help='Output directory where the output file will be saved')
   args = parser.parse_args(sys.argv[1:])
   
   # Check if required input paths are valid
   if not os.path.exists(args.inFile[0]):
      print("***inFile DOES NOT EXISTS*** Exiting.....")
      exit()    # Check if required input paths are valid

   if not os.path.exists(args.outputDir[0]):
      print("***OUTPUT DIRECTORY DOES NOT EXISTS*** Exiting.....")
      exit()
      
   main(args.inFile[0], args.outputDir[0], predictCol = args.c, predictRangeStart = args.s, predictRangeEnd = args.e, outputFile = args.o)