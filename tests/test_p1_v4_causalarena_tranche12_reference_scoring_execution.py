import importlib.util
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def mod():
 p=ROOT/"scripts/score_p1_v4_causalarena_tranche12_reference_authorized.py";s=importlib.util.spec_from_file_location("score",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def test_metric_counts_and_reverse_penalty():
 m=mod();pred={('A','B')};truth={('B','A')};assert m.counts(pred,truth)==(0,1,1);assert m.metric(0,1,1)==(0.0,0.0,0.0)
def test_seeded_skeleton_extension_is_acyclic_and_complete():
 m=mod();nodes=['A','B','C'];u={frozenset(('A','B')),frozenset(('B','C')),frozenset(('A','C'))};d=m.extension(nodes,set(),u,'seed',True);assert len(d)==3 and m.acyclic(nodes,d)
def test_cpdag_extension_does_not_require_parents_to_be_adjacent():
 m=mod();nodes=['P1','P2','N','X'];d={('P1','X'),('P2','X')};u={frozenset(('N','X')),frozenset(('N','P1')),frozenset(('N','P2'))};assert m.extension(nodes,d,u,'seed',False)is not None
def test_dry_run_does_not_decode_reference(tmp_path,monkeypatch,capsys):
 m=mod();monkeypatch.setattr('sys.argv',['score','dry-run']);m.main();assert 'PASS_DRY_RUN_REFERENCE_NOT_DECODED' in capsys.readouterr().out
