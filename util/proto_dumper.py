import os

def decode_varint(data, offset):
    """Decodes a variable-length integer."""
    val = 0
    shift = 0
    while offset < len(data):
        b = data[offset]
        offset += 1
        val |= (b & 0x7f) << shift
        shift += 7
        if not (b & 0x80):
            return val, offset
    raise Exception("Varint parsing failed")

def inspect_protobuf(data, depth=0):
    """Recursively parses and formats the protobuf structure."""
    indent = "  " * depth
    lines = []
    offset = 0
    while offset < len(data):
        try:
            key, offset = decode_varint(data, offset)
            wire = key & 7
            field = key >> 3

            if wire == 0: # Integer (Varint)
                v, offset = decode_varint(data, offset)
                lines.append(f"{indent}Field {field} (Integer): {v}")
            
            elif wire == 1: # 64-bit fixed
                v = data[offset:offset+8]
                offset += 8
                lines.append(f"{indent}Field {field} (64-bit): {v.hex()}")
            
            elif wire == 2: # Length-delimited (String, Bytes, or Sub-Message)
                l, offset = decode_varint(data, offset)
                if offset + l > len(data) or l < 0:
                    break
                v = data[offset:offset+l]
                offset += l
                
                # 1. Try to decode as readable Text/String
                try:
                    text = v.decode('utf-8')
                    if all(c.isprintable() or c in '\n\r\t' for c in text) and len(text) > 0:
                        lines.append(f"{indent}Field {field} (String): {text}")
                        continue
                except UnicodeDecodeError:
                    pass
                    
                # 2. If it's not text, try parsing it as a nested Protobuf Message
                try:
                    sub_lines = inspect_protobuf(v, depth + 1)
                    if sub_lines:
                        lines.append(f"{indent}Field {field} (Sub-Message):")
                        lines.extend(sub_lines)
                        continue
                except Exception:
                    pass
                    
                # 3. If all else fails, output as raw hex bytes
                lines.append(f"{indent}Field {field} (Bytes, len {l}): {v[:16].hex()}...")
                
            elif wire == 5: # 32-bit fixed
                v = data[offset:offset+4]
                offset += 4
                lines.append(f"{indent}Field {field} (32-bit): {v.hex()}")
            else:
                lines.append(f"{indent}Unknown wire type {wire} at field {field}. Stopping branch.")
                break
        except Exception:
            break
            
    return lines

def dump_files(directory="."):
    print("Mapping Protobuf structures...")
    # Grab the first 10 .pro files
    pro_files = [f for f in os.listdir(directory) if f.endswith(".pro")][:10]
    
    with open("Protobuf_Dump.txt", "w", encoding="utf-8") as out:
        for filename in pro_files:
            out.write(f"\n{'='*50}\nFILE: {filename}\n{'='*50}\n")
            filepath = os.path.join(directory, filename)
            try:
                with open(filepath, 'rb') as f:
                    data = f.read()
                dump_lines = inspect_protobuf(data)
                out.write("\n".join(dump_lines) + "\n")
            except Exception as e:
                out.write(f"Error reading file: {e}\n")
                
    print(f"✅ Dumped {len(pro_files)} files to 'Protobuf_Dump.txt'")

if __name__ == "__main__":
    dump_files()