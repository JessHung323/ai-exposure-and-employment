"""Create a font-faithful slide PDF from high-resolution final PPTX renders."""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
import re
import zipfile
ROOT=Path(__file__).resolve().parents[1]
output=ROOT/"presentation/tech_hiring_presentation.pdf"
c=canvas.Canvas(str(output),pagesize=(960,540),pageCompression=1)
c.setTitle("Is the tech hiring slowdown hitting younger workers harder?")
c.setAuthor("Jessica Hung")
with zipfile.ZipFile(ROOT/"presentation/tech_hiring_presentation.pptx") as package:
    slide_count=sum(bool(re.fullmatch(r"ppt/slides/slide\d+\.xml",name)) for name in package.namelist())
for i in range(1,slide_count+1):
    image=ROOT/f".slide-build/final-slide-{i}.png"
    if not image.is_file():
        raise FileNotFoundError(image)
    c.drawImage(ImageReader(str(image)),0,0,width=960,height=540)
    c.showPage()
c.save()
print(output)
