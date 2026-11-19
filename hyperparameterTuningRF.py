#############################################################################
#
# Creates random forest pickle file for TORP 
#
# Example command: python hyperparameterTuningRF.py dataset.csv $PWD -c 0-30preTor
#
# Author:    Thea Sandmael - 20240327
# Last Edit: Thea Sandmael - 20260211
#
#############################################################################

import argparse, os, pickle, sys
import pandas as pd
from glob import glob
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix, roc_auc_score, make_scorer, accuracy_score, precision_score, recall_score, f1_score
from sklearn.model_selection import GridSearchCV, cross_val_score, RandomizedSearchCV
from tqdm import tqdm

def main(dataset, outputDir, predictCol = 'tornado', outputFile = ''):
   if outputFile == '':
      outputFile = 'TORPrandomForest20260216.pkl'
   
   print('This is the output file name: ' + outputFile, flush=True)
   # predictors = ["RangeInterval","AzShear_max","AzShear_min","AzShear_25th_percentile",
   #               "AzShear_median","DivShear_max","DivShear_min","DivShear_median",
   #               "DivShear_75th_percentile","PhiDP_AzGradient_median",
   #               "PhiDP_DivGradient_min","PhiDP_DivGradient_25th_percentile",
   #               "PhiDP_DivGradient_median","PhiDP_DivGradient_75th_percentile",
   #               "PhiDP_Gradient_max","PhiDP_Gradient_min","PhiDP_Gradient_median",
   #               "PhiDP_MedianFiltered_max","PhiDP_MedianFiltered_min",
   #               "Reflectivity_AzGradient_max","Reflectivity_AzGradient_min",
   #               "Reflectivity_AzGradient_median","Reflectivity_DivGradient_min",
   #               "Reflectivity_DivGradient_median","Reflectivity_Gradient_max",
   #               "Reflectivity_Gradient_min","Reflectivity_MedianFiltered_max",
   #               "Reflectivity_MedianFiltered_min","RhoHV_AzGradient_25th_percentile",
   #               "RhoHV_AzGradient_median","RhoHV_AzGradient_75th_percentile",
   #               "RhoHV_DivGradient_median","RhoHV_Gradient_max","RhoHV_Gradient_min",
   #               "RhoHV_MedianFiltered_max","RhoHV_MedianFiltered_min",
   #               "RhoHV_MedianFiltered_median","SpectrumWidth_AzGradient_min",
   #               "SpectrumWidth_AzGradient_25th_percentile",
   #               "SpectrumWidth_AzGradient_median",
   #               "SpectrumWidth_AzGradient_75th_percentile",
   #               "SpectrumWidth_DivGradient_min",
   #               "SpectrumWidth_DivGradient_25th_percentile",
   #               "SpectrumWidth_DivGradient_median",
   #               "SpectrumWidth_DivGradient_75th_percentile",
   #               "SpectrumWidth_Gradient_min","SpectrumWidth_MedianFiltered_max",
   #               "SpectrumWidth_MedianFiltered_min","Velocity_Gradient_min",
   #               "Velocity_Gradient_25th_percentile","Velocity_MedianFiltered_absmax",
   #               "Velocity_MedianFiltered_absmin","Velocity_MedianFiltered_median",
   #               "Zdr_AzGradient_median","Zdr_DivGradient_min",
   #               "Zdr_DivGradient_25th_percentile","Zdr_DivGradient_median",
   #               "Zdr_DivGradient_75th_percentile","Zdr_Gradient_min",
   #               "Zdr_MedianFiltered_max","Zdr_MedianFiltered_min",
   #               "Zdr_MedianFiltered_median"]
   predictors = ["AzShear_max", "AzShear_min", "AzShear_25th_percentile", "AzShear_median", "DivShear_max",
                 "DivShear_min", "DivShear_median", "PhiDP_AzGradient_max", "PhiDP_AzGradient_min",
                 "PhiDP_AzGradient_25th_percentile", "PhiDP_AzGradient_median", "PhiDP_RanGradient_25th_percentile",
                 "PhiDP_RanGradient_median", "PhiDP_Gradient_min", "PhiDP_Gradient_25th_percentile",
                 "PhiDP_MedianFiltered_max", "PhiDP_MedianFiltered_25th_percentile", "Reflectivity_AzGradient_max",
                 "Reflectivity_AzGradient_min", "Reflectivity_AzGradient_median", "Reflectivity_RanGradient_max",
                 "Reflectivity_RanGradient_min", "Reflectivity_RanGradient_median", "Reflectivity_Gradient_max",
                 "Reflectivity_Gradient_min", "Reflectivity_Gradient_25th_percentile", "Reflectivity_MedianFiltered_max",
                 "Reflectivity_MedianFiltered_min", "RhoHV_AzGradient_min", "RhoHV_AzGradient_25th_percentile",
                 "RhoHV_AzGradient_median", "RhoHV_AzGradient_75th_percentile", "RhoHV_RanGradient_max",
                 "RhoHV_RanGradient_25th_percentile", "RhoHV_RanGradient_median", "RhoHV_RanGradient_75th_percentile",
                 "RhoHV_Gradient_min", "RhoHV_Gradient_25th_percentile", "RhoHV_MedianFiltered_max",
                 "RhoHV_MedianFiltered_median", "SpectrumWidth_AzGradient_max", "SpectrumWidth_AzGradient_min",
                 "SpectrumWidth_AzGradient_median", "SpectrumWidth_AzGradient_75th_percentile",
                 "SpectrumWidth_RanGradient_max", "SpectrumWidth_RanGradient_min",
                 "SpectrumWidth_RanGradient_25th_percentile", "SpectrumWidth_RanGradient_median",
                 "SpectrumWidth_RanGradient_75th_percentile", "SpectrumWidth_Gradient_min",
                 "SpectrumWidth_Gradient_25th_percentile", "SpectrumWidth_MedianFiltered_min",
                 "SpectrumWidth_MedianFiltered_median", "Velocity_Gradient_min", "V_rotDistance",
                 "Velocity_MedianFiltered_max", "Velocity_MedianFiltered_25th_percentile",
                 "Zdr_AzGradient_25th_percentile", "Zdr_AzGradient_median", "Zdr_AzGradient_75th_percentile",
                 "Zdr_RanGradient_min", "Zdr_RanGradient_25th_percentile", "Zdr_RanGradient_median",
                 "Zdr_RanGradient_75th_percentile", "Zdr_Gradient_min", "Zdr_Gradient_25th_percentile",
                 "Zdr_MedianFiltered_max", "Zdr_MedianFiltered_min", "Zdr_MedianFiltered_median", "RangeInterval"]
   # Read in CSV and store as a dataframe
   dftrain = pd.DataFrame()
   dftest = pd.DataFrame()
   if ".csv" in dataset:
      filesToCombine = [dataset]
   else:
      torpFolder = "/raid/jcintineo/torcnn/torp_datasets2"
      repFolder  = "/home/thea.sandmael/StormReportsExpanded_20251107"
      filesToCombine = sorted(glob("{}/20*/*Info.csv".format(torpFolder)))
      filesToCombine2 = sorted(glob("{}/20*Storm*nodup.csv".format(repFolder)))
   for files in [filesToCombine, filesToCombine2]:
      # dfs = []
      train = []
      test = []
      for f in tqdm(files):
         try:
            r = pd.read_csv(f, encoding="ISO-8859-1", low_memory=False, na_values=[-99900, "-99900"])
            r._consolidate_inplace()
            if "year" not in r.columns:
               r["year"] = r["Time"].str[:4].astype(int)
            if int(r["year"].values[0]) < 2019:
               train.append(r)
            else:
               test.append(r)
            # dfs.append(r)
         except OSError as err:
            print(f"Error reading file {f}:\n{err}\nExiting.")
            exit()
      print("Read in files.")
      # df = pd.concat(dfs, ignore_index=True)
      train = pd.concat(train, ignore_index=True, sort=False)
      print("Finished first concat.")
      test = pd.concat(test, ignore_index=True, sort=False)
      print("Finished second concat.")
      # print(df)
      for i, df in enumerate([train, test]):
         shouldFail = 0
         missPred = set(predictors) - set(df.columns)
         for m in missPred:
            if m == "Velocity_MedianFiltered_max" or m == "Velocity_MedianFiltered_min":
               n = m.replace("MedianFiltered_", "MedianFiltered_abs")
               df[m] = df[n]
            elif m == "Velocity_MedianFiltered_absmax" or m == "Velocity_MedianFiltered_absmin":
               n = m.replace("abs", "")
               df[m] = df[n]
            else:
               print("Missing predictor {}".format(m))
               shouldFail+=1
         if shouldFail > 0:
            print("{} predictors missing. Exiting.".format(shouldFail))
            exit()
         sbs = predictors.copy()
         sbs.extend([predictCol, "year"])
         print(df)
         df = df.dropna(subset=sbs)
         print(len(df))
         if "pretor" in df.columns:
            print(len(df[(df["pretor"] == 1)]))
            df = df[(df["pretor"] == 0) | (df[predictCol] == 1)]
            print(len(df))
         elif "stormID" in df.columns:
            print(len(df[df["stormID"].notna()]))
            df = df[(df["stormID"].isna()) | (df[predictCol] == 1)]
            print(len(df))
         if i == 0:
            dftrain = pd.concat([dftrain, df[sbs]])
         else:
            dftest = pd.concat([dftest, df[sbs]])
   # print(finaldf)
   # print(len(finaldf))
   # dftrain = finaldf[finaldf["year"] < 2019]
   # dftest = finaldf[finaldf["year"] >= 2019]
   print(dftrain)
   print(dftest)
   print(len(dftrain))
   print(len(dftest))
   fractrain = len(dftrain[dftrain[predictCol] == 1])/len(dftrain)
   fractest = len(dftest[dftest[predictCol] == 1])/len(dftest)

   param_grid = {
   'n_estimators':      [500, 700],        # Number of trees in the forest
   'max_depth':         [10, 30],          # Maximum depth of the trees
   'min_samples_split': [5,3],             # Minimum number of samples required to split a node
   'min_samples_leaf':  [3,1],             # Minimum number of samples required at each leaf node
   'max_features':      ['log2', 'sqrt'],  # Number of features to consider when looking for the best split
   'criterion' :        ['entropy','gini'],
   'class_weight': ["balanced_subsample", "balanced"]}
   
   # For testing if the code works
   #param_grid = [{'n_estimators': [300, 700]}]
   
   #scoring_methods = ['accuracy', 'precision', 'recall', 'f1', 'roc_auc', 'balanced_accuracy', 'neg_log_loss']
   scoring_methods = ['jaccard', 'neg_brier_score', 'f1', 'precision', 'average_precision']
   
   for scoring_method in scoring_methods:
      print("Scoring method: {}".format(scoring_method), flush=True)
      print("Performing search.", flush=True)
      # Add custom CV split possibly. Separate by event IDs.
      #grid_search = GridSearchCV(RandomForestClassifier(n_jobs = 9, verbose = 2), param_grid, scoring=scoring_methods, return_train_score=True)
      grid_search = RandomizedSearchCV(RandomForestClassifier(n_jobs = 9, verbose = 0), param_grid, scoring=scoring_method, return_train_score=True)
      print("Fitting data.", flush=True)
      grid_search.fit(dftrain[predictors], dftrain[predictCol])
      
      print("Best hyperparameter combinations:", flush=True)
      
      print(grid_search.best_params_)
      
      best_n = grid_search.best_estimator_
      
      print(best_n)
      
      print()
      print("Results for all combinations:\n", flush=True)
      
      results = grid_search.cv_results_
      
      for mean_train_score, mean_test_score, params, std_train_score, std_test_score in zip(results["mean_train_score"], results["mean_test_score"], results["params"], results["std_train_score"], results["std_test_score"]):
         print("Parameters:", params, flush=True)
         print("Mean Train Score:", mean_train_score, flush=True)
         print("Standard Deviation of Train Score:", std_train_score, flush=True)
         print("Mean Test Score:", mean_test_score, flush=True)
         print("Standard Deviation of Test Score:", std_test_score, flush=True)
         print()
      
      # Test data results
      best_model = grid_search.best_estimator_
      best_model = grid_search.best_estimator_

      # Find the index of class 1 in the model
      class_index = list(best_model.classes_).index(1)

      # Predict probabilities for class 1 safely
      probs_best = best_model.predict_proba(dftest[predictors])[:, class_index]
      predictions_best = best_model.predict(dftest[predictors])
      
      # scores = cross_val_score(best_model, dftest[predictors], dftest[predictCol], cv=5)
      roc_value = roc_auc_score(dftest[predictCol], probs_best)
      
      print(" ", flush=True)
      print("------------", flush=True)
      print("TEST DATASET BEST MODEL with scoring method {}".format(scoring_method), flush=True)
      
      print("ROC AUC = {}".format(roc_value), flush=True)
      
      confusion_best = confusion_matrix(dftest[predictCol], predictions_best)
      
      print(confusion_best)
      
      performance_metrics = calculate_performance_metrics(dftest[predictCol], predictions_best)
      metric_names = ["POD", "FAR", "POFD", "CSI",
                "Bias", "Accuracy", "HSS", "PSS"]

      with open("{}/{}_{}_{}.txt".format(outputDir, predictCol, scoring_method, outputFile[:-4]), "w") as f:
         f.write("Fraction of target in training set: {}\n Fraction of target in testing set: {}\n".format(fractrain, fractest))
         f.write("Best hyperparameters: {}\n".format(grid_search.best_params_))
         f.write("TEST DATASET BEST MODEL with scoring method {}\n".format(scoring_method))
         f.write("ROC AUC = {}\n".format(roc_value))
         for name, value in zip(metric_names, performance_metrics):
            f.write(f"{name}: {value}\n")
      
      print("POD:", performance_metrics[0], flush=True)
      print("FAR:", performance_metrics[1], flush=True)
      print("POFD:", performance_metrics[2], flush=True)
      print("CSI:", performance_metrics[3], flush=True)
      print("Bias:", performance_metrics[4], flush=True)
      print("Accuracy:", performance_metrics[5], flush=True)
      print("HSS:", performance_metrics[6], flush=True)
      print("PSS:", performance_metrics[7], flush=True)
      print()
      
      best_model.feature_names_ = predictors
      pickle.dump(best_model, open("{}/{}_{}_{}".format(outputDir, predictCol, scoring_method, outputFile), "wb"))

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
   parser = argparse.ArgumentParser(description='Hyperparameter tuning for random forest for TORP.')
   parser.add_argument('-c', metavar='predictCol', type=str, nargs='?', default='tornado', help='Column name of the variable to predict.')
   parser.add_argument('-o', metavar='outputFile', type=str, nargs='?', default='', help='Output pickle file name for the random forest model.')
   parser.add_argument('dataset',      type=str, nargs=1, help='CSV with dataset.')
   parser.add_argument('outputDir',    type=str, nargs=1, help='Output directory where the output file will be saved')
   args = parser.parse_args(sys.argv[1:])
   
   # Check if required input paths are valid
   if not os.path.exists(args.dataset[0]):
      print("{} does not exist. Please restart with valid data.".format(args.dataset[0]))
      exit()

   if not os.path.exists(args.outputDir[0]):
      print("{} does not exist. Please restart with valid output directory.".format(args.outputDir[0]))
      exit()
      
   main(args.dataset[0], args.outputDir[0], predictCol = args.c, outputFile = args.o)