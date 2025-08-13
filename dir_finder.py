import os
import json

def build_file_tree(root_dir, exclude_dirs=None, exclude_extensions=None):
    if exclude_dirs is None:
        exclude_dirs = []
    if exclude_extensions is None:
        exclude_extensions = []

    def recurse(directory):
        tree = {}
        try:
            entries = os.listdir(directory)
        except PermissionError:
            return {}

        for entry in entries:
            full_path = os.path.join(directory, entry)

            if os.path.isdir(full_path):
                if entry not in exclude_dirs:
                    subtree = recurse(full_path)
                    if subtree:
                        tree[entry] = subtree
            else:
                # Skip excluded extensions
                if any(entry.lower().endswith(ext.lower()) for ext in exclude_extensions):
                    continue
                tree.setdefault("__files__", []).append(entry)

        return tree

    return recurse(root_dir)

def main():
    base_path = os.getcwd()
    excluded_dirs = ["venv", "__pycache__", ".git"]
    excluded_extensions = [".obj", ".pyc", ".log", ".tmp"]

    file_tree = build_file_tree(
        base_path,
        exclude_dirs=excluded_dirs,
        exclude_extensions=excluded_extensions
    )

    print(f"\nSaving directory structure to output.json...\n")

    with open("dir_structure.json", "w", encoding="utf-8") as f:
        json.dump(file_tree, f, indent=2)

if __name__ == "__main__":
    main()
