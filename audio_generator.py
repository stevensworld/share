import os
import json
from typing import List, Dict, Any
from openai import OpenAI


def to_filename(obj_node_name: str) -> str:
    """Sanitizes an objective name by uppercasing, keeping only alphanumeric 
    characters, and replacing spaces with underscores for macOS safety.
    """
    # 1. Convert everything to uppercase
    upper_name = obj_node_name.upper()
    
    # 2. Keep only alphanumeric characters (A-Z, 0-9) and spaces
    clean_name = "".join(c for c in upper_name if c.isalnum() or c == ' ')
    
    # 3. Strip accidental padding, then swap remaining spaces with underscores
    return clean_name.strip().replace(" ", "_")


class AudioGenerator:
    def __init__(self, filename: str = "notes.json"):
        self.filename = filename
        self.storage_root = os.getcwd()
        self.client = OpenAI() 

    def run_production(self):
        """Loads data from the JSON blueprint and builds isolated objective playlists."""
        if not os.path.exists(self.filename):
            print(f"❌ Error: Cannot run production. '{self.filename}' not found.")
            return

        with open(self.filename, "r", encoding="utf-8") as f:
            module_data = json.load(f)

        print(f"🚀 Launching Audio Generator for Module: {module_data.get('name')}")
        
        # Target the children of the root module (Objectives)
        for child_node in module_data.get("children", []):
            if child_node.get("type") == "objective":
                self._process_objective_block(child_node)
                
        print(f"\n✅ All objectives processed. Playlist indices finalized.")

    def _process_objective_block(self, obj_node: Dict):
        """Processes a single objective block, rendering flagged tracks and compiling a full playlist."""
        obj_id = obj_node.get("id", "unknown_obj")
        obj_name = obj_node.get("name", "Unnamed Objective")
        notes_list = obj_node.get("children", [])

        if not notes_list:
            print(f"🎯 Objective [{obj_id}] '{obj_name}' has no notes. Skipping playlist generation.")
            return

        print(f"\n🎯 Processing Block ➔ [{obj_id}] {obj_name}")

        # Loop through every single note mapped to this objective
        for note in notes_list:
            if note.get("type") == "note":
                note_id = note.get("id")
                note_name = note.get("name")
                
                # 🎯 FIX: Remove the hardcoded 'note_' prefix since note_id already includes it
                file_path = os.path.join(self.storage_root, f"{note_id}.mp3")

                # Check control flag: Only call OpenAI if explicitly requested
                if note.get("make_audio") is True:
                    self._generate_audio_asset(note, file_path)
                else:
                    print(f"  [SKIPPED AUDIO] '{note_name}' (make_audio is False)")

        # Pass the note nodes straight into the playlist builder
        self._write_m3u_playlist(obj_id, obj_name, notes_list)

    def _generate_audio_asset(self, note: Dict, file_path: str):
        metadata = note.get("metadata", {})
        text = metadata.get("text_content", note.get("name"))

        print(f"  [TTS API CALL] Dispatching track ➔ {os.path.basename(file_path)}")
        try:
            response = self.client.audio.speech.create(model="tts-1", voice="alloy", input=text)
            with open(file_path, "wb") as f:
                for chunk in response.iter_bytes(): 
                    f.write(chunk)
        except Exception as e: 
            print(f"  [ERROR] OpenAI Generation Failed for {os.path.basename(file_path)}: {e}")

    def _write_m3u_playlist(self, obj_id: str, obj_name: str, notes: List[Dict]):
        """Builds the playlist directly from the existing database note schema."""
        
        playlist_filename = to_filename(obj_name) + ".m3u"
        playlist_path = os.path.join(self.storage_root, playlist_filename)
        print(f"  [PLAYLIST INDEX] Compiling full track menu ({len(notes)} notes) ➔ {playlist_filename}")
        
        try:
            with open(playlist_path, "w", encoding="utf-8") as f:
                f.write("#EXTM3U\n")
                f.write(f"#PLAYLIST:{obj_name}\n")  
                
                for note in notes:
                    if note.get("type") == "note":
                        note_id = note.get("id")
                        note_name = note.get("name")
                        
                        # 🎯 FIX: Match the standardized clean filename format on disk
                        mp3_filename = f"{note_id}.mp3"
                        
                        f.write(f"#EXTINF:-1,{note_name}\n{mp3_filename}\n")
                        
        except Exception as e:
            print(f"  [PLAYLIST ERROR] Writing index failed for {playlist_filename}: {e}")

if __name__ == "__main__":
    generator = AudioGenerator()
    generator.run_production()