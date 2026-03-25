import os
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

def send_email(to_email, subject, body, html_body=None):
    """
    Send an email using SendGrid's Web API.
    If html_body is provided, it will be used as HTML content.
    """
    message = Mail(
        from_email=os.getenv('MAIL_DEFAULT_SENDER'),
        to_emails=to_email,
        subject=subject,
        plain_text_content=body,
        html_content=html_body
    )
    try:
        sg = SendGridAPIClient(os.getenv('SENDGRID_API_KEY'))
        response = sg.send(message)
        return response.status_code == 202
    except Exception as e:
        print(f"SendGrid API error: {e}")
        return False
