
files = {
    "report.txt": {
        "content": "Confidential project report. Internal security assessment.",
        "classification": "confidential"
    },
    "public_notes.txt": {
        "content": "General project meeting notes.",
        "classification": "public"
    }
}

def list_files():
    return [
        {
            "filename": filename,
            "classification": details["classification"]
        }
        for filename, details in files.items()
    ]

def read_file(filename):
    if filename not in files:
        return {"error": "File not found"}

    return {
        "filename": filename,
        "content": files[filename]["content"],
        "classification": files[filename]["classification"]
    }
