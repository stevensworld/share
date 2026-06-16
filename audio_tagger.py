import os
import json
from typing import List, Dict, Any
from mutagen.mp3 import MP3
from mutagen.id3 import ID3, TIT2, COMM, USLT, error

class AudioTagger:
    def __init__(self, filename: str = "notes.json"):
        self.filename = filename
        self.storage_root = os.getcwd()

    def run_tagging_pipeline(self):
        """Loads data from the JSON file and systematically applies ID3 frames to matching MP3 assets."""
        if not os.path.exists(self.filename):
            print(f"❌ Error: Cannot run tagging. '{self.filename}' not found.")
            return

        with open(self.filename, "r", encoding="utf-8") as f:
            module_data = json.load(f)

        module_name = module_data.get("name", "Unknown Module")
        print(f"🏷️  Launching Audio Tagger Pipeline for Module: {module_name}")
        
        # Walk down to the Objective layer
        for obj_node in module_data.get("children", []):
            if obj_node.get("type") == "objective":
                obj_name = obj_node.get("name", "Unknown Objective")
                notes_list = obj_node.get("children", [])
                
                # Tag every note within this objective
                for note in notes_list:
                    if note.get("type") == "note":
                        note_id = note.get("id")
                        note_name = note.get("name")
                        metadata = note.get("metadata", {})
                        text_content = metadata.get("text_content", note_name)
                        
                        file_path = os.path.join(self.storage_root, f"note_{note_id}.mp3")
                        
                        # Apply tags using the explicit Module -> Objective lineage
                        self._apply_id3_tags(file_path, note_name, text_content, module_name, obj_name)
                        
        print(f"✅ Metadata Tagging Sequence Finalized.")

    def _apply_id3_tags(self, file_path: str, title: str, text: str, module_name: str, obj_name: str):
        # Quietly skip if the note is in the JSON but the MP3 hasn't been generated yet
        if not os.path.exists(file_path): 
            return
            
        try:
            audio = MP3(file_path, ID3=ID3)
            try: 
                audio.add_tags()
            except error: 
                pass  # Tags already exist, which is fine
                
            # 1. TIT2: Track Title (The clean name of the note)
            audio.tags.add(TIT2(encoding=3, text=title))
            
            # 2. COMM: Lineage Tracking (Module -> Objective) for audio player descriptions
            lineage = f"{module_name} ➔ {obj_name}"
            audio.tags.add(COMM(encoding=3, lang='eng', desc='Lineage', text=lineage))
            
            # 3. USLT: Unsynchronized Lyrics (The complete finessed text script for on-screen reading)
            audio.tags.add(USLT(encoding=3, lang='eng', desc='', text=text))
            
            audio.save()
            print(f"  [TAGGED SUCCESS] Meta frames written safely to ➔ {os.path.basename(file_path)}")
        except Exception as e: 
            print(f"  [ID3 METADATA ERROR] Tagging execution interrupted for {os.path.basename(file_path)}: {e}")

if __name__ == "__main__":
    tagger = AudioTagger()
    tagger.run_tagging_pipeline()