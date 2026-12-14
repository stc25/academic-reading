from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from reading.models import ActivityTurn, ReadingSession


class UploadedTextAdminTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("root", "root@x.org", "pw-root-12345")
        self.reader = User.objects.create_user("reader", "reader@x.org", "pw-reader-12345")
        self.client.force_login(self.admin)
        self.list_url = reverse("admin:reading_uploadedtext_changelist")
        self.upload = self._session("up:1", "My own essay", uploaded=True)
        self.library = self._session("lib:1", "Zebra catalogue piece", uploaded=False)
        ActivityTurn.objects.create(
            session=self.upload, activity_id="a1", turn=ActivityTurn.OPENING,
            content="hi",
        )

    def _session(self, ref, title, uploaded):
        return ReadingSession.objects.create(
            user=self.reader, session_key="k", source_ref=ref, title=title, body="Text. " * 20,
            uploaded=uploaded, language_code="de", language_name="German", level_id="b1",
        )

    def test_list_shows_only_uploaded_texts_with_their_reader(self):
        response = self.client.get(self.list_url)
        self.assertContains(response, "My own essay")
        self.assertContains(response, "reader@x.org")
        self.assertNotContains(response, "Zebra catalogue piece")

    def test_superuser_can_delete_an_upload_and_its_turns(self):
        pk = self.upload.pk
        response = self.client.post(
            reverse("admin:reading_uploadedtext_delete", args=[pk]), {"post": "yes"}
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(ReadingSession.objects.filter(pk=pk).exists())
        self.assertFalse(ActivityTurn.objects.filter(session_id=pk).exists())
        self.assertTrue(ReadingSession.objects.filter(pk=self.library.pk).exists())

    def test_bulk_delete_action(self):
        response = self.client.post(
            self.list_url,
            {"action": "delete_selected", "_selected_action": [self.upload.pk], "post": "yes"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(ReadingSession.objects.filter(pk=self.upload.pk).exists())

    def test_library_session_cannot_be_deleted_through_this_admin(self):
        response = self.client.post(
            reverse("admin:reading_uploadedtext_delete", args=[self.library.pk]), {"post": "yes"}
        )
        self.assertEqual(response.status_code, 302)  # admin redirects: object not found
        self.assertTrue(ReadingSession.objects.filter(pk=self.library.pk).exists())

    def test_no_add_button(self):
        self.assertEqual(self.client.get(reverse("admin:reading_uploadedtext_add")).status_code, 403)
