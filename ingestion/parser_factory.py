from ingestion.pdf_parser import PDFParser

from ingestion.docx_parser import (
    DOCXParser
)

from ingestion.excel_parser import (
    ExcelParser
)


class ParserFactory:

    @staticmethod
    def get_parser(
        file_name
    ):

        extension = (
            file_name
            .split(".")[-1]
            .lower()
        )

        parsers = {
            "pdf": PDFParser(),
            "docx": DOCXParser(),
            "xlsx": ExcelParser(),
            "xls": ExcelParser()
        }

        parser = parsers.get(extension)

        if not parser:

            raise ValueError(
                f"Unsupported file type: {extension}"
            )

        return parser