from djoser.email import ActivationEmail as DjoserActivationEmail
from djoser.email import PasswordResetEmail as DjoserPasswordResetEmail
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings

class CustomActivationEmail(DjoserActivationEmail):
    def get_context_data(self):
        context = super().get_context_data()
        context["domain"] = settings.FRONTEND_DOMAIN.replace("https://", "").replace("http://", "")
        context["site_name"] = "EmpowerLawPH"
        context["activation_url"] = f"{context['protocol']}://{context['domain']}/{context['url']}"
        return context

    def send(self, to, **kwargs):
        context = self.get_context_data()
        subject = "Activate your EmpowerLawPH account"

        # You can also render from a template file instead of embedding HTML here
        html_content = f"""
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
                            <a href="{context['activation_url']}"
                               style="background-color: #0070c0; color: #ffffff; padding: 12px 25px; text-decoration: none; border-radius: 5px; font-weight: bold;">
                                Activate Account
                            </a>
                        </p>
                        <p style="font-size: 14px; color: #777777;">
                            If the button doesn't work, copy and paste this link into your browser:
                        </p>
                        <p style="font-size: 14px; color: #0070c0; word-break: break-word;">
                            {context['activation_url']}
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

        # Plain text version for fallback
        text_content = f"""
        You're receiving this email because you need to finish activation process on {context['site_name']}.

        Please go to the following page to activate your account:
        {context['activation_url']}

        Thanks for using our site!
        The {context['site_name']} team
        """

        # Compose and send email
        email_message = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[to],
        )
        email_message.attach_alternative(html_content, "text/html")
        email_message.send()


class CustomPasswordResetEmail(DjoserPasswordResetEmail):
    def get_context_data(self):
        context = super().get_context_data()
        context["domain"] = settings.FRONTEND_DOMAIN.replace("https://", "").replace("http://", "")
        context["site_name"] = "EmpowerLawPH"
        context["reset_url"] = f"{context['protocol']}://{context['domain']}/{context['url']}"
        return context

    def send(self, to, **kwargs):
        context = self.get_context_data()
        subject = "Reset your EmpowerLawPH password"

        html_content = f"""
            <div style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f5f7fa; padding: 40px;">
                <div style="max-width: 600px; margin: auto; background: #ffffff; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.05); overflow: hidden;">
                    <div style="background-color: #0070c0; padding: 20px; text-align: center;">
                        <h1 style="color: #ffffff; margin: 0;">EmpowerLawPH</h1>
                    </div>
                    <div style="padding: 30px;">
                        <h2 style="color: #333333;">Password Reset Requested</h2>
                        <p style="font-size: 16px; color: #555555;">
                            Hi <strong>{context['user'].email}</strong>,
                        </p>
                        <p style="font-size: 16px; color: #555555;">
                            We received a request to reset your EmpowerLawPH password. Click the button below to proceed:
                        </p>
                        <p style="text-align: center; margin: 30px 0;">
                            <a href="{context['reset_url']}"
                               style="background-color: #0070c0; color: #ffffff; padding: 12px 25px; text-decoration: none; border-radius: 5px; font-weight: bold;">
                                Reset Password
                            </a>
                        </p>
                        <p style="font-size: 14px; color: #777777;">
                            If the button doesn't work, copy and paste this link into your browser:
                        </p>
                        <p style="font-size: 14px; color: #0070c0; word-break: break-word;">
                            {context['reset_url']}
                        </p>
                        <hr style="margin: 40px 0; border: none; border-top: 1px solid #eeeeee;" />
                        <p style="font-size: 14px; color: #999999;">
                            If you didn't request this, you can ignore this email.
                        </p>
                        <p style="font-size: 14px; color: #999999;">— The EmpowerLawPH Team</p>
                    </div>
                </div>
            </div>
        """

        text_content = f"""
        You're receiving this email because you requested a password reset on {context['site_name']}.

        Please go to the following page to reset your password:
        {context['reset_url']}

        If you didn’t request this, you can ignore this email.

        Thanks,
        The {context['site_name']} Team
        """

        email_message = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[to],
        )
        email_message.attach_alternative(html_content, "text/html")
        email_message.send()
