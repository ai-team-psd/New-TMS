import json

def read_first_10_objects():
    try:
        with open('DVLD.json', 'r') as f:
            # Read the first 10 objects
            data = []
            for i, line in enumerate(f):
                if i >= 10:
                    break
                try:
                    obj = json.loads(line)
                    data.append(obj)
                except json.JSONDecodeError:
                    continue
            
            # Print the objects in a readable format
            for i, obj in enumerate(data, 1):
                print(f"\nObject {i}:")
                print(json.dumps(obj, indent=2))

    except FileNotFoundError:
        print("Error: DVLD.json file not found")
    except Exception as e:
        print(f"Error reading file: {str(e)}")

if __name__ == "__main__":
    read_first_10_objects() 