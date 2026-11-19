import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import re
from matplotlib.colors import rgb2hex
from textwrap import fill

def extract_colors_from_colormap(cmap_name, num_colors):
    # Get the colormap
    cmap = plt.get_cmap(cmap_name)
    # Generate colors
    colors = cmap(np.linspace(0, 1, num_colors))
    hex_colors = [rgb2hex(color) for color in colors]
    return hex_colors

def multiple_replace(text, replacements):
    # Create a regular expression from the dictionary keys
    regex = re.compile("|".join(map(re.escape, replacements.keys())))
    # Replace matched patterns using the dictionary values
    return regex.sub(lambda match: replacements[match.group(0)], text)

surveyFile = "/Users/thea.sandmael/2024HWTWeeklySurvey.csv"

df = pd.read_csv(surveyFile,encoding='ISO-8859-1',na_values=-99900)

question = "If/when AzShear and/or DivShear all tilt products become operational, would you use it (if your CWA was under a severe or tornado watch)?"

# Define the questions
questions = [question + " - AzShear", question + " - DivShear"]

question = "If/when AzShear and/or DivShear all tilt products become operational, would you use it\n(if your CWA was under a severe or tornado watch)?"

titles = ["AzShear", "DivShear"]

# Define answer options
answer_options = ['Yes', 'Maybe', 'No', 'N/A']
cmap_name = 'RdYlBu'

# Set up the plot
fig, axes = plt.subplots(1, 2, figsize=(14, 8))
fig.suptitle(question, fontsize=16)

# Data storage for legend creation
all_labels = []
all_handles = []

# Specify the colormap name and number of colors to extract
cmap_name = 'RdYlBu'
num_colors = len(answer_options) - 1

# Extract the colors
colors = extract_colors_from_colormap(cmap_name, num_colors)

colors = np.append(colors, "#999999")

coloranswer = {a: c for a, c in zip(answer_options, colors)}

legend_dict = {a: [] for a in answer_options}

for idx, q in enumerate(questions):
   # Calculate answer counts for each question
   answer_counts = df[q].value_counts()
   filtered_colors = [coloranswer[a] for a in answer_counts.index]
   #for a, v in answer_counts.items():
   #   legend_dict[a].append(str(v))

   for ans in answer_options:
      foundMatch = False
      for a, v in answer_counts.items():
         if a == ans:
            legend_dict[ans].append(str(v))
            foundMatch = True
      if foundMatch == False:
         legend_dict[ans].append("0")
         
      #if answer_counts.items().contains(a):
      #    legend_dict[a].append(str())
      #else:
      #   legend_dict[a].append("0")

   # Plot a donut chart
   wedges, texts, autotexts = axes[idx].pie(answer_counts.values, labels=answer_counts.index, autopct='%1.1f%%', startangle=90, pctdistance=0.85,
                                            wedgeprops={'edgecolor': 'k', 'linewidth': 1}, colors=filtered_colors)
   axes[idx].add_artist(plt.Circle((0, 0), 0.60, fc='white', edgecolor='k'))
   axes[idx].set_title(titles[idx], fontsize=14, y = 0.95)
   for autotext in autotexts:
        autotext.set_fontsize(14)
   for t in texts:
        t.set_fontsize(14)      

for a in legend_dict:
   if legend_dict[a] == ["0","0"]:
       legend_dict[a] = []

# Create a shared legend
# Customize the legend to show all answer options, including unused ones
# Using placeholder wedges to create a full legend
legend_wedges = [plt.Rectangle((0,0),1,1, facecolor=color, edgecolor='k') for color in colors]
legend_labels = [f"{a} ({' | '.join(legend_dict[a])})" if len(legend_dict[a]) > 0 else f"{a} (0)"
                  for a in answer_options]
fig.legend(legend_wedges, legend_labels, loc='center', bbox_to_anchor=(0.5, 0.1), title='Responses', fontsize=14)
fig.tight_layout()

# Define the replacements dictionary
replacements = {'/': '-', ' ': '_', '?': ''}

plt.savefig('/Users/thea.sandmael/2024_HWT_RCA/{}.png'.format(multiple_replace(question, replacements)), facecolor='white', edgecolor='black', bbox_inches='tight', dpi=500)
plt.savefig('/Users/thea.sandmael/2024_HWT_RCA/{}.pdf'.format(multiple_replace(question, replacements)), facecolor='white', edgecolor='black', bbox_inches='tight')
#plt.show()

exit()