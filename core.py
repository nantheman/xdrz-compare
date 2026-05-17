# core.py
import zipfile
import xml.etree.ElementTree as ET
import difflib
import tempfile
import re
from pathlib import Path
from typing import Dict

def normalize_sql(sql: str) -> str:
    if not sql:
        return ""
    lines = [line.strip() for line in sql.splitlines() if line.strip()]
    return '\n'.join(re.sub(r'\s+', ' ', line) for line in lines)


def clean_model_name(stem: str) -> str:
    return stem[:-11] if stem.lower().endswith('_data_model') else stem


def clean_report_name(stem: str) -> str:
    return stem[:-7] if stem.lower().endswith('_report') else stem


def extract_sql_from_xdmz(xdmz_path: Path) -> Dict[str, str]:
    sql_dict = {}
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(xdmz_path, 'r') as z:
            z.extractall(tmp)

        xml_files = list(Path(tmp).rglob("*.[xX][dD][mM]")) + list(Path(tmp).rglob("*.xml"))
        if not xml_files:
            return sql_dict

        xml_file = xml_files[0]

        try:
            tree = ET.parse(xml_file)
            root = tree.getroot()
        except Exception:
            return sql_dict

        ns = {'xp': 'http://xmlns.oracle.com/oxp/xmlp'}

        for ds in root.findall(".//xp:dataSet", ns):
            name = ds.get('name') or "Main_DataSet"
            sql_elem = ds.find("xp:sql", ns)
            if sql_elem is not None:
                sql_text = ''.join(sql_elem.itertext()).strip()
                if sql_text:
                    sql_dict[name] = sql_text

        for vs in root.findall(".//xp:valueSet", ns):
            vs_id = vs.get('id')
            if vs_id:
                sql_elem = vs.find("xp:sql", ns)
                if sql_elem is not None:
                    sql_text = ''.join(sql_elem.itertext()).strip()
                    if sql_text:
                        sql_dict[f"LOV_{vs_id}"] = sql_text

    return sql_dict


def extract_bip_fields_from_rtf(content: str) -> set[str]:
    patterns = [r'\$\{([^}]+)\}', r'<\?([^?]+)\?>', r'<\?=(.*?)\?>', r'<\?([^?]*?)\?>']
    fields = set()
    for pattern in patterns:
        for match in re.finditer(pattern, content, re.DOTALL | re.IGNORECASE):
            expr = match.group(1).strip()
            if expr:
                field = expr.split('.')[-1].strip()
                if len(field) > 1:
                    fields.add(field)
    return fields