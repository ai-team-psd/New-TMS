def check_problematic_line(line_number=162486, context_lines=5):
    try:
        with open('DVLD.json', 'r') as f:
            # Read lines around the problematic line
            start_line = max(0, line_number - context_lines)
            end_line = line_number + context_lines
            
            for i, line in enumerate(f):
                if i < start_line:
                    continue
                if i > end_line:
                    break
                    
                if i == line_number:
                    print(f"\nProblematic line {i}:")
                    print("=" * 50)
                    print(line)
                    print("=" * 50)
                    print("\nTrying to parse as JSON:")
                    try:
                        import json
                        data = json.loads(line)
                        print(json.dumps(data, indent=2))
                    except json.JSONDecodeError as e:
                        print(f"JSON Parse Error: {str(e)}")
                else:
                    print(f"\nContext line {i}:")
                    print(line.strip())
                    
    except FileNotFoundError:
        print("Error: DVLD.json file not found")
    except Exception as e:
        print(f"Error reading file: {str(e)}")

if __name__ == "__main__":
    check_problematic_line() 