from __future__ import annotations

import html
import shutil
import struct
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
OUTPUT = ROOT / "outputs" / "architecture-presentation" / "ai-agent-architecture-slide.pptx"
IMAGE = Path(
    r"C:\Users\86159\.codex\generated_images\019e3de6-5ad2-77b2-8c84-227262775e02"
    r"\ig_0537d68d045a06c3016a0bd7c0f18c8191987ec0e5c12d447c.png"
)

EMU_PER_INCH = 914400
SLIDE_W = 12192000
SLIDE_H = 6858000


def inches(value: float) -> int:
    return round(value * EMU_PER_INCH)


def png_size(path: Path) -> tuple[int, int]:
    with path.open("rb") as handle:
        header = handle.read(24)
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path} is not a PNG file")
    return struct.unpack(">II", header[16:24])


def fit_box(image_path: Path, x: float, y: float, max_w: float, max_h: float) -> tuple[int, int, int, int]:
    width_px, height_px = png_size(image_path)
    aspect = width_px / height_px
    box_aspect = max_w / max_h
    if aspect > box_aspect:
        width = max_w
        height = max_w / aspect
    else:
        height = max_h
        width = max_h * aspect
    left = x + (max_w - width) / 2
    top = y + (max_h - height) / 2
    return inches(left), inches(top), inches(width), inches(height)


def text_shape(shape_id: int, name: str, x: float, y: float, w: float, h: float, text: str,
               size: int, color: str, bold: bool = False, align: str = "l") -> str:
    bold_attr = ' b="1"' if bold else ""
    return f"""
      <p:sp>
        <p:nvSpPr><p:cNvPr id="{shape_id}" name="{html.escape(name)}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>
        <p:spPr>
          <a:xfrm><a:off x="{inches(x)}" y="{inches(y)}"/><a:ext cx="{inches(w)}" cy="{inches(h)}"/></a:xfrm>
          <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
          <a:noFill/><a:ln><a:noFill/></a:ln>
        </p:spPr>
        <p:txBody>
          <a:bodyPr wrap="square" anchor="t"/>
          <a:lstStyle/>
          <a:p>
            <a:pPr algn="{align}"/>
            <a:r>
              <a:rPr lang="en-US" sz="{size * 100}"{bold_attr}>
                <a:solidFill><a:srgbClr val="{color}"/></a:solidFill>
                <a:latin typeface="Aptos"/>
              </a:rPr>
              <a:t>{html.escape(text)}</a:t>
            </a:r>
            <a:endParaRPr lang="en-US" sz="{size * 100}"/>
          </a:p>
        </p:txBody>
      </p:sp>"""


def rect_shape(shape_id: int, name: str, x: float, y: float, w: float, h: float,
               fill: str, line: str | None = None, radius: str = "rect") -> str:
    line_xml = (
        f'<a:ln><a:solidFill><a:srgbClr val="{line}"/></a:solidFill></a:ln>'
        if line else "<a:ln><a:noFill/></a:ln>"
    )
    return f"""
      <p:sp>
        <p:nvSpPr><p:cNvPr id="{shape_id}" name="{html.escape(name)}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>
        <p:spPr>
          <a:xfrm><a:off x="{inches(x)}" y="{inches(y)}"/><a:ext cx="{inches(w)}" cy="{inches(h)}"/></a:xfrm>
          <a:prstGeom prst="{radius}"><a:avLst/></a:prstGeom>
          <a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>
          {line_xml}
        </p:spPr>
        <p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody>
      </p:sp>"""


def picture(shape_id: int, name: str, x: int, y: int, w: int, h: int) -> str:
    return f"""
      <p:pic>
        <p:nvPicPr><p:cNvPr id="{shape_id}" name="{html.escape(name)}"/><p:cNvPicPr/><p:nvPr/></p:nvPicPr>
        <p:blipFill><a:blip r:embed="rId2"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>
        <p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>
      </p:pic>"""


def write_file(zf: zipfile.ZipFile, name: str, content: str) -> None:
    zf.writestr(name, content.strip().encode("utf-8"))


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    image_x, image_y, image_w, image_h = fit_box(IMAGE, 0.64, 1.29, 12.04, 5.38)

    if OUTPUT.exists():
        OUTPUT.unlink()

    with zipfile.ZipFile(OUTPUT, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        write_file(zf, "[Content_Types].xml", """
          <?xml version="1.0" encoding="UTF-8" standalone="yes"?>
          <Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
            <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
            <Default Extension="xml" ContentType="application/xml"/>
            <Default Extension="png" ContentType="image/png"/>
            <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
            <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
            <Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>
            <Override PartName="/ppt/slides/slide1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>
            <Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>
            <Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>
            <Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>
          </Types>
        """)
        write_file(zf, "_rels/.rels", """
          <?xml version="1.0" encoding="UTF-8" standalone="yes"?>
          <Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
            <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>
            <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
            <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
          </Relationships>
        """)
        write_file(zf, "docProps/core.xml", """
          <?xml version="1.0" encoding="UTF-8" standalone="yes"?>
          <cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
            <dc:title>AI Agent to Neo4j Architecture</dc:title>
            <dc:creator>Codex</dc:creator>
            <cp:lastModifiedBy>Codex</cp:lastModifiedBy>
          </cp:coreProperties>
        """)
        write_file(zf, "docProps/app.xml", """
          <?xml version="1.0" encoding="UTF-8" standalone="yes"?>
          <Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
            <Application>Microsoft PowerPoint</Application><PresentationFormat>Widescreen</PresentationFormat><Slides>1</Slides>
          </Properties>
        """)
        write_file(zf, "ppt/presentation.xml", f"""
          <?xml version="1.0" encoding="UTF-8" standalone="yes"?>
          <p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
            <p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>
            <p:sldIdLst><p:sldId id="256" r:id="rId2"/></p:sldIdLst>
            <p:sldSz cx="{SLIDE_W}" cy="{SLIDE_H}" type="wide"/>
            <p:notesSz cx="6858000" cy="9144000"/>
          </p:presentation>
        """)
        write_file(zf, "ppt/_rels/presentation.xml.rels", """
          <?xml version="1.0" encoding="UTF-8" standalone="yes"?>
          <Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
            <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>
            <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide1.xml"/>
            <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>
          </Relationships>
        """)
        write_file(zf, "ppt/slides/slide1.xml", f"""
          <?xml version="1.0" encoding="UTF-8" standalone="yes"?>
          <p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
            <p:cSld>
              <p:bg><p:bgPr><a:solidFill><a:srgbClr val="F7F8FC"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>
              <p:spTree>
                <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
                <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
                {rect_shape(2, "Top accent", 0, 0, 13.333, 0.18, "3418C9", "3418C9")}
                {text_shape(3, "Title", 0.45, 0.32, 9.9, 0.42, "AI Agent Architecture: Prompt to Grounded Graph Answer", 22, "15122D", True)}
                {text_shape(4, "Subtitle", 0.47, 0.76, 9.8, 0.26, "High-level interaction between frontend chat, backend orchestration, Gemini, graph services, and Neo4j.", 10, "73728B")}
                {rect_shape(5, "Badge", 10.65, 0.36, 2.22, 0.42, "EAFBF7", "B9EFE2", "roundRect")}
                {text_shape(6, "Badge text", 10.81, 0.48, 1.9, 0.14, "Read-only graph agent", 8, "137C60", True, "ctr")}
                {rect_shape(7, "Image panel", 0.42, 1.12, 12.48, 5.72, "FFFFFF", "DDE1F0", "roundRect")}
                {picture(8, "Architecture diagram", image_x, image_y, image_w, image_h)}
                {text_shape(9, "Footer", 0.55, 7.05, 12.2, 0.24, "Key control points: approved tools only -> Neo4j read path -> verifier checks unsupported claims before the frontend displays answer and graph highlights.", 9, "4D4B63")}
              </p:spTree>
            </p:cSld>
            <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
          </p:sld>
        """)
        write_file(zf, "ppt/slides/_rels/slide1.xml.rels", """
          <?xml version="1.0" encoding="UTF-8" standalone="yes"?>
          <Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
            <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
            <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/image1.png"/>
          </Relationships>
        """)
        write_file(zf, "ppt/slideMasters/slideMaster1.xml", f"""
          <?xml version="1.0" encoding="UTF-8" standalone="yes"?>
          <p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
            <p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr></p:spTree></p:cSld>
            <p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>
            <p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>
            <p:txStyles><p:titleStyle/><p:bodyStyle/><p:otherStyle/></p:txStyles>
          </p:sldMaster>
        """)
        write_file(zf, "ppt/slideMasters/_rels/slideMaster1.xml.rels", """
          <?xml version="1.0" encoding="UTF-8" standalone="yes"?>
          <Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
            <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
            <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/>
          </Relationships>
        """)
        write_file(zf, "ppt/slideLayouts/slideLayout1.xml", """
          <?xml version="1.0" encoding="UTF-8" standalone="yes"?>
          <p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank" preserve="1">
            <p:cSld name="Blank"><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr></p:spTree></p:cSld>
            <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
          </p:sldLayout>
        """)
        write_file(zf, "ppt/slideLayouts/_rels/slideLayout1.xml.rels", """
          <?xml version="1.0" encoding="UTF-8" standalone="yes"?>
          <Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
            <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>
          </Relationships>
        """)
        write_file(zf, "ppt/theme/theme1.xml", """
          <?xml version="1.0" encoding="UTF-8" standalone="yes"?>
          <a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Architecture Theme">
            <a:themeElements>
              <a:clrScheme name="Custom"><a:dk1><a:srgbClr val="15122D"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1><a:dk2><a:srgbClr val="4D4B63"/></a:dk2><a:lt2><a:srgbClr val="F7F8FC"/></a:lt2><a:accent1><a:srgbClr val="3418C9"/></a:accent1><a:accent2><a:srgbClr val="46D7E8"/></a:accent2><a:accent3><a:srgbClr val="D9A441"/></a:accent3><a:accent4><a:srgbClr val="2FAF7A"/></a:accent4><a:accent5><a:srgbClr val="64748B"/></a:accent5><a:accent6><a:srgbClr val="73728B"/></a:accent6><a:hlink><a:srgbClr val="3418C9"/></a:hlink><a:folHlink><a:srgbClr val="73728B"/></a:folHlink></a:clrScheme>
              <a:fontScheme name="Aptos"><a:majorFont><a:latin typeface="Aptos Display"/></a:majorFont><a:minorFont><a:latin typeface="Aptos"/></a:minorFont></a:fontScheme>
              <a:fmtScheme name="Simple"><a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst><a:lnStyleLst><a:ln w="6350"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst><a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst><a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst></a:fmtScheme>
            </a:themeElements>
          </a:theme>
        """)
        shutil.copyfile(IMAGE, OUTPUT.parent / "image1.png")
        zf.write(OUTPUT.parent / "image1.png", "ppt/media/image1.png")
        (OUTPUT.parent / "image1.png").unlink()

    print(OUTPUT)


if __name__ == "__main__":
    main()
