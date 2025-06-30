from djoser import email
import requests
import os
from djoser.email import PasswordResetEmail as DjoserPasswordResetEmail
from django.conf import settings

RESEND_API_KEY = os.getenv("RESEND_API_KEY")


class CustomPasswordResetEmail(DjoserPasswordResetEmail):
    def get_context_data(self):
        context = super().get_context_data()
        context["domain"] = settings.FRONTEND_DOMAIN.replace("https://", "").replace("http://", "")
        context["site_name"] = "EmpowerLawPh"
        return context

class CustomActivationEmail(email.ActivationEmail):
    def send(self, to, **kwargs):
        context = self.get_context_data()
        activation_url = f"{context['protocol']}://{context['domain']}/{context['url']}"

        subject = "Activate your EmpowerLawPH account"
        html_body = f"""
            <div style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f5f7fa; padding: 40px;">
                <div style="max-width: 600px; margin: auto; background: #ffffff; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.05); overflow: hidden;">
                    <div style="background-color: #0070c0; padding: 20px; text-align: center;">
                        <h1 style="color: #ffffff; margin: 0;">EmpowerLawPH</h1>
                    </div>
                    <div style="padding: 30px;">
                        <h2 style="color: #333333;">Welcome 👋</h2>
                        <p style="font-size: 16px; color: #555555;">
                            Hi <strong>{context['user'].email}</strong>,
                        </p>
                        <p style="font-size: 16px; color: #555555;">
                            Thank you for registering with EmpowerLawPH. Please click the button below to activate your account:
                        </p>
                        <p style="text-align: center; margin: 30px 0;">
                            <a href="{activation_url}"
                               style="background-color: #0070c0; color: #ffffff; padding: 12px 25px; text-decoration: none; border-radius: 5px; font-weight: bold;">
                                Activate Account
                            </a>
                        </p>
                        <p style="font-size: 14px; color: #777777;">
                            If the button doesn't work, copy and paste this link into your browser:
                        </p>
                        <p style="font-size: 14px; color: #0070c0; word-break: break-word;">
                            {activation_url}
                        </p>
                        <hr style="margin: 40px 0; border: none; border-top: 1px solid #eeeeee;" />
                        <p style="font-size: 14px; color: #999999;">
                            Need help? Just reply to this email.
                        </p>
                        <p style="font-size: 14px; color: #999999;">— The EmpowerLawPH Team</p>
                    </div>
                </div>
            </div>
        """

        response = requests.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {RESEND_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "from": "EmpowerLawPH <onboarding@resend.dev>",
                "to": to,
                "subject": subject,
                "html": html_body,
            },
        )

        if response.status_code >= 400:
            print("❌ Resend Email Error:", response.status_code, response.text)
