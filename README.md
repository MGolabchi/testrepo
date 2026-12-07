# Predicting Falcon 9 first-stage landing outcomes

Project repository: https://github.com/MGolabchi/testrepo

The report uses three different analytical samples: 90 API-derived launches for visual EDA and prediction, 101 mission records for SQLite, and 56 launch records for the map and dashboard. The independent Wikipedia extract illustrates the collection task. Each sample has its own date span, site labels and outcome definitions.

## 1. Set up on macOS

Unzip the code package and open Terminal in the extracted folder containing this README. In Finder you can right-click the folder and choose **Services → New Terminal at Folder**. Use Python 3.11 or 3.12. If your Python command is `python3.12`, use that command on the first line.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows use PowerShell and activate with `.venv\Scripts\Activate.ps1`. Installation, collection and online map tiles need internet access.

## 2. Run the notebooks

```bash
python -m jupyterlab
```

Open each of the seven numbered notebooks in order. Select **Run → Run All Cells**, then save. The API and scrape notebooks include a network collection cell and a separate frozen-data result. The Folium notebook includes a cell that renders and saves the interactive map. The original code package already contains the locally computed SQL, chart, model and snapshot-inspection outputs. Live API retrieval, Wikipedia retrieval and notebook map display should be run on your computer. A change to a web source can change refreshed results. The submitted analysis always uses the included frozen CSVs.

## 3. Reproduce the results and explore the apps

Open a second Terminal in the project folder and activate the environment. Run:

```bash
source .venv/bin/activate
python analysis.py
python visuals.py
python maps.py
open launch_map.html
python dashboard.py
```

Open http://127.0.0.1:8050 in a browser. Select **All sites**, then **KSC LC-39A**. Try payload ranges **0–3,000** and **3,000–10,000 kg**. Press Control+C in Terminal to stop the app. In the Folium map, zoom in on Florida, expand the launch clusters and hover over the coastline line.

Expected checks: **60/90** positive labels, **45,596 kg** for the exact NASA (CRS) customer, and **10/13** positive outcomes at Kennedy in the dashboard. The validation-selected k-NN gives **13/18** correct; its matrix (actual rows, predicted columns, class order 0 then 1) is **[[4,2],[3,9]]**.

## 4. Generate the literal application screenshots requested by the template

The supplied reports contain static data views. To replace the map and dashboard panels with browser-rendered output, copy the downloaded original presentation and PDF into this folder. Their names must be `Falcon9_Capstone.pptx` and `Data Science Capstone Project Report.pdf`. Run:

```bash
python -m pip install -r capture-requirements.txt
python -m playwright install chromium
python capture_views.py
```

This optional rendering workflow requires internet for the map tiles and Folium's browser assets. It writes the two updated reports and six PNGs to **submission/**. Open the PDF and inspect pages 35–37 and 39–41. If your browser cannot load a map tile or the screenshot selector fails, use the map and dashboard from step 3, capture the same views, replace the pictures on those six PowerPoint slides, and export the deck as a PDF with the assigned name.

## 5. Publish the project files on GitHub

Open your repository and select **Add file → Upload files**. Drag the extracted project files and the **data/** and **figures/** folders into the root of `MGolabchi/testrepo`. Keep the seven notebook names and the Python filenames unchanged. Exclude `.venv`, caches, temporary downloads and the ZIP itself. If GitHub already contains a file with the same name, compare it before replacing it. Commit the upload. Check that the notebook cells and saved outputs are visible and that the grader can open the repository without signing in. The slide links use **blob/HEAD/** and should resolve on the default branch once the files are uploaded. You may also upload your final PDF and PowerPoint.

## 6. Submit once

Open the course assignment, select **Begin**, upload **Data Science Capstone Project Report.pdf** and paste the repository URL if there is a URL field. If only a PDF field appears, the repository URL is already on slide 1. Select **Submit assignment** and review the feedback. Choose one grading route: AI or peer review.

## Data provenance

- IBM Skills Network historical API launch response: https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/IBM-DS0321EN-SkillsNetwork/datasets/API_call_spacex_api.json . The four original reference URLs appear in collect.py. SpaceX API endpoint: https://api.spacexdata.com/v4/launches/past .
- Historical Wikipedia revision: https://en.wikipedia.org/w/index.php?title=List_of_Falcon_9_and_Falcon_Heavy_launches&oldid=1027686922 .
- API-derived, map and dashboard CSV snapshots: https://github.com/andreiramani/IBM-Data-Science-Capstone-Project . SQL and Wikipedia CSV snapshots: https://github.com/adgsenpai/IBM-DataScience-SpaceX-Capstone . Only dataset files were used from these mirrors.
- U.S. outline for the static geographic view: https://github.com/johan/world.geo.json/blob/master/countries/USA.geo.json . Interactive basemap: OpenStreetMap contributors. Coastline reference coordinate from the supplied IBM launch-site location lab.
- Reproducibility: the SQL file uses day-month-year dates; parse explicitly before filtering. The course API extract already contains mean-imputed payload values. The unobserved values cannot be reconstructed from this file. The prediction split is a stratified random split and can contain flights of the same booster on both sides. A later-year split and grouping by core serial would provide a stronger test for deployment.
- The positive class includes true controlled ocean outcomes. Class 0 includes no attempt and unknown status. These definitions prevent interpreting classifier accuracy as a cost-saving estimate.
