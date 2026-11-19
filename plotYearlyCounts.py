#############################################################################
#
#
#
# Example command: python 
#
# Author:    Thea Sandmael - 20260224
# Last edit: Thea Sandmael - 20260224
#
#############################################################################

import argparse
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.font_manager import FontProperties
from matplotlib.ticker import FuncFormatter
from mpl_toolkits.axes_grid1.inset_locator import inset_axes
from os import makedirs, path
from sys import argv

def main(file, outputFolder = "/Users/thea.sandmael/Pictures/NWSclimo"):
   try:
      df = pd.read_csv(file, encoding="utf8", na_values=[-99900, "-99900"], low_memory=False)
   except OSError as err:
      print("Error reading file {}:\n{}\nExiting.".format(file, err))
      exit()

   summary = df.iloc[-1].copy()
   df = df.iloc[:-1]
   extracols = {}
   for col in df.columns:
      if col != "year":
         extracols["{}_10yr".format(col)] = df[col].copy().rolling(10, center=True, min_periods=1).mean()
   df = pd.concat([df, pd.DataFrame(extracols)], axis = 1)
   df["year"] = df["year"].astype(int)
   # print(list(df.columns))

   fp = FontProperties(fname='/Users/thea.sandmael/Library/Fonts/Montserrat-Regular.ttf')
   plt.rcParams['text.usetex'] = False  # MathText (default)
   plt.rcParams.update({
   'font.family': 'Montserrat',
   'mathtext.fontset': 'custom',
   'mathtext.rm': 'Montserrat',
   'mathtext.it': 'Montserrat:italic',
   'mathtext.bf': 'Montserrat:bold',})
   plt.rcParams['font.weight'] = "regular"
   # plt.rcParams['font.size'] = 16
   plt.rcParams['axes.edgecolor'] = '#595959'       # axes spines
   plt.rcParams['axes.labelcolor'] = '#595959'      # axis labels
   plt.rcParams['xtick.color'] = '#595959'          # tick lines on x-axis
   plt.rcParams['ytick.color'] = '#595959'          # tick lines on y-axis
   plt.rcParams['xtick.labelcolor'] = '#595959'     # tick labels on x-axis
   plt.rcParams['ytick.labelcolor'] = '#595959'     # tick labels on y-axis
   plt.rcParams['axes.titlecolor'] = '#595959'      # title text color
   plt.rcParams['text.color'] = '#595959'           # default text color
   plt.rcParams['hatch.linewidth'] = 0.5
   plt.rcParams['legend.fontsize'] = 12

   plt.rcParams['axes.formatter.useoffset'] = False

   colors = ["#C9E5F2", "#B7DAEB", "#91C9E3", "#7BBDDB", #blues
             "#D5F2DD", "#B5EBC3", "#91E3A7", "#7BDB95", #greens
             "#F2D5DD", "#EBB7C5", "#E391A7", "#DB7B95", #pinks
             "#DADADA"]
   dark = ["#C24463", "#44C063", "#3C95C3"]

   fig, axes = plt.subplots(3, 1, figsize=(15,11), sharex=True)
   fig.canvas.mpl_connect('draw_event', autoCommaFormatting)
   labels = [["Spout", "Tornado", "Significant Tornado"][::-1], ["Hail (Unknown Size)", "Sub-Severe Hail", "Severe Hail", "Significant Hail"][::-1], ["Wind (Unknown Speed)", "Sub-Severe Wind", "Severe Wind", "Significant Wind"][::-1]]
   coloridxs = [[8, 9, 11][::-1], [12, 4, 5, 7][::-1], [12, 0, 1, 3][::-1]]
   cols = [["numAllSpoutReports","numNonSigAllTornadoes", "numSigAllTornadoes"][::-1],
           ["numUnknownHailReports", "numSubSevereHailReports", "numSevereHailReports", "numSigHailReports"][::-1],
           ["numUnknownWindReports", "numSubSevereWindReports", "numAllWindReports", "numSigWindReports"][::-1]]
   means = ["numAllTornadoes_10yr", "numAllHailReports_10yr", "numAllWindReports_10yr"]
   meanlabels = ["Tornado", "Severe Hail", "Severe Wind"]
   abc = ["A) Tornado", "B) Hail", "C) Wind"]
   days = [["numTornadoDays", "numSigTornadoDays"], ["numHailDays", "numSigHailDays"], ["numWindDays", "numSigWindDays"]]
   markers = [['v'], ['o', 's']]
   xplt = df["year"]
   ms = 2
   for idx, ax in enumerate(axes):
      bottom = np.zeros(len(xplt))
      for p in range(len(cols[idx])):
         ax.bar(xplt, df[cols[idx][p]], label=labels[idx][p], bottom = bottom, color = colors[coloridxs[idx][p]], zorder = 1)
         bottom += df[cols[idx][p]].values
         # ax.set_yscale('log')
      ax.plot(xplt, df[means[idx]], color = dark[idx], linestyle='--', label = "{} 10-Year Mean".format(meanlabels[idx]), zorder = 2)
      ax.xaxis.set_major_locator(mticker.MultipleLocator(5))
      ax.set_xlim(1949.5, 2024.5)
      ax.set_ylim(0, np.nanmax(bottom)*1.05)
      ax.set_ylabel("Count")
      ax.set_title("{}".format(abc[idx]))
      handles, legendlabels = ax.get_legend_handles_labels()
      ax.yaxis.set_major_formatter(FuncFormatter(numberFormatting))
      ax.set_axisbelow(True)
      ax.grid(True,
              which="major",
              axis="y",
              linestyle="--",
              linewidth=0.8,
              color=dark[idx],
              alpha=0.2,
              zorder=0)
      ax2 = ax.twinx()
      ax2.plot(xplt, df[days[idx][0]], color = dark[idx], linestyle='-', label = "{} Days".format(meanlabels[idx]), zorder = 2)
      ax2.set_ylim(0, 365)
      handles2, legendlabels2 = ax2.get_legend_handles_labels()
      ax.legend(handles[::-1] + handles2, legendlabels[::-1] + legendlabels2, loc='upper left')
      for xi, yi, s in zip(xplt, df[days[idx][0]], df[days[idx][1]]):
         if np.isnan(yi) or yi == 0:
            continue  # skip empty years
         nonsig = yi - s
         pdata = [s, nonsig]
         axins = inset_axes(ax2,
                            width=0.15, height=0.15,      # pie size in inches
                            loc="center",
                            bbox_to_anchor=(xi, yi),
                            bbox_transform=ax2.transData,
                            borderpad=0)
         axins.pie(pdata,
                   colors=[colors[coloridxs[idx][0]], colors[coloridxs[idx][1]]],   # sig, non-sig
                   startangle=90,
                   counterclock=False,
                   wedgeprops=dict(edgecolor=dark[idx]))
         axins.set_aspect("equal")
         axins.axis("off")
      ax2.set_ylabel("Days")
   ax.set_xlabel("Year")
   fig.suptitle("Yearly Hazard Counts")
   plt.tight_layout()
   # plt.xticks(rotation=90)
   plt.savefig("{}/YearlyCounts.pdf".format(outputFolder), bbox_inches="tight", pad_inches=0.2, dpi=700, transparent=True, format="pdf")
   plt.savefig("{}/YearlyCounts.png".format(outputFolder), bbox_inches="tight", pad_inches=0.2, dpi=700, transparent=True, format="png")

   # plt.show()
   plt.close()

   return 0

   bins = np.array([0, 5, 10, 15, 30,
                    60, 120, 180, 360,
                    720,          # 12h
                    1440,         # 1d
                    2880,         # 2d
                    4320,         # 3d
                    10080])       # 7d
   # Keep only bins below max
   bins = bins[bins < known["issuedTimeDiff"].max()]
   bins = np.append(bins, known["issuedTimeDiff"].max())
   plt.figure(figsize=(9, 4))
   # Primary axis: histogram
   ax_hist = plt.gca()
   ax_hist.grid(True,
               which="major",
               axis="y",
               linestyle="--",
               linewidth=0.8,
               color=ec,
               alpha=0.1,
               zorder=0)
   sns.histplot(known["issuedTimeDiff"], bins=bins, kde=False, color=c, edgecolor=ec, ax=ax_hist)
   ax_hist.set_xlabel(titl)

   ax_hist.set_ylabel("Count")
   ax_hist.yaxis.set_major_formatter(FuncFormatter(numberFormatting))
   ax_hist.set_xscale("log")

   # Secondary axis: ECDF
   ax_ecdf = ax_hist.twinx()  # shares x-axis
   sns.ecdfplot(known["issuedTimeDiff"], color=ec, linewidth=1, ax=ax_ecdf)
   ax_ecdf.set_ylabel("Cumulative fraction")
   ax_ecdf.set_ylim(0, 1)  # fraction from 0 to 1
   # ax_ecdf.set_xscale("log")
   ax_hist.minorticks_off()

   plt.title("{} Reporting Timeline\nn = {}".format(typ, len(known["issuedTimeDiff"])))

   ax_hist.xaxis.set_major_formatter(FuncFormatter(timeFormatting))
   # ax_hist.set_xticks([1, 2, 5, 10, 30, 60, 180, 360, 720, 1440, 2880, 4320, 10080, 20160])
   # ax_hist.set_xlim(0, known["issuedTimeDiff"].max())

   plt.text(0.01, 0.98,
            "Unknown (no LSR): {:,} ({:.1%})".format(unknownCount, unknownCount/totalCount),
            ha="left", va="top",
            transform=ax_hist.transAxes,
            fontsize=10,
            bbox=dict(facecolor="white", alpha=0.7, edgecolor="none"))
   plt.tight_layout()
   plt.savefig("{}/YearlyCounts.pdf".format(outputFolder), bbox_inches="tight", pad_inches=0.2, dpi=700, transparent=True, format="pdf")
   plt.savefig("{}/YearlyCounts.png".format(outputFolder), bbox_inches="tight", pad_inches=0.2, dpi=700, transparent=True, format="png")
   # plt.show()
   plt.close()
   return 0

def numberFormatting(x, pos):
    if x == int(x):
        return f"{x:,.0f}"     # no decimals if whole number
    else:
        return f"{x:,.2f}"     # show up to 2 decimals if needed

def timeFormatting(x, pos):
      if x < 60:
         return f"{int(x)} min"
      elif x < 1440:
         return f"{x/60:.0f} h"
      else:
         return f"{x/1440:.0f} d"

def autoCommaFormatting(event):
   for ax in event.canvas.figure.axes:
      formatter = mticker.StrMethodFormatter('{x:,.10g}')
      ax.yaxis.set_major_formatter(formatter)

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='....') 
   parser.add_argument("-out", metavar="outputFolder", type=str, nargs='?', default="/Users/thea.sandmael/Pictures/NWSclimo", help="...")  
   parser.add_argument("file", type=str, nargs=1, help="File with yearly stats.")
   args = parser.parse_args(argv[1:])
   
   # Check if required input path is valid
   if not path.exists(args.file[0]):
      print("{} does not exist. Please restart with valid data.".format(args.dataset[0]))
      exit()

   # Check if the directory exists
   if not path.exists(args.out):
      # Ask the user if they want to create the directory
      createDir = input("The directory {} does not exist. Would you like to create it? (y/n): ".format(args.out)).strip().lower()

      if createDir == 'y':
         try:
            makedirs(args.out)
            print("Directory {} created successfully.".format(args.out))
         except Exception as e:
            print("An error occurred while creating the directory: {}".format(e))
            exit()
      else:
         print("Directory creation was canceled. Restart with valid output directory. Exiting.")
         exit()
       
   main(args.file[0], outputFolder = args.out)