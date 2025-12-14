import json
import os

def get_resolved_answer_text(item):
    """
    Resolves the answer keys (e.g. 'A', 'B') to their actual text values from options.
    Returns a sorted, comma-joined string of answer texts.
    """
    if not item.get('answer') or not item.get('options'):
        return ""
    
    # Split answers (handle "A, B" format)
    answer_keys = [k.strip() for k in item['answer'].split(',')]
    
    resolved_texts = []
    for key in answer_keys:
        # We assume the key exists in options, but let's be safe
        # The key in options might be "A" or "A." depending on parsing, 
        # but based on previous script it should be "A"
        text = item['options'].get(key)
        if text:
            resolved_texts.append(text.strip())
        else:
            # Fallback if key not found (shouldn't happen with valid data)
            resolved_texts.append(f"MISSING_KEY_{key}")
            
    # Sort to ensure "A, B" is same as "B, A" if the text is the same
    resolved_texts.sort()
    return " || ".join(resolved_texts)

def deduplicate_exams(directory):
    input_path = os.path.join(directory, 'all_exams.json')
    output_path = os.path.join(directory, 'all_exams_optimized.json')
    
    if not os.path.exists(input_path):
        print(f"Error: {input_path} not found.")
        return

    with open(input_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    print(f"Loaded {len(data)} questions.")
    
    unique_questions = []
    # Dictionary to track seen questions.
    # Key: question text
    # Value: List of dicts { 'id': '...', 'answer_text': '...' }
    seen_hashes = {}
    
    duplicates_removed = 0
    variations_kept = 0
    
    print("\n--- PROCESSING ---")
    
    for item in data:
        q_text = item.get('question', '').strip()
        a_text = get_resolved_answer_text(item)
        item_id = item.get('id')
        
        if not q_text:
            # Skip empty questions if any
            continue
            
        if q_text in seen_hashes:
            # Potential duplicate found (same question text)
            existing_entries = seen_hashes[q_text]
            
            is_duplicate = False
            match_id = None
            
            for entry in existing_entries:
                if entry['answer_text'] == a_text:
                    is_duplicate = True
                    match_id = entry['id']
                    break
            
            if is_duplicate:
                print(f"[REMOVED] Duplicate: {item_id} matches {match_id}")
                duplicates_removed += 1
            else:
                print(f"[KEPT] Variation: {item_id} matches question of {existing_entries[0]['id']} but has different answer.")
                # Add to unique and update seen hashes
                unique_questions.append(item)
                existing_entries.append({'id': item_id, 'answer_text': a_text})
                variations_kept += 1
                
        else:
            # New question
            unique_questions.append(item)
            seen_hashes[q_text] = [{'id': item_id, 'answer_text': a_text}]

    # Save output
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(unique_questions, f, indent=2, ensure_ascii=False)
        
    print("\n--- SUMMARY ---")
    print(f"Original count: {len(data)}")
    print(f"Final count:    {len(unique_questions)}")
    print(f"Duplicates removed: {duplicates_removed}")
    print(f"Variations kept:    {variations_kept}")
    print(f"Saved to {output_path}")

if __name__ == "__main__":
    target_dir = r"c:\Users\oscar\Documents\Cursos\CCP\Web"
    deduplicate_exams(target_dir)
