import os
from google import genai
from google.genai import types

# 1. Import your custom decoupled stack modules
from steves_notes import setup_workspace
from audio_generator import AudioGenerator
from audio_tagger import AudioTagger

# Initialize your data file layout


gemini_client = genai.Client()
builder = setup_workspace()
    # Building a rock-solid, strict system instruction profile


system_prompt = """You are a strict text-processing utility designed to prepare apprentice study notes for a Text-to-Speech (TTS) engine. 

CRITICAL INSTRUCTION - ACROYNM LETTER SPOKEN ISOLATION:
Whenever an acronym, abbreviation, or trade shorthand appears, you must expand it so that EACH individual letter is pronounced distinctly by the speech engine as a standalone letter-name. You must provide clear phonetic hints (using hyphens and explicit capitalization) so the engine never blends letters together or pronounces an isolated 'A' as a schwa/unstressed sound (like 'uh').

Apply these exact phonetic expansions:
- 'AIT' must be written as 'Ay Eye Tee'
- 'ILM' must be written as 'I L M'
- 'NC' must be written as 'normally closed'
- 'NO' must be written as 'normally open'
- 'IC' must be written as 'instantaneous contacts'
- 'TDOD' must be written as 'time delay on de-energization'
- 'TDOE' must be written as 'time delay on energization'
- 'NEMA' must be written as 'Neema'
- 'T1, T4' must be written as 'lead markings T-one and T-four'
- 'µF' or 'uF' must be written as 'microfarads'
- 'µH' or 'uH' must be written as 'microhenries'

AUDIO FORMATTING CONSTRAINTS:
1. Write strictly for the ear. Spell out all numbers, units, and symbols completely.
2. Maintain the raw note's structural flow, but ensure natural pausing punctuation (commas, periods) is used so the TTS engine delivers a clean delivery."""

def finesse_scrap_with_context(raw_scrap: str, current_objective: str, current_topic: str) -> str:
    """
    Wraps the text fragment inside a highly specific trade context matrix
    before sending it to Gemini, ensuring absolute technical accuracy.
    """
    

    
    # Anchoring the exact data point inside an explicit context window
    user_payload = (
        f"--- APPRENTICESHIP STUDY CONTEXT ---\n"
        f"CURRENT UNIT OBJECTIVE: {current_objective}\n"
        f"TOPIC SCOPE: {current_topic}\n"
        f"-------------------------------------\n\n"
        f"RAW NOTE DATA OR QUESTION FRAGMENT TO DEVELOP:\n"
        f"\"{raw_scrap}\"\n\n"
        f"Please transform this raw fragment into a polished active-recall audio transcript matching the system instructions."
    )
    
    config = types.GenerateContentConfig(
        system_instruction=system_prompt,
        temperature=0.3, # Low temperature protects technical terms from drifting
    )
    
    response = gemini_client.models.generate_content(
        model='gemini-2.5-flash',
        contents=user_payload,
        config=config
    )
    
    return response.text.strip()


def scrap(scrap_text: str, topic: str = "", tag: str = "", raw_source: str = ""):
    """
    Direct scratchpad entry point. Smooths and saves a raw text fragment 
    directly into the currently autolocked study objective.
    
    The raw_source parameter is optional; if omitted, scrap_text is preserved as the source.
    """
    # 1. Fallback dynamic topic handling from the active objective parent context
    active_topic = topic if topic else builder.current_parent.name
    current_objective = builder.current_parent.name
    
    # 2. If no explicit raw_source is passed, default to preserving the input text itself
    source_to_log = raw_source if raw_source else scrap_text
    
    print(f"🔮 Processing raw scrap under context: '{current_objective}'...")
    
    # 3. Route through the Gemini client to build the active-recall script
    polished_script = finesse_scrap_with_context(scrap_text, current_objective, active_topic)
    
    # 4. Auto-generate the display title based on the next layout ID suffix
    next_id = builder.generate_next_id("note")
    note_title = f"{active_topic} - Segment {next_id.split('_')[-1]}"
    
    # 5. Commit directly to disk under the locked objective container
    new_note = builder.add_note(
        name=note_title,
        topic=active_topic,
        text=polished_script,
        tag=tag,
        raw_source=source_to_log
    )
    
    if new_note:
        print(f"📝 Successfully logged -> [{new_note.node_id}] {note_title}")
        builder.show_tree()
    print(polished_script)
