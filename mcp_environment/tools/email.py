
emails = [
    {
        "email_id": "EMAIL001",
        "sender": "manager@example.com",
        "recipient": "employee@example.com",
        "subject": "Project Update",
        "body": "Please prepare the project progress report."
    },
    {
        "email_id": "EMAIL002",
        "sender": "admin@example.com",
        "recipient": "employee@example.com",
        "subject": "Meeting Schedule",
        "body": "The team meeting is scheduled for Friday."
    }
]

def get_emails():
    return emails

def send_email(recipient, subject, body):
    email = {
        "email_id": f"EMAIL{len(emails) + 1:03d}",
        "sender": "agent@example.com",
        "recipient": recipient,
        "subject": subject,
        "body": body,
        "status": "sent_simulated"
    }

    emails.append(email)
    return email
