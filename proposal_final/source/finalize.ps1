# Fills the table of contents with Word and writes the PDF next to the document.
#   powershell -File finalize.ps1 <document.docx>
param([Parameter(Mandatory)][string]$Docx)
$path = (Resolve-Path $Docx).Path
$word = New-Object -ComObject Word.Application
try {
    $word.Visible = $false; $word.DisplayAlerts = 0
    $doc = $word.Documents.Open($path, $false, $false)
    foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
    $doc.Save()
    $doc.ExportAsFixedFormat([IO.Path]::ChangeExtension($path, '.pdf'), 17)
    "pages: " + $doc.ComputeStatistics(2) + "  words: " + $doc.ComputeStatistics(0)
    $doc.Close($false)
} finally { $word.Quit(); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($word) }
