from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

from create_ai_architecture_slide import (
    IMAGE,
    SLIDE_H,
    SLIDE_W,
    fit_box,
    inches,
    picture,
    rect_shape,
    text_shape,
    write_file,
)


ROOT = Path(__file__).resolve().parents[3]
OUTPUT = ROOT / "outputs" / "architecture-presentation" / "ai-agent-architecture-deck.pptx"


def slide_xml(content: str) -> str:
    return f"""
      <?xml version="1.0" encoding="UTF-8" standalone="yes"?>
      <p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
        <p:cSld>
          <p:bg><p:bgPr><a:solidFill><a:srgbClr val="F7F8FC"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>
          <p:spTree>
            <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
            <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
            {content}
          </p:spTree>
        </p:cSld>
        <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
      </p:sld>
    """


def common_header(title: str, subtitle: str, badge: str, start_id: int = 2) -> tuple[str, int]:
    content = [
        rect_shape(start_id, "Top accent", 0, 0, 13.333, 0.18, "3418C9", "3418C9"),
        text_shape(start_id + 1, "Title", 0.45, 0.34, 9.7, 0.42, title, 22, "15122D", True),
        text_shape(start_id + 2, "Subtitle", 0.47, 0.79, 9.8, 0.26, subtitle, 10, "73728B"),
        rect_shape(start_id + 3, "Badge", 10.55, 0.37, 2.32, 0.42, "EAFBF7", "B9EFE2", "roundRect"),
        text_shape(start_id + 4, "Badge text", 10.73, 0.49, 1.96, 0.14, badge, 8, "137C60", True, "ctr"),
    ]
    return "\n".join(content), start_id + 5


def problem_statement_slide() -> str:
    header, sid = common_header(
        "Problem Statement",
        "Operations teams need a faster way to ask dependency questions when a system is unhealthy or down.",
        "AI-powered graph queries",
    )
    body = [
        header,
        rect_shape(sid, "Problem panel", 0.68, 1.32, 5.85, 4.88, "FFFFFF", "DDE1F0", "roundRect"),
        text_shape(sid + 1, "Problem label", 1.02, 1.66, 1.45, 0.16, "CURRENT GAP", 8, "3418C9", True),
        text_shape(sid + 2, "Problem title", 1.02, 2.02, 4.85, 0.32, "Dependency impact is hard to answer quickly.", 15, "15122D", True),
        text_shape(sid + 3, "Problem body 1", 1.02, 2.62, 4.85, 0.36,
                   "System dependency relationships are stored in a backend graph database, but users still need an easier query layer.",
                   10, "4D4B63"),
        text_shape(sid + 4, "Problem body 2", 1.02, 3.24, 4.85, 0.36,
                   "When one system is down, teams need to identify downstream impact, related internal systems, and probable root causes.",
                   10, "4D4B63"),
        text_shape(sid + 5, "Problem body 3", 1.02, 3.86, 4.85, 0.36,
                   "The goal is a web app that lets users ask natural-language questions and receive grounded graph answers.",
                   10, "4D4B63"),
        rect_shape(sid + 6, "Stack ribbon", 1.02, 5.28, 4.9, 0.45, "F2F0FF", "D7D1FF", "roundRect"),
        text_shape(sid + 7, "Stack ribbon text", 1.22, 5.43, 4.5, 0.14,
                   "Web stack: Vite + React frontend, Node.js + Express backend, Neo4j graph database",
                   8, "3418C9", True),
        rect_shape(sid + 8, "Query panel", 6.84, 1.32, 5.74, 4.88, "15122D", "15122D", "roundRect"),
        text_shape(sid + 9, "Query label", 7.18, 1.66, 1.62, 0.16, "QUERY EXAMPLES", 8, "46D7E8", True),
        text_shape(sid + 10, "Query title", 7.18, 2.02, 4.7, 0.32, "Ask impact and diagnostic questions directly.", 15, "FFFFFF", True),
        text_shape(sid + 11, "Query 1", 7.18, 2.66, 4.78, 0.2, "1. If System A is down, what downstream systems are affected?", 10, "E8EAF6", True),
        text_shape(sid + 12, "Query 2", 7.18, 3.13, 4.78, 0.2, "2. List all internal systems and their dependency relationships.", 10, "E8EAF6", True),
        text_shape(sid + 13, "Query 3", 7.18, 3.6, 4.78, 0.2, "3. Find the probable root cause from upstream dependency paths.", 10, "E8EAF6", True),
        text_shape(sid + 14, "Future label", 7.18, 4.43, 1.25, 0.16, "FUTURE", 8, "D9A441", True),
        text_shape(sid + 15, "Future body", 7.18, 4.78, 4.78, 0.46,
                   "Connect a second data layer for system logs, then use AI to detect patterns and predict whether a system may go down.",
                   10, "FFFFFF"),
        text_shape(sid + 16, "Problem footer", 0.72, 7.05, 11.85, 0.2,
                   "Outcome: a safer natural-language interface over graph dependencies, without exposing direct database control to users.",
                   8, "4D4B63"),
    ]
    return slide_xml("\n".join(body))


def overview_slide() -> str:
    header, sid = common_header(
        "Project Architecture Overview",
        "The chatbot turns a user prompt into a grounded graph answer, backed by a React UI, Node API, Gemini, and Neo4j.",
        "System dependency chatbot",
    )
    cards = [
        ("1", "Frontend experience", "ChatPanel collects the prompt, shows graph highlights, and keeps the user in the graph workflow.", "46D7E8"),
        ("2", "Backend orchestration", "Controllers route chat requests into a bounded AI agent that can only call approved backend tools.", "3418C9"),
        ("3", "Graph truth source", "GraphService talks to Neo4j for System nodes and AFFECTS relationships with protocol and propagate data.", "2FAF7A"),
        ("4", "Grounded response", "A verifier checks the answer against tool trace and graph data before the frontend displays it.", "D9A441"),
    ]
    body = [header]
    for index, (num, title, desc, color) in enumerate(cards):
        x = 0.68 + (index % 2) * 6.18
        y = 1.34 + (index // 2) * 1.82
        body.extend([
            rect_shape(sid, f"Card {num}", x, y, 5.72, 1.34, "FFFFFF", "DDE1F0", "roundRect"),
            rect_shape(sid + 1, f"Card {num} marker", x + 0.28, y + 0.26, 0.46, 0.46, color, color, "roundRect"),
            text_shape(sid + 2, f"Card {num} number", x + 0.43, y + 0.39, 0.16, 0.12, num, 8, "FFFFFF", True, "ctr"),
            text_shape(sid + 3, f"Card {num} title", x + 0.92, y + 0.24, 4.35, 0.24, title, 13, "15122D", True),
            text_shape(sid + 4, f"Card {num} desc", x + 0.92, y + 0.58, 4.34, 0.5, desc, 9, "4D4B63"),
        ])
        sid += 5
    body.extend([
        rect_shape(sid, "Implementation strip", 0.68, 5.1, 11.9, 1.78, "FFFFFF", "DDE1F0", "roundRect"),
        rect_shape(sid + 1, "Implementation divider", 6.5, 5.28, 0.01, 1.42, "DDE1F0", "DDE1F0"),
        text_shape(sid + 2, "Tech stack label", 0.96, 5.36, 2.1, 0.17, "TECH STACK NEEDED", 8, "3418C9", True),
        text_shape(sid + 3, "Tech stack line 1", 0.96, 5.69, 5.0, 0.18, "Frontend: React + Vite graph workspace", 9, "15122D", True),
        text_shape(sid + 4, "Tech stack line 2", 0.96, 5.98, 5.0, 0.18, "Backend: Node.js + Express orchestration API", 9, "15122D", True),
        text_shape(sid + 5, "Tech stack line 3", 0.96, 6.27, 5.0, 0.18, "AI / data: Gemini API + Neo4j graph database", 9, "15122D", True),
        text_shape(sid + 6, "Dependencies label", 6.82, 5.36, 2.7, 0.17, "DEPENDENCIES DOWNLOADED", 8, "137C60", True),
        text_shape(sid + 7, "Dependencies line 1", 6.82, 5.69, 5.25, 0.18, "Frontend npm: react, react-dom, vite, @vitejs/plugin-react", 9, "15122D", True),
        text_shape(sid + 8, "Dependencies line 2", 6.82, 5.98, 5.25, 0.18, "Graph UI npm: cytoscape, react-cytoscapejs", 9, "15122D", True),
        text_shape(sid + 9, "Dependencies line 3", 6.82, 6.27, 5.25, 0.18, "Backend npm: express, cors, dotenv, neo4j-driver, @google/genai", 9, "15122D", True),
        text_shape(sid + 10, "Overview footer", 0.72, 7.05, 11.85, 0.2,
                   "Core design principle: Gemini reasons over prompts and tool results; backend services keep database access and safety boundaries.",
                   8, "4D4B63"),
    ])
    return slide_xml("\n".join(body))


def diagram_slide() -> str:
    image_x, image_y, image_w, image_h = fit_box(IMAGE, 0.64, 1.29, 12.04, 5.38)
    header, sid = common_header(
        "AI Agent Architecture: Prompt to Grounded Graph Answer",
        "High-level interaction between frontend chat, backend orchestration, Gemini, graph services, and Neo4j.",
        "Read-only graph agent",
    )
    body = [
        header,
        rect_shape(sid, "Image panel", 0.42, 1.12, 12.48, 5.72, "FFFFFF", "DDE1F0", "roundRect"),
        picture(sid + 1, "Architecture diagram", image_x, image_y, image_w, image_h),
        text_shape(sid + 2, "Footer", 0.55, 7.05, 12.2, 0.24,
                   "Key control points: approved tools only -> Neo4j read path -> verifier checks unsupported claims before the frontend displays answer and graph highlights.",
                   9, "4D4B63"),
    ]
    return slide_xml("\n".join(body))


def process_slide() -> str:
    header, sid = common_header(
        "Prompt Processing Flow",
        "What happens after the user submits a graph question.",
        "Runtime sequence",
    )
    steps = [
        ("01", "Prompt enters the backend", "Frontend sends the chat question and recent history to the backend API."),
        ("02", "Agent chooses safe tools", "The orchestrator builds a prompt and Gemini selects from approved read-only graph tools."),
        ("03", "Graph services query Neo4j", "Backend services resolve systems and fetch nodes, relationships, protocols, and traversal results."),
        ("04", "Tool trace grounds the answer", "The agent drafts an answer using only returned tool data and records the trace."),
        ("05", "Verifier checks claims", "A second model compares the draft against graph data and can revise unsupported statements."),
        ("06", "Frontend renders outcome", "The answer, verification metadata, and graph highlight action return to the UI."),
    ]
    body = [header]
    for index, (num, title, desc) in enumerate(steps):
        y = 1.3 + index * 0.84
        body.extend([
            rect_shape(sid, f"Step {num} marker", 0.72, y + 0.02, 0.56, 0.4, "3418C9", "3418C9", "roundRect"),
            text_shape(sid + 1, f"Step {num} num", 0.86, y + 0.14, 0.28, 0.11, num, 7, "FFFFFF", True, "ctr"),
            text_shape(sid + 2, f"Step {num} title", 1.55, y - 0.01, 3.45, 0.23, title, 13, "15122D", True),
            text_shape(sid + 3, f"Step {num} desc", 5.05, y - 0.01, 7.25, 0.32, desc, 10, "4D4B63"),
        ])
        sid += 4
    body.extend([
        rect_shape(sid, "Safety callout", 0.7, 6.55, 12.0, 0.55, "FFF9EA", "F2D492", "roundRect"),
        text_shape(sid + 1, "Safety text", 0.95, 6.73, 11.45, 0.15,
                   "Safety boundary: chatbot requests cannot directly write to Neo4j; all graph access goes through backend-owned tools and services.",
                   9, "5C4514", True),
    ])
    return slide_xml("\n".join(body))


def slide_rels(has_image: bool) -> str:
    image_rel = (
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/image1.png"/>'
        if has_image else ""
    )
    return f"""
      <?xml version="1.0" encoding="UTF-8" standalone="yes"?>
      <Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
        <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
        {image_rel}
      </Relationships>
    """


def write_static_parts(zf: zipfile.ZipFile) -> None:
    slide_overrides = "\n".join(
        f'<Override PartName="/ppt/slides/slide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        for i in range(1, 5)
    )
    write_file(zf, "[Content_Types].xml", f"""
      <?xml version="1.0" encoding="UTF-8" standalone="yes"?>
      <Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
        <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
        <Default Extension="xml" ContentType="application/xml"/>
        <Default Extension="png" ContentType="image/png"/>
        <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
        <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
        <Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>
        {slide_overrides}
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
        <dc:title>AI Agent to Neo4j Architecture</dc:title><dc:creator>Codex</dc:creator><cp:lastModifiedBy>Codex</cp:lastModifiedBy>
      </cp:coreProperties>
    """)
    write_file(zf, "docProps/app.xml", """
      <?xml version="1.0" encoding="UTF-8" standalone="yes"?>
      <Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
        <Application>Microsoft PowerPoint</Application><PresentationFormat>Widescreen</PresentationFormat><Slides>4</Slides>
      </Properties>
    """)
    write_file(zf, "ppt/presentation.xml", f"""
      <?xml version="1.0" encoding="UTF-8" standalone="yes"?>
      <p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
        <p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>
        <p:sldIdLst><p:sldId id="256" r:id="rId2"/><p:sldId id="257" r:id="rId3"/><p:sldId id="258" r:id="rId4"/><p:sldId id="259" r:id="rId5"/></p:sldIdLst>
        <p:sldSz cx="{SLIDE_W}" cy="{SLIDE_H}" type="wide"/><p:notesSz cx="6858000" cy="9144000"/>
      </p:presentation>
    """)
    write_file(zf, "ppt/_rels/presentation.xml.rels", """
      <?xml version="1.0" encoding="UTF-8" standalone="yes"?>
      <Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
        <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>
        <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide1.xml"/>
        <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide2.xml"/>
        <Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide3.xml"/>
        <Relationship Id="rId5" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide4.xml"/>
        <Relationship Id="rId6" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>
      </Relationships>
    """)
    write_file(zf, "ppt/slideMasters/slideMaster1.xml", """
      <?xml version="1.0" encoding="UTF-8" standalone="yes"?>
      <p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
        <p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr></p:spTree></p:cSld>
        <p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>
        <p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst><p:txStyles><p:titleStyle/><p:bodyStyle/><p:otherStyle/></p:txStyles>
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
        <p:cSld name="Blank"><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr></p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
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


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    if OUTPUT.exists():
        OUTPUT.unlink()
    with zipfile.ZipFile(OUTPUT, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        write_static_parts(zf)
        write_file(zf, "ppt/slides/slide1.xml", problem_statement_slide())
        write_file(zf, "ppt/slides/slide2.xml", overview_slide())
        write_file(zf, "ppt/slides/slide3.xml", diagram_slide())
        write_file(zf, "ppt/slides/slide4.xml", process_slide())
        write_file(zf, "ppt/slides/_rels/slide1.xml.rels", slide_rels(False))
        write_file(zf, "ppt/slides/_rels/slide2.xml.rels", slide_rels(False))
        write_file(zf, "ppt/slides/_rels/slide3.xml.rels", slide_rels(True))
        write_file(zf, "ppt/slides/_rels/slide4.xml.rels", slide_rels(False))
        shutil.copyfile(IMAGE, OUTPUT.parent / "image1.png")
        zf.write(OUTPUT.parent / "image1.png", "ppt/media/image1.png")
        (OUTPUT.parent / "image1.png").unlink()
    print(OUTPUT)


if __name__ == "__main__":
    main()
