import email
import os
import tempfile
import unittest
from unittest.mock import patch

from app.utils import send_report_email


class SendReportEmailTests(unittest.TestCase):
    def test_missing_smtp_credentials_do_not_report_success(self):
        with patch("smtplib.SMTP") as smtp:
            sent = send_report_email(
                to_email="patient@example.invalid",
                patient_name="Patient",
                token_no="T-1",
                department="General",
                symptoms="Test",
                report="Test report",
                doctor_name="Doctor",
            )

        self.assertFalse(sent)
        smtp.assert_not_called()

    def test_report_attachment_is_sent_to_patient_email(self):
        attachment_content = b"%PDF-1.4 test report"
        with tempfile.TemporaryDirectory() as directory:
            attachment_path = os.path.join(directory, "report.pdf")
            with open(attachment_path, "wb") as attachment:
                attachment.write(attachment_content)

            with patch("smtplib.SMTP") as smtp:
                server = smtp.return_value.__enter__.return_value
                server.sendmail.return_value = {}
                sent = send_report_email(
                    to_email="patient@example.invalid",
                    patient_name="Patient",
                    token_no="T-1",
                    department="General",
                    symptoms="Test",
                    report="Test report",
                    doctor_name="Doctor",
                    smtp_host="smtp.example.invalid",
                    smtp_user="sender@example.invalid",
                    smtp_password="test-password",
                    report_files=[{
                        "path": attachment_path,
                        "original_name": "patient-report.pdf",
                    }],
                )

        self.assertTrue(sent)
        args = server.sendmail.call_args.args
        self.assertEqual(args[0], "sender@example.invalid")
        self.assertEqual(args[1], "patient@example.invalid")
        message = email.message_from_string(args[2])
        attachments = [
            part for part in message.walk()
            if part.get_content_disposition() == "attachment"
        ]
        self.assertEqual(len(attachments), 1)
        self.assertEqual(attachments[0].get_filename(), "patient-report.pdf")
        self.assertEqual(attachments[0].get_payload(decode=True), attachment_content)

    def test_missing_attachment_prevents_sending(self):
        with patch("smtplib.SMTP") as smtp:
            sent = send_report_email(
                to_email="patient@example.invalid",
                patient_name="Patient",
                token_no="T-1",
                department="General",
                symptoms="Test",
                report="Test report",
                doctor_name="Doctor",
                smtp_host="smtp.example.invalid",
                smtp_user="sender@example.invalid",
                smtp_password="test-password",
                report_files=[{
                    "path": "missing-report.pdf",
                    "original_name": "patient-report.pdf",
                }],
            )

        self.assertFalse(sent)
        smtp.assert_not_called()

    def test_smtp_recipient_rejection_is_not_reported_as_success(self):
        with patch("smtplib.SMTP") as smtp:
            smtp.return_value.__enter__.return_value.sendmail.return_value = {
                "patient@example.invalid": (550, b"Recipient rejected")
            }
            sent = send_report_email(
                to_email="patient@example.invalid",
                patient_name="Patient",
                token_no="T-1",
                department="General",
                symptoms="Test",
                report="Test report",
                doctor_name="Doctor",
                smtp_host="smtp.example.invalid",
                smtp_user="sender@example.invalid",
                smtp_password="test-password",
            )

        self.assertFalse(sent)


if __name__ == "__main__":
    unittest.main()
