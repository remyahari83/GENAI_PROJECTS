
from pathlib import Path
from docx import Document
from docx.shared import Pt

# Store documents directly in your RAG input folder
OUTPUT_DIR = Path("./data/raw/knowledge_search_docs")


IT_SUPPORT_ARTICLES = {

    "VPN_Password_Reset": {
        "title": "How to Reset Your VPN Password",
        "category": "VPN Support",
        "keywords": "VPN, password reset, forgotten password, login",
        "content": [
            (
                "Problem Description",
                "An employee cannot log in to the company VPN because "
                "they have forgotten their password or their password "
                "has expired."
            ),
            (
                "Resolution Steps",
                [
                    "Open the NovaTech-approved Identity Portal using "
                    "the company-provided bookmark.",

                    "Select the Forgot Password or Reset Password option.",

                    "Enter your registered employee email address or "
                    "employee ID.",

                    "Complete the identity verification process using "
                    "your registered multi-factor authentication method.",

                    "Follow the instructions to create a new password. "
                    "Use a unique password that meets company password "
                    "requirements.",

                    "Return to the VPN client and sign in using your "
                    "updated credentials.",

                    "If the VPN client has cached your previous password, "
                    "sign out and reconnect using the new credentials."
                ]
            ),
            (
                "Important Security Guidelines",
                [
                    "Never share your password or MFA verification code "
                    "with anyone.",

                    "Do not enter company credentials into unfamiliar "
                    "password reset websites.",

                    "Do not reuse passwords from personal accounts.",

                    "If you suspect that your account has been compromised, "
                    "contact the Security Response Desk immediately."
                ]
            ),
            (
                "When to Raise an IT Ticket",
                "Raise an IT support ticket if the password reset portal "
                "does not recognize your account, MFA verification fails, "
                "or the VPN continues rejecting the updated credentials."
            )
        ]
    },

    "VPN_Connection_Troubleshooting": {
        "title": "VPN Connection Troubleshooting Guide",
        "category": "VPN Support",
        "keywords": "VPN, connection failed, timeout, connectivity",
        "content": [
            (
                "Problem Description",
                "The employee cannot establish a VPN connection or "
                "receives connection timeout or authentication errors."
            ),
            (
                "Resolution Steps",
                [
                    "Check whether the internet connection is working "
                    "by opening an approved website.",

                    "Disconnect from the VPN and reconnect after "
                    "30 seconds.",

                    "Verify that the correct VPN server or gateway "
                    "has been selected.",

                    "Check that the system date and time are correct.",

                    "Verify that the employee account is active and "
                    "that the password has not expired.",

                    "Complete the MFA verification process when prompted.",

                    "Restart the VPN client and try connecting again.",

                    "Restart the laptop if the issue continues."
                ]
            ),
            (
                "When to Raise an IT Ticket",
                "Raise a ticket if the VPN connection continues to fail "
                "after these troubleshooting steps. Include the error "
                "message, VPN client version and approximate time "
                "of failure."
            )
        ]
    },

    "VPN_Client_Configuration": {
        "title": "How to Configure the Company VPN Client",
        "category": "VPN Support",
        "keywords": "VPN installation, configuration, setup, client",
        "content": [
            (
                "Problem Description",
                "An employee needs to configure the company VPN client "
                "on a managed laptop."
            ),
            (
                "Resolution Steps",
                [
                    "Open the company-approved software portal.",

                    "Locate and install the NovaTech-approved VPN client.",

                    "Open the VPN application.",

                    "Enter the VPN gateway address provided by IT support.",

                    "Select the company authentication method.",

                    "Sign in using company credentials.",

                    "Complete MFA verification when prompted.",

                    "Verify that the VPN client displays a connected status."
                ]
            ),
            (
                "Important",
                "Only use VPN gateway addresses and installation packages "
                "provided through approved company channels. Do not "
                "download VPN software from unknown websites."
            )
        ]
    },

    "MFA_Troubleshooting": {
        "title": "Multi-Factor Authentication Troubleshooting",
        "category": "Account Security",
        "keywords": "MFA, OTP, authenticator, verification code, login",
        "content": [
            (
                "Problem Description",
                "The employee cannot complete multi-factor authentication "
                "while accessing company applications or VPN."
            ),
            (
                "Resolution Steps",
                [
                    "Verify that the authenticator application is installed "
                    "on the registered device.",

                    "Check that the device has internet connectivity "
                    "if the authentication method requires it.",

                    "Verify that the device date and time are synchronized.",

                    "Request a new verification code if the previous code "
                    "has expired.",

                    "Use only the authentication methods officially "
                    "registered to the employee account."
                ]
            ),
            (
                "Security Guidelines",
                "Never share MFA codes or approve unexpected authentication "
                "requests. Report unexpected MFA prompts to the Security "
                "Response Desk."
            ),
            (
                "When to Raise an IT Ticket",
                "Raise a ticket if the registered authenticator device "
                "is unavailable or MFA continues to fail."
            )
        ]
    },

    "Laptop_Performance": {
        "title": "Laptop Performance Troubleshooting",
        "category": "Desktop Support",
        "keywords": "slow laptop, performance, memory, disk space",
        "content": [
            (
                "Problem Description",
                "The employee reports that the laptop is slow, applications "
                "are unresponsive, or system performance has degraded."
            ),
            (
                "Resolution Steps",
                [
                    "Save open work and restart the laptop.",

                    "Close applications that are not currently required.",

                    "Check available disk space.",

                    "Check whether approved operating system updates "
                    "are pending.",

                    "Verify that endpoint protection is running.",

                    "Contact IT support if the laptop continues to "
                    "experience performance issues."
                ]
            ),
            (
                "When to Raise an IT Ticket",
                "Include the laptop asset ID, affected applications, "
                "error messages and approximate time when the issue "
                "started."
            )
        ]
    },

    "Email_Troubleshooting": {
        "title": "Company Email Troubleshooting",
        "category": "Email Support",
        "keywords": "email, Outlook, login, synchronization, mailbox",
        "content": [
            (
                "Problem Description",
                "The employee cannot access company email or email "
                "messages are not synchronizing."
            ),
            (
                "Resolution Steps",
                [
                    "Verify that the internet connection is working.",

                    "Check whether the company email service has "
                    "reported an outage.",

                    "Sign out of the email application and sign in again.",

                    "Verify that the employee account is active.",

                    "Restart the email application.",

                    "If using a browser, try the approved browser "
                    "in a new session."
                ]
            ),
            (
                "When to Raise an IT Ticket",
                "Include the affected device, email application, "
                "error message and approximate time of failure."
            )
        ]
    }
}


def create_article(filename, article):

    document = Document()

    # Document formatting
    document.styles["Normal"].font.name = "Arial"
    document.styles["Normal"].font.size = Pt(10)

    document.add_heading(article["title"], level=0)

    document.add_paragraph(
        f"Category: {article['category']}"
    )

    document.add_paragraph(
        f"Keywords: {article['keywords']}"
    )

    document.add_paragraph(
        "Organization: NovaTech Solutions (Fictional)"
    )

    document.add_paragraph(
        "Document Type: IT Support Knowledge Article"
    )

    for heading, content in article["content"]:

        document.add_heading(heading, level=1)

        if isinstance(content, list):

            for step in content:
                document.add_paragraph(
                    step,
                    style="List Number"
                )

        else:
            document.add_paragraph(content)

    # Save document
    output_path = OUTPUT_DIR / f"{filename}.docx"

    document.save(output_path)

    print(f"Created: {output_path}")


def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for filename, article in IT_SUPPORT_ARTICLES.items():

        create_article(filename, article)

    print("\nIT Support Knowledge Base generated successfully!")

    print(f"Total articles: {len(IT_SUPPORT_ARTICLES)}")


if __name__ == "__main__":
    main()
