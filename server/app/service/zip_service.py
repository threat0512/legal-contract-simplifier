import zipfile
from io import BytesIO


class ZipService:
    @staticmethod
    def extract_pdfs(zip_bytes: bytes) -> list[tuple[str, bytes]]:
        """
        Extract all PDF files from ZIP

        Args:
            zip_bytes: ZIP file content as bytes

        Returns:
            List of tuples (filename, pdf_bytes)
        """

        pdf_files = []

        try:
            with zipfile.ZipFile(BytesIO(zip_bytes), "r") as zip_ref:
                for file_info in zip_ref.filelist:
                    # skip dirs
                    if file_info.is_dir():
                        continue

                    filename = file_info.filename

                    if filename.lower().endswith(".pdf"):
                        pdf_bytes = zip_ref.read(filename)

                        # Extract just the filename without path
                        clean_filename = filename.split("/")[-1]
                        pdf_files.append((clean_filename, pdf_bytes))

        except zipfile.BadZipFile as e:
            raise ValueError("Invalid ZIP file") from e

        if not pdf_files:
            raise ValueError("No PDF files found in ZIP")

        return pdf_files
