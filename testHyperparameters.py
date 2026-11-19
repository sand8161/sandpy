import argparse, os, sys
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.model_selection import GridSearchCV

#############################################################################
#
# Creates random forest pickle file for the NTDA 
#
# Example command: python createRF.py /Users/thea.sandmael/Downloads/20200211_ExtractedVariables/2011-2016_Storm_Reports_Dual-pol_Only_Expanded_radar_RF_10000_nocor_nmiss_imputed.csv /Users/thea.sandmael/Downloads/20200211_ExtractedVariables/2017-2018_Storm_Reports_Dual-pol_Only_Expanded_radar_RF_10000_nocor_nmiss_imputed.csv /Users/thea.sandmael
#
# Author:  Thea Sandmael - 20200214
#
#############################################################################


def main(inputData, predictCol = 'Tornado', predictRangeStart = 18, predictRangeEnd = -15):   
   # Read in CSV and store as a dataframe
   try:
      dfi = pd.read_csv(inputData, encoding='ISO-8859-1')
   except OSError as err:
      print('Error reading CSV file: {}\n{}\nExiting.'.format(inFile, err), flush=True)
      exit() 

   dftrain = dfi[dfi["Year"] < 2017]
   dftest = dfi[dfi["Year"] >= 2017]

   param_grid = [{'min_samples_leaf': [3, 5, 10],
                  'max_depth': [60, 70, None]}]
   
   print("param_grid:", flush=True)
   
   print(param_grid, flush=True)
   
   grid_search = GridSearchCV(RandomForestClassifier(bootstrap=True,
                                    class_weight='balanced_subsample',
                                    criterion='entropy',
                                    n_estimators=600,
                                    min_samples_leaf = 1,
                                    max_features=None,
                                    max_leaf_nodes=None,
                                    min_impurity_decrease=0.0,
                                    min_impurity_split=None,
                                    min_samples_split=5,
                                    min_weight_fraction_leaf=0.0,
                                    n_jobs=8,
                                    oob_score=False,
                                    random_state=None,
                                    verbose=1,
                                    warm_start=False), param_grid, scoring='neg_mean_absolute_error')
   
   grid_search.fit(dftrain[dftrain.columns[predictRangeStart:predictRangeEnd]], dftrain[predictCol])
   
   print("RFC:", flush=True)
   
   print(grid_search.best_params_, flush=True)
   
   #best_n = grid_search.best_estimator_
   
   #print(best_n)
   
   
   #grid_search = GridSearchCV(GradientBoostingRegressor(verbose = 1), param_grid, scoring='neg_mean_absolute_error')
   #grid_search.fit(dftrain[dftrain.columns[predictRangeStart:predictRangeEnd]], dftrain[predictCol])
   #print("GBR:", flush=True)
   #print(grid_search.best_params_, flush=True)
      
   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='Tests hyperparameters.')
   parser.add_argument('-c', metavar='predictCol',        type=str,  nargs='?', default='Tornado', help='Column name of the variable to predict.')
   parser.add_argument('-s', metavar='predictRangeStart', type=int,  nargs='?', default=18,        help='Start index of the predictor range.')
   parser.add_argument('-e', metavar='predictRangeEnd',   type=int,  nargs='?', default=-15,        help='End index of the predictor range.')
   parser.add_argument('inputData', type=str, nargs=1, help='Storm report csv with training/testing data.')
   args = parser.parse_args(sys.argv[1:])
   
   # Check if required input paths are valid
   if not os.path.exists(args.inputData[0]):
      print("{} does not exist. Exiting.".format(args.inputData[0]), flush=True)
      
   main(args.inputData[0], predictCol = args.c, predictRangeStart = args.s,
        predictRangeEnd = args.e)