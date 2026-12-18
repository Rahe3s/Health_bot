class TextCleaner:

    @staticmethod
    def clean(text):

        lines = text.splitlines()

        cleaned_lines = []

        for line in lines:

            line = line.strip()

            if line:
                cleaned_lines.append(line)

        return "\n".join(cleaned_lines)