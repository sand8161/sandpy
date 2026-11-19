#! /bin/bash

import sys, argparse, math, re
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from os import path
#from pandas.tools import plotting
from sys import argv

#############################################################################
#
# Reads in StormEvent files from NCEI from a specified folder and year range and writes
# a comma separated .csv file to specified output directory of tornado, severe hail and severe thunderstorm wind.
# You can set a time threshold to not include severe reports within a certain time of a tornado.
#
# Example command: python expandReports.py /Users/theasandmael/2011_Severe_Storm_Reports_Dual-pol_Only.csv /Users/theasandmael/Documents/nexrad-stations.csv /Users/theasandmael
#
# Author:  Thea Sandmael - 20190514
#
#############################################################################


def main(inFile, variable, torVar = 'width', outputDir = '', type = 'png', regLine = False):    
    if outputDir != '':
        if not path.exists(outputDir):
            print("***OUTPUT DIRECTORY DOES NOT EXISTS*** Exiting.....")
            exit()
    # Read in CSV and store as a dataframe
    try:
        data = pd.read_csv(inFile,encoding='ISO-8859-1', na_values='-99900',low_memory=False)
    except OSError as err:
        print('***ERROR READING RADAR CSV FILE***: {}\n{}\nEXITING......'.format(inFile,err))
        exit()
    
    setdpi=96
    numRow=math.ceil(len(variable)/2)
    if len(variable) == 1: numCol=1
    else: numCol = 2
    
    fig, axes = plt.subplots(numRow,numCol,figsize=(2000/setdpi, 1000/setdpi),dpi=setdpi)
    if len(variable) != 1: axes = axes.flatten()
    #if len(variable) == 2:

    if len(variable) == 2:
        fig.subplots_adjust(top=0.85,
                            bottom=0.2,
                            left=0.051,
                            right=0.989,
                            hspace=0.192,
                            wspace=0.113)
    elif len(variable) > 4:
        fig.subplots_adjust(top=0.977,
                            bottom=0.077,
                            left=0.051,
                            right=0.989,
                            hspace=0.322,
                            wspace=0.103)
    else:
        fig.subplots_adjust(top=0.978,
                            bottom=0.077,
                            left=0.051,
                            right=0.989,
                            hspace=0.192,
                            wspace=0.113)
                 
    name = outputDir + "/scatterplot_" + torVar

    data = data[data["tornado"] == 1]
    data = data[data["magnitude"] != "U"]

    palette2 = sns.color_palette("hls", 6)
    palette2.reverse()

    if len(variable) > 1:
        for i, t in enumerate(variable):
            data["all"] = ""
            if regLine:
                sns.lmplot(y=t, x=torVar, data=data, palette=palette2[2:]+palette2[:2])
                name += '_regline'
            else:   
                sns.scatterplot(y=t, x=torVar, data=data, hue = 'magnitude', hue_order=['0','1','2','3','4','5'], ax=axes[i], palette=palette2[2:]+palette2[:2])
                axes[i].set_ylabel(re.sub("(^|\s)(\S)", lambda m: m.group(1) + m.group(2).upper(), t.replace("_", " ")))
                axes[i].set_xlabel(torVar.replace("_", " ").title())
                axes[i].tick_params(top=False, bottom=False)
            #axes[i].legend_.remove()
            name += '_' + t
    else:
        data["all"] = ""
        if regLine:
            sns.lmplot(y=variable[0], x=torVar, data=data, palette=palette2[2:]+palette2[:2])
            name += '_regline'
        else:
            sns.scatterplot(y=variable[0], x=torVar, data=data, hue = 'magnitude', hue_order=['0','1','2','3','4','5'], ax=axes, palette=palette2[2:]+palette2[:2])
            axes.set_ylabel(re.sub("(^|\s)(\S)", lambda m: m.group(1) + m.group(2).upper(), variable[0].replace("_", " ")))
            axes.set_xlabel(torVar.replace("_", " ").title())
            axes.tick_params(top=False, bottom=False)
        #axes.legend_.remove()
        name += '_' + variable[0]
    
    name += '.' + type
    #plt.legend(title="Tornado", loc='best')
    
    if len(variable) != 1 and len(variable)%2 != 0: fig.delaxes(axes.flatten()[len(variable)])
    
    if outputDir != '': plt.savefig(name)
    else: plt.show()
    #stormData = data.groupby('tornado')

    #stormData.boxplot(column=['AzShear_max', 'DivShear_min', 'Velocity_Gradient_max'])
        
    return 0

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Reads in filtered storm reports and expands them in time.\
    \n Usage: {} -o <output_directory> <path_to_storm_reports_csv>')
    parser.add_argument('-o',  metavar='outputDir', type=str,  nargs='?', default='', help='Output directory')
    parser.add_argument('-re', metavar='regLine',   type=bool, nargs='?', default=False, help='Plot linear regression line')     
    parser.add_argument('-t',  metavar='type',      type=str, nargs='?', default='png', help='File type for saved figure')      
    parser.add_argument('-tv', metavar='torVar',    type=str, nargs='?', default='tornado_width', help='Tornado variable. Options: tornado_width or tornado_length')
    parser.add_argument('inFile',   type=str, nargs=1,   help='Storm report csv')
    parser.add_argument('variable', type=str, nargs='+', help='Variable to plot')
    args = parser.parse_args(argv[1:])
    
    # Check if required input paths are valid
    if not path.exists(args.inFile[0]):
        print("***inFile DOES NOT EXISTS*** Exiting.....")
        exit()
        
    main(args.inFile[0], args.variable, torVar = args.tv, outputDir = args.o, type = args.t, regLine = args.re)