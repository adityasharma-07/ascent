from botocore.exceptions import ClientError

from app.services.storage import LocalStorage, S3Storage


class FakeS3:
    """Just enough of the boto3 client for S3Storage."""

    def __init__(self):
        self.objects = {}

    def put_object(self, Bucket, Key, Body, ContentType):
        self.objects[(Bucket, Key)] = Body

    def get_object(self, Bucket, Key):
        if (Bucket, Key) not in self.objects:
            raise ClientError({"Error": {"Code": "NoSuchKey"}}, "GetObject")
        body = self.objects[(Bucket, Key)]
        return {"Body": type("Body", (), {"read": lambda self: body})()}

    def delete_object(self, Bucket, Key):
        self.objects.pop((Bucket, Key), None)


def test_local_storage_round_trip(tmp_path):
    storage = LocalStorage(tmp_path)
    storage.put("u/p.jpg", b"img", "image/jpeg")
    assert storage.get("u/p.jpg") == b"img"
    storage.delete("u/p.jpg")
    assert storage.get("u/p.jpg") is None
    storage.delete("u/p.jpg")


def test_s3_storage_round_trip():
    client = FakeS3()
    storage = S3Storage(client, "photos")
    storage.put("u/p.jpg", b"img", "image/jpeg")
    assert client.objects == {("photos", "u/p.jpg"): b"img"}
    assert storage.get("u/p.jpg") == b"img"
    storage.delete("u/p.jpg")
    assert storage.get("u/p.jpg") is None


def test_s3_client_uses_path_style_urls():
    from app.services.storage import _s3_client

    client = _s3_client("https://example.supabase.co/storage/v1/s3", "us-east-1", "id", "secret")
    url = client.generate_presigned_url("get_object", Params={"Bucket": "photos", "Key": "a.jpg"})
    assert url.startswith("https://example.supabase.co/storage/v1/s3/photos/a.jpg")
