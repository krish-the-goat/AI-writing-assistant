import logging
import smtplib
from email.message import EmailMessage
from config import settings
import asyncio

logger = logging.getLogger(__name__)


def send_verification_email_sync(to_email: str, code: str):
    """
    Sends a beautifully formatted HTML email containing the verification code.
    Runs synchronously but we will wrap it in asyncio.to_thread.
    """
    msg = EmailMessage()
    msg['Subject'] = 'Your Verification Code'
    msg['From'] = f"AI Writing Assistant <{settings.SMTP_USER}>"
    msg['To'] = to_email

    html_content = f"""
    <html>
      <body style="font-family: Arial, sans-serif; background-color: #f9fafb; padding: 40px; color: #111827;">
        <div style="max-width-md mx-auto bg-white p-8 rounded-xl shadow-sm border border-gray-100 text-center">
          <h1 style="color: #6d28d9; margin-bottom: 20px;">Welcome!</h1>
          <p style="font-size: 16px; color: #4b5563; margin-bottom: 30px;">
            Thank you for registering. Please use the following 6-digit code to verify your email address and activate your account.
          </p>
          <div style="background-color: #f3f4f6; padding: 15px; border-radius: 8px; font-size: 32px; font-weight: bold; letter-spacing: 4px; color: #111827;">
            {code}
          </div>
          <p style="font-size: 14px; color: #9ca3af; margin-top: 30px;">
            If you did not request this code, you can safely ignore this email.
          </p>
        </div>
      </body>
    </html>
    """

    msg.set_content(f"Your verification code is: {code}")
    msg.add_alternative(html_content, subtype='html')

    try:
        # Connect to SMTP server
        with smtplib.SMTP_SSL(settings.SMTP_SERVER, settings.SMTP_PORT) as server:
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
        logger.info("Verification email sent to %s", to_email)
    except Exception as e:
        logger.error("Failed to send verification email to %s: %s", to_email, str(e))
        # In a real app, consider raising or queuing for retry


async def send_verification_email(to_email: str, code: str):
    """Async wrapper for the SMTP sending logic."""
    await asyncio.to_thread(send_verification_email_sync, to_email, code)

def send_password_reset_email_sync(to_email: str, code: str):
    """
    Sends a beautifully formatted HTML email containing the password reset code.
    """
    msg = EmailMessage()
    msg['Subject'] = 'Password Reset Request'
    msg['From'] = f"AI Writing Assistant <{settings.SMTP_USER}>"
    msg['To'] = to_email

    html_content = f"""
    <html>
      <body style="font-family: Arial, sans-serif; background-color: #f9fafb; padding: 40px; color: #111827;">
        <div style="max-width-md mx-auto bg-white p-8 rounded-xl shadow-sm border border-gray-100 text-center">
          <h1 style="color: #6d28d9; margin-bottom: 20px;">Password Reset</h1>
          <p style="font-size: 16px; color: #4b5563; margin-bottom: 30px;">
            We received a request to reset your password. Please use the following 6-digit code to choose a new password.
          </p>
          <div style="background-color: #f3f4f6; padding: 15px; border-radius: 8px; font-size: 32px; font-weight: bold; letter-spacing: 4px; color: #111827;">
            {code}
          </div>
          <p style="font-size: 14px; color: #9ca3af; margin-top: 30px;">
            If you did not request a password reset, you can safely ignore this email.
          </p>
        </div>
      </body>
    </html>
    """

    msg.set_content(f"Your password reset code is: {code}")
    msg.add_alternative(html_content, subtype='html')

    try:
        with smtplib.SMTP_SSL(settings.SMTP_SERVER, settings.SMTP_PORT) as server:
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
        logger.info("Password reset email sent to %s", to_email)
    except Exception as e:
        logger.error("Failed to send password reset email to %s: %s", to_email, str(e))

async def send_password_reset_email(to_email: str, code: str):
    """Async wrapper for the SMTP sending logic."""
    await asyncio.to_thread(send_password_reset_email_sync, to_email, code)
