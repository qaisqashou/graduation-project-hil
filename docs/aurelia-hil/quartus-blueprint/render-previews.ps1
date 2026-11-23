param(
    [string]$LayoutPath = (Join-Path $PSScriptRoot 'previews/layout.json')
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$sheets = Get-Content -LiteralPath $LayoutPath -Raw | ConvertFrom-Json
$ink = [System.Drawing.ColorTranslator]::FromHtml('#454b50')
$headerColor = [System.Drawing.ColorTranslator]::FromHtml('#edf3f3')
$isolationColor = [System.Drawing.ColorTranslator]::FromHtml('#a04136')

function Draw-Label {
    param($Graphics, [string]$Value, [float]$X, [float]$Y, [float]$Size, [bool]$Bold = $false)
    $style = [System.Drawing.FontStyle]::Regular
    if ($Bold) { $style = [System.Drawing.FontStyle]::Bold }
    $font = [System.Drawing.Font]::new('Arial', $Size, $style, [System.Drawing.GraphicsUnit]::Point)
    try {
        $Graphics.DrawString($Value, $font, [System.Drawing.Brushes]::Black, $X, $Y)
    } finally {
        $font.Dispose()
    }
}

foreach ($sheet in $sheets) {
    $bitmap = [System.Drawing.Bitmap]::new([int]$sheet.width, [int]$sheet.height)
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    $pen = [System.Drawing.Pen]::new($ink, 1.5)
    $isolationPen = [System.Drawing.Pen]::new($isolationColor, 1.5)
    $isolationPen.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash
    $headerBrush = [System.Drawing.SolidBrush]::new($headerColor)
    try {
        $graphics.Clear([System.Drawing.Color]::White)
        $graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
        $graphics.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
        foreach ($wire in $sheet.wires) {
            $graphics.DrawLine($pen, [float]$wire.a[0], [float]$wire.a[1], [float]$wire.b[0], [float]$wire.b[1])
        }
        foreach ($block in $sheet.blocks) {
            $x = [float]$block.x
            $y = [float]$block.y
            $w = [float]$block.w
            $h = [float]$block.h
            $headerHeight = 48
            $titleY = 14
            if (@($block.ports | Where-Object { $_.y -lt 64 }).Count -gt 0) {
                $headerHeight = 32
                $titleY = 8
            }
            $graphics.FillRectangle([System.Drawing.Brushes]::White, $x + 16, $y, $w - 32, $h)
            $graphics.FillRectangle($headerBrush, $x + 16, $y, $w - 32, $headerHeight)
            $graphics.DrawRectangle($pen, $x + 16, $y, $w - 32, $h)
            $graphics.DrawLine($pen, $x + 16, $y + $headerHeight, $x + $w - 16, $y + $headerHeight)
            Draw-Label $graphics $block.name ($x + 32) ($y + $titleY) 10 $true
            Draw-Label $graphics $block.instance ($x + 32) ($y + $h - 24) 8
            if ($block.isolation) {
                $lastPortY = ($block.ports | Measure-Object -Property y -Maximum).Maximum
                $isolationEnd = [Math]::Min($h - 40, $lastPortY + 32)
                $graphics.DrawLine($isolationPen, $x + $w / 2, $y + 64, $x + $w / 2, $y + $isolationEnd)
            }
            foreach ($port in $block.ports) {
                $px = 0
                $endX = 16
                $labelX = 32
                if ($port.side -eq 'right') {
                    $px = $w
                    $endX = $w - 16
                    $labelX = $w - 32 - [Math]::Ceiling($port.name.Length * 8 * 0.9)
                }
                $graphics.DrawLine($pen, $x + $px, $y + $port.y, $x + $endX, $y + $port.y)
                Draw-Label $graphics $port.name ($x + $labelX) ($y + $port.y - 8) 8
            }
            foreach ($note in $block.notes) {
                Draw-Label $graphics $note.value ($x + $note.x) ($y + $note.y) $note.size ([bool]$note.bold)
            }
        }
        foreach ($dot in $sheet.dots) {
            $graphics.FillEllipse([System.Drawing.Brushes]::Black, [float]$dot[0] - 4, [float]$dot[1] - 4, 8, 8)
        }
        foreach ($label in $sheet.labels) {
            Draw-Label $graphics $label.value $label.x $label.y $label.size ([bool]$label.bold)
        }
        $outputPath = Join-Path $PSScriptRoot ('previews/' + $sheet.name + '.png')
        $bitmap.Save($outputPath, [System.Drawing.Imaging.ImageFormat]::Png)
        Write-Output $outputPath
    } finally {
        $headerBrush.Dispose()
        $isolationPen.Dispose()
        $pen.Dispose()
        $graphics.Dispose()
        $bitmap.Dispose()
    }
}
