import fitz


class PDFParser:

    def extract_text(self, file_path):

        pages = []

        doc = fitz.open(file_path)

        for page_num, page in enumerate(doc):

            text = page.get_text()

            pages.append({
                "page": page_num + 1,
                "text": text
            })

        return pages