import glob
import json
import re
import os

def parse_markdown_exams(directory):
    json_output = []
    errors = []
    
    # Find all matching markdown files
    files = glob.glob(os.path.join(directory, "practice-exam-*.md"))
    
    # Sort files to maintain order (optional but good for consistency)
    # Extract number from filename to sort numerically
    def get_file_number(filename):
        match = re.search(r'practice-exam-(\d+)\.md', filename)
        return int(match.group(1)) if match else 0
        
    files.sort(key=get_file_number)

    print(f"Found {len(files)} files to process.")

    for filepath in files:
        filename = os.path.basename(filepath)
        file_id = os.path.splitext(filename)[0] # e.g., practice-exam-9
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            errors.append(f"Error reading file {filename}: {str(e)}")
            continue

        # Split content by "Number. " to find questions
        # This regex looks for a digit followed by a dot and a space at the start of a line
        # We use a lookahead to split but keep the delimiter, or we can just find all matches
        
        # Strategy: Iterate line by line to build state machine might be more robust for error detection
        lines = content.split('\n')
        
        current_question = {}
        current_options = {}
        current_q_num = None
        capturing_question = False
        capturing_options = False
        
        # Regex patterns
        q_start_pattern = re.compile(r'^(\d+)\.\s+(.+)')
        option_pattern = re.compile(r'^\s*-\s+([A-Z])\.\s+(.+)')
        answer_pattern = re.compile(r'Correct answer:\s*([A-Z](?:,\s*[A-Z])*)', re.IGNORECASE)
        
        # We will process the file in chunks or just iterate lines
        # Let's try a block-based approach using regex to split the file into question blocks first
        # But simple line iteration is often safer for error reporting
        
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            
            # Skip metadata or empty lines if we aren't in a question
            if not line:
                i += 1
                continue
                
            # Check for new question start
            q_match = q_start_pattern.match(line)
            if q_match:
                # If we were building a question, save it (or report error if incomplete)
                if current_q_num is not None:
                    # Validate previous question
                    if current_question and current_options and 'answer' in current_question:
                        current_question['options'] = current_options
                        json_output.append(current_question)
                    else:
                        # Missing something
                        missing = []
                        if not current_options: missing.append("options")
                        if 'answer' not in current_question: missing.append("answer")
                        errors.append(f"File: {filename}, Question: {current_q_num} - Incomplete data. Missing: {', '.join(missing)}")

                # Start new question
                current_q_num = q_match.group(1)
                current_question = {
                    "id": f"{file_id}_q{current_q_num}",
                    "question": q_match.group(2),
                    "options": {},
                    "answer": None,
                    "category": None,
                    "stats": {
                        "correct_count": 0,
                        "incorrect_count": 0
                    }
                }
                current_options = {}
                capturing_question = True
                i += 1
                continue

            # If we are inside a question, check for options
            opt_match = option_pattern.match(line)
            if opt_match and current_q_num:
                opt_char = opt_match.group(1)
                opt_text = opt_match.group(2)
                current_options[opt_char] = opt_text
                i += 1
                continue
            
            # Check for answer
            # Answers are usually inside <details>... Correct answer: X ... </details>
            # We might see "Correct answer: X" on a line by itself or indented
            ans_match = answer_pattern.search(line)
            if ans_match and current_q_num:
                current_question['answer'] = ans_match.group(1)
                i += 1
                continue
            
            # If it's just text and we are capturing question (multi-line question text)
            # This is a bit tricky if options haven't started yet
            if capturing_question and not current_options and not line.startswith('<') and not line.startswith('Correct answer'):
                 # Append to question text if it's a continuation
                 # But be careful not to append unrelated text
                 current_question['question'] += " " + line
            
            i += 1

        # Handle the very last question
        if current_q_num is not None:
             if current_question and current_options and 'answer' in current_question:
                current_question['options'] = current_options
                json_output.append(current_question)
             else:
                missing = []
                if not current_options: missing.append("options")
                if 'answer' not in current_question: missing.append("answer")
                errors.append(f"File: {filename}, Question: {current_q_num} - Incomplete data (EOF). Missing: {', '.join(missing)}")

    # Write output
    output_path = os.path.join(directory, 'all_exams.json')
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(json_output, f, indent=2, ensure_ascii=False)
        
    print(f"Successfully converted {len(json_output)} questions.")
    print(f"Saved to {output_path}")
    
    if errors:
        print("\n--- ERRORS FOUND ---")
        for err in errors:
            print(err)
    else:
        print("\nNo errors found.")

if __name__ == "__main__":
    # Current directory based on user context
    target_dir = r"c:\Users\oscar\Documents\Cursos\CCP\Web"
    parse_markdown_exams(target_dir)
