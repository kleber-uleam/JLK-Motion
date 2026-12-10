from django.test import SimpleTestCase

from storages.backends.s3boto3 import S3Boto3Storage


class SupabaseStorageTests(SimpleTestCase):
    def test_url_publica_del_bucket(self):
        storage = S3Boto3Storage(
            bucket_name="media",
            endpoint_url="https://abc123.storage.supabase.co/storage/v1/s3",
            region_name="us-east-1",
            access_key="clave",
            secret_key="secreto",
            custom_domain="abc123.supabase.co/storage/v1/object/public/media",
            addressing_style="path",
            querystring_auth=False,
            signature_version="s3v4",
        )

        self.assertEqual(
            storage.url("products/camiseta.jpg"),
            "https://abc123.supabase.co/storage/v1/object/public/media/products/camiseta.jpg",
        )
