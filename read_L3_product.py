import os, sys, stat, struct
import numpy as N
import pyL3

input_path = '/Users/thea.sandmael/SRM'

#NOTE: Replace this with an os.listdir() command to get a list of multiple files
#files=['KABR_SDUS63_NTVABR_201806170107']
files=['KOUN_SDUS54_N0SVNX_201104090004','KOUN_SDUS54_N0STLX_201305202059']

for f in files:
    siteID=f[0:4]

    filename=input_path+'/'+f

    msghdr,pdb,sym,grp,tab = pyL3.read_L3(filename)


    # DO STUFF HERE --------------------------------
    # NOTE: tab['data'] is where the alphanumeric stuff from TVS is stored
    # NOTE 2: All the outputs above except are in python dictionary objects.
    #         Print out dictionary keys to see what's in each. Example contents
    #         are shown below. 
    # NOTE 3: See the RPG to Class 1 User ICD document for additional details

    print("Message Header Block Dictionary Contents ---------------------------- ")
    for key,val in msghdr.items():
        print(key,": ",val)

    print("\n")
    print("Product Description Block Dictionary Contents ----------------------- ")
    for key,val in pdb.items():
        print(key,": ",val)

    #print("\n")
    #print("Symbology Block Dictionary Contents --------------------------------- ")
    #for key,val in sym.items():
    #    print(key,": ",val)
    #
    print("\n")
    print("Graphic Alphanumeric Block Dictionary Contents ---------------------- ")
    #for key,val in grp.items():
    #    print key,": ",val
    for line in grp['data']:
        print(line)

    print("\n")
    print("Tabular Alphanumeric Block Dictionary Contents ---------------------- ")
    #for key,val in tab.items():
    #    print key,": ",val
    for line in tab['data']:
        print(line)
