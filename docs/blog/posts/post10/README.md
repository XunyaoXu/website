# Blog Post 10 · Ames house prices

This folder contains a Quarto post and the Python analysis that produces its table and figure. The analysis was run with Python 3.11 or newer and the package versions in `requirements.txt`.

1. From this folder, run `python -m pip install -r requirements.txt`.
2. Run `python analysis.py`. If the data file is missing, the script downloads the original tab-separated Ames Housing file from the Journal of Statistics Education. The included copy lets the analysis run offline once dependencies are installed.
3. Run `quarto render index.qmd` with Quarto installed, or copy the whole folder to `blog/posts/post10/` in the course site and render the site. Submit the published URL and the repository URL.

`results/` contains held-out test metrics, the winning tuning configurations, and permutation importance. The post includes the generated metrics table and figure directly. Its narrative describes this specific run.

Source: Dean De Cock (2011), [Ames, Iowa: Alternative to the Boston Housing Data as an End of Semester Regression Project](https://doi.org/10.1080/10691898.2011.11889627). The data originate with the Ames Assessor’s Office. The script retains all sales, uses 2006–2009 for training with expanding-year cross-validation, and holds out 2010.
