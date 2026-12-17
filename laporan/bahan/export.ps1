$ErrorActionPreference="Stop"
$w=New-Object -ComObject Word.Application
$w.Visible=$false
$w.DisplayAlerts=0
try {
$d=$w.Documents.Open('D:\KP FINAL\laporan\Laporan_KP_Nagata.docx',$false,$true)
$d.Repaginate()
$d.ExportAsFixedFormat('D:\KP FINAL\laporan\Laporan_KP_Nagata.pdf',17)
$d.Close(0)
} finally {$w.Quit(0)}
