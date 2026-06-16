import os
import csv
import json
import hashlib
import shutil
from typing import List, Dict, Any

# Dependencies
try:
    from openai import OpenAI
    from mutagen.mp3 import MP3
    from mutagen.id3 import ID3, TIT2, COMM, USLT, error
except ImportError:
    print("❌ ERROR: Missing dependencies. Run: !pip install openai mutagen")

# ==============================================================================
# SPECIALIST CONVERSION LAYER (JSON <-> CSV)
# ==============================================================================

def json_to_spreadsheet(json_filename="notes.json", csv_filename="notes.csv"):
    """STEP 1: Unpacks a nested notes.json tree layout into a flat CSV row grid."""
    if not os.path.exists(json_filename):
        print(f"❌ Error: Cannot find '{json_filename}' to export.")
        return

    print(f"🔄 Unpacking {json_filename} -> {csv_filename}...")
    with open(json_filename, "r", encoding="utf-8") as f:
        album_data = json.load(f)

    headers = [
        "album_id", "album_name", 
        "module_id", "module_name", "module_objective", 
        "objective_id", "objective_name", "objective_description", 
        "note_id", "note_name", "topic", "text_content", "tag"
    ]

    flat_rows = []
    album_id = album_data.get("id", "")
    album_name = album_data.get("name", "")

    for module in album_data.get("children", []):
        mod_id = module.get("id", "")
        mod_name = module.get("name", "")
        mod_obj = module.get("metadata", {}).get("module_objective", "")

        for objective in module.get("children", []):
            obj_id = objective.get("id", "")
            obj_name = objective.get("name", "")
            obj_desc = objective.get("metadata", {}).get("description", "")

            for note in objective.get("children", []):
                note_meta = note.get("metadata", {})
                flat_rows.append({
                    "album_id": album_id, "album_name": album_name,
                    "module_id": mod_id, "module_name": mod_name, "module_objective": mod_obj,
                    "objective_id": obj_id, "objective_name": obj_name, "objective_description": obj_desc,
                    "note_id": note.get("id", ""), "note_name": note.get("name", ""),
                    "topic": note_meta.get("topic", ""), "text_content": note_meta.get("text_content", ""), "tag": note_meta.get("tag", "")
                })

    with open(csv_filename, mode="w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(flat_rows)
    print(f"✨ Export Complete! Open '{csv_filename}' in Excel or Google Sheets to edit your text.")


def spreadsheet_to_json(csv_filename="notes.csv", json_filename="notes.json"):
    """STEP 2: Repacks your edited spreadsheet rows back into the nested structural JSON tree."""
    if not os.path.exists(csv_filename):
        print(f"❌ Error: Cannot find edited spreadsheet '{csv_filename}' to re-import.")
        return

    print(f"🔄 Repacking {csv_filename} back into structure -> {json_filename}...")
    album_node = None
    modules_map = {}
    objectives_map = {}

    with open(csv_filename, mode="r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row = {k.strip(): v.strip() for k, v in row.items() if k}
            
            if not album_node:
                album_node = {
                    "id": row["album_id"], "type": "album", "name": row["album_name"],
                    "metadata": {"album_id": row["album_id"], "album_objective": "Dynamic Base Track"},
                    "children": []
                }

            mod_id = row["module_id"]
            if mod_id not in modules_map:
                modules_map[mod_id] = {
                    "id": mod_id, "type": "module", "name": row["module_name"],
                    "metadata": {"module_id": mod_id, "module_objective": row["module_objective"]}, "children": []
                }
                album_node["children"].append(modules_map[mod_id])

            obj_key = f"{mod_id}::{row['objective_id']}"
            if obj_key not in objectives_map:
                objectives_map[obj_key] = {
                    "id": row["objective_id"], "type": "objective", "name": row["objective_name"],
                    "metadata": {"description": row["objective_description"]}, "children": []
                }
                modules_map[mod_id]["children"].append(objectives_map[obj_key])

            objectives_map[obj_key]["children"].append({
                "id": row["note_id"], "type": "note", "name": row["note_name"],
                "metadata": {"topic": row["topic"], "text_content": row["text_content"], "tag": row["tag"]}, "children": []
            })

    with open(json_filename, "w", encoding="utf-8") as f:
        json.dump(album_node, f, indent=4)
    print(f"✨ Sync Complete! Structural hierarchy database file updated.")

# ==============================================================================
# AUDIO COMPILATION ENGINE
# ==============================================================================

class NoteTaker:
    def __init__(self):
        self.storage_root = os.getcwd()
        self.client = OpenAI() 
        self._playlist_tracks = []

    def process_blueprint(self, json_filename="notes.json"):
        """STEP 3: Hydrates from the freshly synced structural file and builds media assets."""
        if not os.path.exists(json_filename):
            print(f"❌ Error: Cannot run pipeline. '{json_filename}' is missing.")
            return

        with open(json_filename, "r", encoding="utf-8") as f:
            blueprint_data = json.load(f)

        def _hydrate(data: Dict):
            node = NoteNode(data['id'], data.get('type', 'note'), data.get('name', ''))
            node.metadata = data.get('metadata', {})
            for child in data.get('children', []):
                node.add_child(_hydrate(child))
            return node

        root_node = _hydrate(blueprint_data)
        output_dir = self.storage_root 

        print(f"🚀 Processing Audio Assets from Schema: {root_node.name}")
        self._playlist_tracks = [] 
        self._traverse(root_node, output_dir, [])
        self._write_m3u_playlist(root_node.node_id, output_dir)
        print(f"\n✅ Pipeline Complete. Folder updated: {output_dir}")

    def _traverse(self, node, output_dir, context_stack):
        current_context = context_stack + [node.metadata] if node.metadata else context_stack
        if node.node_type == "note":
            text = node.metadata.get("text_content", node.name)
            
            # Intercept "IS" acronym voice glitch before calling cache/API
            normalized_text = text.replace(" IS ", " is ").replace(" IS", " is")
            
            filename = f"note_{node.node_id}.mp3"
            file_path = os.path.join(output_dir, filename)

            self._generate_audio_with_cache(normalized_text, file_path)
            self._apply_id3_tags(file_path, node, current_context)
            self._playlist_tracks.append((node.name, file_path))

        for child in node.children:
            self._traverse(child, output_dir, current_context)

    def _generate_audio_with_cache(self, text, destination):
        text_hash = hashlib.sha256(text.encode()).hexdigest()
        cache_dir = os.path.join(self.storage_root, ".cache")
        cache_path = os.path.join(cache_dir, f"{text_hash}.mp3")
        os.makedirs(cache_dir, exist_ok=True)

        if os.path.exists(cache_path):
            print(f"  [CACHE] Hit -> '{os.path.basename(destination)}'")
            shutil.copy(cache_path, destination)
            return

        print(f"  [TTS API] Generating -> {os.path.basename(destination)}")
        try:
            response = self.client.audio.speech.create(model="tts-1", voice="alloy", input=text)
            with open(destination, "wb") as f:
                for chunk in response.iter_bytes(): f.write(chunk)
            shutil.copy(destination, cache_path)
        except Exception as e:
            print(f"  [ERROR] API Failure: {e}")

    def _apply_id3_tags(self, file_path, node, context_stack):
        try:
            audio = MP3(file_path, ID3=ID3)
            try: audio.add_tags()
            except error: pass
            audio.tags.add(TIT2(encoding=3, text=node.name))
            lineage = " -> ".join([c['album_id'] if 'album_id' in c else c['module_id'] if 'module_id' in c else c['description'] for c in context_stack if c and ('album_id' in c or 'module_id' in c or 'description' in c)])
            audio.tags.add(COMM(encoding=3, lang='eng', desc='Lineage', text=lineage))
            audio.tags.add(USLT(encoding=3, lang='eng', desc='', text=node.metadata.get('text_content', '')))
            audio.save()
        except Exception as e:
            print(f"  [ERROR] Tagging Glitch: {e}")

    def _write_m3u_playlist(self, album_id, output_dir):
        if not self._playlist_tracks: return
        playlist_path = os.path.join(output_dir, f"{album_id}.m3u")
        with open(playlist_path, "w", encoding="utf-8") as f:
            f.write("#EXTM3U\n")
            for name, path in self._playlist_tracks:
                f.write(f"#EXTINF:-1,{name}\n{os.path.basename(path)}\n")

class NoteNode:
    def __init__(self, node_id: str, node_type: str, name: str):
        self.node_id, self.node_type, self.name = node_id, node_type, name
        self.metadata, self.children = {}, []
    def add_child(self, child):
        self.children.append(child)
        return self

# ==============================================================================
# RUNNER SYSTEM COMMANDS
# ==============================================================================
if __name__ == "__main__":
    import sys
    
    usage_instructions = """
⚙️ Curriculum Loop CLI Workflow:
  1.  python pipeline_manager.py export   --> Unpacks local 'notes.json' to 'notes.csv'
  2.  (Open 'notes.csv' in Sheets/Excel, make adjustments to your text rows, save as CSV)
  3.  python pipeline_manager.py sync     --> Repacks updated 'notes.csv' back to 'notes.json'
  4.  python pipeline_manager.py compile  --> Reads 'notes.json' and outputs MP3 tracks & M3U list
    """

    if len(sys.argv) < 2:
        print(usage_instructions)
        sys.exit(1)

    command = sys.argv[1].lower()

    if command == "export":
        json_to_spreadsheet()
    elif command == "sync":
        spreadsheet_to_json()
    elif command == "compile":
        engine = NoteTaker()
        engine.process_blueprint()
    else:
        print(f"❌ Unknown command option: '{command}'")
        print(usage_instructions)