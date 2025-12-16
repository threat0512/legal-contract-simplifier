import uuid
from datetime import timedelta
from io import BytesIO

from minio import Minio
from minio.deleteobjects import DeleteObject


class MinioService:
    def __init__(self, endpoint: str, access_key: str, secret_key: str, bucket_name: str):
        """Initialize MinIO client with explicit parameters"""
        if not all([endpoint, access_key, secret_key, bucket_name]):
            raise ValueError("MinIO endpoint, access_key, secret_key, and bucket_name are required")

        self.client = Minio(
            endpoint=endpoint,
            access_key=access_key,
            secret_key=secret_key,
            secure=False,
        )
        self.bucket_name = bucket_name
        self.ensure_bucket_exists()

    def check_connection(self) -> bool:
        """Check if MinIO server is reachable"""
        try:
            self.client.list_buckets()
            return True
        except Exception:
            return False

    def ensure_bucket_exists(self):
        """Create bucket if it doesn't exist"""
        try:
            if not self.client.bucket_exists(bucket_name=self.bucket_name):
                self.client.make_bucket(bucket_name=self.bucket_name)
                print(f"Bucket '{self.bucket_name}' created successfully")
        except Exception as e:
            print(f"Error checking/creating bucket: {e}")
            raise

    def generate_object_name(self, filename: str, prefix: str = "pdfs") -> str:
        unique_id = str(uuid.uuid4())[:8]
        return f"{prefix}/{unique_id}_{filename}"

    def generate_presigned_put_url(
        self, object_name: str, expiry: timedelta = timedelta(hours=1)
    ) -> str:
        """Generate presigned PUT URL for uploading to MinIO"""
        try:
            return self.client.presigned_put_object(
                bucket_name=self.bucket_name, object_name=object_name, expires=expiry
            )
        except Exception as e:
            print(f"Error generating presigned URL: {e}")
            raise

    def check_object_exists(self, object_name: str) -> bool:
        """Check if an object exists in MinIO"""
        try:
            self.client.stat_object(bucket_name=self.bucket_name, object_name=object_name)
            return True
        except Exception:
            return False

    def get_object(self, object_name: str) -> bytes:
        """Download an object from MinIO"""
        with self.client.get_object(
            bucket_name=self.bucket_name, object_name=object_name
        ) as response:
            return response.read()

    def put_object(self, object_name: str, data: bytes, content_type: str):
        """Upload a new object to MinIO from bytes"""
        try:
            self.client.put_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
                data=BytesIO(data),
                length=len(data),
                content_type=content_type,
            )
        except Exception as e:
            print(f"Error uploading object {object_name}: {e}")
            raise

    def _delete_helper(self, object_names: list[str]) -> dict:
        """Helper to delete multiple objects and report results."""
        if not object_names:
            return {"removed": [], "errors": []}

        delete_object_list = [DeleteObject(name) for name in object_names]
        errors = self.client.remove_objects(
            bucket_name=self.bucket_name, delete_object_list=delete_object_list
        )
        error_list = [{"object_name": err.object_name, "error": err.message} for err in errors]
        removed_set = set(object_names) - {err.object_name for err in error_list}
        return {"removed": list(removed_set), "errors": error_list}

    def delete_object(self, object_name: str) -> dict:
        """Delete a single object."""
        return self._delete_helper([object_name])

    def delete_object_many(self, object_names: list[str]) -> dict:
        """Delete many objects."""
        return self._delete_helper(object_names)

    def delete_all(self) -> dict:
        """Delete all objects in the bucket."""
        all_objects = [
            obj.object_name
            for obj in self.client.list_objects(bucket_name=self.bucket_name, recursive=True)
        ]
        return self._delete_helper(all_objects)

    def file_exists(self, object_name: str) -> bool:
        # Check if a file exists in MinIO by object name.
        try:
            self.client.stat_object(bucket_name=self.bucket_name, object_name=object_name)
            return True
        except Exception:
            return False

    def upload_file_from_bytes(self, object_name: str, file_data: bytes, content_type: str) -> str:
        """
        Upload file data from bytes to MinIO.
        Args:
            object_name: The object name/path in MinIO
            file_data: File content as bytes
            content_type: MIME type
        Returns:
            object_name
        """
        file_stream = BytesIO(file_data)
        file_size = len(file_data)
        self.client.put_object(
            bucket_name=self.bucket_name,
            object_name=object_name,
            data=file_stream,
            length=file_size,
            content_type=content_type,
        )
        return object_name

    def download_file(self, object_name: str) -> bytes:
        # Download a file from MinIO and return as bytes.
        response = self.client.get_object(bucket_name=self.bucket_name, object_name=object_name)
        data = response.read()
        response.close()
        response.release_conn()
        return data
