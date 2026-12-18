import pandas as pd


class ExcelParser:

    def extract_text(
        self,
        file_path
    ):

        excel_data = pd.read_excel(
            file_path,
            sheet_name=None
        )

        pages = []

        page_num = 1

        for sheet_name, df in excel_data.items():

            text = df.to_string()

            pages.append({
                "page": page_num,
                "text": (
                    f"Sheet: {sheet_name}\n\n{text}"
                )
            })

            page_num += 1

        return pages