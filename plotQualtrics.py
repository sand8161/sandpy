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

question = "Overall, how useful did you find"

# Define the questions
questions = [question + "AzShear ", question + " DivShear"]

titles = ["AzShear", "DivShear"]

# Define answer options
sub_questions = ['For situational awareness', 'For warning decision making', 'Overall']
answer_options = ['Extremely useful', 'Very useful', 'Moderately useful', 'Slightly useful', 'Not at all useful']
cmap_name = 'RdYlBu'

# Define the questions and titles
questions = [
    'Overall, how useful did you find AzShear? - For situational awareness','Overall, how useful did you find AzShear? - For warning decision making','Overall, how useful did you find AzShear? - Overall',
    'Overall, how useful did you find DivShear? - For situational awareness','Overall, how useful did you find DivShear? - For warning decision making','Overall, how useful did you find DivShear? - Overall',

]

# Extract colors
colors = extract_colors_from_colormap(cmap_name, len(answer_options))
color_map = {answer: color for answer, color in zip(answer_options, colors)}

# Group data by sub_questions
grouped = {sub: [] for sub in sub_questions}
for question in questions:
    for sub in sub_questions:
        if sub in question:
            grouped[sub].append(question)

fig, axes = plt.subplots(1, 3, figsize=(18, 8))
fig.suptitle(question, fontsize=16)

for ax, sub in zip(axes, sub_questions):
    all_counts = []
    labels = []

    for question in grouped[sub]:
        answer_counts = df[question].value_counts().reindex(answer_options, fill_value=0)
        all_counts.append(answer_counts.values)
        labels.extend([f"{sub} - {question.split(' - ')[0]}"] * len(answer_options))

    all_counts = np.array(all_counts).T
    bar_width = 0.15
    bar_positions = np.arange(all_counts.shape[1])

    for i in range(all_counts.shape[0]):
        ax.barh(bar_positions + i * bar_width, all_counts[i], height=bar_width, label=answer_options[i], color=color_map[answer_options[i]])

    ax.set_yticks(bar_positions + bar_width)
    ax.set_yticklabels(answer_options)
    ax.set_title(sub)
    ax.set_xlabel('Count')
    ax.legend(title='Responses')

# Create a shared legend
handles = [plt.Line2D([0], [0], color=color_map[answer], lw=4) for answer in answer_options]
labels = answer_options
fig.legend(handles, labels, loc='center', bbox_to_anchor=(0.5, -0.05), title='Responses', fontsize=14)

# Define the replacements dictionary
replacements = {'/': '-', ' ': '_', '?': ''}

plt.savefig('/Users/thea.sandmael/2024_HWT_RCA/{}.png'.format(multiple_replace(question, replacements)), facecolor='white', edgecolor='black', bbox_inches='tight', dpi=500)
plt.savefig('/Users/thea.sandmael/2024_HWT_RCA/{}.pdf'.format(multiple_replace(question, replacements)), facecolor='white', edgecolor='black', bbox_inches='tight')
#plt.show()

exit()