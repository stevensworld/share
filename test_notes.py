import os
import unittest
from typing import Dict, Any

# Assuming your code is saved as 'note_engine.py'
from note_engine import Builder, NoteNode, setup_workspace

class TestNoteBuilderSystem(unittest.TestCase):
    
    def setUp(self):
        """Runs before every single test. Sets up a clean, isolated test file."""
        self.test_filename = "test_notes_workspace.json"
        # Ensure we start with no leftover file
        if os.path.exists(self.test_filename):
            os.remove(self.test_filename)
            
    def tearDown(self):
        """Runs after every single test. Cleans up the filesystem."""
        if os.path.exists(self.test_filename):
            os.remove(self.test_filename)

    # ==========================================
    # 1. INITIALIZATION & SPEC ENFORCEMENT TESTS
    # ==========================================
    
    def test_fresh_fallback_creation(self):
        """Verify that a fresh file initializes with a root module and an initial objective."""
        builder = Builder(filename=self.test_filename, default_mod_id="mod_test", default_mod_name="Test Module")
        
        self.assertTrue(os.path.exists(self.test_filename))
        self.assertEqual(builder.root.node_id, "mod_test")
        self.assertEqual(builder.root.node_type, "module")
        
        # Verify initial system objective spec constraint
        self.assertEqual(len(builder.root.children), 1)
        self.assertEqual(builder.root.children[0].node_type, "objective")
        self.assertEqual(builder.root.children[0].node_id, "obj_01")

    def test_startup_highest_objective_lock(self):
        """Verify specification requirement: Automatically target the highest objective node on startup."""
        # Pre-seed a file with multiple objectives manually to test loading state logic
        builder = Builder(filename=self.test_filename)
        builder.add_objective("Objective 1") # Will become obj_02 (obj_01 created by fallback)
        builder.add_objective("Objective 2") # Will become obj_03
        
        # Reload a brand new builder instances reading from the same file
        reloaded_builder = Builder(filename=self.test_filename)
        
        # The active target context parent must lock onto obj_03 automatically
        self.assertEqual(reloaded_builder.current_parent.node_id, "obj_03")
        self.assertEqual(reloaded_builder.current_objective_name, "Objective 2")

    # ==========================================
    # 2. CORE FUNCTIONAL BEHAVIOR TESTS
    # ==========================================

    def test_id_generation_sequence(self):
        """Verify that sequential IDs scale properly based on global tree counts."""
        builder = Builder(filename=self.test_filename)
        
        # obj_01 exists by default, next should be obj_02
        next_obj_id = builder.generate_next_id("objective")
        self.assertEqual(next_obj_id, "obj_02")
        
        # Build a note
        builder.add_note(name="Note A", topic="T1", text="Text A", tag="Tag1")
        next_note_id = builder.generate_next_id("note")
        self.assertEqual(next_note_id, "note_02")

    def test_duplicate_note_blocking(self):
        """Verify that adding an identical note script is caught and omitted."""
        builder = Builder(filename=self.test_filename)
        
        # First insertion should pass
        note1 = builder.add_note(name="Unique Note", topic="T1", text="System Check Cleared", tag="Tag1")
        self.assertIsNotNone(note1)
        
        # Duplicate text insertion (even with different casing/spacing) should fail
        note2 = builder.add_note(name="Duplicate Note", topic="T1", text="  system check cleared  ", tag="Tag1")
        self.assertIsNone(note2)

    def test_backward_compatibility_layer(self):
        """Verify that _hydrate dynamically fixes missing raw tracking metadata fields."""
        import json
        
        # Simulate an old schema layout saved on disk without 'raw_source_text'
        old_data = {
            "id": "mod_01",
            "type": "module",
            "name": "Legacy Module",
            "metadata": {},
            "children": [
                {
                    "id": "note_01",
                    "type": "note",
                    "name": "Legacy Note",
                    "metadata": {
                        "text_content": "Legacy content text."
                    },
                    "children": []
                }
            ]
        }
        
        with open(self.test_filename, "w", encoding="utf-8") as f:
            json.dump(old_data, f)
            
        builder = Builder(filename=self.test_filename)
        legacy_note = builder.root.children[0]
        
        # Ensure the fallback safeguard script filled the gap dynamically
        self.assertIn("raw_source_text", legacy_note.metadata)
        self.assertEqual(legacy_note.metadata["raw_source_text"], "Legacy content text.")

    # ==========================================
    # 3. CONTEXT MANAGEMENT & STATE TESTS
    # ==========================================

    def test_context_lock_shifting(self):
        """Verify explicitly setting operational context by string node ID."""
        builder = Builder(filename=self.test_filename)
        new_obj = builder.add_objective("Target Branch")
        
        # Break context lock back to root module
        builder.set_active_by_id("mod_01")
        self.assertEqual(builder.current_parent.node_id, "mod_01")
        
        # Shift back down to targeted objective
        success = builder.set_active_by_id(new_obj.node_id)
        self.assertTrue(success)
        self.assertEqual(builder.current_parent.node_id, new_obj.node_id)

    def test_rename_utilities(self):
        """Verify node renaming mutates local object attributes and commits state."""
        builder = Builder(filename=self.test_filename)
        
        builder.rename_module("Advanced Avionics")
        self.assertEqual(builder.root.name, "Advanced Avionics")
        
        builder.rename_current_objective("Calculus Formulations")
        self.assertEqual(builder.current_parent.name, "Calculus Formulations")


if __name__ == "__main__":
    unittest.main()
