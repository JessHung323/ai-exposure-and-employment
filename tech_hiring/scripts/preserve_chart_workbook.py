"""Restore the unchanged source workbook lost by the presentation importer.

Only the original referenced chart is repaired. New charts remain literal data
until the finalizer packages their new workbooks. No formulas are fabricated.
"""
from pathlib import Path
import copy
import io
import sys
import zipfile
import xml.etree.ElementTree as ET

source,candidate=map(Path,sys.argv[1:3])
CHART="ppt/slides/charts/chart1.xml"
RELS="ppt/slides/charts/_rels/chart1.xml.rels"
WORKBOOK="ppt/embeddings/chart-data-snapshot-001.xlsx"
NS={"c":"http://schemas.openxmlformats.org/drawingml/2006/chart"}
ET.register_namespace("", "http://schemas.openxmlformats.org/package/2006/content-types")
ET.register_namespace("c", NS["c"])
ET.register_namespace("r", "http://schemas.openxmlformats.org/officeDocument/2006/relationships")
with zipfile.ZipFile(source) as src,zipfile.ZipFile(candidate) as dest:
    old=ET.fromstring(src.read(CHART))
    new=ET.fromstring(dest.read(CHART))
    assert [x.text for x in old.findall(".//c:f",NS)]==[x.text for x in new.findall(".//c:f",NS)]
    external=old.find("c:externalData",NS)
    assert external is not None and new.find("c:externalData",NS) is None
    new.append(copy.deepcopy(external))
    types=ET.fromstring(dest.read("[Content_Types].xml"))
    original_types=ET.fromstring(src.read("[Content_Types].xml"))
    if not any(e.get("Extension")=="xlsx" for e in types):
        entry=next(e for e in original_types if e.get("Extension")=="xlsx")
        types.append(copy.deepcopy(entry))
    replacements={CHART:ET.tostring(new,encoding="utf-8",xml_declaration=True),
                  RELS:src.read(RELS),WORKBOOK:src.read(WORKBOOK),
                  "[Content_Types].xml":ET.tostring(types,encoding="utf-8",xml_declaration=True)}
    output=io.BytesIO()
    with zipfile.ZipFile(output,"w",zipfile.ZIP_DEFLATED) as z:
        for item in dest.infolist():
            z.writestr(item,replacements.pop(item.filename,dest.read(item.filename)))
        for name,content in replacements.items():
            z.writestr(name,content)
candidate.write_bytes(output.getvalue())
print("Restored the original embedded workbook and its unchanged chart relationship.")
