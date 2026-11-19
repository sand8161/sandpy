from calendar import timegm
from datetime import datetime
import os
import time
import geopandas as gpd
import pandas as pd
from glob import glob
from tqdm import tqdm

inpath = "/Users/thea.sandmael/data/DATdata"
paths = sorted(os.listdir(inpath))
print(paths)
# Think this is wrong?
paths=[inpath+'/'+path for path in paths if os.path.isdir(inpath+path)]
subpaths2=[]

torpaths  = glob(inpath + "/*/*/nws_dat_damage_paths.shp")
torpolys  = glob(inpath + "/*/*/nws_dat_damage_polys.shp")
torpoints = glob(inpath + "/*/*/nws_dat_damage_pnts.shp")
os.listdir(inpath)
paths = [torpaths, torpolys, torpoints]
for path in tqdm(paths):
   print(path)
   if path:
      gdf = gpd.GeoDataFrame(pd.concat([gpd.read_file(i) for i in path], 
                                       ignore_index=True), crs=gpd.read_file(path[0]).crs)
      gdf.sort_values(by="stormdate",inplace=True, ignore_index=True)
      type = 'paths'
      if "polys" in path[0]:
         type = "polygons"
      if "pnts" in path[0]:
         type = "points"
      print("{} before: {}".format(type, len(gdf)))
      gdf.drop_duplicates(inplace=True)
      print("{} after: {}".format(type, len(gdf)))
      gdf["year"]  = [str(gdate)[:4]  for gdate in gdf["stormdate"]]
      gdf["month"] = [str(gdate)[5:7] for gdate in gdf["stormdate"]]
      gdf["day"]   = [str(gdate)[8:10] for gdate in gdf["stormdate"]]
      gdf["time"]  = [str(gdate)[:4] for gdate in gdf["stormtime"]]
      gdf["timestamp"] = ["{}-{}".format(str(d)[:10].replace("-", ""), t) for d, t in zip(gdf["stormdate"], gdf["time"])]
      if "starttimez" in gdf and "endtimez" in gdf:
         gdf["beginTimestamp"] = ["{}-{}".format(str(d)[:10].replace("-", ""), t).replace(" UTC", "") for d, t in zip(gdf["stormdate"], gdf["starttimez"])]
         gdf["endTimestamp"]   = ["{}-{}".format(str(d)[:10].replace("-", ""), t).replace(" UTC", "") for d, t in zip(gdf["stormdate"], gdf["endtimez"])]
      gdf.sort_values(by="timestamp",inplace=True, ignore_index=True)
      for year in tqdm(sorted(set(gdf["year"].values))):
         gdf[gdf["year"] == year].to_file(inpath + "/" + year + "/" + year + '_DAT_' + type + ".shp")
         gdf[gdf["year"] == year].to_csv(inpath + "/" + year + "/" + year + '_DAT_' + type + ".csv", index = False, na_rep=-99900)