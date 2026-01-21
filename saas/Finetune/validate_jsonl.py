#!/usr/bin/env python3
import json

def validate_jsonl(file_path):
    count = 0
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                json.loads(line.strip())
                count += 1
            except json.JSONDecodeError as e:
                print(f"Invalid JSON at line {count + 1}: {e}")
                return False

    print(f"All {count} lines are valid JSON")
    return True

if __name__ == "__main__":
    validate_jsonl('yogateria_finetune_dataset.jsonl')