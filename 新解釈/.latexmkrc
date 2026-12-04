# 原稿から gen/ を生成し、生成された同名の原稿を upLaTeX で組む。
# エラーや SyncTeX は gen/ 側を指す。行番号は元原稿と同じなので、元原稿の同じ行を直す。
use Cwd qw(abs_path getcwd);
use File::Basename qw(dirname basename);
my $book_dir = abs_path(dirname(__FILE__));
my $repo_dir = abs_path("$book_dir/..");
my $gen_dir  = "$repo_dir/gen/" . basename($book_dir);
my $python   = $^O eq 'MSWin32' ? 'python' : 'python3';
system($python, "$repo_dir/scripts/tex-spacing.py") == 0
  or die "Cannot generate gen/ from the manuscripts\n";
sub book_generated_latex {
  my $source = pop @_;
  my $here = getcwd();
  chdir $gen_dir or die "Cannot enter $gen_dir\n";
  my $status = system('uplatex', '-halt-on-error', '-interaction=nonstopmode',
                      '-file-line-error', @_, basename($source));
  chdir $here;
  return $status;
}
$latex      = 'internal book_generated_latex %O %S';
$bibtex     = 'upbibtex %O %B';
$makeindex  = 'upmendex %O -o %D %S';
$dvipdf     = 'dvipdfmx %O -o %D %S';
$pdf_mode   = 3;   # dvi -> pdf (dvipdfmx)
$max_repeat = 5;
$aux_dir    = "$repo_dir/out/latex-aux/new-interpretation";
