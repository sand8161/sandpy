#############################################################################
#
# Reads NWS warning WKT CSVs from year-based folders and creates a 5x5km density grid
#
# Example command: python gridWarnings.py /path/to/output /Users/thea.sandmael/data/NWS_warnings 2007 -e 2010
#
# Author:    Thea Sandmael - 20260825
# Last Edit: Thea Sandmael - 20260825
#
#############################################################################

import pandas as pd
import geopandas as gpd
from shapely.geometry import box
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import argparse
import sys
import re
from os import path, makedirs

def main(years, warningDir, outputDir, outputFile='', fileSuffix='_warnings_withText_tags_pop_rep.csv', countyShapefile=''):
   print(f"Initializing density mapping for years: {years}")
   
   # SAFEGUARD: If the user passed a path ending in a year, strip it back to the base directory
   if re.search(r'/\d{4}/?$', warningDir):
      warningDir = path.dirname(warningDir.rstrip('/'))
      print(f"Adjusted base directory to: {warningDir}")

   gdfs = []
   
   # ---------------------------------------------------------
   # 1. Load Data
   # ---------------------------------------------------------
   for year in years:
      filename = f"{year}{fileSuffix}"
      filepath = path.join(warningDir, str(year), filename)
      
      if path.exists(filepath):
         print(f"Loading {filepath}...")
         df = pd.read_csv(filepath, na_values=[-99900,"-99999"], low_memory=False)
         
         if 'geometry' in df.columns: # Update 'geometry' to your actual geometry column name
            # FASTER VECTORIZED LOADING
            gdf = gpd.GeoDataFrame(df, geometry=gpd.GeoSeries.from_wkt(df['geometry']), crs="EPSG:4326")
            # FILTER: Only keep Tornado warnings (TOR)
            if 'PRODUCT' in gdf.columns:
               gdf = gdf[gdf['PRODUCT'] == 'TOR']
               print(f"  Filtered to {len(gdf)} TOR warnings.")
            else:
               print(f"  Warning: 'PRODUCT' column not found in {filepath}. Cannot filter.")
            # Only append if the filtered dataframe isn't empty
            if not gdf.empty:
               gdfs.append(gdf)
         else:
            print(f"Error: 'geometry' not found in {filepath}. Please update the script with the correct column name.")
            return
      else:
         print(f"Warning: {filepath} not found. Skipping year {year}.")

   if not gdfs:
      print("No data found for the specified years. Exiting.")
      return

   gdf_combined = pd.concat(gdfs, ignore_index=True)

   # ---------------------------------------------------------
   # 1b. Limit dataset to CONUS
   # ---------------------------------------------------------
   # Approximate CONUS bounding box in WGS84 (lon/lat)
   conus_bbox_wgs84 = box(-125.0, 24.0, -66.5, 50.0)
   pre_filter_count = len(gdf_combined)
   gdf_combined = gdf_combined[gdf_combined.intersects(conus_bbox_wgs84)].copy()
   print(f"Filtered to CONUS: {len(gdf_combined)} of {pre_filter_count} TOR warnings retained.")

   if gdf_combined.empty:
      print("No CONUS TOR warning geometries found for the specified years. Exiting.")
      return

   # ---------------------------------------------------------
   # 2. Reproject to a Metric Coordinate System
   # ---------------------------------------------------------
   print("Reprojecting data to metric CRS (EPSG:3857)...")
   gdf_metric = gdf_combined.to_crs(epsg=3857)

   # ---------------------------------------------------------
   # 3. Create the 5x5 km Grid
   # ---------------------------------------------------------
   xmin, ymin, xmax, ymax = gdf_metric.total_bounds
   grid_size = 5000 

   print("Generating 5x5 km grid...")
   grid_cells = []
   for x0 in np.arange(xmin, xmax, grid_size):
      for y0 in np.arange(ymin, ymax, grid_size):
         x1 = x0 + grid_size
         y1 = y0 + grid_size
         grid_cells.append(box(x0, y0, x1, y1))

   grid = gpd.GeoDataFrame(geometry=grid_cells, crs=gdf_metric.crs)

   # ---------------------------------------------------------
   # 4. Count Polygon Overlaps per Grid Cell
   # ---------------------------------------------------------
   print("Performing spatial join to count overlaps...")
   joined = gpd.sjoin(grid, gdf_metric, how='left', predicate='intersects')

   joined['hit'] = joined['index_right'].notna().astype(int)
   density_counts = joined.groupby(joined.index)['hit'].sum()
   
   # DIVIDE BY THE NUMBER OF YEARS TO GET THE YEARLY AVERAGE
   grid['yearly_avg'] = density_counts / len(years)

   # Population-weighted overlap metric:
   # per grid cell, sum populationCount_2pt5_min for intersecting warning polygons,
   # then divide by number of years to get an average yearly affected population value.
   if 'populationCount_2pt5_min' in joined.columns:
      joined['populationCount_2pt5_min'] = pd.to_numeric(joined['populationCount_2pt5_min'], errors='coerce').fillna(0)
      pop_sums = joined.groupby(joined.index)['populationCount_2pt5_min'].sum()
      grid['yearly_pop_avg'] = pop_sums / len(years)
   else:
      print("Warning: 'populationCount_2pt5_min' not found. Population plot will be empty.")
      grid['yearly_pop_avg'] = 0

   # False alarm metric (TOR warning with tornado == 0)
   if 'tornado' in joined.columns:
      tornado_vals = pd.to_numeric(joined['tornado'], errors='coerce')
      joined['false_alarm_hit'] = ((joined['index_right'].notna()) & (tornado_vals == 0)).astype(int)
      false_alarm_counts = joined.groupby(joined.index)['false_alarm_hit'].sum()
      grid['false_alarm_yearly_avg'] = false_alarm_counts / len(years)
   else:
      print("Warning: 'tornado' column not found. False alarm plot will be empty.")
      grid['false_alarm_yearly_avg'] = 0

   # Lead-time metric from tornadoOverallLeadTime
   # Handles values like "25;;29;;43" by taking the mean per warning polygon,
   # then averages those warning-level means per grid cell.
   if 'tornadoOverallLeadTime' in joined.columns:
      def parse_lead_time(value):
         if pd.isna(value):
            return np.nan
         if isinstance(value, (int, float, np.number)):
            return float(value)
         parts = [p.strip() for p in str(value).split(';;') if p.strip() != '']
         vals = []
         for p in parts:
            try:
               vals.append(float(p))
            except ValueError:
               continue
         if not vals:
            return np.nan
         return float(np.mean(vals))

      joined['warning_lead_time_mean'] = joined['tornadoOverallLeadTime'].apply(parse_lead_time)
      grid['avg_lead_time'] = joined.groupby(joined.index)['warning_lead_time_mean'].mean().fillna(0)
   else:
      print("Warning: 'tornadoOverallLeadTime' column not found. Lead-time plot will be empty.")
      grid['avg_lead_time'] = 0

   # ---------------------------------------------------------
   # 5. Export Output
   # ---------------------------------------------------------
   out_filename = outputFile if outputFile else f"{years[0]}-{years[-1]}_Tornado_Warning_Density_Grid.geojson"
   out_path = path.join(outputDir, out_filename)
   
   print(f"Saving grid with density counts to {out_path}...")
   grid.to_file(out_path, driver="GeoJSON")

   # ---------------------------------------------------------
   # 6. Visualize
   # ---------------------------------------------------------
   print("Rendering maps...")

   # Optional county layer (loaded once)
   counties = None
   if countyShapefile and path.exists(countyShapefile):
      print(f"Loading county background from {countyShapefile}...")
      counties = gpd.read_file(countyShapefile).to_crs(grid.crs)

   # Fixed CONUS extent in EPSG:3857 for consistent framing
   conus_bbox_metric = gpd.GeoSeries([box(-125.0, 24.0, -66.5, 50.0)], crs="EPSG:4326").to_crs(grid.crs)
   conus_xmin, conus_ymin, conus_xmax, conus_ymax = conus_bbox_metric.total_bounds

   def plot_metric(column_name, title_text, legend_label, pdf_path, cmap_name='YlOrRd', legend_in_millions=False, fixed_boundaries=None, rate_ticks=False):
      fig, ax = plt.subplots(1, 1, figsize=(14, 8), constrained_layout=True)

      if counties is not None:
         counties.plot(ax=ax, facecolor='none', edgecolor='darkgray', linewidth=0.05, zorder=2, alpha=0.5)

      plot_df = grid[grid[column_name] > 0]
      if plot_df.empty:
         print(f"No non-zero values for {column_name}; skipping plot.")
         plt.close(fig)
         return

      if fixed_boundaries is not None:
         boundaries = np.array(fixed_boundaries, dtype=float)
      else:
         max_bin = max(1, int(np.ceil(plot_df[column_name].max())))
         step = max(1, int(np.ceil(max_bin / 15)))
         boundaries = np.arange(0, max_bin + step, step)
         if boundaries[-1] < max_bin:
            boundaries = np.append(boundaries, max_bin)

      discrete_cmap = plt.get_cmap(cmap_name, len(boundaries) - 1)
      discrete_norm = mcolors.BoundaryNorm(boundaries, discrete_cmap.N, clip=True)

      plot_df.plot(
         column=column_name,
         cmap=discrete_cmap,
         norm=discrete_norm,
         linewidth=0.5,
         edgecolor='none',
         legend=True,
         ax=ax,
         zorder=1,
         alpha=0.8,
         legend_kwds={
            'label': legend_label,
            'ticks': boundaries[1:],
            'shrink': 0.72,
            'pad': 0.01
         }
      )

      # Optional: replace scientific notation with values in millions on colorbar
      if legend_in_millions and len(fig.axes) > 1:
         cbar_ax = fig.axes[-1]
         tick_vals = boundaries[1:]
         cbar_ax.set_yticks(tick_vals)
         cbar_ax.set_yticklabels([f"{v/1_000_000:.1f}M" for v in tick_vals])

      # Optional: clearer rate labels for yearly warning maps
      if rate_ticks and len(fig.axes) > 1:
         cbar_ax = fig.axes[-1]
         tick_vals = boundaries[1:]
         cbar_ax.set_yticks(tick_vals)
         tick_labels = []
         for v in tick_vals:
            if np.isclose(v, 0.1):
               tick_labels.append("0.1 (1/10 yr)")
            elif np.isclose(v, 0.2):
               tick_labels.append("0.2 (1/5 yr)")
            elif np.isclose(v, 0.5):
               tick_labels.append("0.5 (1/2 yr)")
            elif v < 1:
               tick_labels.append(f"{v:.2f}".rstrip('0').rstrip('.'))
            elif float(v).is_integer():
               tick_labels.append(f"{int(v)}")
            else:
               tick_labels.append(f"{v:.1f}")
         cbar_ax.set_yticklabels(tick_labels)

      ax.set_xlim([conus_xmin, conus_xmax])
      ax.set_ylim([conus_ymin, conus_ymax])
      ax.set_axis_off()
      ax.set_title(title_text)

      plt.savefig(pdf_path, format='pdf', bbox_inches='tight', pad_inches=0.1)
      print(f"Saved figure PDF to {pdf_path}")
      # plt.show()

   plot_stem = path.splitext(out_filename)[0]

   # Shared colorbar setup for "all warnings" and "false alarm warnings"
   nonzero_all = grid[grid['yearly_avg'] > 0]
   if not nonzero_all.empty:
      yearly_max = float(nonzero_all['yearly_avg'].max())

      # Force added granularity below 1/year:
      # 0.1 = one TOR per decade, 0.2 = one TOR per 5 years
      low_rate_bins = np.array([0.0, 0.1, 0.2, 0.5, 1.0])

      if yearly_max <= 1.0:
         shared_warning_boundaries = low_rate_bins
      else:
         high_max_int = int(np.ceil(yearly_max))
         high_step = max(1, int(np.ceil((high_max_int - 1) / 12)))
         high_bins = np.arange(1 + high_step, high_max_int + high_step, high_step, dtype=float)
         shared_warning_boundaries = np.unique(np.concatenate([low_rate_bins, high_bins, [float(high_max_int)]]))
   else:
      shared_warning_boundaries = np.array([0, 1])

   # Original density map
   plot_metric(
      'yearly_avg',
      f"5x5 km Grid Coverage Density for TOR Warnings ({years[0]}-{years[-1]})",
      "Average Yearly TOR Warnings",
      path.join(outputDir, f"{plot_stem}.pdf"),
      cmap_name='YlOrRd',
      fixed_boundaries=shared_warning_boundaries,
      rate_ticks=True
   )

   # Population-weighted map
   plot_metric(
      'yearly_pop_avg',
      f"5x5 km Population-Weighted TOR Warning ({years[0]}-{years[-1]})",
      "Average Yearly Population in TOR Warnings",
      path.join(outputDir, f"{plot_stem}_population.pdf"),
      cmap_name='YlGnBu',
      legend_in_millions=True
   )

   # False alarm map (tornado == 0)
   plot_metric(
      'false_alarm_yearly_avg',
      f"5x5 km Grid Coverage Density for False Alarm TOR Warning ({years[0]}-{years[-1]})",
      "Average Yearly False Alarm TOR Warnings",
      path.join(outputDir, f"{plot_stem}_false_alarm.pdf"),
      cmap_name='YlOrRd',
      fixed_boundaries=shared_warning_boundaries,
      rate_ticks=True
   )

   # Average lead-time map (minutes)
   plot_metric(
      'avg_lead_time',
      f"5x5 km Average TOR Lead Time ({years[0]}-{years[-1]})",
      "Average TOR Lead Time (minutes)",
      path.join(outputDir, f"{plot_stem}_lead_time.pdf"),
      cmap_name='PuBuGn'
   )

   print("Done!")

if __name__ == "__main__":    
   parser = argparse.ArgumentParser(description="Reads in NWS warning files from year-based subfolders and creates a 5x5km density map grid.")
   parser.add_argument("-c", metavar="countyShapefile", type=str, nargs="?", default='', help="Path to county shapefile for map background")    
   parser.add_argument("-e", metavar="endYear",         type=int, nargs="?", default=-1, help="Specify end year for year range. Start year will be what you specify in the required input.")    
   parser.add_argument("-o", metavar="outputFile",      type=str, nargs="?", default='', help="Output file name (default: [years]_TOR_Density_Grid.geojson)")    
   parser.add_argument("-s", metavar="fileSuffix",      type=str, nargs="?", default='_warnings_withText_tags_pop_rep.csv', help="Everything in the file name after the year")    
   
   # Required positional arguments
   parser.add_argument("outputDir",     type=str, nargs=1,   help="Output directory where the output file will be saved")
   parser.add_argument("stormDataDir",  type=str, nargs=1,   help="Base directory where storm reports are located")
   parser.add_argument("years",         type=int, nargs="+", help="Years to include for storm reports")
   
   args = parser.parse_args(sys.argv[1:])

   # Process year range
   if not args.e == -1 and len(args.years) == 1:
      years = list(range(args.years[0], args.e + 1))
   else:
      years = args.years

   # Check if the output directory exists
   if not path.exists(args.outputDir[0]):
      createDir = input("The directory {} does not exist. Would you like to create it? (y/n): ".format(args.outputDir[0])).strip().lower()
      if createDir == "y":
         try:
               makedirs(args.outputDir[0])
               print("Directory {} created successfully.".format(args.outputDir[0]))
         except Exception as e:
               print("An error occurred while creating the directory: {}".format(e))
               sys.exit()
      else:
         print("Directory creation was canceled. Restart with valid output directory. Exiting.")
         sys.exit()
         
   # Run main logic
   main(years, args.stormDataDir[0], args.outputDir[0], outputFile=args.o, fileSuffix=args.s, countyShapefile=args.c)