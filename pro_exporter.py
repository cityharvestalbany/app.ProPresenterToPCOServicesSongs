import os
import gc
import csv

def decode_varint(data, offset):
    """Decodes a Google Protobuf variable-length integer."""
    val = 0
    shift = 0
    while offset < len(data):
        b = data[offset]
        offset += 1
        val |= (b & 0x7f) << shift
        shift += 7
        if not (b & 0x80):
            return val, offset
    raise EOFError("Varint parsing failed")

def parse_protobuf(data):
    """Safely decodes a Protobuf message into a dictionary of fields."""
    msg = {}
    offset = 0
    length = len(data)
    while offset < length:
        try:
            key, offset = decode_varint(data, offset)
            wire = key & 7
            field = key >> 3
            
            if wire == 0: # Integer
                v, offset = decode_varint(data, offset)
                msg.setdefault(field, []).append(v)
            elif wire == 1: # 64-bit fixed
                offset += 8
            elif wire == 2: # Length-delimited (String/Bytes/Message)
                l, offset = decode_varint(data, offset)
                if offset + l > length or l < 0:
                    break
                val = data[offset:offset+l]
                msg.setdefault(field, []).append(val)
                offset += l
            elif wire == 5: # 32-bit fixed
                offset += 4
            else:
                break # Unknown wire type, safely exit this branch
        except Exception:
            break
    return msg

def find_ccli_recursively(data, depth=0):
    """Recursively hunts the binary tree for the exact CCLI map you identified."""
    if depth > 20 or not isinstance(data, bytes) or len(data) == 0:
        return None
        
    msg = parse_protobuf(data)
    
    # --- THE USER'S MAP ---
    # Field 14 (Sub-Message) -> Field 6 (Integer)
    if 14 in msg:
        for f14_bytes in msg[14]:
            if isinstance(f14_bytes, bytes):
                f14_msg = parse_protobuf(f14_bytes)
                
                # We found the Copyright block! Now grab Field 6.
                if 6 in f14_msg:
                    for raw_val in f14_msg[6]:
                        # ProPresenter typically stores the CCLI here as a raw Integer
                        if isinstance(raw_val, int):
                            # Ensure it's not a 0 or blank placeholder
                            if raw_val > 0: 
                                return str(raw_val)
                                
                        # Fallback: Just in case it's stored as a String/Bytes in older files
                        elif isinstance(raw_val, bytes):
                            text = raw_val.decode('utf-8', errors='ignore').strip()
                            if text.isdigit(): 
                                return text

    # If it wasn't in this layer, search all sub-messages recursively
    for field_num, vals in msg.items():
        for v in vals:
            if isinstance(v, bytes):
                result = find_ccli_recursively(v, depth + 1)
                if result:
                    return result
                    
    return None

def extract_library(directory="."): # Leave as "." to run in the current folder, or paste your path!
    output_csv = "ProPresenter_CCLI_Export.csv"
    
    with open(output_csv, mode='w', newline='', encoding='utf-8') as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["Song Title", "CCLI Number"])
        
        # Get list of .pro files
        files = [f for f in os.listdir(directory) if f.endswith(".pro")]
        
        for filename in files:
            filepath = os.path.join(directory, filename)
            
            # RULE: Song name is the filename minus the .pro extension
            title = os.path.splitext(filename)[0]
            ccli_number = "None"
            
            try:
                with open(filepath, 'rb') as f:
                    file_bytes = f.read()
                    
                # Call the isolated helper function to find the CCLI
                found_ccli = find_ccli_recursively(file_bytes)
                if found_ccli:
                    ccli_number = found_ccli
                
                # Write to CSV while the data is fresh
                writer.writerow([title, ccli_number])
                print(f"Processed: '{title}' | CCLI: {ccli_number}")

                # Memory Management: Clear the bytes and collect garbage
                del file_bytes
                gc.collect()
                    
            except Exception as e:
                print(f"Error reading '{filename}': {e}")

    print(f"\n✅ Export complete! Check the '{output_csv}' file.")

if __name__ == "__main__":
    extract_library(".")
