import csv
import requests
import time
import os

# --- CONFIGURATION ---
PAT_APPLICATION_ID = 'YOUR_PAT_APPLICATION_ID'
PAT_SECRET = 'YOUR_PAT_SECRET'

CSV_FILENAME = 'ProPresenter_CCLI_Export.csv'  # Updated to match your new export filename
TODO_FILENAME = 'Needs_SongSelect_Import.txt'
BASE_URL = 'https://api.planningcenteronline.com/services/v2'

auth = (PAT_APPLICATION_ID, PAT_SECRET)
headers = {'Content-Type': 'application/json'}

def find_song(ccli, title):
    """Finds a song by CCLI number, or falls back to an exact Title match if CCLI is missing."""
    if ccli and ccli.isdigit():
        url = f"{BASE_URL}/songs?where[ccli_number]={ccli}"
    else:
        # Fallback: search by exact title
        url = f"{BASE_URL}/songs?where[title]={requests.utils.quote(title)}"

    response = requests.get(url, auth=auth)
    
    if response.status_code == 200:
        data = response.json().get('data', [])
        if data:
            return data[0]['id'] # Found a match!
    else:
        print(f"⚠️ Error checking PCO for '{title}': {response.status_code}")
        
    return None

def has_lyrics_chords_or_attachments(song_id):
    """Checks for text lyrics/chords OR physical file attachments (PDFs)."""
    # 1. Check for SongSelect Text (Lyrics or Chord Chart fields)
    url_arr = f"{BASE_URL}/songs/{song_id}/arrangements"
    resp_arr = requests.get(url_arr, auth=auth)
    
    if resp_arr.status_code == 200:
        arrangements = resp_arr.json().get('data', [])
        for arr in arrangements:
            attrs = arr.get('attributes', {})
            if attrs.get('lyrics') or attrs.get('chord_chart'):
                return True # Found text!

    # 2. Check for File Attachments (PDFs, Word Docs, etc.)
    url_att = f"{BASE_URL}/songs/{song_id}/attachments"
    resp_att = requests.get(url_att, auth=auth)
    
    if resp_att.status_code == 200:
        attachments = resp_att.json().get('data', [])
        if len(attachments) > 0:
            return True # Found an attached file!
            
    return False # Nothing found, it needs attention

def create_song(title, ccli):
    """Creates a new song in PCO and returns its ID."""
    url = f"{BASE_URL}/songs"
    payload = {"data": {"type": "Song", "attributes": {"title": title}}}
    
    if ccli and ccli.isdigit():
        payload["data"]["attributes"]["ccli_number"] = int(ccli)

    response = requests.post(url, auth=auth, headers=headers, json=payload)
    if response.status_code == 201:
        return response.json()['data']['id']
    return None

def log_missing_chords(title, ccli):
    """Appends songs missing lyrics/chords to a text file for manual review."""
    with open(TODO_FILENAME, "a", encoding='utf-8') as f:
        f.write(f"- {title} (CCLI: {ccli})\n")

def run_import():
    print("Starting Smart Planning Center Import...\n")
    
    if os.path.exists(TODO_FILENAME):
        os.remove(TODO_FILENAME)
    
    try:
        with open(CSV_FILENAME, mode='r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            rows = list(reader)
            
        # Sort the list alphabetically by the 'Song Title' column
        rows.sort(key=lambda x: x.get('Song Title', '').strip().lower())
        
        for row in rows:
            title = row.get('Song Title', '').strip()
            
            raw_ccli = row.get('CCLI Number', '')
            ccli = ''.join(filter(str.isdigit, raw_ccli))

            if not title:
                continue

            print(f"Processing: '{title}' (CCLI: {ccli if ccli else 'None'})...", end=" ")

            # 1. SMART CHECK: Look for CCLI, fallback to Title
            song_id = find_song(ccli, title)
            
            if song_id:
                # 2. Song exists! Do the deep check for lyrics/attachments.
                if not has_lyrics_chords_or_attachments(song_id):
                    print("⚠️ Found, but missing lyrics/chords/files!")
                    log_missing_chords(title, ccli)
                else:
                    print("⏭️ Skipped (Already exists & complete)")
            else:
                # 3. Doesn't exist. Create it!
                new_song_id = create_song(title, ccli)
                if new_song_id:
                    print("✅ Created new song!")
                    log_missing_chords(title, ccli) 
            
            # Respect PCO limits
            time.sleep(1) 

    except FileNotFoundError:
        print(f"❌ Could not find '{CSV_FILENAME}'.")
    except Exception as e:
        print(f"❌ An unexpected error occurred: {e}")

    print(f"\n🎉 Complete! Check '{TODO_FILENAME}' for your manual SongSelect import checklist.")

if __name__ == "__main__":
    run_import()