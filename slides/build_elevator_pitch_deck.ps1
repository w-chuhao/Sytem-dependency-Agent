$ErrorActionPreference = 'Stop'

$outPath = Join-Path $PSScriptRoot 'system-dependency-intelligence-elevator-pitch.pptx'
$previewDir = Join-Path $PSScriptRoot 'system-dependency-intelligence-preview'

$navy = 0x211407
$panel = 0x352417
$panel2 = 0x422C1C
$white = 0xF7F3EE
$muted = 0xB9B2AA
$cyan = 0xEED322
$purple = 0xF65C8B
$green = 0x9DDC67
$amber = 0x53B7FF
$dark = 0x160D08

function Pt([double]$inches) { return $inches * 72 }

function Add-Text {
    param($slide, [string]$text, [double]$x, [double]$y, [double]$w, [double]$h,
          [double]$size = 18, [int]$color = $white, [bool]$bold = $false,
          [int]$align = 1, [string]$font = 'Aptos', [double]$margin = 0)
    $shape = $slide.Shapes.AddTextbox(1, (Pt $x), (Pt $y), (Pt $w), (Pt $h))
    $shape.TextFrame2.MarginLeft = Pt $margin
    $shape.TextFrame2.MarginRight = Pt $margin
    $shape.TextFrame2.MarginTop = 0
    $shape.TextFrame2.MarginBottom = 0
    $shape.TextFrame2.WordWrap = -1
    $shape.TextFrame2.AutoSize = 0
    $range = $shape.TextFrame2.TextRange
    $range.Text = $text
    $range.Font.Name = $font
    $range.Font.Size = $size
    $range.Font.Fill.ForeColor.RGB = $color
    $range.Font.Bold = $(if ($bold) { -1 } else { 0 })
    $range.ParagraphFormat.Alignment = $align
    $range.ParagraphFormat.SpaceWithin = 1.0
    return $shape
}

function Add-Rect {
    param($slide, [double]$x, [double]$y, [double]$w, [double]$h,
          [int]$fill = $panel, [int]$line = $panel, [double]$radiusShape = 5,
          [double]$transparency = 0)
    $shape = $slide.Shapes.AddShape($radiusShape, (Pt $x), (Pt $y), (Pt $w), (Pt $h))
    $shape.Fill.ForeColor.RGB = $fill
    $shape.Fill.Transparency = $(if ($transparency -gt 1) { $transparency / 100 } else { $transparency })
    $shape.Line.ForeColor.RGB = $line
    $shape.Line.Weight = 1.2
    return $shape
}

function Add-Line {
    param($slide, [double]$x1, [double]$y1, [double]$x2, [double]$y2,
          [int]$color = $cyan, [double]$weight = 2, [bool]$arrow = $false)
    $line = $slide.Shapes.AddLine((Pt $x1), (Pt $y1), (Pt $x2), (Pt $y2))
    $line.Line.ForeColor.RGB = $color
    $line.Line.Weight = $weight
    if ($arrow) { $line.Line.EndArrowheadStyle = 3 }
    return $line
}

function Add-Label {
    param($slide, [string]$text, [double]$x, [double]$y, [double]$w, [double]$h,
          [int]$fill = $panel2, [int]$color = $white, [double]$size = 12,
          [bool]$bold = $true, [int]$line = $panel2)
    $shape = Add-Rect $slide $x $y $w $h $fill $line 5 0
    $shape.TextFrame2.VerticalAnchor = 3
    $shape.TextFrame2.MarginLeft = Pt 0.08
    $shape.TextFrame2.MarginRight = Pt 0.08
    $range = $shape.TextFrame2.TextRange
    $range.Text = $text
    $range.Font.Name = 'Aptos'
    $range.Font.Size = $size
    $range.Font.Bold = $(if ($bold) { -1 } else { 0 })
    $range.Font.Fill.ForeColor.RGB = $color
    $range.ParagraphFormat.Alignment = 2
    return $shape
}

function Add-Base {
    param($slide, [string]$title, [string]$kicker, [int]$number)
    $slide.FollowMasterBackground = 0
    $bg = $slide.Background.Fill
    $bg.Solid()
    $bg.ForeColor.RGB = $navy
    Add-Text $slide $kicker.ToUpper() 0.48 0.22 5.5 0.25 8.5 $cyan $true | Out-Null
    Add-Text $slide $title 0.48 0.55 12.1 0.62 26 $white $true | Out-Null
    Add-Line $slide 0.48 1.20 12.85 1.20 $panel2 1 | Out-Null
    Add-Text $slide ('{0:D2}/06' -f $number) 12.14 7.10 0.72 0.18 7.5 $muted $false 3 | Out-Null
}

function Add-IconDot {
    param($slide, [double]$x, [double]$y, [int]$color = $cyan, [double]$size = 0.12)
    $dot = $slide.Shapes.AddShape(9, (Pt $x), (Pt $y), (Pt $size), (Pt $size))
    $dot.Fill.ForeColor.RGB = $color
    $dot.Line.Visible = 0
    return $dot
}

$ppt = New-Object -ComObject PowerPoint.Application
$ppt.Visible = -1
$presentation = $ppt.Presentations.Add()
$presentation.PageSetup.SlideWidth = Pt 13.333
$presentation.PageSetup.SlideHeight = Pt 7.5

# Slide 1 — problem to guided resolution
$s = $presentation.Slides.Add(1, 12)
Add-Base $s 'From scattered symptoms to guided resolution' 'System Dependency Intelligence Platform' 1
Add-Text $s 'Symptoms arrive first.' 0.56 1.50 5.15 0.58 29 $white $true | Out-Null
Add-Text $s 'The cause arrives later.' 0.56 2.10 5.15 0.58 29 $purple $true | Out-Null
Add-Text $s 'The agent connects fragmented operational context, narrows the likely source, and keeps the response team focused through resolution.' 0.58 2.95 4.65 1.18 15 $muted $false | Out-Null
Add-Label $s 'Earlier shared understanding' 0.58 4.45 2.08 0.44 $cyan $dark 11 $true $cyan | Out-Null
Add-Label $s 'Right people · Right problem' 2.82 4.45 2.24 0.44 $purple $white 11 $true $purple | Out-Null

$sources = @(
    @{t='CHATS'; y=1.62; c=$cyan},
    @{t='DASHBOARDS'; y=2.34; c=$purple},
    @{t='REPORTS'; y=3.06; c=$cyan},
    @{t='VENDORS'; y=3.78; c=$purple}
)
foreach ($item in $sources) {
    Add-Label $s $item.t 6.05 $item.y 1.62 0.46 $panel $white 10 $true $item.c | Out-Null
    Add-Line $s 7.67 ($item.y + 0.23) 8.28 3.00 $item.c 1.4 $true | Out-Null
}
$agent = Add-Rect $s 8.30 2.12 2.12 1.74 $panel2 $cyan 5 0
Add-Text $s 'AI' 8.49 2.35 1.72 0.38 20 $cyan $true 2 | Out-Null
Add-Text $s "INVESTIGATION`nASSISTANT" 8.49 2.76 1.72 0.65 13 $white $true 2 | Out-Null
Add-Line $s 10.42 3.00 11.05 3.00 $cyan 2.5 $true | Out-Null
Add-Label $s 'LIKELY CAUSE' 11.08 2.17 1.56 0.48 $cyan $dark 10 $true $cyan | Out-Null
Add-Label $s 'RELEVANT TEAMS' 11.08 2.78 1.56 0.48 $purple $white 9.5 $true $purple | Out-Null
Add-Label $s 'NEXT ACTION' 11.08 3.39 1.56 0.48 $panel $white 10 $true $cyan | Out-Null
Add-Text $s 'Less noise. Less wasted effort. Faster action.' 6.05 5.42 6.55 0.55 20 $white $true 2 | Out-Null

# Slide 2 — OODA loop
$s = $presentation.Slides.Add(2, 12)
Add-Base $s 'A continuous OODA loop for incident response' 'How the platform works' 2
$cx = 4.12; $cy = 3.87
$centre = $s.Shapes.AddShape(9, (Pt 3.18), (Pt 2.93), (Pt 1.88), (Pt 1.88))
$centre.Fill.ForeColor.RGB = $panel2; $centre.Line.ForeColor.RGB = $cyan; $centre.Line.Weight = 2
Add-Text $s "AI INCIDENT`nASSISTANT" 3.38 3.45 1.48 0.62 14 $white $true 2 | Out-Null
$nodes = @(
    @{n='01'; title='OBSERVE'; sub="Live MELT +`nsystem relationships"; x=3.12; y=1.50; c=$cyan},
    @{n='02'; title='ORIENT'; sub="Graph +`nknowledge base"; x=5.38; y=2.90; c=$purple},
    @{n='03'; title='DECIDE'; sub="Evidence +`nresponse options"; x=3.12; y=5.20; c=$cyan},
    @{n='04'; title='ACT'; sub="Human-authorised`nresponse"; x=0.86; y=2.90; c=$purple}
)
foreach ($n in $nodes) {
    $card = Add-Rect $s $n.x $n.y 2.02 1.05 $panel $n.c 5 0
    Add-Text $s $n.n ($n.x+0.15) ($n.y+0.13) 0.35 0.25 9 $n.c $true | Out-Null
    Add-Text $s $n.title ($n.x+0.50) ($n.y+0.10) 1.30 0.27 12 $white $true | Out-Null
    Add-Text $s $n.sub ($n.x+0.17) ($n.y+0.47) 1.68 0.44 10.5 $muted $false | Out-Null
}
Add-Line $s 4.22 2.55 5.33 3.15 $cyan 2.1 $true | Out-Null
Add-Line $s 5.33 4.03 4.80 5.12 $purple 2.1 $true | Out-Null
Add-Line $s 3.28 5.18 1.97 4.03 $cyan 2.1 $true | Out-Null
Add-Line $s 1.96 2.91 3.36 2.42 $purple 2.1 $true | Out-Null

Add-Text $s 'THE LEARNING LOOP' 7.34 1.56 4.6 0.30 10 $cyan $true | Out-Null
$learnItems = @(
    @{t='Learn normal behaviour'; y=2.02; c=$cyan},
    @{t='Predict emerging risk'; y=2.80; c=$purple},
    @{t='Send an early warning'; y=3.58; c=$cyan},
    @{t='Prevent escalation'; y=4.36; c=$green}
)
foreach ($li in $learnItems) {
    Add-IconDot $s 7.38 ($li.y+0.15) $li.c 0.16 | Out-Null
    Add-Text $s $li.t 7.72 $li.y 4.50 0.44 18 $white $true | Out-Null
    if ($li.y -lt 4.3) { Add-Line $s 7.46 ($li.y+0.36) 7.46 ($li.y+0.69) $panel2 1.4 $true | Out-Null }
}
Add-Text $s 'Every confirmed outcome strengthens the next investigation.' 7.38 5.30 4.75 0.70 14 $muted $false | Out-Null

# Slide 3 — tech solution
$s = $presentation.Slides.Add(3, 12)
Add-Base $s 'One agentic workflow, grounded in approved evidence' 'Technical solution' 3
Add-Label $s 'BUILT IN THE ENGINE CODER ENVIRONMENT' 0.58 1.42 12.18 0.42 $panel2 $cyan 10.5 $true $panel2 | Out-Null

Add-Text $s 'EVIDENCE' 0.70 2.08 2.12 0.30 9.5 $muted $true | Out-Null
$inputs = @('DEPENDENCY GRAPH','RAG KNOWLEDGE','LIVE MELT')
for ($i=0; $i -lt $inputs.Count; $i++) {
    $yy = 2.53 + ($i * 0.85)
    Add-Label $s $inputs[$i] 0.68 $yy 2.16 0.52 $panel $white 10.5 $true $(if($i%2 -eq 0){$cyan}else{$purple}) | Out-Null
    Add-Line $s 2.84 ($yy+0.26) 3.49 3.62 $(if($i%2 -eq 0){$cyan}else{$purple}) 1.4 $true | Out-Null
}

$core = Add-Rect $s 3.52 2.18 3.32 2.92 $panel2 $cyan 5 0
Add-Text $s 'LANGGRAPH + LANGCHAIN' 3.80 2.48 2.76 0.32 14 $cyan $true 2 | Out-Null
Add-Text $s 'ReAct agent loop' 4.02 2.90 2.30 0.35 19 $white $true 2 | Out-Null
$react = @('REASON','ACT','OBSERVE','ADJUST')
for ($i=0; $i -lt $react.Count; $i++) {
    $xx = 3.79 + (($i % 2) * 1.47)
    $yy = 3.48 + ([math]::Floor($i/2) * 0.72)
    Add-Label $s $react[$i] $xx $yy 1.20 0.43 $(if($i -eq 3){$purple}else{$panel}) $white 9.5 $true $(if($i -eq 3){$purple}else{$cyan}) | Out-Null
}
Add-Text $s 'Plan · use a tool · inspect · adapt' 3.91 4.64 2.55 0.24 9.5 $muted $false 2 | Out-Null

Add-Line $s 6.84 3.62 7.40 3.62 $cyan 2.2 $true | Out-Null
Add-Text $s 'SPECIALISED MODELS' 7.48 2.08 2.50 0.30 9.5 $muted $true | Out-Null
$models = @(
    @{name='DEEPSEEK V4 FLASH'; role='Investigation + reasoning'; y=2.50; c=$cyan},
    @{name='QWEN 3.5 122B'; role='Independent verification'; y=3.46; c=$purple},
    @{name='QWEN 3 EMBEDDING'; role='Searchable RAG knowledge'; y=4.42; c=$cyan}
)
foreach ($m in $models) {
    Add-Rect $s 7.46 $m.y 3.12 0.75 $panel $m.c 5 0 | Out-Null
    Add-Text $s $m.name 7.65 ($m.y+0.12) 2.73 0.23 11 $white $true | Out-Null
    Add-Text $s $m.role 7.65 ($m.y+0.39) 2.73 0.20 9.5 $muted $false | Out-Null
}
Add-Line $s 10.60 3.62 11.10 3.62 $purple 2.2 $true | Out-Null
Add-Label $s "EVIDENCE-`nBACKED GUIDANCE" 11.13 3.08 1.62 1.08 $cyan $dark 12 $true $cyan | Out-Null
Add-Text $s 'AI chooses approved tools. Backend services control every query.' 3.52 5.63 7.05 0.46 13 $muted $false 2 | Out-Null

# Slide 4 — operational impact
$s = $presentation.Slides.Add(4, 12)
Add-Base $s 'Support engineers from early signal to lasting improvement' 'Operational impact' 4
$steps = @(
    @{t='DETECT'; sub='Earlier'; c=$cyan},
    @{t='DIAGNOSE'; sub='With context'; c=$purple},
    @{t='RESOLVE'; sub='Guided'; c=$cyan},
    @{t='CAPTURE'; sub='AAR'; c=$purple},
    @{t='IMPROVE'; sub='Next response'; c=$green}
)
for ($i=0; $i -lt $steps.Count; $i++) {
    $xx = 0.63 + ($i * 2.52)
    $circle = $s.Shapes.AddShape(9, (Pt $xx), (Pt 1.80), (Pt 1.18), (Pt 1.18))
    $circle.Fill.ForeColor.RGB = $panel; $circle.Line.ForeColor.RGB = $steps[$i].c; $circle.Line.Weight = 2.1
    Add-Text $s ('0'+($i+1)) ($xx+0.34) 2.08 0.50 0.28 13 $steps[$i].c $true 2 | Out-Null
    Add-Text $s $steps[$i].t ($xx-0.18) 3.15 1.54 0.28 13 $white $true 2 | Out-Null
    Add-Text $s $steps[$i].sub ($xx-0.18) 3.50 1.54 0.26 10 $muted $false 2 | Out-Null
    if ($i -lt 4) { Add-Line $s ($xx+1.22) 2.39 ($xx+2.33) 2.39 $steps[$i].c 1.8 $true | Out-Null }
}
Add-Line $s 11.82 4.02 1.22 4.02 $green 1.5 $true | Out-Null
Add-Text $s 'Each confirmed resolution improves the next investigation' 3.82 3.88 5.25 0.30 10.5 $green $true 2 | Out-Null

Add-Text $s 'A SCALABLE OPERATING MODEL' 0.66 4.66 4.2 0.30 10 $cyan $true | Out-Null
Add-Rect $s 0.66 5.12 8.18 0.70 $panel $panel 5 0 | Out-Null
Add-Rect $s 0.66 5.12 6.55 0.70 $cyan $cyan 5 0 | Out-Null
Add-Text $s '80%  AI-supported routine monitoring + investigation' 0.94 5.32 5.90 0.26 13 $dark $true | Out-Null
Add-Text $s '20%  human judgement + approval' 7.33 5.32 1.30 0.30 10 $white $true 2 | Out-Null
Add-Label $s '11 AI AGENTS' 9.31 4.92 1.52 0.64 $purple $white 12 $true $purple | Out-Null
Add-Text $s 'support' 10.96 5.10 0.65 0.25 10 $muted $false 2 | Out-Null
Add-Label $s '28 SYSTEMS' 11.70 4.92 1.08 0.64 $panel $white 11 $true $cyan | Out-Null
Add-Text $s 'Scale capability—not manpower at the same rate.' 9.32 5.92 3.45 0.45 13 $white $true 2 | Out-Null

# Slide 5 — roadmap
$s = $presentation.Slides.Add(5, 12)
Add-Base $s 'Build trust first. Then expand capability.' 'Product roadmap' 5
Add-Text $s 'WE ARE HERE' 0.72 1.42 2.46 0.32 13 $cyan $true 2 | Out-Null
$down = $s.Shapes.AddShape(36, (Pt 1.60), (Pt 1.78), (Pt 0.70), (Pt 0.60))
$down.Fill.ForeColor.RGB = $cyan; $down.Line.Visible = 0

$stageX = @(0.58,3.75,6.92,10.09)
$stageW = 2.68
$stageData = @(
    @{num='01'; title='FOUNDATION'; color=$cyan; items=@('Documents + AARs','Dependency graph','Evidence-backed Q&A','Read-only + verifier')},
    @{num='02'; title='LIVE INTELLIGENCE'; color=$purple; items=@('Live MELT','Adaptive baselines','Anomaly detection','Teams alerts')},
    @{num='03'; title='LEARNING LOOP'; color=$purple; items=@('AAR learning','Pattern recognition','Improvement plans','Specialist agents')},
    @{num='04'; title='CONTROLLED ACTION'; color=$purple; items=@('Approved remediation','Human authorisation','Full audit trail','Bounded autonomy')}
)
Add-Line $s 1.20 2.74 11.90 2.74 $panel2 8 $false | Out-Null
for ($i=0; $i -lt 4; $i++) {
    $d=$stageData[$i]; $x=$stageX[$i]
    $dot=$s.Shapes.AddShape(9,(Pt ($x+0.98)),(Pt 2.48),(Pt 0.52),(Pt 0.52))
    $dot.Fill.ForeColor.RGB=$d.color; $dot.Line.ForeColor.RGB=$navy; $dot.Line.Weight=2
    Add-Text $s $d.num ($x+1.04) 2.61 0.40 0.18 9 $dark $true 2 | Out-Null
    $cardFill = $(if($i -eq 0){$panel2}else{$panel})
    $card = Add-Rect $s $x 3.27 $stageW 2.60 $cardFill $d.color 5 $(if($i -eq 0){0}else{8})
    Add-Text $s $d.title ($x+0.20) 3.52 ($stageW-0.40) 0.32 13 $d.color $true | Out-Null
    for ($j=0; $j -lt $d.items.Count; $j++) {
        Add-IconDot $s ($x+0.22) (4.10+$j*0.40) $d.color 0.09 | Out-Null
        Add-Text $s $d.items[$j] ($x+0.43) (4.00+$j*0.40) ($stageW-0.62) 0.25 10.5 $(if($i -eq 0){$white}else{$muted}) $false | Out-Null
    }
    if ($i -lt 3) { Add-Line $s ($x+$stageW+0.08) 4.54 ($stageX[$i+1]-0.08) 4.54 $d.color 1.7 $true | Out-Null }
}
Add-Label $s 'CURRENT MVP' 0.78 6.15 2.28 0.42 $cyan $dark 10.5 $true $cyan | Out-Null
Add-Text $s 'The earlier stages remain human-controlled; autonomy expands only after safety and reliability are proven.' 3.74 6.18 8.98 0.40 12 $muted $false | Out-Null

# Slide 6 — reflection and closing
$s = $presentation.Slides.Add(6, 12)
Add-Base $s 'What we learned—and what we carry forward' 'Reflection' 6
$cards = @(
    @{x=0.58; title='WHAT WORKED'; body='Nexus gave us the frameworks and libraries to move quickly.'; c=$cyan; n='01'},
    @{x=3.72; title='THE CHALLENGE'; body='First-time NGINE Coder setup: proxy, routing and exposure.'; c=$purple; n='02'},
    @{x=6.86; title='KEY LESSON'; body='Early collaboration resolves unfamiliar platform issues faster.'; c=$cyan; n='03'},
    @{x=10.00; title='NEXT TIME'; body='Engage the platform team earlier—and stay focused on the app.'; c=$purple; n='04'}
)
foreach ($c in $cards) {
    Add-Rect $s $c.x 1.68 2.72 2.52 $panel $c.c 5 0 | Out-Null
    Add-Text $s $c.n ($c.x+0.20) 1.91 0.40 0.27 10 $c.c $true | Out-Null
    Add-Text $s $c.title ($c.x+0.20) 2.33 2.30 0.34 12.5 $white $true | Out-Null
    Add-Text $s $c.body ($c.x+0.20) 2.85 2.28 0.94 12 $muted $false | Out-Null
}
Add-Label $s 'CONTINUE IMPROVING' 0.58 4.55 2.06 0.42 $panel2 $cyan 10 $true $cyan | Out-Null
Add-Text $s 'RAG accuracy and evidence quality remain active improvement areas.' 2.86 4.58 7.95 0.34 13 $muted $false | Out-Null
Add-Line $s 0.58 5.35 12.76 5.35 $panel2 1 | Out-Null
Add-Text $s 'Give engineers the right context earlier.' 0.58 5.72 8.25 0.48 25 $white $true | Out-Null
Add-Text $s 'Support them through resolution.' 0.58 6.21 8.25 0.46 25 $cyan $true | Out-Null
Add-Label $s 'HUMANS REMAIN IN CONTROL' 9.46 5.82 3.30 0.62 $purple $white 12 $true $purple | Out-Null

if (Test-Path -LiteralPath $outPath) { Remove-Item -LiteralPath $outPath -Force }
$presentation.SaveAs($outPath, 24)

if (Test-Path -LiteralPath $previewDir) {
    Get-ChildItem -LiteralPath $previewDir -File | Remove-Item -Force
} else {
    New-Item -ItemType Directory -Path $previewDir | Out-Null
}
$imageFormat = "PNG"
$presentation.Export($previewDir, $imageFormat, 1600, 900)
$presentation.Close()
$ppt.Quit()
[System.Runtime.InteropServices.Marshal]::ReleaseComObject($presentation) | Out-Null
[System.Runtime.InteropServices.Marshal]::ReleaseComObject($ppt) | Out-Null

Write-Output $outPath
Write-Output $previewDir
