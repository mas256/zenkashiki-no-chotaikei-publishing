# 生成物：scripts/tex-spacing.py が生成。Pythonを使わずに素の upLaTeX で組む。
$latex      = 'uplatex -halt-on-error -interaction=nonstopmode -file-line-error %O %S';
$bibtex     = 'upbibtex %O %B';
$makeindex  = 'upmendex %O -o %D %S';
$dvipdf     = 'dvipdfmx %O -o %D %S';
$pdf_mode   = 3;   # dvi -> pdf (dvipdfmx)
$max_repeat = 5;
