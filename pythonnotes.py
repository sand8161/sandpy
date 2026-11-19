import argparse, re
import pandas as pd
from os import path, system, listdir
from sys import argv
from tqdm import tqdm
import geopandas as gpd
from shapely.geometry.polygon import Polygon
from shapely.geometry import Point
import numpy as np
from math import atan2, cos, radians, sin, sqrt
import itertools
import glob
import os
from shapely.wkt import loads
from shapely.geometry import Polygon, Point, MultiPolygon
from shapely.ops import unary_union, transform
from shapely.geometry.base import BaseGeometry
from pyproj import Geod
import requests
import os


import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.cluster import DBSCAN
from scipy.spatial.distance import cdist
from shapely import wkt
from matplotlib.font_manager import FontProperties
from scipy.interpolate import interp1d
from frechetdist import frdist


import pandas as pd
import matplotlib.cm as cm
import matplotlib.colors as mcolors
import xml.etree.ElementTree as ET
import os



def calculateDistVec(lat1, lon1, lat2, lon2, labels = [], limit = None):
   R = 6373.0
   rlat1 = np.radians(lat1)
   rlon1 = np.radians(lon1)
   rlat2 = np.radians(lat2)
   rlon2 = np.radians(lon2)
   dlat = rlat2 - rlat1
   dlon = rlon2 - rlon1
   a = np.sin(dlat / 2)**2 + np.cos(rlat1) * np.cos(rlat2) * np.sin(dlon / 2)**2
   c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))
   distance = R * c
   if len(labels) > 0:
      labels = np.array(labels, dtype=object)
      pairedResult = np.column_stack((distance, labels))
      if limit:
         filteredResult = pairedResult[pairedResult[:, 0] < limit]
      sortedFilteredResult = filteredResult[filteredResult[:, 0].argsort()]
      return sortedFilteredResult
   return distance

############################

filelist = ['/Users/thea.sandmael/data/TORP/{}/{}_tracks_WarningReportPreTornadoInfo.csv'.format(yyyymm[:4], yyyymm) if int(yyyymm[:4]) < 2021 else '/Users/thea.sandmael/data/TORP/{}/{}_tracks_WarningReportInfo.csv'.format(yyyymm[:4], yyyymm) for yyyymm in yearmonths]
torpdfs = [pd.read_csv(f, encoding="utf8", na_values=[-99900, "-99900"], low_memory=False) for f in tqdm(filelist)]
for i, df in enumerate(torpdfs):
    keep_mask = df['tornado'] != 1
    if 'pretor' in df.columns:
        keep_mask = keep_mask & (df['pretor'] != 1)
    torpdfs[i] = df[keep_mask]
for df in smallerdfs:
    df['buffered_start_unix'] = df['start_unix_timestamp'] - 600
    df['buffered_end_unix'] = df['end_unix_timestamp'] + 600
warning_days = set()
for df in smallerdfs:
    dates = pd.to_datetime(df['start_unix_timestamp'], unit='s').dt.strftime('%Y%m%d').astype(int)
    warning_days.update(dates.unique())
for i, m_df in tqdm(enumerate(torpdfs)):
    if m_df.empty: continue
    m_df['TimeUnix'] = m_df['TimeUnix'].astype('float64')
    m_df = m_df.sort_values('TimeUnix')
    m_df_year = pd.to_datetime(m_df['TimeUnix'].iloc[0], unit='s').year
    year_match = None
    for y_df in smallerdfs:
        if not y_df.empty and y_df['warning_year'].iloc[0] == m_df_year:
            year_match = y_df.copy()
            year_match['buffered_start_unix'] = year_match['buffered_start_unix'].astype('float64')
            year_match = year_match.sort_values('buffered_start_unix')
            break
    if year_match is not None:
        merged = pd.merge_asof(
            m_df, 
            year_match[['buffered_start_unix', 'buffered_end_unix']], 
            left_on='TimeUnix', 
            right_on='buffered_start_unix', 
            direction='backward'
        )
        mask = (merged['TimeUnix'] >= merged['buffered_start_unix']) & \
               (merged['TimeUnix'] <= merged['buffered_end_unix'])
        torpdfs[i] = merged[mask].drop(columns=['buffered_start_unix', 'buffered_end_unix'])
'warning_centroid_longitude','warning_centroid_latitude'

for i, m_df in tqdm(enumerate(torpdfs)):
    if m_df.empty: continue
    m_time = pd.to_datetime(m_df['TimeUnix'].iloc[0], unit='s')
    curr_year, curr_month = m_time.year, m_time.month
    y_df = next((df for df in smallerdfs if not df.empty and df['warning_year'].iloc[0] == curr_year), None)
    if y_df is None:
        torpdfs[i] = m_df.iloc[0:0]
        continue
    warn_m = y_df[y_df['start_warning_month'] == curr_month]
    if warn_m.empty:
        torpdfs[i] = m_df.iloc[0:0]
        continue
    t_lats = m_df['Lat'].values[:, np.newaxis]
    t_lons = m_df['Lon'].values[:, np.newaxis]
    t_times = m_df['TimeUnix'].values[:, np.newaxis]
    w_lats = warn_m['warning_centroid_latitude'].values[np.newaxis, :]
    w_lons = warn_m['warning_centroid_longitude'].values[np.newaxis, :]
    w_start = warn_m['buffered_start_unix'].values[np.newaxis, :]
    w_end = warn_m['buffered_end_unix'].values[np.newaxis, :]
    dist_matrix = calculateDistVec(t_lats, t_lons, w_lats, w_lons)
    time_mask = (t_times >= w_start) & (t_times <= w_end)
    final_mask = ((dist_matrix <= 30) & time_mask).any(axis=1)
    torpdfs[i] = m_df[final_mask].copy()
############################

all_years = range(2000, 2025)
groups = yearlydf.groupby(["state", "year"])
numbers = groups["oneTorID"].nunique()
states_gdf = gpd.read_file("/Users/thea.sandmael/data/shapefiles_for_locations/cb_2024_us_state_500k/cb_2024_us_state_500k.shp")
states_gdf["area"] = 1e-11 * states_gdf["ALAND"]
valid_states = states_gdf["NAME"].tolist()
state_areas = states_gdf.set_index("NAME")["area"].to_dict()

# numbers: MultiIndex (state, year)
states = numbers.index.get_level_values(0).unique()

# Create a complete MultiIndex: all states × all years
full_index = pd.MultiIndex.from_product([states, all_years], names=["state", "year"])

# Reindex numbers, filling missing values with 0
numbers = numbers.reindex(full_index, fill_value=0)

density = numbers / numbers.index.get_level_values(0).map(state_areas)
density = density.fillna(0)

# Flatten the Series
numbers = numbers.sort_index()  # MultiIndex: (state, year)

# Use Reds colormap
N_COLORS = 100
cmap = cm.get_cmap("Reds", N_COLORS)

# Global min/max based on density
vmin = density.min()
vmax = density.max()

# Map density values to colors
def dvalue_to_color(val):
   idx = int((val - vmin) / (vmax - vmin) * (N_COLORS - 1))
   r, g, b, a = [int(255*x) for x in cmap(idx)]
   return f"{r},{g},{b},255"

# Global min/max based on density
nmin = numbers.min()
nmax = numbers.max()
def cvalue_to_color(val):
   idx = int((val - nmin) / (nmax - nmin) * (N_COLORS - 1))
   r, g, b, a = [int(255*x) for x in cmap(idx)]
   return f"{r},{g},{b},255"

# Precompute colors
colors_for_density = {val: dvalue_to_color(val) for val in density.unique()}
colors_for_count = {val: cvalue_to_color(val) for val in numbers.unique()}


norm = mcolors.Normalize(vmin=vmin, vmax=vmax)

fig, ax = plt.subplots(figsize=(6, 1))
fig.subplots_adjust(bottom=0.5)

cb = plt.colorbar(
    cm.ScalarMappable(norm=norm, cmap=cmap),
    cax=ax,
    orientation="horizontal"
)

cb.set_label("Tornadoes per 100,000 km²")
plt.show()

norm = mcolors.Normalize(vmin=nmin, vmax=nmax)

fig, ax = plt.subplots(figsize=(6, 1))
fig.subplots_adjust(bottom=0.5)

cb = plt.colorbar(
    cm.ScalarMappable(norm=norm, cmap=cmap),
    cax=ax,
    orientation="horizontal"
)

cb.set_label("Tornado count")
plt.show()

root = ET.Element("qgis_style", version="2")
ET.SubElement(root, "symbols")
colorramps = ET.SubElement(root, "colorramps")

for state, group in density.groupby(level=0):
   years = group.index.get_level_values(1)
   values = group.values
   N = len(values)
   
   stops = []
   for i, val in enumerate(values):
      pos = round(i / (N-1), 5)
      color = colors_for_density[val]
      stops.append(f"{pos};{color}")
   stops_str = ":".join(stops)
   
   ramp = ET.SubElement(
      colorramps,
      "colorramp",
      type="gradient",
      name=f"{state}_Tornado_Density",
      tags="Tornado"
   )
   ET.SubElement(ramp, "prop", k="color1", v=stops[0].split(";")[1])
   ET.SubElement(ramp, "prop", k="color2", v=stops[-1].split(";")[1])
   ET.SubElement(ramp, "prop", k="discrete", v="1")
   ET.SubElement(ramp, "prop", k="rampType", v="gradient")
   ET.SubElement(ramp, "prop", k="stops", v=stops_str)

ET.SubElement(root, "textformats")
ET.SubElement(root, "labelsettings")
ET.SubElement(root, "legendpatchshapes")
ET.SubElement(root, "symbols3d")

# Write single XML containing all states
ET.ElementTree(root).write("all_states_tornado_density.xml", encoding="UTF-8", xml_declaration=True)
print("All state ramps written to all_states_tornado.xml")

root = ET.Element("qgis_style", version="2")
ET.SubElement(root, "symbols")
colorramps = ET.SubElement(root, "colorramps")

for state, group in numbers.groupby(level=0):
   years = group.index.get_level_values(1)
   counts = group.values
   N = len(counts)
   
   # Assign colors using precomputed global mapping
   stops = []
   for i, count in enumerate(counts):
      pos = round(i / (N-1), 5)
      color = colors_for_count[count]
      stops.append(f"{pos};{color}")
   stops_str = ":".join(stops)
   
   ramp = ET.SubElement(
      colorramps,
      "colorramp",
      type="gradient",
      name=f"{state}_Tornado_Count",
      tags="Tornado"
   )
   ET.SubElement(ramp, "prop", k="color1", v=stops[0].split(";")[1])
   ET.SubElement(ramp, "prop", k="color2", v=stops[-1].split(";")[1])
   ET.SubElement(ramp, "prop", k="discrete", v="1")
   ET.SubElement(ramp, "prop", k="rampType", v="gradient")
   ET.SubElement(ramp, "prop", k="stops", v=stops_str)

ET.SubElement(root, "textformats")
ET.SubElement(root, "labelsettings")
ET.SubElement(root, "legendpatchshapes")
ET.SubElement(root, "symbols3d")

# Write single XML containing all states
ET.ElementTree(root).write("all_states_tornado_count.xml", encoding="UTF-8", xml_declaration=True)
print("All state ramps written to all_states_tornado_count.xml")


flat_distances2 = (
    path_stats_df["DAT point rating"]
    .explode()
    .dropna()
    .astype(float)
)

f = "/Users/thea.sandmael/data/DATdata/2024/2024_DAT_points_tornadoIDs.csv"
df = pd.read_csv(f, encoding="utf8", na_values=[-99900, "-99900"], low_memory=False)
bytor = df.groupby("tornadoID")
f = "/Users/thea.sandmael/data/StormReports/tornado/2024_Tornado_Reports_Expanded.csv"
df2 = pd.read_csv(f, encoding="utf8", na_values=[-99900, "-99900"], low_memory=False)

fp = FontProperties(fname='/Users/thea.sandmael/Library/Fonts/Montserrat-Regular.ttf')

plt.rcParams['text.usetex'] = False  # MathText (default)
plt.rcParams.update({
'font.family': 'Montserrat',
'mathtext.fontset': 'custom',
'mathtext.rm': 'Montserrat',
'mathtext.it': 'Montserrat:italic',
'mathtext.bf': 'Montserrat:bold',})
plt.rcParams['font.weight'] = "regular"
plt.rcParams['font.size'] = 16
plt.rcParams['axes.edgecolor'] = '#595959'       # axes spines
plt.rcParams['axes.labelcolor'] = '#595959'      # axis labels
plt.rcParams['xtick.color'] = '#595959'          # tick lines on x-axis
plt.rcParams['ytick.color'] = '#595959'          # tick lines on y-axis
plt.rcParams['xtick.labelcolor'] = '#595959'     # tick labels on x-axis
plt.rcParams['ytick.labelcolor'] = '#595959'     # tick labels on y-axis
plt.rcParams['axes.titlecolor'] = '#595959'      # title text color
plt.rcParams['text.color'] = '#595959'            # default text color
plt.rcParams['hatch.linewidth'] = 0.5

def nearest_neighbor_path(points,max_jump=np.inf):
   X=points.to_numpy()
   n=len(X)
   visited=np.zeros(n,dtype=bool)
   start_idx=np.argmin(X[:,0])
   path=[start_idx]
   visited[start_idx]=True
   for _ in range(n-1):
      last=path[-1]
      d=cdist(X[last:last+1],X)[0]
      d[visited]=np.inf
      if np.min(d)>max_jump:
         break
      nxt=np.argmin(d)
      path.append(nxt)
      visited[nxt]=True
   return X[path]


def haversine(lon1, lat1, lon2, lat2):
   R=6371.0
   lon1,lat1,lon2,lat2=map(np.radians,[lon1,lat1,lon2,lat2])
   dlon=lon2-lon1
   dlat=lat2-lat1
   a=np.sin(dlat/2.0)**2+np.cos(lat1)*np.cos(lat2)*np.sin(dlon/2.0)**2
   c=2*np.arcsin(np.sqrt(a))
   return R*c


def path_length(path):
   d = 0
   for i in range(1, len(path)):
      d += haversine(path[i-1,0], path[i-1,1], path[i,0], path[i,1])
   return d


def tortuosity(path):
   if len(path) < 2:
      return np.nan
   actual_length = path_length(path)
   straight_length = haversine(path[0,0], path[0,1], path[-1,0], path[-1,1])
   if straight_length == 0:
      return np.nan
   return actual_length / straight_length


def path_to_xy(path):
   x = haversine(path[0,0], path[0,1], path[:,0], path[0,1])
   y = haversine(path[0,0], path[0,1], path[0,0], path[:,1])
   return np.vstack([x, y]).T


def resample_path(path, n_points=100):
   dists = np.cumsum(np.r_[0, np.linalg.norm(np.diff(path, axis=0), axis=1)])
   fx = interp1d(dists, path[:,0], kind='linear')
   fy = interp1d(dists, path[:,1], kind='linear')
   new_d = np.linspace(0, dists[-1], n_points)
   return np.vstack([fx(new_d), fy(new_d)]).T


def frechet_distance(path1, path2):
   p1 = path_to_xy(path1)
   p2 = path_to_xy(path2)
   p1r = resample_path(p1)
   p2r = resample_path(p2)
   return frdist(p1r.tolist(), p2r.tolist())


def remove_near_ends(centroids, begin, end, frac=0.05, min_km=0.05):
   total_len=haversine(begin[0,0],begin[0,1],end[0,0],end[0,1])
   min_dist_km=max(frac*total_len,min_km)
   d_begin=haversine(centroids[:,0],centroids[:,1],begin[0,0],begin[0,1])
   d_end=haversine(centroids[:,0],centroids[:,1],end[0,0],end[0,1])
   mask=(d_begin>min_dist_km)&(d_end>min_dist_km)
   return centroids[mask]


def smooth_path(path, angle_threshold=100, alpha=0.5, iterations=1):
   path_smoothed = path.copy()
   for _ in range(iterations):
      for i in range(1, len(path)-1):
         prev = path_smoothed[i-1]
         curr = path_smoothed[i]
         nxt = path_smoothed[i+1]
         v1 = prev - curr
         v2 = nxt - curr
         norm = np.linalg.norm(v1)*np.linalg.norm(v2)
         if norm == 0:
               continue
         cos_theta = np.dot(v1, v2)/norm
         cos_theta = np.clip(cos_theta, -1, 1)
         angle_deg = np.degrees(np.arccos(cos_theta))
         if angle_deg < angle_threshold:
               path_smoothed[i] = curr*(1-alpha) + 0.5*alpha*(prev + nxt)
   return path_smoothed


tornadoIDs=list(bytor.groups.keys())[:10]
min_cluster_distance=0.001
max_cluster_distance=0.05
min_clusters=3
pad = 0.005
first_paths = df2.groupby('oneTorID')['DATpathGeometry'].apply(lambda x: x.dropna().iloc[0] if x.notna().any() else None).reset_index()

for tornadoID in tornadoIDs:
   g=bytor.get_group(tornadoID)
   g=g[g['efscale']!='TSTM/Wind']
   pts=g[['lon','lat']]
   df2_points=df2[df2['oneTorID']==tornadoID].sort_values('unixTime')
   begin=np.array([[df2_points.iloc[0]['beginLongitude'],df2_points.iloc[0]['beginLatitude']]])
   end=np.array([[df2_points.iloc[-1]['endLongitude'],df2_points.iloc[-1]['endLatitude']]])
   all_pts=pd.concat([pts,pd.DataFrame(np.vstack([begin,end]),columns=['lon','lat'])],ignore_index=True)
   eps=min_cluster_distance
   while eps<=max_cluster_distance:
      clustering=DBSCAN(eps=eps,min_samples=2).fit(all_pts)
      n_clusters=len(set(clustering.labels_))-(1 if -1 in clustering.labels_ else 0)
      if n_clusters>=min_clusters:
         break
      eps*=1.5
   unique_labels=np.unique(clustering.labels_)
   centroids=[]
   for label in unique_labels:
      cluster_points=all_pts.iloc[clustering.labels_==label]
      centroids.append(cluster_points.mean().to_numpy())
   if len(centroids)!=0:
      centroids=np.array(centroids)
      centroids = remove_near_ends(centroids, begin, end, frac=0.05, min_km=0.05)
   if len(centroids)==0:
      path_clustered=np.vstack([begin,end])
   else:
      path_centroids=nearest_neighbor_path(pd.DataFrame(centroids,columns=['lon','lat']))
      path_clustered=np.vstack([begin,path_centroids,end])
   plt.figure(figsize=(12,8))
   plt.xlim(min(begin[0,0],end[0,0])-pad, max(begin[0,0],end[0,0])+pad)
   plt.ylim(min(begin[0,1],end[0,1])-pad, max(begin[0,1],end[0,1])+pad)
   plt.scatter(pts['lon'],pts['lat'],alpha=0.2,color="#A891E3",label='DAT Damage Points')
   plt.scatter(centroids[:,0],centroids[:,1],color='#91E3A7',s=50,label='DAT Points Cluster Centroids')
   plt.scatter(begin[:,0],begin[:,1],color='#E391A7',s=90,label='Tornado Begin/End Point')
   plt.scatter(end[:,0],end[:,1],color='#E391A7',s=90)
   plt.plot(df2_points['longitude'],df2_points['latitude'],'--',color='#E391A7',lw=1,label='Linearly-Interpolated Tornado Path')
   path_smooth=smooth_path(path_clustered, alpha=0)
   plt.plot(path_smooth[:,0],path_smooth[:,1],'--',lw=1,color = 'magenta')
   path_smooth=smooth_path(path_clustered, alpha=0.1)
   plt.plot(path_smooth[:,0],path_smooth[:,1],'--',lw=1, color = 'pink')
   path_smooth=smooth_path(path_clustered, alpha=0.2)
   plt.plot(path_smooth[:,0],path_smooth[:,1],'--',lw=1, color = 'cyan')
   path_smooth=smooth_path(path_clustered, alpha=0.3)
   plt.plot(path_smooth[:,0],path_smooth[:,1],'--',lw=1, color = 'lime')
   plt.plot(path_clustered[:,0],path_clustered[:,1],'-',lw=1, color="#91E3A7" ,label='Tornado Path from Cluster Centroids')
   geom_row = first_paths[first_paths['oneTorID']==tornadoID]
   if not geom_row.empty and geom_row.iloc[0]['DATpathGeometry'] is not None:
      line = wkt.loads(geom_row.iloc[0]['DATpathGeometry'])
      dat_path = np.array(line.coords)
      len_dat = path_length(dat_path) if dat_path is not None else np.nan
      tor_dat = tortuosity(dat_path) if dat_path is not None else np.nan
      x, y = line.xy
      plt.plot(x, y, '-', color="#A891E3", lw=1, label='DAT Tornado Path')
   plt.title(f'Tornado ID {int(tornadoID)} (eps = {eps:.3f})')
   plt.xlabel('Longitude (°)')
   plt.ylabel('Latitude (°)')
   plt.legend(loc='lower right')
   path_original = np.vstack([begin, end])
   len_clustered = path_length(path_clustered)
   len_original = path_length(path_original)
   tor_clustered = tortuosity(path_clustered)
   tor_original = tortuosity(path_original)
   frechet_clustered = frechet_distance(dat_path, path_clustered)
   frechet_original = frechet_distance(dat_path, path_original)
   print("\n\n-----------------------\n")
   print(f"Tornado {int(tornadoID)}:")
   pathlength = df2[df2["oneTorID"] == tornadoID]["totalTornadoLength"].iloc[0] * 1.60934
   print(f"  Report path               -> length: {pathlength:.2f} km")
   print(f"  Linear interpolation path -> length: {len_original:.2f} km, tortuosity: {tor_original:.2f}")
   print(f"  Clustered path            -> length: {len_clustered:.2f} km, tortuosity: {tor_clustered:.2f}")
   if not geom_row.empty and geom_row.iloc[0]['DATpathGeometry'] is not None:
      print(f"  DAT path                  -> length: {len_dat:.2f} km, tortuosity: {tor_dat:.2f}")
      print(f"  Frechet distance DAT vs clustered = {frechet_clustered:.2f} km, DAT vs Interpolated = {frechet_original:.2f} km")
   print("\n-----------------------\n\n")
   plt.show()


folder = "/Users/thea.sandmael/data/SPC_preliminary_reports"
paths  = sorted(glob.glob(folder + "/*/*_reports.csv", recursive=True))

for p in paths:
   df = pd.read_csv(p, encoding="utf8", na_values=["-99900", -99900])
   df["type"] = [t if pd.notna(m) else pd.NA for t, m in zip(df["type"], df["magnitude"])]
   df.to_csv(p, index = False, na_rep=-99900)

######################################################
years = list(range(1990, 2026))
for year in years:
   print("\n-----------------\nYear = {}:".format(year))
   infile = "/Users/thea.sandmael/data/StormReports/tornado/{}_Tornado_Reports.csv".format(year)
   df = pd.read_csv(infile, encoding="utf8", na_values=["-99900", -99900])
   if len(df[df["durationMin"] > 60]) > 0:
      print("Duration over an hour:")
      print(df[df["durationMin"] > 60][["beginTimestamp", "endTimestamp", "tornadoLength", "stormEventsReportID"]])
      for i in df[df["durationMin"] > 60]["details"]: print(i)
   if len(df[(df["beginLatitude"].isna()) & (df["spout"] == 0)]) > 0:
      print("No start location:")
      print(df[(df["beginLatitude"].isna()) & (df["spout"] == 0)][["beginTimestamp", "endTimestamp", "stormEventsReportID"]])
   if len(df[(df["endLatitude"].isna()) & (df["spout"] == 0)]) > 0:
      print("No end location:")
      print(df[(df["endLatitude"].isna()) & (df["spout"] == 0)][["beginTimestamp", "endTimestamp", "stormEventsReportID"]])
######################################################

year = 2011
infile1 = "/Users/thea.sandmael/data/StormReports/nodup/{}_Storm_Reports_Expanded_tilt0050_dualpolRadar_r2500_nodup.csv".format(year)
infile2 = "/Users/thea.sandmael/data/StormReports/nodup/{}_Storm_Reports_Expanded_tilt0050_radar_r2500_nodup.csv".format(year)
df1 = pd.read_csv(infile1, encoding="utf8", na_values=["-99900", -99900])
df2 = pd.read_csv(infile2, encoding="utf8", na_values=["-99900", -99900])
df3 = pd.concat([df1, df2], ignore_index=True)
df3.sort_values('distToExtractCenter', inplace=True, ignore_index=True)
duplicates = df3[df3.duplicated(subset=["stormEventsReportID", "radarTimestamp"], keep=False)]
duplicates[["timestamp","radar","radarTimestamp", "distToExtractCenter"]]
df3 = df3.drop_duplicates(subset=["stormEventsReportID", "radarTimestamp"], keep="first")
df3 = df3.sort_values("timestamp")
df3.to_csv(infile2, index = False, na_rep=-99900)

infile1 = "/Users/thea.sandmael/data/NWS_warnings/{}/{}_warnings_withText_tags_pop_rep2.csv".format(year, year)
infile2 = "/Users/thea.sandmael/data/NWS_warnings/{}/{}_warnings_withText_tags_pop_rep.csv".format(year, year)
df1 = pd.read_csv(infile1, encoding="utf8", na_values=["-99900", -99900])
df2 = pd.read_csv(infile2, encoding="utf8", na_values=["-99900", -99900])
df3 = pd.concat([df1, df2], ignore_index=True)
df3.sort_values('distToExtractCenter', inplace=True, ignore_index=True)
duplicates = df3[df3.duplicated(subset=["stormEventsReportID", "radarTimestamp"], keep=False)]
duplicates[["timestamp","radar","radarTimestamp", "distToExtractCenter"]]
df3 = df3.drop_duplicates(subset=["stormEventsReportID", "radarTimestamp"], keep="first")
df3 = df3.sort_values("timestamp")
df3.to_csv(infile2, index = False, na_rep=-99900)

infile1 = "/Users/thea.sandmael/data/pretornadic/nodup/{}_pretornadic_expanded_tilt0050_dualpolRadar_r2500_nodup.csv".format(year)
infile2 = "/Users/thea.sandmael/data/pretornadic/nodup/{}_pretornadic_expanded_tilt0050_radar_r2500_nodup.csv".format(year)
df1 = pd.read_csv(infile1, encoding="utf8", na_values=["-99900", -99900])
df2 = pd.read_csv(infile2, encoding="utf8", na_values=["-99900", -99900])
df3 = pd.concat([df1, df2], ignore_index=True)
df3.sort_values('distToExtractCenter', inplace=True, ignore_index=True)
duplicates = df3[df3.duplicated(subset=["stormID", "radarTimestamp"], keep=False)]
duplicates[["timestamp","radar","radarTimestamp", "distToExtractCenter"]]
df3 = df3.drop_duplicates(subset=["stormID", "radarTimestamp"], keep="first")
stormName = "stormID"
df3.sort_values(by=[stormName, "timestamp"], inplace=True)  
df3["tortime"] = [t - m*60 for t, m in zip(df3["unixTime"], df3["minPreTornado"])]
df3["firsttortime"] = [min(df3[df3[stormName] == id]["tortime"].values) for id in df3[stormName]]
df3.sort_values(["firsttortime", stormName, "timestamp"], ascending=[1, 1, 1], inplace=True, ignore_index=True)
dropCols = ["tortime", "firsttortime"]
df3 = df3.drop(columns=dropCols)
df3.to_csv(infile2, index = False, na_rep=-99900)

###################################################
years = list(range(2004, 2026))
for year in years:
   infile1 = "/Users/thea.sandmael/data/NWS_warnings/{}/{}_warnings_withText_tags.csv".format(year, year)
   df = pd.read_csv(infile1, encoding="utf8", na_values=["-99900", -99900])
   df = df[df["PRODUCT"] == "TOR"]
   print(df["SPEED"].describe())
   df = df[df["POLYGON"].isna()]
   print("\n-------\n")
   print(year)
   print(df)
   print(df["WRN_TXT"].values)
   print("\n-------\n")

###################################################

matches = ["ROW", "ALB", "APN", "LSE", "ISN", "BHM", "DEN", "BOS", "YNG", "DSM", "MLI", "MCI", "ELP", "SAT", "ATL", "FAR", "FLG", "FTW", "GRI", "PWM", "HI1", "GLS", "FAT", "HSV", "SPI", "FWA", "EYW", "VTN", "ESF", "NEW", "EKO", "SDF", "CHI", "STL", "LBB", "WBC", "LIT", "MEM", "MIA", "HAT", "MKE", "MSP", "SFO", "OMA", "BNA", "NYC", "GEG", "OKC", "EVV", "PIT", "PHL", "PHX", "RNO", "CRW", "SAN", "SAC", "TLH", "TUL", "TUS", "RAP", "LAS", "GTF", "BIL", "AER", "FAI", "JNU"]
curwfos = ['ABQ', 'ABR', 'AKQ', 'ALY', 'AMA', 'APX', 'ARX', 'BGM', 'BIS', 'BMX', 'BOI', 'BOU', 'BOX', 'BRO', 'BTV', 'BUF', 'CAE', 'CAR', 'CHS', 'CLE', 'CRP', 'CTP', 'CYS', 'DDC', 'DLH', 'DMX', 'DTX', 'DVN', 'EAX', 'EKA', 'EPZ', 'EWX', 'FFC', 'FGF', 'FGZ', 'FSD', 'FWD', 'GGW', 'GID', 'GJT', 'GLD', 'GRB', 'GRR', 'GSP', 'GYX', 'HFO', 'HGX', 'HNX', 'HUN', 'ICT', 'ILM', 'ILN', 'ILX', 'IND', 'IWX', 'JAN', 'JAX', 'JKL', 'KEY', 'LBF', 'LCH', 'LIX', 'LKN', 'LMK', 'LOT', 'LOX', 'LSX', 'LUB', 'LWX', 'LZK', 'MAF', 'MEG', 'MFL', 'MFR', 'MHX', 'MKX', 'MLB', 'MOB', 'MPX', 'MQT', 'MRX', 'MSO', 'MTR', 'OAX', 'OHX', 'OKX', 'OTX', 'OUN', 'PAH', 'PBZ', 'PDT', 'PHI', 'PQR', 'PSR', 'PUB', 'RAH', 'REV', 'RLX', 'RNK', 'SEW', 'SGF', 'SGX', 'SHV', 'SJT', 'SJU', 'SLC', 'STO', 'TAE', 'TBW', 'TOP', 'TSA', 'TWC', 'UNR', 'VEF', 'TFX', 'BYZ', 'PIH', 'RIW', 'PPG', 'PQE', 'PQW', 'GUM', 'AFC', 'AFG', 'AJK']
paths = glob.glob("/Users/thea.sandmael/data/IEM_warning_text/*/*.txt")
smwpaths = glob.glob("/Users/thea.sandmael/data/IEM_warning_text/SMWs/*/*.txt")
paths.sort()
smwpaths.sort()
paths += smwpaths
wfos = list(set([x[-20:-17] for x in paths if "-2" not in x]))
oldwfos = [x for x in wfos if x not in curwfos]
noid = [x for x in oldwfos if x not  in matches]
for x in noid:
   files = [p for p in paths if p[-20:-17] == x]
   print("{} files for {}".format(len(files), x))
   lastfile = files[-1]
   with open(lastfile, "r") as file:
      txt = file.read()
   print(txt)
   print("\n--------------------\n")

##############################################


years = list(range(2004, 2008))
for year in years:
   infile1 = "/Users/thea.sandmael/data/NWS_warnings/{}/{}_warnings_withText.csv".format(year, year)
   dfraw = pd.read_csv(infile1, encoding="utf8", na_values=["-99900", -99900])
   duplicates = dfraw[dfraw.duplicated('ID', keep=False)]
   print("\n-------\n")
   print(year)
   print(duplicates)
   print("\n-------\n")


##############################################

def make_missing_rank(s):
   ranks = np.zeros(len(s), dtype=int)
   if s.isna().any():
      ranks[s.isna()] = np.arange(1, s.isna().sum() + 1)
   return ranks

year = 2005
infile1 = "/Users/thea.sandmael/data/NWS_warnings/{}/{}_warnings_withText_raw.csv".format(year, year)
dfraw = pd.read_csv(infile1, encoding="utf8", na_values=["-99900", -99900])
dfraw["ETN"] = pd.to_numeric(dfraw["ETN"], errors="coerce")
dfraw["max_etn"] = dfraw.groupby(["PRODUCT", "WFO"])["ETN"].transform("max").fillna(0)
dfraw["missing_rank"] = dfraw.groupby(["PRODUCT", "WFO"])["ETN"].transform(make_missing_rank)
dfraw["ETN"] = dfraw["ETN"].fillna(dfraw["max_etn"] + dfraw["missing_rank"])
dfraw["ETN"] = dfraw["ETN"].astype(int)
dfraw = dfraw.drop(columns=["max_etn", "missing_rank"])
dfraw["ID"] = ["{}-{}{}-{}".format(year, p, w, str(e).zfill(4)) for w, e, p in zip(dfraw["WFO"], dfraw["ETN"], dfraw["PRODUCT"])]
print(dfraw)
dfraw.to_csv("{}_2.csv".format(infile1[:infile1.rfind('.')]), index = False, na_rep=-99900)

########################################################

from calendar import timegm
import time
import pandas as pd
from tqdm import tqdm
from datetime import datetime
years = list(range(2005, 2006))
for year in years:
   infile1 = "/Users/thea.sandmael/data/NWS_warnings/{}/{}_warnings_withText.csv".format(year, year)
   infile2 = "/Users/thea.sandmael/data/NWS_warnings/{}/{}_warnings_cb.csv".format(year, year)
   df = pd.read_csv(infile1, encoding="utf8", na_values=["-99900", -99900])
   dfcb = pd.read_csv(infile2, encoding="utf8", na_values=["-99900", -99900])
   dfcb["BEGIN_TIME"] = [datetime.strptime(t, "%m/%d/%Y %H:%M").strftime("%Y%m%d-%H%M") for t in dfcb["Issuance Date/Time (UTC)"]]
   dfcb["BEGIN_UNIX"] = [timegm(time.strptime(t, "%m/%d/%Y %H:%M")) for t in dfcb["Issuance Date/Time (UTC)"]]
   end_dt = pd.to_datetime(dfcb["Expiration Date/Time (UTC)"], format="%m/%d/%Y %H:%M", errors="coerce")
   begin_dt = pd.to_datetime(dfcb["BEGIN_UNIX"], unit="s").dt.tz_localize(None)
   end_dt_adjusted = end_dt.where(end_dt > begin_dt, end_dt + pd.Timedelta(days=1))
   dfcb["END_UNIX"] = end_dt_adjusted.view("int64") // 10**9
   dfcb["END_TIME"] = pd.to_datetime(dfcb["END_UNIX"], unit="s", utc=True).dt.strftime("%Y%m%d-%H%M")
   dfcb = dfcb.rename(columns={"Warning Type": "PRODUCT","State" : "STATE"})
   print("Finding IDs for {}:".format(year))
   dfcb_merged = dfcb.merge(df[["BEGIN_UNIX", "PRODUCT", "ID"]],on=["BEGIN_UNIX", "PRODUCT"],how="left")
   dfcb_merged = dfcb_merged[['ID', 'PRODUCT', 'WFO', 'BEGIN_TIME', 'END_TIME', 'BEGIN_UNIX', 'END_UNIX', 'STATE', 'UGC', 'County/Zone Name', 'Verifying Event(s)']]
   print(dfcb_merged[dfcb_merged["ID"].isna()])
   dfcb_merged.to_csv("{}_2.csv".format(infile2[:infile2.rfind('.')]), index = False, na_rep=-99900)

   dfcb_merged1 = dfcb.merge(df[["BEGIN_UNIX", "END_UNIX", "PRODUCT", "ID"]],on=["BEGIN_UNIX", "END_UNIX", "PRODUCT"],how="left")
   print(len(dfcb_merged1[dfcb_merged1["ID"].isna()]))

   dfcb_merged = dfcb_merged1.copy()
   dfcb_merged["ID"] = dfcb_merged2["ID"].combine_first(dfcb_merged1["ID"])
########################################################

years = list(range(1986, 2025))
for year in tqdm(years):
   infile1 = "/Users/thea.sandmael/data/NWS_warnings/{}/{}_warnings_withText_raw.csv".format(year, year)
   df1 = pd.read_csv(infile1, encoding="utf8", na_values=["-99900", -99900])
   df1["year"] = [t[:4] for t in df1["BEGIN_TIME"]]
   test = df1[df1["year"] != str(year)]
   if len(test) > 0:
      print(year)
      print(test)

########################################################
year = 2011
infile = "/Users/thea.sandmael/data/NWS_warnings/{}/{}_warnings_withText.csv".format(year, year)
df = pd.read_csv(infile, encoding="utf8", na_values=["-99900", -99900])
print(df[df["ID"] == "{}-TORLZK-0115".format(year)]["WRN_TXT"].values[0])
########################################################

paths = glob.glob("/Users/thea.sandmael/data/NWS_warnings/*/*.csv")
paths.sort()
for p in paths:
   file = pd.read_csv(p, encoding="utf8", na_values=[-99900, "-99900"])
   if "ID" in file.columns:
      file["ID"] = ["{}-{}{}-{}".format(b[:4], p, w, str(e).zfill(4)) for b, w, e, p in zip(file["BEGIN_TIME"], file["WFO"], file["ETN"], file["PRODUCT"])]
      file["ID"]
      file.to_csv("{}".format(p), index = False, na_rep=-99900)
   else:
      print("{} has no ID column.".format(p))

########################################################

year = 2023
infile1 = "/Users/thea.sandmael/data/NWS_warnings/{}/{}_warnings_withText.csv".format(year, year)
df1 = pd.read_csv(infile1, encoding="utf8", na_values=["-99900", -99900])
def find_missing_etns(group):
   etn_min = group["ETN"].min()
   etn_max = group["ETN"].max()
   all_expected = set(range(etn_min, etn_max + 1))
   actual = set(group["ETN"])
   missing = sorted(all_expected - actual)
   if missing:
      return pd.Series({"missing_etns": missing})
   return None

missing_summary = (df1.groupby(["PRODUCT", "WFO"]).apply(find_missing_etns).dropna().reset_index())
missing_summary


######################################################

year = 2024
infile1 = "/Users/thea.sandmael/data/NWS_warnings/{}/{}_warnings_withText.csv".format(year, year)
df1 = pd.read_csv(infile1, encoding="utf8", na_values=["-99900", -99900])
infile2 = "/Users/thea.sandmael/data/NWS_warnings/{}/{}_warnings_withText2.csv".format(year, year)
df2 = pd.read_csv(infile2, encoding="utf8", na_values=["-99900", -99900])
df3 = pd.concat([df1,df2])
df3 = df3.drop(columns=["URL"])
df3.sort_values(['BEGIN_UNIX', 'END_UNIX', "ETN"], ascending=[1, 1, 1], inplace=True, ignore_index=True)
df3.to_csv("{}/test.csv".format(infile1[:infile1.rfind('/')]), index = False, na_rep=-99900)


#######################################################

folder = "/Users/thea.sandmael/data/SPC_preliminary_reports/2004"
upaths  = sorted(glob.glob(folder + "/unfiltered/*.csv", recursive=True))
fpaths  = sorted(glob.glob(folder + "/filtered/*.csv", recursive=True))

for p in upaths:
   with open(p, "r") as file:
      txt = file.read()
   result = re.sub("(-\d{2,3}\.?\d{0,2},)((?=[^\"\n]*,)[^\"\n]*)", r'\1"\2"', txt)
   if result != txt:
      with open(p, "w", encoding="utf-8") as file:
         file.write(result)

for p in fpaths:
   with open(p, "r") as file:
      txt = file.read()
   result = re.sub("(-\d{2,3}\.?\d{0,2},)((?=[^\"\n]*,)[^\"\n]*)", r'\1"\2"', txt)
   if result != txt:
      with open(p, "w", encoding="utf-8") as file:
         file.write(result)

#########################################################

folder = "/Users/thea.sandmael/data/IEM_warning_text"
wpaths  = sorted(glob.glob(folder + "/*/*.txt", recursive=True))
ws = [p[p.rfind('_')-3:p.rfind('_')] for p in wpaths]
ws = list(set(ws))
nonwfos = sorted([w for w in ws if w not in wfos])
test  = sorted(glob.glob(folder + "/*/*BFF*.txt", recursive=True))
len(test)
open(test[0]).read()
old = "BDR"
new = "CYS"
paths  = sorted(glob.glob(folder + "/*/*{}_*.txt".format(old), recursive=True))
for p in paths:
   os.rename(p, p.replace(old, new))
   #print(f"Renamed: {p} -> {p.replace(old, new)}")

##########################################################
"https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py?sdate=1986-01-01T00:00Z&edate=2003-01-01T00:00Z&pil=TOR&fmt=zip&limit=9999"
def download_svr_and_tor_for_wfo(year):
   output_folder = "/Users/thea.sandmael/data/IEM_warning_text"
   # warning_types = ["SVR", "TOR"]
   warning_types = ["SMW"]
   intmonths = range(1,13)
   if not os.path.exists(output_folder):
      os.makedirs(output_folder)
   for warning_type in warning_types:
      for month in intmonths:
         if month == 12:
            eyear = year + 1
            emonth = "01"
         else:
            eyear = year
            emonth = str(month + 1).zfill(2)
         month = str(month).zfill(2)
         pil = f"{year}-{month}_{warning_type}"
         output_filename = f"{pil}.zip"
         output_path = os.path.join(output_folder, output_filename)
         print(f"Downloading {pil}...")
         try:
            response = requests.get("https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py?sdate={}-{}-01T00:00Z&edate={}-{}-01T00:00Z&pil={}&fmt=zip&limit=9999".format(year, month, eyear, emonth, warning_type), timeout=60)
            response.raise_for_status()
            with open(output_path, 'wb') as f:
               f.write(response.content)
            print(f"✔ Saved to {output_path}\n")
         except Exception as e:
            print(f"✖ Failed to download {pil}: {e}\n")

def download_lsr(year):
   output_folder = "/Users/thea.sandmael/data/IEM_LSR_text"
   intmonths = range(1,13)
   if not os.path.exists(output_folder):
      os.makedirs(output_folder)
   for month in intmonths:
      if month == 12:
         eyear = year + 1
         emonth = "01"
      else:
         eyear = year
         emonth = str(month + 1).zfill(2)
      month = str(month).zfill(2)
      pil = f"{year}-{month}_LSR"
      output_filename = f"{pil}.zip"
      output_filename2 = f"{pil}_2.zip"
      output_path = os.path.join(output_folder, output_filename)
      output_path2 = os.path.join(output_folder, output_filename2)
      print(f"Downloading {pil}...")
      try:
         response = requests.get("https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py?sdate={}-{}-01T00:00Z&edate={}-{}-15T00:00Z&pil=LSR&fmt=zip&limit=9999".format(year, month, year, month), timeout=60)
         response.raise_for_status()
         with open(output_path, 'wb') as f:
            f.write(response.content)
         print(f"✔ Saved to {output_path}\n")
      except Exception as e:
         print(f"✖ Failed to download {pil}: {e}\n")
      try:
         response = requests.get("https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py?sdate={}-{}-15T00:00Z&edate={}-{}-01T00:00Z&pil=LSR&fmt=zip&limit=9999".format(year, month, eyear, emonth), timeout=60)
         response.raise_for_status()
         with open(output_path2, 'wb') as f:
            f.write(response.content)
         print(f"✔ Saved to {output_path2}\n")
      except Exception as e:
         print(f"✖ Failed to download {pil}: {e}\n")

# Change this WFO code as needed
wfos = ["ABQ", "ABR", "AKQ", "ALY", "AMA", "APX", "ARX", "BGM", "BIS", "BMX", "BOI", "BOU", "BOX",
    "BRO", "BTV", "BUF", "CAE", "CAR", "CHS", "CLE", "CRP", "CTP", "CYS", "DDC", "DLH", "DMX",
    "DTX", "DVN", "EAX", "EKA", "EPZ", "EWX", "FFC", "FGF", "FGZ", "FSD", "FWD", "GGW", "GID",
    "GJT", "GLD", "GRB", "GRR", "GSP", "GYX", "HFO", "HGX", "HNX", "HUN", "ICT", "ILM", "ILN",
    "ILX", "IND", "IWX", "JAN", "JAX", "JKL", "KEY", "LBF", "LCH", "LIX", "LKN", "LMK", "LOT",
    "LOX", "LSX", "LUB", "LWX", "LZK", "MAF", "MEG", "MFL", "MFR", "MHX", "MKX", "MLB", "MOB",
    "MPX", "MQT", "MRX", "MSO", "MTR", "OAX", "OHX", "OKX", "OTX", "OUN", "PAH", "PBZ", "PDT",
    "PHI", "PQR", "PSR", "PUB", "RAH", "REV", "RLX", "RNK", "SEW", "SGF", "SGX", "SHV", "SJT",
    "SJU", "SLC", "STO", "TAE", "TBW", "TOP", "TSA", "TWC", "UNR", "VEF", "TFX", "BYZ", "PIH",
    "RIW", "PPG", "PQE", "PQW", "GUM", "AFC", "AFG", "AJK"]
years = list(range(1986, 2025))
for year in years:
   download_lsr(year)
for year in years:
   download_svr_and_tor_for_wfo(year)

########################
dfr, latName, lonName, radName, dualpolInfo = readRadarCSV("/Users/thea.sandmael/data/radarInfo.csv")
radlats   = dfr[latName].values
radlons   = dfr[lonName].values
radlabels = dfr[radName].values
geod = Geod(ellps='WGS84')
years = list(range(2008, 2025))
years = list(range(2008, 2009))
paths = ["/Users/thea.sandmael/data/NWS_warnings/{}/{}_warnings_withText_tags_pop.csv".format(year, year) for year in years]
for file in paths:
   df = pd.read_csv(file, encoding="utf8", na_values=["-99900", -99900])
   df["CENTER"] = [loads(p) for p in df["CENTER"]]
   df["CENTER"] = [roundCoords(g) for g in df["CENTER"]]
   lats = [p.y if pd.notnull(p) else np.nan for p in df["CENTER"]]
   lons = [p.x if pd.notnull(p) else np.nan for p in df["CENTER"]]
   radDist = [calculateDistVec(lat, lon, radlats, radlons, radlabels, 300) if not pd.isnull(lat) else np.nan for lat, lon in zip(tqdm(lats), lons)]
   ran = [round(rads[0][0], 3) if isinstance(rads, np.ndarray) and len(rads) > 0 else np.nan for rads in radDist]
   radarIndex = df.columns.get_loc('RADAR')
   df.insert(radarIndex + 1, "RANGEKM", ran)
   df["AREAKM2"] = [np.round(a,3) for a in df["AREAKM2"]]
   df["geometry"] = [loads(p) for p in df["geometry"]]
   df["geometry"] = [roundCoords(g) if g.is_valid else roundCoords(g.buffer(0)) for g in df["geometry"]]
   df.to_csv("{}".format(file), index=False, na_rep=-99900)

########################

from datetime import datetime, timedelta
import requests

# Start and end dates
start_date = datetime.strptime("0813", "%m%d")
end_date = datetime.strptime("1231", "%m%d")

# List to hold date strings
date_strings = []

# Current date starts from start_date
current_date = start_date

# Loop through each day until end_date
while current_date <= end_date:
    date_strings.append(current_date.strftime("%m%d"))
    current_date += timedelta(days=1)

htmls = ["https://www.spc.noaa.gov/products/outlook/archive/2024/day3otlk_2024{}_1930.html".format(x) for x in date_strings]
txts = ["https://www.spc.noaa.gov/products/outlook/archive/2024/KWNSPTSDY3_2024{}1930.txt".format(x) for x in date_strings]
outdir = "data/SPC_outlooks/2024"
for file in htmls:
   try:
      # Fetch the directory listing page
      response = requests.get(file)
      if response.status_code < 400:
         res = response.text
         with open("{}/{}".format(outdir, file[file.rfind('/')+1:]), 'w', encoding='utf-8') as f:
            f.write(res)
      else:
         if response.status_code > 500:
            print(f"Error occurred for file {file}: {response.status_code}")
   except:
      print("Unable to download {}".format(file))

for file in txts:
   try:
      # Fetch the directory listing page
      response = requests.get(file)
      if response.status_code < 400:
         res = response.text
         with open("{}/{}".format(outdir, file[file.rfind('/')+1:]), 'w', encoding='utf-8') as f:
            f.write(res)
      else:
         if response.status_code > 500:
            print(f"Error occurred for file {file}: {response.status_code}")
   except:
      print("Unable to download {}".format(file))

########################
indir = "/Users/thea.sandmael/data/SPC_outlooks"
files = glob.glob("{}/*/*_outlooks.csv".format(indir))
files.sort()

outlooks = {p: pd.read_csv(p, na_values=["-99900",-99900], keep_default_na=False) for p in tqdm(files)}
df = pd.DataFrame()
for p, o in outlooks.items():
   print(len(o))
   t = o[o["beginTime"].str[:4] == p[p.rfind('/')+1:p.rfind('/')+5]].copy()
   print(len(t))
   df = pd.concat([df, t], ignore_index=True)
print(len(df))
df = df.drop_duplicates()
print(len(df))
df.replace("None", "No risk", inplace=True)
df.drop("duration", axis=1, inplace=True)
replacement_dict = {'Spc': np.nan, 'Ows': '15OWS', 'OWS' : '15OWS', '26': 'Mead/Cook/ARM #26', 
                    'Nws': np.nan, 'NWS' : np.nan, 'Edwardsbroyles' : 'Edwards/Broyles', 
                    'Forecaster': np.nan, "/Thompson" : "Thompson"}
df['forecaster'] = df['forecaster'].str.replace('Jpr', 'Racy')
df['forecaster'] = df['forecaster'].str.replace('JPR', 'Racy')
df['forecaster'] = df['forecaster'].str.replace('Stoppkotte', 'Leitman')
df['forecaster'] = df['forecaster'].str.replace('Stopkotte', 'Leitman')
df['forecaster'] = df['forecaster'].str.replace('Spigna', 'DiSpigna')
df['forecaster'] = df['forecaster'].str.replace('Dispigna', 'DiSpigna')
df['forecaster'] = df['forecaster'].str.replace('Cb', 'Broyles')
df['forecaster'] = df['forecaster'].str.replace('Edwarrds', 'Edwards')
df['forecaster'] = df['forecaster'].str.replace('Edwads', 'Edwards')
df['forecaster'] = df['forecaster'].str.replace('15_OWS', '15OWS')
df['forecaster'] = df['forecaster'].str.replace('Jirvak', 'Jirak')
df['forecaster'] = df['forecaster'].str.replace('Smitb', 'Smith')
df['forecaster'] = df['forecaster'].str.replace('Lietman', 'Leitman')
df['forecaster'] = df['forecaster'].str.replace('Crobsie', 'Crosbie')
df['forecaster'] = df['forecaster'].str.replace('Crosby', 'Crosbie')
df['forecaster'] = df['forecaster'].str.replace('Crosie', 'Crosbie')
df['forecaster'] = df['forecaster'].str.replace('Bryoles', 'Broyles')
df['forecaster'] = df['forecaster'].str.replace('Conliglio', 'Coniglio')
df['forecaster'] = df['forecaster'].str.replace('Hulrbut', 'Hurlbut')
df['forecaster'] = df['forecaster'].str.replace('Elloitt', 'Elliott')
df['forecaster'] = df['forecaster'].str.replace('Elliot', 'Elliott')
df['forecaster'] = df['forecaster'].str.replace('Kiss', 'Kis')
df['forecaster'] = df['forecaster'].str.replace('Moisier', 'Mosier')
df['forecaster'] = df['forecaster'].str.replace('Nausler', 'Nauslar')
df['forecaster'] = df['forecaster'].str.replace('Squiteiri', 'Squitieri')
df['forecaster'] = df['forecaster'].str.replace('Squiteri', 'Squitieri')
df['forecaster'] = df['forecaster'].str.replace('Supine', 'Supinie')
df['forecaster'] = df['forecaster'].str.replace('Wednt', 'Wendt')
df['forecaster'] = df['forecaster'].str.replace('Thorton', 'Thornton')
df['forecaster'] = df['forecaster'].str.replace('/SPC', '')
df['forecaster'] = df['forecaster'].str.replace('SPC/', '')
df['forecaster'] = df['forecaster'].str.replace('Elliottt', 'Elliott')

df['forecaster'] = df['forecaster'].replace(replacement_dict)
df[(df["year"] < 2020) & (df["type"] == "DAY2") & (df["TornadoMaxProb"] == "No risk")]["TornadoMaxProb"]
tcols = [t for t in df.columns if "Wind" in t]
tcols = [t for t in df.columns if "Tornado" in t]
tcols = [t for t in df.columns if "Hail" in t]
df.loc[?,tcols] = np.nan

years = [p[p.rfind("/")+1:p.rfind("_")] for p in files]

df.sort_values(by=["issuedTime"], inplace=True)

for y in tqdm(years):
   dfo = df[(df["beginTime"].str[:4] == y) | (df["endTime"].str[:4] == y) | (df["issuedTime"].str[:4] == y)].copy()
   dfo.to_csv("{}/{}/{}_outlooks.csv".format(indir, y, y), index=False, na_rep=-99900)

########################
indir = "/Users/thea.sandmael/data/SPC_watches"
files = glob.glob("{}/*/*_watches_pop_rep.csv".format(indir))
files.sort()

watches = {p: pd.read_csv(p, na_values=["-99900",-99900]) for p in tqdm(files)}
df = pd.DataFrame()
for p, w in watches.items():
   df = pd.concat([df, w])
print(len(df))
df = df.drop_duplicates()
print(len(df))
years = [p[p.rfind("/")+1:p.rfind("/")+5] for p in files]

df["duration"] = (df["endUnix"] - df["beginUnix"])/60
df["duration"] = df["duration"].astype(int)
col_to_move = "duration"
target_col = "endUnix"
cols = df.columns.tolist()
cols.remove(col_to_move)
insert_at = cols.index(target_col) + 1
cols.insert(insert_at, col_to_move)
df = df[cols]

for y in tqdm(years):
   dfo = df[(df["beginTime"].str[:4] == y) | (df["endTime"].str[:4] == y)].copy()
   dfo.to_csv("{}/{}/{}_watches_pop_rep.csv".format(indir, y, y), index=False, na_rep=-99900)

########################
indir = "/Users/thea.sandmael/data/SPC_mds"
files = glob.glob("{}/*/*_MDs_pop.csv".format(indir))
files.sort()

mds = {p: pd.read_csv(p, na_values=["-99900",-99900]) for p in tqdm(files)}
df = pd.DataFrame()
for p, o in mds.items():
   df = pd.concat([df, o])
print(len(df))
df = df.drop_duplicates()
print(len(df))
years = [p[p.rfind("/")+1:p.rfind("/")+5] for p in files]

df["duration"] = (df["endUnix"] - df["beginUnix"])/60
df["duration"] = df["duration"].astype(int)
col_to_move = "duration"
target_col = "endUnix"
cols = df.columns.tolist()
cols.remove(col_to_move)
insert_at = cols.index(target_col) + 1
cols.insert(insert_at, col_to_move)
df = df[cols]

for y in tqdm(years):
   dfo = df[(df["beginTime"].str[:4] == y) | (df["endTime"].str[:4] == y)].copy()
   dfo.to_csv("{}/{}/{}_MDs_pop.csv".format(indir, y, y), index=False, na_rep=-99900)

########################

indir = "~/test"
prods = ["Reflectivity", "SpectrumWidth", "PhiDP", "Zdr", "RhoHV", "Velocity", "Velocity_MedianFiltered", "AzShear", "DivShear", "Velocity_Gradient"]
nonllsd = ["Velocity", "Velocity_MedianFiltered", "AzShear", "DivShear", "Velocity_Gradient"]
llsd = ["AzGradient", "RanGradient", "Gradient", "MedianFiltered"]
for p in prods:
   os.system("mkdir {}/{}".format(indir, p))
   os.system("mkdir {}/{}/00.50".format(indir, p))
   os.system("cp /sas8tb/localdata_MRMS/realtime/radar/KENX/{}/00.50/20250813-174* {}/{}/00.50/.".format(p, indir, p))
   if p not in nonllsd:
      for l in llsd:
         os.system("mkdir {}/{}_{}".format(indir, p, l))
         os.system("mkdir {}/{}_{}/00.50".format(indir, p, l))
         os.system("cp /sas8tb/localdata_MRMS/realtime/radar/KENX/{}_{}/00.50/20250813-174* {}/{}_{}/00.50/.".format(p, l, indir, p, l))


########################
         dfsAdd["hazard"] = ["Sub-Severe Hail" if pd.isnull(t) and h == 1 else
                             "Sub-Severe Wind" if pd.isnull(t) and w == 1 else
                                  t for t, w, h in zip(dfsAdd["hazard"], dfsAdd["wind"], dfsAdd["hail"])]
      #   dfsAdd["hazard"] = ["Significant " + s if "Sig" in t else
      #                       "Sub-Severe " + s if pd.isnull(t) else
      #                       "Severe " + s if s in ["Hail", "Wind"] else
      #                       "Spout" if "spout" in t else
      #                       s for s, t in zip(dfsAdd["severeType"], dfsAdd["type"])]
      #   dfsAdd["warningTypeMax"] = [np.nan if pd.isnull(t) else
      #                               "Tornado Warned" if "TO" in t else
      #                               "Severe Warned" if "SV" in t else
      #                               "Marine Warned" if "MA" in t else
      #                               np.nan for t in dfsAdd["warningType"]]
      #   dfsAdd["tornado_warned"] = ["Not Warned" if pd.isnull(t) else
      #                               "Warned" if "TO" in t else
      #                               "Not Tornado Warned" for t in dfsAdd["warningType"]]
      #   dfsAdd["severe_warned"]  = ["Not Warned" if pd.isnull(t) else
      #                               "Warned" if "SV" in t else
      #                               "Not Severe Warned" for t in dfsAdd["warningType"]]
      #   dfsAdd["marine_warned"]  = ["Not Warned" if pd.isnull(t) else
      #                               "Warned" if "MA" in t else
      #                               "Not Marine Warned" for t in dfsAdd["warningType"]]
      #   dfsAdd["tornado_tag"]      = ["No Tag" if pd.isnull(t) and w == 1 else 
      #                                 "Not Warned" if w == 0 else 
      #                                 "Observed" if "OBS" in t else
      #                                 "Radar Indicated" if "RAD" in t else
      #                                 "Possible" if "POS" in t else
      #                                 "No Tag" for t, w in zip(dfsAdd["warningTornadoTag"], dfsAdd["warned"])]
      #   damagetags = [np.nan if pd.isnull(t) else t.replace("CONSIDERABLESV","CONSSV") for t in dfsAdd["warningDamageTag"]]
      #   dfsAdd["Impact-Based_Damage_Tag"]   = ["No Tag" if pd.isnull(t) and w == 1 else
      #                                          "Not Warned" if w == 0 else
      #                               "Tornado Emergency/Catastrophic" if "TOR" in t or "CAT" in t else
      #                               "Tornado Considerable" if "CONSIDERABLE" in t else
      #                               "Severe Destructive" if "DEST" in t else
      #                               "Severe Considerable" if "CONSSV" in t else
      #                               "No Tag" for t, w in zip(damagetags, dfsAdd["warned"])]
      #   dfsAdd["warned_for_type"] = [np.nan if pd.isnull(p) else
      #                                s if "Tornado" not in p else
      #                                t if "Tornado" in p else
      #                                np.nan for p, t, s in zip(dfsAdd["severeType"], dfsAdd["tornado_warned"], dfsAdd["severe_warned"])]
      #   dfsAdd["tornado_watch_type"] = ["No Watch" if pd.isnull(t) else
      #                                   "PDS Tornado Watch" if "Tor" in t and "1" in p else
      #                                   "Tornado Watch" if "Tor" in t else
      #                                   "No Tornado Watch" for t, p in zip(dfsAdd["watchType"], dfsAdd["watchPDS"])]
      #   dfsAdd["storm_type"] = [np.nan if pd.isnull(s) or "spout" in t else
      #                           "Supercell" if s == "Supercell" or s == "Discrete" else
      #                           "Tropical Cyclone" if s == "TC" else
      #                           "Linear" if s == "QLCS" or s == "Linear" else
      #                            np.nan for s, t in zip(dfsAdd["stormType"], dfsAdd["type"])]
      #   dfsAdd.to_csv(path_or_buf = str("{}_plotting.csv".format(f[:-4])), index=False, na_rep=-99900)
      #exit()

#######################
join_cols = ['unixTime', 'latitude', 'longitude']

col_idx = dfrad.columns.get_loc('overallWarningLeadTime')
cols_to_add = dfrad.columns[col_idx + 1:]

# No .tolist() on join_cols, only on cols_to_add
dfrad_subset = dfrad[join_cols + cols_to_add.tolist()]

merged_df = pd.merge(df, dfrad_subset, on=join_cols, how='left')
###################

dftest = dfi.merge(dfrep[['stormEventsReportID', 'timestamp'] + extra_cols], on=['stormEventsReportID', 'timestamp'], how='left')
dftest.to_csv("1995-2024_TCtor_test.csv", index=False, na_rep=-99900)

paths = glob.glob("/Users/thea.sandmael/data/StormReports/nodup/*.csv")
paths = glob.glob("/Users/thea.sandmael/data/StormReports/SPCinfo/*.csv")
paths.sort()
for p in paths:
   df = pd.read_csv(p, encoding="utf8", na_values=[-99900, "-99900"])
   print(len(df.columns))
   if "tornadoBeginTime" in df.columns:
      continue
   print(p)
   year = df["year"].iloc[0]
   tpath = glob.glob("/Users/thea.sandmael/data/StormReports/base/{}_Storm_Reports.csv".format(year))[0]
   dfnew = pd.read_csv(tpath, encoding="utf8", na_values=[-99900, "-99900"])
   dfnew_dedup = dfnew.drop_duplicates(subset="oneTorID")[["oneTorID", "tornadoBeginTime", "tornadoEndTime"]]
   dfnew_dedup = dfnew.drop_duplicates(subset="oneTorID")[["oneTorID", "tornadoBeginTime", "tornadoEndTime"]]
   begin_map = dfnew_dedup.set_index("oneTorID")["tornadoBeginTime"]
   end_map = dfnew_dedup.set_index("oneTorID")["tornadoEndTime"]
   df["tornadoBeginTime"] = df["oneTorID"].map(begin_map)
   df["tornadoEndTime"] = df["oneTorID"].map(end_map)
   insert_at = df.columns.get_loc("previousSegment") + 1
   for col in ["tornadoBeginTime", "tornadoEndTime"]:
      df.insert(insert_at, col, df.pop(col))
      insert_at += 1
   df.to_csv("{}.csv".format(p[:-4]), index = False, na_rep=-99900)

paths = glob.glob("/Users/thea.sandmael/data/StormReports/radar/*r2500.csv")
for p in paths:
   df = pd.read_csv(p, encoding="utf8", na_values=[-99900, "-99900"])
   df.columns = df.columns.str.replace('Div', 'Ran')
   df.columns = df.columns.str.replace('RanShear', 'DivShear')
   df = df.dropna(subset=['radarTimestamp'])
   df.to_csv(p, index = False, na_rep=-99900)

indir = "/Users/thea.sandmael/data/NWS_warnings"
years = ['2007', '2008', '2009', '2010', '2011', '2012', '2013', '2014', '2015', '2016', '2017', '2018', '2019', '2020', '2021', '2022', '2023', '2024']
for y in years:
   if y == '2007':
      df = pd.read_csv("{}/{}/{}10-12_warnings_withText_tags.csv".format(indir, y, y), encoding='utf8')
   else:
      df = pd.read_csv("{}/{}/{}_warnings_withText_tags.csv".format(indir, y, y), encoding='utf8')
   df = df[(df["PRODUCT"] == "TOR") | ((df["PRODUCT"] == "SVR") & (df["TORNADOTAG"] == "POSSIBLE")) | ((df["PRODUCT"] == "SMW") & (df["TORNADOTAG"] == "OBSERVED"))]
   df.to_csv("{}/{}/{}_torwarnings_withText_tags.csv".format(indir, y, y), index = False, na_rep=-99900)


paths = glob.glob("/Users/thea.sandmael/data/pretornadic/radar/*r2500.csv")
for p in paths:
   df = pd.read_csv(p, encoding="utf8", na_values=[-99900, "-99900"])
   df.columns = df.columns.str.replace('Vrot', 'V_rot')
   df.columns = df.columns.str.replace('Vrot_Distance', 'V_rotDistance')
   df.columns = df.columns.str.replace('rng_int', 'RangeInterval')
   df.columns = df.columns.str.replace('rangeAzShearMax', 'rangeExtractCenter')
   df.columns = df.columns.str.replace('latitudeAzShearMax', 'latitudeExtractCenter')
   df.columns = df.columns.str.replace('longitudeAzShearMax', 'longitudeExtractCenter')
   df.columns = df.columns.str.replace('distToAzShearMax', 'distToExtractCenter')
   df.to_csv(p, index = False, na_rep=-99900)

paths = glob.glob("/Users/thea.sandmael/data/StormReports/*/*r2500.csv")
for p in paths:
   df = pd.read_csv(p, encoding="utf8", na_values=[-99900, "-99900"])
   df["month"] = [str(x).zfill(2) for x in df["month"]]
   df["day"] = [str(x).zfill(2) for x in df["day"]]
   df["time"] = [str(x).zfill(4) for x in df["time"]]
   df.columns = df.columns.str.replace('Div', 'Ran')
   df.columns = df.columns.str.replace('RanShear', 'DivShear')
   df = df[["timestamp","year","month","day","time","unixTime","latitude",
            "longitude","radar","rangeKm","beginTimestamp","beginYear",
            "beginMonth","beginDay","beginTime","beginUnix","beginLongitude",
            "beginLatitude","endTimestamp","endYear","endMonth","endDay","endTime",
            "endUnix","endLongitude","endLatitude","durationMin","tornado","spout",
            "anticyclonic","hail","wind","severeType","magnitude","magnitudeType",
            "type","tornadoLength","tornadoWidth","injuriesDirect","injuriesIndirect",
            "deathsDirect","deathsIndirect","damageProperty","damageCrops","source",
            "overview","details","stormEventsEpisodeID","stormEventsReportID",
            "oneTorID","multiSegment","previousSegment","totalDurationMin",
            "maxMagnitudeAcrossSeg","totalTornadoLength","maxTornadoWidth",
            "totalInjuriesDirect","totalInjuriesIndirect","totalDeathsDirect",
            "totalDeathsIndirect","totalDamageProperty","totalDamageCrops","preTornadoTracked","stormID","stormType","county","state","CWA","NWSRegion","QCd","corrected","QCnotes","autoQCnotes","season","minutesFromReport","minutesFromTornado","distNearestTornado1Hr","distNearestTornado3Hr","populationDensity_15_min","populationDensity_2pt5_min","populationDensity_30_sec","warned","warningID","warningType","warningArea","warningTornadoTag","warningDamageTag","pointWarningLeadTime","overallWarningLeadTime","rangeAzShearMax","rng_int","radarTimestamp","latitudeAzShearMax","longitudeAzShearMax","distToAzShearMax","AzShear_max","AzShear_mean","AzShear_min","AzShear_25th_percentile","AzShear_median","AzShear_75th_percentile","DivShear_max","DivShear_mean","DivShear_min","DivShear_25th_percentile","DivShear_median","DivShear_75th_percentile","PhiDP_AzGradient_max","PhiDP_AzGradient_mean","PhiDP_AzGradient_min","PhiDP_AzGradient_25th_percentile","PhiDP_AzGradient_median","PhiDP_AzGradient_75th_percentile","PhiDP_RanGradient_max","PhiDP_RanGradient_mean","PhiDP_RanGradient_min","PhiDP_RanGradient_25th_percentile","PhiDP_RanGradient_median","PhiDP_RanGradient_75th_percentile","PhiDP_Gradient_max","PhiDP_Gradient_mean","PhiDP_Gradient_min","PhiDP_Gradient_25th_percentile","PhiDP_Gradient_median","PhiDP_Gradient_75th_percentile","PhiDP_MedianFiltered_max","PhiDP_MedianFiltered_mean","PhiDP_MedianFiltered_min","PhiDP_MedianFiltered_25th_percentile","PhiDP_MedianFiltered_median","PhiDP_MedianFiltered_75th_percentile","Reflectivity_AzGradient_max","Reflectivity_AzGradient_mean","Reflectivity_AzGradient_min","Reflectivity_AzGradient_25th_percentile","Reflectivity_AzGradient_median","Reflectivity_AzGradient_75th_percentile","Reflectivity_RanGradient_max","Reflectivity_RanGradient_mean","Reflectivity_RanGradient_min","Reflectivity_RanGradient_25th_percentile","Reflectivity_RanGradient_median","Reflectivity_RanGradient_75th_percentile","Reflectivity_Gradient_max","Reflectivity_Gradient_mean","Reflectivity_Gradient_min","Reflectivity_Gradient_25th_percentile","Reflectivity_Gradient_median","Reflectivity_Gradient_75th_percentile","Reflectivity_MedianFiltered_max","Reflectivity_MedianFiltered_mean","Reflectivity_MedianFiltered_min","Reflectivity_MedianFiltered_25th_percentile","Reflectivity_MedianFiltered_median","Reflectivity_MedianFiltered_75th_percentile","RhoHV_AzGradient_max","RhoHV_AzGradient_mean","RhoHV_AzGradient_min","RhoHV_AzGradient_25th_percentile","RhoHV_AzGradient_median","RhoHV_AzGradient_75th_percentile","RhoHV_RanGradient_max","RhoHV_RanGradient_mean","RhoHV_RanGradient_min","RhoHV_RanGradient_25th_percentile","RhoHV_RanGradient_median","RhoHV_RanGradient_75th_percentile","RhoHV_Gradient_max","RhoHV_Gradient_mean","RhoHV_Gradient_min","RhoHV_Gradient_25th_percentile","RhoHV_Gradient_median","RhoHV_Gradient_75th_percentile","RhoHV_MedianFiltered_max","RhoHV_MedianFiltered_mean","RhoHV_MedianFiltered_min","RhoHV_MedianFiltered_25th_percentile","RhoHV_MedianFiltered_median","RhoHV_MedianFiltered_75th_percentile","SpectrumWidth_AzGradient_max","SpectrumWidth_AzGradient_mean","SpectrumWidth_AzGradient_min","SpectrumWidth_AzGradient_25th_percentile","SpectrumWidth_AzGradient_median","SpectrumWidth_AzGradient_75th_percentile","SpectrumWidth_RanGradient_max","SpectrumWidth_RanGradient_mean","SpectrumWidth_RanGradient_min","SpectrumWidth_RanGradient_25th_percentile","SpectrumWidth_RanGradient_median","SpectrumWidth_RanGradient_75th_percentile","SpectrumWidth_Gradient_max","SpectrumWidth_Gradient_mean","SpectrumWidth_Gradient_min","SpectrumWidth_Gradient_25th_percentile","SpectrumWidth_Gradient_median","SpectrumWidth_Gradient_75th_percentile","SpectrumWidth_MedianFiltered_max","SpectrumWidth_MedianFiltered_mean","SpectrumWidth_MedianFiltered_min","SpectrumWidth_MedianFiltered_25th_percentile","SpectrumWidth_MedianFiltered_median","SpectrumWidth_MedianFiltered_75th_percentile","Vrot","Vrot_Distance","Velocity_Gradient_max","Velocity_Gradient_mean","Velocity_Gradient_min","Velocity_Gradient_25th_percentile","Velocity_Gradient_median","Velocity_Gradient_75th_percentile","Velocity_MedianFiltered_max","Velocity_MedianFiltered_mean","Velocity_MedianFiltered_min","Velocity_MedianFiltered_25th_percentile","Velocity_MedianFiltered_median","Velocity_MedianFiltered_75th_percentile","Zdr_AzGradient_max","Zdr_AzGradient_mean","Zdr_AzGradient_min","Zdr_AzGradient_25th_percentile","Zdr_AzGradient_median","Zdr_AzGradient_75th_percentile","Zdr_RanGradient_max","Zdr_RanGradient_mean","Zdr_RanGradient_min","Zdr_RanGradient_25th_percentile","Zdr_RanGradient_median","Zdr_RanGradient_75th_percentile","Zdr_Gradient_max","Zdr_Gradient_mean","Zdr_Gradient_min","Zdr_Gradient_25th_percentile","Zdr_Gradient_median","Zdr_Gradient_75th_percentile","Zdr_MedianFiltered_max","Zdr_MedianFiltered_mean","Zdr_MedianFiltered_min","Zdr_MedianFiltered_25th_percentile","Zdr_MedianFiltered_median","Zdr_MedianFiltered_75th_percentile"]]
   df.to_csv(p, index = False, na_rep=-99900)

import glob
import pandas as pd

paths = glob.glob(folder + "/*.csv")
for p in paths:
   df = pd.read_csv(p, encoding="utf8", na_values=[-99900, "-99900"])
   row_index = df[df["id_date"] == "id_date"].index
   if not row_index.empty:
      row_index = row_index[0]
      df = df.iloc[:row_index]
      df.to_csv(p, index = False, na_rep=-99900)


paths = glob.glob("/Users/thea.sandmael/data/StormReports/*/*r2500_nodup.csv")
pathsexp = glob.glob("/Users/thea.sandmael/data/StormReports/ex*/*panded.csv")
for p in paths:
   #if p[p.rfind('/')+1:p.rfind('/')+5] not in ['2011']:
   #    continue
   df = pd.read_csv(p, encoding="utf8", na_values=[-99900, "-99900"])
   corrfile = [file for file in pathsexp if p[p.rfind('/')+1:p.rfind('/')+5] in file][0]
   dfexp = pd.read_csv(corrfile, encoding="utf8", na_values=[-99900, "-99900"])
   dfexp.rename(columns={'minutesFromTornado': 'minutesFromTornado_exp',
                         'distNearestTornado1Hr': 'distNearestTornado1Hr_exp',
                         'distNearestTornado3Hr': 'distNearestTornado3Hr_exp',
                         'stormID': 'stormID_exp',
                         "warningArea" : "warningArea_exp",
                         "longitude" : "longitude_exp",
                         "latitude" : "latitude_exp"}, inplace=True)
   #dfh = df[df["hail"] == 1].copy()
   #df.loc[df["hail"] == 1, "magnitude"] = [dfexp[dfexp["stormEventsReportID"] == id]["magnitude"].values[0] for id in dfh["stormEventsReportID"]]
   df_merged = df.merge(dfexp[['stormEventsReportID', 'timestamp', 
                               'minutesFromTornado_exp', 'distNearestTornado1Hr_exp', 
                               'distNearestTornado3Hr_exp', 'stormID_exp', "warningArea_exp", "latitude_exp", "longitude_exp"]],
                        on=['stormEventsReportID', 'timestamp'],
                        how='left')
   df["minutesFromTornado"] = df_merged["minutesFromTornado_exp"]
   df["distNearestTornado1Hr"] = df_merged["distNearestTornado1Hr_exp"]
   df["distNearestTornado3Hr"] = df_merged["distNearestTornado3Hr_exp"]
   df["stormID"] = df_merged["stormID_exp"]
   df["warningArea"] = df_merged["warningArea_exp"]
   df["latitude"] = df_merged["latitude_exp"]
   df["longitude"] = df_merged["longitude_exp"]
   df["month"] = [str(x).zfill(2) for x in df["month"]]
   df["day"] = [str(x).zfill(2) for x in df["day"]]
   df["time"] = [str(x).zfill(4) for x in df["time"]]
   df.columns = df.columns.str.replace('Div', 'Ran')
   df.columns = df.columns.str.replace('RanShear', 'DivShear')
   df = df[["timestamp","year","month","day","time","unixTime","latitude",
            "longitude","radar","rangeKm","beginTimestamp","beginYear",
            "beginMonth","beginDay","beginTime","beginUnix","beginLatitude",
            "beginLongitude","endTimestamp","endYear","endMonth","endDay","endTime",
            "endUnix","endLatitude","endLongitude","durationMin","tornado","spout",
            "anticyclonic","hail","wind","severeType","magnitude","magnitudeType",
            "type","tornadoLength","tornadoWidth","injuriesDirect","injuriesIndirect",
            "deathsDirect","deathsIndirect","damageProperty","damageCrops","source",
            "overview","details","stormEventsEpisodeID","stormEventsReportID",
            "oneTorID","multiSegment","previousSegment","totalDurationMin",
            "maxMagnitudeAcrossSeg","totalTornadoLength","maxTornadoWidth",
            "totalInjuriesDirect","totalInjuriesIndirect","totalDeathsDirect",
            "totalDeathsIndirect","totalDamageProperty","totalDamageCrops","preTornadoTracked","stormID","stormType","county","state","CWA","NWSRegion","QCd","corrected","QCnotes","autoQCnotes","season","minutesFromReport","minutesFromTornado","distNearestTornado1Hr","distNearestTornado3Hr","populationDensity_15_min","populationDensity_2pt5_min","populationDensity_30_sec","warned","warningID","warningType","warningArea","warningTornadoTag","warningDamageTag","pointWarningLeadTime","overallWarningLeadTime","rangeAzShearMax","rng_int","radarTimestamp","latitudeAzShearMax","longitudeAzShearMax","distToAzShearMax","AzShear_max","AzShear_mean","AzShear_min","AzShear_25th_percentile","AzShear_median","AzShear_75th_percentile","DivShear_max","DivShear_mean","DivShear_min","DivShear_25th_percentile","DivShear_median","DivShear_75th_percentile","PhiDP_AzGradient_max","PhiDP_AzGradient_mean","PhiDP_AzGradient_min","PhiDP_AzGradient_25th_percentile","PhiDP_AzGradient_median","PhiDP_AzGradient_75th_percentile","PhiDP_RanGradient_max","PhiDP_RanGradient_mean","PhiDP_RanGradient_min","PhiDP_RanGradient_25th_percentile","PhiDP_RanGradient_median","PhiDP_RanGradient_75th_percentile","PhiDP_Gradient_max","PhiDP_Gradient_mean","PhiDP_Gradient_min","PhiDP_Gradient_25th_percentile","PhiDP_Gradient_median","PhiDP_Gradient_75th_percentile","PhiDP_MedianFiltered_max","PhiDP_MedianFiltered_mean","PhiDP_MedianFiltered_min","PhiDP_MedianFiltered_25th_percentile","PhiDP_MedianFiltered_median","PhiDP_MedianFiltered_75th_percentile","Reflectivity_AzGradient_max","Reflectivity_AzGradient_mean","Reflectivity_AzGradient_min","Reflectivity_AzGradient_25th_percentile","Reflectivity_AzGradient_median","Reflectivity_AzGradient_75th_percentile","Reflectivity_RanGradient_max","Reflectivity_RanGradient_mean","Reflectivity_RanGradient_min","Reflectivity_RanGradient_25th_percentile","Reflectivity_RanGradient_median","Reflectivity_RanGradient_75th_percentile","Reflectivity_Gradient_max","Reflectivity_Gradient_mean","Reflectivity_Gradient_min","Reflectivity_Gradient_25th_percentile","Reflectivity_Gradient_median","Reflectivity_Gradient_75th_percentile","Reflectivity_MedianFiltered_max","Reflectivity_MedianFiltered_mean","Reflectivity_MedianFiltered_min","Reflectivity_MedianFiltered_25th_percentile","Reflectivity_MedianFiltered_median","Reflectivity_MedianFiltered_75th_percentile","RhoHV_AzGradient_max","RhoHV_AzGradient_mean","RhoHV_AzGradient_min","RhoHV_AzGradient_25th_percentile","RhoHV_AzGradient_median","RhoHV_AzGradient_75th_percentile","RhoHV_RanGradient_max","RhoHV_RanGradient_mean","RhoHV_RanGradient_min","RhoHV_RanGradient_25th_percentile","RhoHV_RanGradient_median","RhoHV_RanGradient_75th_percentile","RhoHV_Gradient_max","RhoHV_Gradient_mean","RhoHV_Gradient_min","RhoHV_Gradient_25th_percentile","RhoHV_Gradient_median","RhoHV_Gradient_75th_percentile","RhoHV_MedianFiltered_max","RhoHV_MedianFiltered_mean","RhoHV_MedianFiltered_min","RhoHV_MedianFiltered_25th_percentile","RhoHV_MedianFiltered_median","RhoHV_MedianFiltered_75th_percentile","SpectrumWidth_AzGradient_max","SpectrumWidth_AzGradient_mean","SpectrumWidth_AzGradient_min","SpectrumWidth_AzGradient_25th_percentile","SpectrumWidth_AzGradient_median","SpectrumWidth_AzGradient_75th_percentile","SpectrumWidth_RanGradient_max","SpectrumWidth_RanGradient_mean","SpectrumWidth_RanGradient_min","SpectrumWidth_RanGradient_25th_percentile","SpectrumWidth_RanGradient_median","SpectrumWidth_RanGradient_75th_percentile","SpectrumWidth_Gradient_max","SpectrumWidth_Gradient_mean","SpectrumWidth_Gradient_min","SpectrumWidth_Gradient_25th_percentile","SpectrumWidth_Gradient_median","SpectrumWidth_Gradient_75th_percentile","SpectrumWidth_MedianFiltered_max","SpectrumWidth_MedianFiltered_mean","SpectrumWidth_MedianFiltered_min","SpectrumWidth_MedianFiltered_25th_percentile","SpectrumWidth_MedianFiltered_median","SpectrumWidth_MedianFiltered_75th_percentile","Vrot","Vrot_Distance","Velocity_Gradient_max","Velocity_Gradient_mean","Velocity_Gradient_min","Velocity_Gradient_25th_percentile","Velocity_Gradient_median","Velocity_Gradient_75th_percentile","Velocity_MedianFiltered_max","Velocity_MedianFiltered_mean","Velocity_MedianFiltered_min","Velocity_MedianFiltered_25th_percentile","Velocity_MedianFiltered_median","Velocity_MedianFiltered_75th_percentile","Zdr_AzGradient_max","Zdr_AzGradient_mean","Zdr_AzGradient_min","Zdr_AzGradient_25th_percentile","Zdr_AzGradient_median","Zdr_AzGradient_75th_percentile","Zdr_RanGradient_max","Zdr_RanGradient_mean","Zdr_RanGradient_min","Zdr_RanGradient_25th_percentile","Zdr_RanGradient_median","Zdr_RanGradient_75th_percentile","Zdr_Gradient_max","Zdr_Gradient_mean","Zdr_Gradient_min","Zdr_Gradient_25th_percentile","Zdr_Gradient_median","Zdr_Gradient_75th_percentile","Zdr_MedianFiltered_max","Zdr_MedianFiltered_mean","Zdr_MedianFiltered_min","Zdr_MedianFiltered_25th_percentile","Zdr_MedianFiltered_median","Zdr_MedianFiltered_75th_percentile"]]
   df.to_csv(p, index = False, na_rep=-99900)

files = glob.glob("/Users/thea.sandmael/data/StormReports/*/*r2500.csv")
dfs = [pd.read_csv(file, encoding="utf8", na_values=[-99900,"-99900"], low_memory=False)
             for file in files if file[-4:] == ".csv"]
for p in paths:
   df = pd.read_csv(p, encoding="utf8", na_values=[-99900, "-99900"])
   corrfile = [file for file in pathsexp if p[p.rfind('/')+1:p.rfind('/')+5] in file][0]
   dfexp = pd.read_csv(corrfile, encoding="utf8", na_values=[-99900, "-99900"])
   dfexp.rename(columns={'minutesFromTornado': 'minutesFromTornado_exp', 'distanceToNearestTornadoWithin1Hr': 'distanceToNearestTornadoWithin1Hr_exp'}, inplace=True)
   dfh = df[df["hail"] == 1].copy()
   df.loc[df["hail"] == 1, "magnitude"] = [dfexp[dfexp["stormEventsReportID"] == id]["magnitude"].values[0] for id in dfh["stormEventsReportID"]]
   df_merged = df.merge(dfexp[['stormEventsReportID', 'timestamp', 'minutesFromTornado_exp', 'distanceToNearestTornadoWithin1Hr_exp']],
                        on=['stormEventsReportID', 'timestamp'],
                        how='left')
   df["minutesFromTornado"] = df_merged["minutesFromTornado_exp"]
   df["distanceToNearestTornadoWithin1Hr"] = df_merged["distanceToNearestTornadoWithin1Hr_exp"]
   if "IDwithOneTor" in df.columns:
      df.drop(columns = ["IDwithOneTor"], inplace=True)
   dfs = pd.concat(dfs, ignore_index=True)
dfs.to_csv(p, index = False, na_rep=-99900)  

subdirs = listdir(indir)

subdirs.remove(".DS_Store")

files = listdir("{}/{}".format(indir, subdirs[6]))

files.remove(".DS_Store")

files.sort()

df = pd.DataFrame()

dfs = [pd.read_csv("{}/{}/{}".format(indir, subdirs[6], file), encoding='utf8')
       for file in files if file[-4:] == ".csv"]

for dfc in dfs:
   dfc.dropna(axis = 0, how = 'all', inplace = True)
   dfc.rename(columns=lambda x: re.sub(r'.*lat.*', 'latitude', x, flags=re.IGNORECASE), inplace = True)
   dfc.rename(columns=lambda x: re.sub(r'.*lon.*', 'longitude', x, flags=re.IGNORECASE), inplace = True)
   dfc.rename(columns=lambda x: re.sub(r'.*time.*', 'timestamp', x, flags=re.IGNORECASE), inplace = True)
   dfc.rename(columns=lambda x: re.sub(r'.*type.*', 'stormType', x, flags=re.IGNORECASE), inplace = True)
   dfc.rename(columns=lambda x: re.sub(r'.*mode.*', 'stormType', x, flags=re.IGNORECASE), inplace = True)
   dfc.rename(columns=lambda x: re.sub(r'.*pre.*', 'minPreTornado', x, flags=re.IGNORECASE), inplace = True)
   dfc.rename(columns=lambda x: re.sub(r'.*until.*', 'minPreTornado', x, flags=re.IGNORECASE), inplace = True)
   dfc.rename(columns=lambda x: re.sub(r'.*post.*', 'minPostTornado', x, flags=re.IGNORECASE), inplace = True)
   dfc.rename(columns=lambda x: re.sub(r'.*ID.*', 'stormID', x, flags=re.IGNORECASE), inplace = True)
   dfc.rename(columns=lambda x: re.sub(r'.*produce.*', 'previousTornado', x, flags=re.IGNORECASE), inplace = True)
   if "radar" in dfc.columns:
      dfc.drop(labels=["radar","rangeKm"],axis=1,inplace=True)
   if "stormID" not in dfc.columns:
      dfc["stormID"] = [-99900 for x in dfc["timestamp"]]
   else:   
      ids = ["{}-{}".format(timestamp[:-7], id) for timestamp, id in zip(dfc["timestamp"], dfc["stormID"])]
      dfc["stormID"] = ids

indir = "/Users/thea.sandmael/data/pretornadic/pretornadic_expanded"
outdir = "/Users/thea.sandmael/data/pretornadic/pretornadic_expanded_renum"

files = listdir(indir)

files.remove(".DS_Store")

files.sort()

dfs = [pd.read_csv("{}/{}".format(indir, file), encoding='utf8')
       for file in files if file[-4:] == ".csv"]

for dfc, f in zip(tqdm(dfs), files):
   ids = ["{}-{}".format(timestamp[:-7], dfc[dfc["stormID"] == id]["tornadoID"].values[0]) for timestamp, id in zip(dfc["timestamp"], dfc["stormID"])]
   dfc["stormIDnew"] = ids
   dfc.to_csv(path_or_buf = str('{}/{}'.format(outdir,f)), index = False, na_rep = -99900)

result = pd.concat(dfs, ignore_index=True)

idspath = '/Users/thea.sandmael/data/ids.csv'
dfid = pd.read_csv(idspath, encoding='ISO-8859-1')
dfid["newIDs"] = [id if id == "-99900" or len(result[result["stormID"] == id]["stormIDnew"].values) == 0 else result[result["stormID"] == id]["stormIDnew"].values[0] for id in dfid["stormID"]]
dfid.to_csv(path_or_buf = "newIDs.csv", index = False, na_rep = -99900)

idspath = '/Users/thea.sandmael/data/pretornadic/2016_pretornadic.csv'
dfid = pd.read_csv(idspath, encoding='utf8')
dfid.sort_values(by=["stormID","timestamp"], inplace=True)
ids = ["{}-{}".format(timestamp[:-7], dfid[dfid["stormID"] == id]["tornadoID"].values[0]) for timestamp, id in zip(dfid["timestamp"], dfid["stormID"])]
dfid["newIDs"] = ids
dfid.sort_values(by=["newIDs","timestamp"], inplace=True)
dfid.to_csv(path_or_buf = "/Users/thea.sandmael/data/pretornadic/2016_pretornadic.csv", index = False, na_rep = -99900)

>>> test = [" ".join(map(str, (dftor[dftor["beginTimestamp"] == t]["oneTorID"].values).tolist())) for t in df["timestamp"]]
>>> df["tornadoID"]=test
>>> df.to_csv(path_or_buf = "/Users/thea.sandmael/data/TCtorIDs.csv", index = False, na_rep = -99900)
>>> infile = '/Users/thea.sandmael/data/tc_reports/1995-2023_TC_TornadoesSPC.csv'
>>> df = pd.read_csv(infile, encoding='utf8', na_values=-99900, low_memory=False)
>>> df = pd.read_csv(infile, encoding='utf8', na_values=-99900, low_memory=False)
>>> df["beginUnix"]      = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in df["beginTimestamp"]]
>>> from calendar import timegm
>>> df["beginUnix"]      = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in df["beginTimestamp"]]
>>> df["duration"] = [dftor[dftor["stormEventsReportID"] == id]["duration"].values[0] if not pd.isnull(id) else np.nan for id in df["stormEventsReportID"]]
Traceback (most recent call last):
  File "/Users/thea.sandmael/Library/Python/3.9/lib/python/site-packages/pandas/core/indexes/base.py", line 3805, in get_loc
    return self._engine.get_loc(casted_key)
  File "index.pyx", line 167, in pandas._libs.index.IndexEngine.get_loc
  File "index.pyx", line 196, in pandas._libs.index.IndexEngine.get_loc
  File "pandas/_libs/hashtable_class_helper.pxi", line 7081, in pandas._libs.hashtable.PyObjectHashTable.get_item
  File "pandas/_libs/hashtable_class_helper.pxi", line 7089, in pandas._libs.hashtable.PyObjectHashTable.get_item
KeyError: 'duration'

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
  File "<stdin>", line 1, in <module>
  File "<stdin>", line 1, in <listcomp>
  File "/Users/thea.sandmael/Library/Python/3.9/lib/python/site-packages/pandas/core/frame.py", line 4102, in __getitem__
    indexer = self.columns.get_loc(key)
  File "/Users/thea.sandmael/Library/Python/3.9/lib/python/site-packages/pandas/core/indexes/base.py", line 3812, in get_loc
    raise KeyError(key) from err
KeyError: 'duration'
>>> df["durationMin"] = [dftor[dftor["stormEventsReportID"] == id]["durationMin"].values[0] if not pd.isnull(id) else np.nan for id in df["stormEventsReportID"]]
>>> df["endUnix"] = [np.nan if pd.isnull(d) else b+(d*60) for d, b in zip(df["durationMin"], df["beginUnix"])]
>>> df["endUnix"]
0       8.023164e+08
1       8.023383e+08
2       8.023404e+08
3       8.023434e+08
4       8.023518e+08
            ...     
1778    1.693436e+09
1779    1.693438e+09
1780    1.693438e+09
1781    1.693448e+09
1782    1.695469e+09
Name: endUnix, Length: 1783, dtype: float64
>>> df["endTimestamp"]      = [time.strftime("%Y%m%d-%H%M", time.gmtime(t)) for t in df["endUnix"]]
Traceback (most recent call last):
  File "<stdin>", line 1, in <module>
  File "<stdin>", line 1, in <listcomp>
ValueError: Invalid value NaN (not a number)
>>> df["endTimestamp"]      = [np.nan ifpd.isnull(t) else time.strftime("%Y%m%d-%H%M", time.gmtime(t)) for t in df["endUnix"]]
  File "<stdin>", line 1
    df["endTimestamp"]      = [np.nan ifpd.isnull(t) else time.strftime("%Y%m%d-%H%M", time.gmtime(t)) for t in df["endUnix"]]
                                      ^
SyntaxError: invalid syntax
>>> df["endTimestamp"]      = [np.nan if pd.isnull(t) else time.strftime("%Y%m%d-%H%M", time.gmtime(t)) for t in df["endUnix"]]
>>> df["endTimestamp"]      
0       19950605-0140
1       19950605-0745
2       19950605-0820
3       19950605-0910
4       19950605-1130
            ...      
1778    20230830-2247
1779    20230830-2327
1780    20230830-2335
1781    20230831-0214
1782    20230923-1138
Name: endTimestamp, Length: 1783, dtype: object
>>> df.to_csv(path_or_buf = "/Users/thea.sandmael/data/TCtors.csv", index = False, na_rep = -99900)

df = pd.concat(dfs, ignore_index=True)
df["minPreTornado"] = [int(minPreTornado) for minPreTornado in df["minPreTornado"]]
df["minPostTornado"] = [int(minPostTornado) for minPostTornado in df["minPostTornado"]]
df["year"]  = [timestamp[:4] for timestamp in df["timestamp"]]
df["month"] = [timestamp[4:6] for timestamp in df["timestamp"]]
df["day"]   = [timestamp[6:8] for timestamp in df["timestamp"]]
df["time"]  = [timestamp[-4:] for timestamp in df["timestamp"]]

df = df[['timestamp', 'year', 'month', 'day',
       'time', 'longitude', 'latitude', 'stormID', 'stormType', 'minPreTornado',
       'previousTornado', 'minPostTornado']]

dfr = pd.read_csv(radarFilePath,encoding='ISO-8859-1')

lats, lons, radars, dates = readRadarCSV(radarFilePath, '', '', '')

radarInfo = [list([icao, lat, lon, date]) for icao, lat, lon, date in zip(radars, lats, lons, dates)]

distdiff = [sorted([[calculateDist(lat, lon, info[1], info[2]), info[0]]
                  if ((calculateDist(lat, lon, info[1], info[2]) <= 300)
                  and (info[3] <= int(timestamp[0:8])))
                  else [99900, "-99900"] for info in radarInfo])
                  for lat, lon, timestamp
                  in zip(tqdm(df[df.columns[np.where(df.columns.str.contains("lat",  case = False))[0][0]]]),
                         df[df.columns[np.where(df.columns.str.contains("lon",       case = False))[0][0]]],
                         df[df.columns[np.where(df.columns.str.contains("timestamp", case = False))[0][0]]])]   

radars = [distdiff[i][0][1] for i in range(len(distdiff))]
df["radar"]   = radars
df["rangeKm"] = [distdiff[i][0][0] for i in range(len(distdiff))]
ind = [i for i in range(len(radars)) if radars[i] == "-99900"]
df.drop(ind, inplace = True)

df["season"] = ['MAM' if int(month) in range(3,6) else 'JJA' if int(month) in range(6,9) else 'SON' if int(month) in range(6,9) else 'DJF' for month in df['month']]

radarFilePath = "/Users/thea.sandmael/Downloads/nexrad-stations.csv"
cwafile = "/Users/thea.sandmael/Downloads/w_10nv20/w_10nv20.shp"
stfile = "/Users/thea.sandmael/Downloads/cb_2018_us_state_500k/cb_2018_us_state_500k.shp"
cofile = "/Users/thea.sandmael/Downloads/cb_2018_us_county_5m/cb_2018_us_county_5m.shp"
mzfile = "/Users/thea.sandmael/Downloads/mz30mr21/mz30mr21.shp"
cwash = gpd.read_file(cwafile)
stsh = gpd.read_file(stfile)
cosh = gpd.read_file(cofile)
mzsh = gpd.read_file(mzfile)

points = [Point(lon, lat) for lon, lat in zip(df["longitude"],df["latitude"])]
cwapolys = cwash["geometry"]
stpolys = stsh["geometry"]
copolys = cosh["geometry"]
mzpolys = mzsh["geometry"]

states = []
counties = []
cwas = []
nwsregions = []

for p in tqdm(points):
   for i in stpolys.index:
      if stpolys[i].contains(p):
         statestemp = stsh["NAME"][i]
         for j in cosh[cosh["STATEFP"] == stsh["STATEFP"][i]].index:
            if copolys[j].contains(p):
               countiestemp = cosh["NAME"][j]
               break
            if j == copolys.index.stop-1:
               countiestemp = "County not found"
         break
      if i == stpolys.index.stop-1:
         for j in mzpolys.index:
            if mzpolys[j].contains(p):
               statestemp = "Body of water"
               countiestemp = mzsh["NAME"][j]
               cwatemp = mzsh["WFO"][j]
               regi = cwash[cwash["CWA"] == mzsh["WFO"][j]].index
               nwsregionstemp = cwash["Region"][regi[0]]
               break
            if j == mzpolys.index.stop-1:
               statestemp = -99900
               countiestemp = -99900
               cwatemp = -99900
               nwsregionstemp = -99900
   for c in cwapolys.index:
      if cwapolys[c].contains(p):
         cwatemp = cwash["CWA"][c]
         nwsregionstemp = cwash["Region"][c]
         break
   states.append(statestemp)
   counties.append(countiestemp)
   cwas.append(cwatemp)
   nwsregions.append(nwsregionstemp)


df["CWA"] = cwas
df["NWSregion"]  = nwsregions
df["county"]  = counties
df["state"]  = states
radarInfo = [list([x, y]) for x, y in zip(dfr['CWA'], dfr['REGION'])]
radarInfo.sort()
radarInfotemp = list(radarInfo for radarInfo,_ in itertools.groupby(radarInfo))
radarInfo = {x: y for x, y in radarInfotemp}

df["region"] = [radarInfo[c] if c != -99900 else -99900 for c in df['CWA']]

fileName = df["year"][0]

df = df[['timestamp', 'year', 'month', 'day','time', 'longitude', 'latitude', 'stormID', 'stormType', 'minPreTornado','previousTornado', 'minPostTornado','season','CWA','NWSregion','county','state','region','radar','rangeKm']]

df.to_csv(path_or_buf = str('{}/{}_pretornadic.csv'.format(outdir, fileName)), index = False)

df = pd.concat(dfs, ignore_index=True)


df.rename(columns=lambda x: re.sub(r'.*lat.*', 'latitude', x, flags=re.IGNORECASE), inplace = True)
df.rename(columns=lambda x: re.sub(r'.*lon.*', 'longitude', x, flags=re.IGNORECASE), inplace = True)
df.rename(columns=lambda x: re.sub(r'.*time.*', 'timestamp', x, flags=re.IGNORECASE), inplace = True)
df.rename(columns=lambda x: re.sub(r'.*type.*', 'stormType', x, flags=re.IGNORECASE), inplace = True)
df.rename(columns=lambda x: re.sub(r'.*mode.*', 'stormType', x, flags=re.IGNORECASE), inplace = True)
df.rename(columns=lambda x: re.sub(r'.*pre.*', 'minPreTornado', x, flags=re.IGNORECASE), inplace = True)
df.rename(columns=lambda x: re.sub(r'.*until.*', 'minPreTornado', x, flags=re.IGNORECASE), inplace = True)
df.rename(columns=lambda x: re.sub(r'.*post.*', 'minPostTornado', x, flags=re.IGNORECASE), inplace = True)
df.rename(columns=lambda x: re.sub(r'.*ID.*', 'stormID', x, flags=re.IGNORECASE), inplace = True)
df.rename(columns=lambda x: re.sub(r'.*produce.*', 'previousTornado', x, flags=re.IGNORECASE), inplace = True)

modemap = {"{},{}".format(lat,lon): mode for mode, lat, lon in zip(df["storm_mode"], df["latitude"], df["longitude"])}

mode = [modemap["{},{}".format(lat,lon)] for lat, lon in zip(df["latitude"], df["longitude"])]   

def calculateDist(lat1, lon1, lat2, lon2):
   rlat1 = radians(float(lat1))
   rlon1 = radians(float(lon1))
   rlat2 = radians(float(lat2))
   rlon2 = radians(float(lon2))
   
   dlon = rlon2 - rlon1
   dlat = rlat2 - rlat1
   
   a = sin(0.5 * dlat)**2 + cos(rlat1) * cos(rlat2) * sin(0.5 * dlon)**2
   c = 2 * atan2(sqrt(a), sqrt(1 - a))
   
   distance = 6373.0 * c
   
   return distance

def readRadarCSV(radarFile, latName, lonName, radarName):
   try:
      rdf = pd.read_csv(radarFile, encoding = "ISO-8859-1")
   except OSError as err:
      print("Unable to read {}.".format(radarFile,err))
      sys.exit(1)
   if (latName != '') and (latName in rdf):
      lats = rdf[latName]
   elif "lat" in rdf:
      lats = rdf["lat"]
   elif "LAT" in rdf:
      lats = rdf["LAT"]
   elif "latitude" in rdf:
      lats = rdf["latitude"]
   elif "LATITUDE" in rdf:
      lats = rdf["LATITUDE"]
   elif "lats" in rdf:
      lats = rdf["lats"]
   elif "LATS" in rdf:
      lats = rdf["LATS"]
   elif "latitudes" in rdf:
      lats = rdf["latitudes"]
   elif "LATITUDES" in rdf:
      lats = rdf["LATITUDES"]
   else:
      print("Latitude column not found in {}.".format(radarFile))
      sys.exit(1)
   if (lonName != '') and (lonName in rdf):
      lons = rdf[lonName]
   elif "lon" in rdf:
      lons = rdf["lon"]
   elif "LON" in rdf:
      lons = rdf["LON"]
   elif "longitude" in rdf:
      lons = rdf["longitude"]
   elif "LONGITUDE" in rdf:
      lons = rdf["LONGITUDE"]
   elif "lons" in rdf:
      lons = rdf["lons"]
   elif "LATS" in rdf:
      lons = rdf["LATS"]
   elif "longitudes" in rdf:
      lons = rdf["longitudes"]
   elif "LONGITUDES" in rdf:
      lons = rdf["LONGITUDES"]
   else:
      print("Longitude column not found in {}.".format(radarFile))
      sys.exit(1)
   if (radarName != '') and (radarName in rdf):
      rads = rdf[radarName]
   elif "rda_id" in rdf:
      rads = rdf["rda_id"]
   elif "ICAO" in rdf:
      rads = rdf["ICAO"]
   else:
      print("Radar ID column not found in {}.".format(radarFile))
      sys.exit(1)
   try:
      dates = rdf["DUALPOL_DATE"]
   except:
      print("Cannot find DUALPOL_DATE in columns in {}.\nExiting.".format(radarFile))
      exit()
   return lats, lons, rads, dates

from treeinterpreter import treeinterpreter as ti
from sklearn.ensemble import RandomForestRegressor
from sklearn.tree import DecisionTreeRegressor
import numpy as np
import pandas as pd

rfpath = "NTDArandomForest_6047_falsealarms.pkl"
rf = pd.read_pickle(rfpath)

predictors = ["RangeInterval","AzShear_max","AzShear_min","AzShear_25th_percentile",
                 "AzShear_median","DivShear_max","DivShear_min","DivShear_median",
                 "DivShear_75th_percentile","PhiDP_AzGradient_median",
                 "PhiDP_RanGradient_min","PhiDP_RanGradient_25th_percentile",
                 "PhiDP_RanGradient_median","PhiDP_RanGradient_75th_percentile",
                 "PhiDP_Gradient_max","PhiDP_Gradient_min","PhiDP_Gradient_median",
                 "PhiDP_MedianFiltered_max","PhiDP_MedianFiltered_min",
                 "Reflectivity_AzGradient_max","Reflectivity_AzGradient_min",
                 "Reflectivity_AzGradient_median","Reflectivity_RanGradient_min",
                 "Reflectivity_RanGradient_median","Reflectivity_Gradient_max",
                 "Reflectivity_Gradient_min","Reflectivity_MedianFiltered_max",
                 "Reflectivity_MedianFiltered_min","RhoHV_AzGradient_25th_percentile",
                 "RhoHV_AzGradient_median","RhoHV_AzGradient_75th_percentile",
                 "RhoHV_RanGradient_median","RhoHV_Gradient_max","RhoHV_Gradient_min",
                 "RhoHV_MedianFiltered_max","RhoHV_MedianFiltered_min",
                 "RhoHV_MedianFiltered_median","SpectrumWidth_AzGradient_min",
                 "SpectrumWidth_AzGradient_25th_percentile",
                 "SpectrumWidth_AzGradient_median",
                 "SpectrumWidth_AzGradient_75th_percentile",
                 "SpectrumWidth_RanGradient_min",
                 "SpectrumWidth_RanGradient_25th_percentile",
                 "SpectrumWidth_RanGradient_median",
                 "SpectrumWidth_RanGradient_75th_percentile",
                 "SpectrumWidth_Gradient_min","SpectrumWidth_MedianFiltered_max",
                 "SpectrumWidth_MedianFiltered_min","Velocity_Gradient_min",
                 "Velocity_Gradient_25th_percentile","Velocity_MedianFiltered_absmax",
                 "Velocity_MedianFiltered_absmin","Velocity_MedianFiltered_median",
                 "Zdr_AzGradient_median","Zdr_RanGradient_min",
                 "Zdr_RanGradient_25th_percentile","Zdr_RanGradient_median",
                 "Zdr_RanGradient_75th_percentile","Zdr_Gradient_min",
                 "Zdr_MedianFiltered_max","Zdr_MedianFiltered_min",
                 "Zdr_MedianFiltered_median"]
dataset1 = "2017-2018_tornadoes_probs_mode_discrete.csv"
dataset2 = "2017-2018_tornadoes_probs_mode_linear.csv"
df1 = pd.read_csv(dataset1, encoding='ISO-8859-1', low_memory=False)
df2 = pd.read_csv(dataset2, encoding='ISO-8859-1', low_memory=False)

missPred = set(predictors) - set(df1.columns)
for m in missPred:
   if m == "Velocity_MedianFiltered_max" or m == "Velocity_MedianFiltered_min":
      n = m.replace("MedianFiltered_", "MedianFiltered_abs")
      df1[m] = df1[n]
   elif m == "Velocity_MedianFiltered_absmax" or m == "Velocity_MedianFiltered_absmin":
      n = m.replace("abs", "")
      df1[m] = df1[n]
   elif m == "RangeInterval":
      df1[m] = df1["rng_int"]
   else:
      print("Missing predictor {}".format(m))

missPred = set(predictors) - set(df2.columns)
for m in missPred:
   if m == "Velocity_MedianFiltered_max" or m == "Velocity_MedianFiltered_min":
      n = m.replace("MedianFiltered_", "MedianFiltered_abs")
      df2[m] = df2[n]
   elif m == "Velocity_MedianFiltered_absmax" or m == "Velocity_MedianFiltered_absmin":
      n = m.replace("abs", "")
      df2[m] = df2[n]
   elif m == "RangeInterval":
      df2[m] = df2["rng_int"]
   else:
      print("Missing predictor {}".format(m))

prediction1, bias1, contributions1 = ti.predict(rf,df1[predictors])
prediction2, bias2, contributions2 = ti.predict(rf,df2[predictors])

totalc1 = np.mean(contributions1, axis=0)
totalc2 = np.mean(contributions2, axis=0)

importance_diff = totalc1 - totalc2
importance_diff = abs(totalc1) - abs(totalc2)

test = [y[0] for y in importance_diff]
importance_diff = test

for c, feature in sorted(zip(importance_diff, 
                             predictors), reverse=True):
   print("{},{}".format(feature, c))

#for i in range(len(df)):
#    print("Instance", i)
#    print("Bias (trainset mean)", bias1[i])
#    print("Feature contributions:")
#    for c, feature in sorted(zip(contributions1[i], 
#                                 predictors), 
#                             key=lambda x: -abs(x[0])):
#        print(feature, c)
#    print ("-"*20)

#disc = 1
#lin = 2