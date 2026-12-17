
records = [
    {
        "record_id": 1,
        "name": "Ali",
        "department": "Cyber Security",
        "access_level": "standard"
    },
    {
        "record_id": 2,
        "name": "Sara",
        "department": "Administration",
        "access_level": "restricted"
    }
]

def get_database_records():
    return records

def search_database(name):
    results = [
        record for record in records
        if record["name"].lower() == name.lower()
    ]

    return results
