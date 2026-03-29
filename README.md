# ProPresenter 7 to Planning Center Importer

This suite of Python scripts automates the process of extracting song titles and CCLI numbers from compiled ProPresenter 7 binary files (`.pro`) and pushing them directly into Planning Center Services (PCO). 

Because ProPresenter 7 `.pro` files are compressed Google Protocol Buffers (Protobufs) rather than plain text or JSON, this toolset includes a custom binary decoder to extract the data accurately without needing to reverse-engineer the entire database.

## 🧰 Prerequisites

* **Python 3** installed on your macOS machine.
* **Planning Center Personal Access Token (PAT)**. 
    * Go to your [Planning Center Developer Dashboard](https://api.planningcenteronline.com/oauth/applications).
    * Scroll to **Personal Access Tokens** and click **New Personal Access Token**.
    * Keep the **Application ID** and **Secret** handy for the uploader script.

---

## ⚙️ Setup & Installation

To prevent dependency conflicts with other Python projects on your Mac, it is highly recommended to run this inside a virtual environment (`venv`).

**1. Open your Terminal and navigate to your project folder:**
```zsh
cd /path/to/your/folder
```

**2. Create the Virtual Environment:**
```zsh
python3 -m venv venv
```

**3. Activate the Virtual Environment:**
```zsh
source venv/bin/activate
```
*(You should now see `(venv)` at the beginning of your terminal prompt.)*

**4. Install the Required Packages:**
```zsh
pip install -r requirements.txt
```

---

## 🚀 Usage Guide

This workflow is broken into two primary steps: exporting the data locally, and then pushing that data to Planning Center.

### Step 1: Exporting from ProPresenter
The `pro_exporter.py` script scans your ProPresenter files, decodes the Protobuf binary, and extracts the Song Title (from the filename) and the CCLI Number.

1. Ensure your `.pro` files are in the same folder as the script (or modify the `extract_library(".")` path at the bottom of the script to point to your ProPresenter Library folder).
2. Run the exporter:
   ```zsh
   python3 pro_exporter.py
   ```
3. This will generate a `ProPresenter_CCLI_Export.csv` file. **Review this file** to ensure your song titles and CCLI numbers extracted correctly.

### Step 2: Uploading to Planning Center
The `pco_uploader.py` script reads your new CSV file, checks PCO to prevent duplicates, and creates new songs. 

1. Open `pco_uploader.py` in a text editor.
2. Paste your PAT credentials into the `PAT_APPLICATION_ID` and `PAT_SECRET` variables at the top of the file. Save the file.
3. Run the uploader:
   ```zsh
   python3 pco_uploader.py
   ```
   
**What the Uploader Does:**
* **Sorts:** Reads your CSV and sorts it alphabetically.
* **Checks for Duplicates:** Searches PCO by CCLI number. If missing, it safely falls back to searching by exact Song Title.
* **Audits Existing Songs:** If a song already exists in PCO, it digs into the arrangements and attachments to ensure it has SongSelect lyrics, chord charts, or PDF files attached.
* **Creates a To-Do List:** Any new song it creates, or any existing song missing chord charts/lyrics, gets logged into a text file called `Needs_SongSelect_Import.txt` so you know exactly which songs need manual attention in the PCO web app.

---

## 🛠 Advanced: Fixing Broken CCLI Extraction

ProPresenter `.pro` files are compiled binaries. ProPresenter occasionally updates their internal schema, which can change the "Field" where the CCLI number is stored. If you run `pro_exporter.py` and all your CCLI numbers say `None`, the schema has likely moved.

You can use the included **Protobuf Dumper** to find exactly where the CCLI numbers are hiding and update the exporter.

**1. Run the Dumper:**
Ensure you have a few `.pro` files in the folder, then run:
```zsh
python3 proto_dumper.py
```
This generates a massive `Protobuf_Dump.txt` file containing the raw, decoded tree structure of your files.

**2. Hunt for the CCLI:**
* Open `Protobuf_Dump.txt`.
* Search (Cmd+F) for a **known CCLI number** from one of those files (e.g., search for `7115744` if *Way Maker* was dumped).
* Look at the indentation hierarchy above where the number was found. 
    * *Example: You might see it nested under `Field 14 (Sub-Message) -> Field 6 (Integer): 7115744`.*

**3. Update the Exporter:**
Open `pro_exporter.py`, locate the `find_ccli_recursively()` function, and update the nested `if` statements to match the new Field map you just discovered. 

---

### Exiting the Environment
When you are completely finished using the scripts, you can close your virtual sandbox by running:
```zsh
deactivate
```
