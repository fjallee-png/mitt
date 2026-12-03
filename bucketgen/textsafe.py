"""Text that leaves Python: file names and paths handed to other programs.

Filip's PCs are Swedish Windows: paths and tags can hold å ä ö (Å Ä Ö), and Windows moves text between programs in
several code pages (Python's ANSI 1252, the console's OEM 850, UTF-8 / UTF-16 in files and APIs). The rules here:
  - file names the engine writes are ASCII: the Swedish letters folded as the shop writes them (å ä -> a, ö -> o),
    other accents stripped, anything else '_'; the text inside the files (labels, stycklista) keeps its å ä ö;
  - OpenCascade gets only ASCII paths (geom.occ_util.occ_path): a folder like 'C:\\Users\\Björn' or 'Ritningar\\Övrigt'
    is reached through the working directory, never spelled out to it;
  - every text file is read and written as UTF-8 (settings and job files also tolerate a BOM: utf-8-sig).
"""
import unicodedata

SV = str.maketrans({'å': 'a', 'ä': 'a', 'ö': 'o', 'Å': 'A', 'Ä': 'A', 'Ö': 'O', 'ø': 'o', 'Ø': 'O', 'æ': 'ae', 'Æ': 'AE',
                    'ß': 'ss', ' ': '_', '+': '-'})


def ascii_name(s):
    """'08 S60 öra' -> '08_S60_ora'; 'PL1600_GÖTEBORG' -> 'PL1600_GOTEBORG'. ASCII characters are kept as they are."""
    s = unicodedata.normalize('NFKD', str(s).translate(SV))
    return ''.join(c if c.isascii() else '_' for c in s if not unicodedata.combining(c))
